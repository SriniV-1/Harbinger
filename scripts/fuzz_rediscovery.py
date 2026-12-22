"""Head-to-head: does aiming fuzzers at Harbinger's forecast rediscover known bugs faster?

For each known OSS-Fuzz bug of a project (one per fixed version):
  - check out the parent of the fix commit (the bug is still there) and build the harnesses;
  - pick the harness whose seed inputs reach the bug's crash frames (same harness for every arm);
  - run three arms, --trials each, --seconds per trial, libFuzzer stopping at the first crash:
      none      no focus (plain libFuzzer, the control)
      forecast  -focus_function = the highest-ranked function in the crash-site forecast made
                at the quarterly cutoff before the fix (walk-forward, trained only on earlier
                quarters), among those the harness's seeds reach
      oracle    -focus_function = the bug's own crash frame (upper bound, uses the answer)
      loop      the closed loop (harbinger/fuzz/loop.py): the top --loop-top forecast functions are
                arms with the forecast probability as prior; 60-second focused slices go to the arm
                where a crash is still most likely, updating each arm's posterior from how much the
                fuzzer has exercised it without crashing (run with --arms loop --tag loop)
  - a trial "rediscovers" the bug if its crash's top frames overlap the bug's crash state.

Writes results/fuzz/rediscovery/<project>.md and .csv. Rediscovered crashes are already-fixed,
public OSS-Fuzz bugs; anything else that crashes is saved privately for review.

  python scripts/fuzz_rediscovery.py --recipe configs/fuzz/lcms.yaml --preds .cache/crash_preds.pkl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import zlib
import subprocess
import threading
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harbinger.fuzz.rig import ENGINE, AflPool, Recipe, build, build_afl, run_afl, run_ensemble, collect_seeds, focus_probe, run_one  # noqa: E402
from harbinger.code.graph import short_name  # noqa: E402
from harbinger.fuzz.loop import Arm, run_loop  # noqa: E402
from harbinger.fuzz.adapt import Harness, Scheduler, run_schedule  # noqa: E402

ARMS = ("none", "afl", "afl4", "afl_all", "afl_pick", "afl_loop", "afl_adapt", "afl_adapt_grow", "afl_rr", "afl_rr_pick", "afl2", "afl_aim", "forecast", "hybrid", "oracle", "loop", "loop_static", "loop_random")
LOOPS = ("loop", "loop_static", "loop_random")


def worktree(repo: Path, sha: str, dest: Path) -> Path:
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "-C", str(repo), "worktree", "add", "--detach", "-f", str(dest.resolve()), sha],
                       check=True, capture_output=True)
    return dest


def bugs_for(project: str, one_per_version: bool = True) -> pd.DataFrame:
    a = pd.read_pickle("results/labels/agreement.pkl")
    a = a[a.project == project].copy()
    # Drop file names and C++ frames too generic to aim at (conversion operators like
    # 'operator unsigned short' run everywhere; 'Foo>' is a truncated template name).
    a["frames"] = a.frames.map(lambda f: [x for x in f if not x.endswith((".c", ".cc", ".cpp", ">"))
                                          and not x.startswith("operator")][:3])
    a = a[a.frames.map(len) > 0]
    return a.drop_duplicates("sha") if one_per_version else a


def matches(crash, frames: list[str]) -> bool:
    if crash is None or not crash.frames:
        return False
    got = [short_name(f) for f in crash.frames[:3]]
    return bool(set(got) & set(frames)) and (got[0] in frames or frames[0] in got)


# Frames of every OSS-Fuzz bug already public in OSV for this project (set in main). Results that
# get committed name a crash only if it matches one of these; any other crash is written as an
# opaque id ("unlisted-<hash>"), so results can be published without disclosing an unknown bug.
KNOWN: list[list[str]] = []


def public_label(crash) -> str:
    fr = [short_name(f) for f in crash.frames[:3]]
    if any(matches(crash, k) for k in KNOWN if k):
        return " <- ".join(fr[:2])
    return "unlisted-" + hashlib.sha1(("|".join([crash.kind or ""] + fr)).encode()).hexdigest()[:10]


def focus_budget(foci: list, prob: dict, seconds: int, weighted: bool, floor: float = 0.5) -> list[int]:
    """Seconds per focus. Even split by default; weighted: in proportion to the forecast
    probability, with every focus guaranteed `floor` of an even share (so a long tail of
    low-probability functions still gets a look) and at least 20 s each."""
    n = len(foci)
    if not weighted or n < 2:
        return [seconds // n] * n
    p = np.array([max(prob.get(f, 0.0), 0.0) for f in foci], dtype=float)
    if p.sum() <= 0:
        return [seconds // n] * n
    w = floor / n + (1 - floor) * p / p.sum()
    return [max(20, int(seconds * x)) for x in w]


def rare_score(p: float, reach: float) -> float:
    """Forecast probability discounted by how much of the seed corpus already runs the function.
    Functions most inputs reach get no direction from -focus_function, and crash sites cluster where
    fuzzing coverage is new (newly reached functions: 4.8x the crash-site rate, coverage study)."""
    return p * (1.0 - min(max(reach, 0.0), 1.0))


def harness_weights(afl_bins: dict, by_name: dict, seeds: Path, top: list[tuple[str, float]],
                    floor: float = 0.5) -> dict[str, float]:
    """Share of the budget per harness: half even, half in proportion to the forecast risk its seed
    inputs reach (sum over the top forecast functions of probability x share of seeds running it).
    Uses only the forecast and the seeds, never the bug."""
    names = sorted(h for h in afl_bins if h in by_name)
    mass = {}
    for h in names:
        n = max(sum(1 for _ in seeds.iterdir()), 1)
        mass[h] = sum(p * max(focus_probe(by_name[h], seeds, f), 0) / n for f, p in dict(top).items())
    return pick_shares(mass, floor)


def harness_prior(weight: float, top: float, lo: float = 0.05, hi: float = 0.5) -> float:
    """A harness's prior chance of holding a findable bug, from its forecast weight relative to
    the best harness: between `lo` (no forecast risk reached) and `hi` (the most)."""
    return lo + (hi - lo) * (weight / top if top > 0 else 0.0)


def pick_shares(mass: dict[str, float], floor: float = 0.5) -> dict[str, float]:
    n = len(mass)
    tot = sum(mass.values())
    if not n:
        return {}
    if tot <= 0:
        return {h: 1 / n for h in mass}
    return {h: floor / n + (1 - floor) * m / tot for h, m in mass.items()}


def hybrid_plan(foci: list, segs: list[int], plain_share: float = 0.5) -> tuple[list, list[int]]:
    """Interleave plain (unaimed) slices with the aimed ones, one corpus throughout: aiming then
    costs at most `1 - plain_share` of plain fuzzing's time, and the plain slices carry on from
    whatever the aimed slices found (and the other way round). The aimed slices keep their
    relative (e.g. confidence-weighted) shares of the aimed time."""
    total = sum(segs)
    aimed = [max(20, int(s * (1 - plain_share))) for s in segs]
    plain = max(20, int(total * plain_share / max(len(foci), 1)))
    out_f, out_s = [], []
    for f, s in zip(foci, aimed):
        out_f += [None, f]
        out_s += [plain, s]
    return out_f, out_s


def closeness_table(ran: pd.DataFrame) -> list[str]:
    """How close each approach got even when nothing crashed: the share of the final corpus that
    runs the bug's crash function ('bug_reach_end'), averaged over trials per bug, then compared
    with plain fuzzing bug by bug (sign test: does the arm beat 'none' on more bugs than chance?)."""
    if "bug_reach_end" not in ran or ran["bug_reach_end"].isna().all():
        return []
    from scipy.stats import binomtest
    per = ran.pivot_table(index="vuln_id", columns="arm", values="bug_reach_end", aggfunc="mean")
    out = ["## How close each approach got", "",
           "Share of the fuzzer's final inputs that run the buggy function (higher = closer to the bug), "
           "mean over bugs; then, bug by bug, how often the approach beat plain fuzzing.", "",
           "| arm | mean closeness | bugs closer than none | bugs further | sign-test p |", "|---|---|---|---|---|"]
    for arm in [x for x in ARMS if x in per.columns]:
        m = per[arm].mean()
        if arm == "none" or "none" not in per:
            out.append(f"| {arm} | {m:.3f} | - | - | - |")
            continue
        pair = per[[arm, "none"]].dropna()
        win, lose = int((pair[arm] > pair["none"]).sum()), int((pair[arm] < pair["none"]).sum())
        p = binomtest(win, win + lose).pvalue if win + lose else float("nan")
        out.append(f"| {arm} | {m:.3f} | {win} | {lose} | {p:.2f} |")
    return out + [""]


def crash_log(timed: list) -> str:
    """Every distinct crash of a run as JSON [[seconds, kind, [top 3 frames]], ...], first sighting
    only. Lets the analysis credit a run with *any* known bug it rediscovers, not just its target."""
    seen, out = set(), []
    for t, c in sorted(timed, key=lambda x: x[0]):
        if c is None or not c.frames:
            continue
        fr = [short_name(f) for f in c.frames[:3]]
        key = (c.kind, tuple(fr))
        if key not in seen:
            seen.add(key)
            label = public_label(c)
            out.append([round(float(t), 1), c.kind, fr if not label.startswith("unlisted-") else [label]])
    return json.dumps(out)


def end_reach(harness, corpus: Path, target: str, scratch: Path) -> float | None:
    """Share of the final corpus that executes the bug's crash frame: progress toward the bug
    even in runs that never trigger it."""
    if not corpus.exists():
        return None
    n = sum(1 for _ in corpus.iterdir())
    hit = focus_probe(harness, corpus, target, timeout=600, scratch=scratch)
    return round(hit / n, 4) if n and hit >= 0 else None


def forecast_scores(preds: pd.DataFrame, project: str, fix_ts: pd.Timestamp, horizon: int = 90) -> list[tuple[str, float]]:
    """(function, crash probability), best first, from the forecast made at the cutoff before the fix."""
    p = preds[preds.project == project]
    cut = [c for c in sorted(p.cutoff.unique()) if c <= fix_ts < c + pd.Timedelta(days=horizon)]
    if not cut:
        return []
    q = p[p.cutoff == cut[0]].sort_values("p_crash_model", ascending=False)
    return [(short_name(n), float(v)) for n, v in zip(q.name, q.p_crash_model)]


def forecast_ranking(preds: pd.DataFrame, project: str, fix_ts: pd.Timestamp, horizon: int = 90) -> list[str]:
    return [n for n, _ in forecast_scores(preds, project, fix_ts, horizon)]


POOL_ARMS = ("afl_adapt", "afl_adapt_grow", "afl_rr", "afl_rr_pick")


def pool_trials_at_once(pool_campaigns: int, max_alive: int) -> int:
    """Concurrent trials of the paused-campaign arms that keep at most `pool_campaigns` alive."""
    return max(1, pool_campaigns // max(max_alive, 1))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--recipe", required=True, type=Path)
    ap.add_argument("--preds", type=Path, default=Path(".cache/crash_preds.pkl"))
    ap.add_argument("--seconds", type=int, default=300)
    ap.add_argument("--trials", type=int, default=3)
    ap.add_argument("--top", type=int, default=50, help="forecast functions considered for focus")
    ap.add_argument("--hub-frac", type=float, default=0.5,
                    help="skip forecast functions run by more than this share of seed inputs")
    ap.add_argument("--segments", type=int, default=5, help="forecast functions the forecast arm cycles through")
    ap.add_argument("--arms", default="none,forecast,oracle")
    ap.add_argument("--tag", default="", help="suffix for the results files, e.g. loop")
    ap.add_argument("--loop-top", type=int, default=50, help="forecast functions the loop arm allocates over")
    ap.add_argument("--slice", type=int, default=60, help="loop arm slice length (seconds)")
    ap.add_argument("--weighted", action="store_true",
                    help="forecast arm: split time by forecast probability instead of evenly")
    ap.add_argument("--reach-sample", type=int, default=200, help="corpus inputs replayed to update reach")
    ap.add_argument("--top-frac", type=float, default=0.0,
                    help="aim the forecast and loop arms at this share of the ranking (e.g. 0.01 = top 1%%); "
                         "overrides --top/--segments/--loop-top")
    ap.add_argument("--value-profile", action="store_true",
                    help="libFuzzer -use_value_profile=1 for every arm (climbs towards magic values)")
    ap.add_argument("--trial-index", type=int, default=-1, help="run only this trial (one runner per trial in CI)")
    ap.add_argument("--explore-every", type=int, default=2,
                    help="afl_loop: every k-th slice goes round robin (0 = pure Thompson sampling)")
    ap.add_argument("--harness-slice", type=int, default=180, help="afl_loop slice length (seconds)")
    ap.add_argument("--max-alive", type=int, default=3,
                    help="afl_adapt: paused AFL++ campaigns kept in memory per trial (about 1 GB each)")
    ap.add_argument("--pool-campaigns", type=int, default=6,
                    help="AFL++ campaigns alive at once per runner over all concurrent pool trials "
                         "(afl_adapt/afl_rr...): trials run at most pool_campaigns // max_alive at a time")
    ap.add_argument("--pick-top", type=int, default=40, help="forecast functions used to weigh harnesses (afl_pick)")
    ap.add_argument("--prefer-rare", action="store_true",
                    help="rank aim targets by forecast x (1 - share of seeds reaching them)")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--max-bugs", type=int, default=0)
    ap.add_argument("--report-only", action="store_true", help="rebuild the report from the CSV and exit")
    ap.add_argument("--bug-index", type=int, default=-1, help="run only the i-th bug (for CI matrices)")
    ap.add_argument("--forecast-json", type=Path, default=None,
                    help="per-bug forecasts exported by --export-forecasts (used instead of --preds, e.g. in CI)")
    ap.add_argument("--export-forecasts", type=Path, default=None,
                    help="write each bug's walk-forward forecast (every function, best first) to this JSON and exit")
    ap.add_argument("--since", default="2022-04-01")
    ap.add_argument("--work", type=Path, default=Path(".cache/fuzzwork/rediscovery"))
    a = ap.parse_args()

    r = Recipe.load(a.recipe)
    ENGINE["value_profile"] = a.value_profile
    name = r.project.split("/")[-1]
    repo = Path(".cache/repos") / (r.project.replace("/", "__") + ".git")
    harness_dir = Path(".cache/fuzzwork/oss-fuzz/projects") / r.oss_fuzz_project
    preds = None if a.forecast_json else pd.read_pickle(a.preds)
    exported = json.loads(a.forecast_json.read_text()) if a.forecast_json else {}
    bugs = bugs_for(r.project)
    KNOWN[:] = [[short_name(f) for f in fr] for fr in bugs_for(r.project, one_per_version=False).frames]
    bugs["fix_ts"] = [pd.Timestamp(subprocess.run(["git", "-C", str(repo), "show", "-s", "--format=%cI", s],
                                                  capture_output=True, text=True).stdout.strip()).tz_convert("UTC")
                      for s in bugs.sha]
    bugs = bugs[bugs.fix_ts >= pd.Timestamp(a.since, tz="UTC")].sort_values("fix_ts")
    bugs = bugs.drop_duplicates("vuln_id")  # one entry per bug, so --bug-index matches the exported forecast order
    if a.max_bugs:
        bugs = bugs.head(a.max_bugs)
    if a.export_forecasts:
        out_json = {b.vuln_id: {"fix": b.sha, "fix_ts": str(b.fix_ts),
                                "scores": [[n, round(p, 6)] for n, p in forecast_scores(preds, r.project, b.fix_ts)],
                                "functions": len(forecast_scores(preds, r.project, b.fix_ts)),
                                "bug_rank": next((i + 1 for i, (n, _) in enumerate(forecast_scores(preds, r.project, b.fix_ts))
                                                  if n in [short_name(f) for f in b.frames]), None)}
                    for b in bugs.itertuples()}
        # every known bug of the project (all dates, one per fix), so runs can be credited for
        # rediscovering any bug still present in the version they fuzz
        allb = bugs_for(r.project)
        allb["fix_ts"] = [str(pd.Timestamp(subprocess.run(["git", "-C", str(repo), "show", "-s", "--format=%cI", x],
                                                          capture_output=True, text=True).stdout.strip() or "NaT"))
                          for x in allb.sha]
        known = [[v, ts, fr] for v, ts, fr in zip(allb.vuln_id, allb.fix_ts, allb.frames)]
        a.export_forecasts.with_name(a.export_forecasts.stem + "_known_bugs.json").write_text(
            json.dumps(known, separators=(",", ":")) + "\n")
        a.export_forecasts.parent.mkdir(parents=True, exist_ok=True)
        a.export_forecasts.write_text(json.dumps(out_json, separators=(",", ":")) + "\n")
        print(f"{len(out_json)} bug forecasts -> {a.export_forecasts}")
        return
    if a.bug_index >= 0:
        bugs = bugs.iloc[[a.bug_index]] if a.bug_index < len(bugs) else bugs.iloc[[]]
    out = Path("results/fuzz/rediscovery")
    out.mkdir(parents=True, exist_ok=True)
    arms_run = tuple(x for x in a.arms.split(",") if x)
    name = name + (f"_{a.tag}" if a.tag else "")
    csv_path = out / f"{name}.csv"
    done = pd.read_csv(csv_path) if csv_path.exists() else pd.DataFrame()
    if a.report_only:
        write_report(done, out / f"{name}.md", r.project, a)
        return
    rows = done.to_dict("records")

    for b in bugs.itertuples():
        if len(done) and b.vuln_id in set(done.vuln_id):
            continue
        parent = subprocess.run(["git", "-C", str(repo), "rev-parse", f"{b.sha}^"], capture_output=True,
                                text=True).stdout.strip()
        src = worktree(repo, parent, a.work / "src" / parent[:12])
        bins = build(r, src, r.harnesses_in(src, harness_dir.parent), a.work / "build" / parent[:12], jobs=a.jobs)
        seeds = collect_seeds(r, src, a.work / "seeds" / parent[:12])
        frames = [short_name(f) for f in b.frames]
        hdir = r.harnesses_in(src, harness_dir.parent)
        # the project's fuzzing dictionary (as OSS-Fuzz uses it), the same for every arm
        dct = next((d for d in (src / (r.dictionary or ""), hdir / (r.dictionary or ""))
                    if r.dictionary and d.is_file()), None)
        best = None
        for f in frames:  # harness whose seeds reach the crash state, innermost frame first
            hits = sorted(((focus_probe(x, seeds, f), x) for x in bins), key=lambda t: (-t[0], t[1].name))
            if hits and hits[0][0] > 0:
                best = (hits[0][1], f)
                break
        base = {"vuln_id": b.vuln_id, "fix": b.sha[:12], "fix_date": str(b.fix_ts.date()), "crash": b.crash_type,
                "frames": " <- ".join(frames), "harnesses_built": len(bins)}
        if best is None:
            why = "no harness built" if not bins else "no harness's seeds reach the crash state"
            rows.append({**base, "arm": "skipped", "note": why})
            pd.DataFrame(rows).to_csv(csv_path, index=False)
            continue
        harness, oracle = best
        if exported:
            scores = [tuple(x) for x in exported[b.vuln_id]["scores"]]
            ranking = [n for n, _ in scores] + [None] * (exported[b.vuln_id]["functions"] - len(scores))
        else:
            scores = forecast_scores(preds, r.project, b.fix_ts)
            ranking = [n for n, _ in scores]
        rank_of_bug = (exported[b.vuln_id]["bug_rank"] if exported else
                       next((i + 1 for i, n in enumerate(ranking) if n in frames), None))
        n_seeds = sum(1 for _ in seeds.iterdir())
        if a.top_frac:  # aim at the top share of the ranking, not a fixed handful
            k = max(5, int(np.ceil(a.top_frac * len(ranking))))
            a.top, a.segments, a.loop_top = 2 * k, k, k
        # top forecast functions this harness reaches, skipping hubs most inputs already run
        # (context setup, allocators, plugin lookup): focusing on those gives libFuzzer no direction
        forecast_foci, reach_share = [], {}
        for n in dict.fromkeys(x for x in ranking[:a.top] if x):  # same short name = same focus target
            touched = focus_probe(harness, seeds, n)
            if 0 < touched <= a.hub_frac * n_seeds:
                forecast_foci.append(n)
                reach_share[n] = touched / max(n_seeds, 1)
            if len(forecast_foci) == (2 if a.prefer_rare else 1) * a.segments:
                break
        prob = dict(scores)
        if a.prefer_rare:  # aim where the forecast is high but the seeds barely reach (the fuzzing frontier)
            prob = {**prob, **{n: rare_score(prob.get(n, 0.0), reach_share[n]) for n in forecast_foci}}
            forecast_foci = sorted(forecast_foci, key=lambda n: -prob[n])[:a.segments]
        def candidates(pool):  # functions the harness resolves, reached or not, minus hubs
            out, seen = [], set()
            for n, pr in pool:  # first (highest) score per name: overloads share one focus target
                if n in seen:
                    continue
                seen.add(n)
                touched = focus_probe(harness, seeds, n)
                if touched >= 0 and touched <= a.hub_frac * n_seeds:
                    out.append((n, pr, touched / max(n_seeds, 1)))
            return out

        loop_sets = {}
        if {"loop", "loop_static"} & set(arms_run):
            loop_sets["loop"] = loop_sets["loop_static"] = candidates(scores[:a.loop_top])
        if "loop_random" in arms_run:
            # ablation: same machinery, but the candidates are a random draw from the whole project
            # (fixed per bug) and every candidate gets the same prior, so the forecast plays no part
            rng = np.random.default_rng(zlib.crc32(b.vuln_id.encode()))
            pool = [scores[i] for i in rng.permutation(len(scores))[: 3 * a.loop_top]]
            cand = candidates(pool)[: len(loop_sets.get("loop", [])) or a.loop_top]
            flat = float(np.mean([p for _, p, _ in loop_sets.get("loop", cand)])) if cand else 0.01
            loop_sets["loop_random"] = [(n, flat, rc) for n, _, rc in cand]
        jobs = []
        for arm in arms_run:
            foci = {"none": [None], "afl": [None], "afl2": [None], "afl4": [None], "afl_aim": forecast_foci, "afl_all": [None], "afl_pick": [None], "afl_loop": [None], "afl_adapt": [None], "afl_adapt_grow": [None], "afl_rr": [None], "afl_rr_pick": [None], "forecast": forecast_foci, "hybrid": forecast_foci, "oracle": [oracle],
                    **{k: [n for n, _, _ in v] for k, v in loop_sets.items()}}[arm]
            if not foci:
                continue
            for t in (range(a.trials) if a.trial_index < 0 else [a.trial_index]):
                jobs.append((arm, t, foci))
        from concurrent.futures import ThreadPoolExecutor

        def go_loop(t, variant="loop"):
            rd = a.work / "runs" / b.vuln_id / (f"{variant}_{a.tag}_{t}" if a.tag else f"{variant}_{t}")
            st = {"offset": 0.0, "found_at": None, "crashes": [], "cov": None, "timed": []}
            arms = [Arm(n, pr, reach=rc) for n, pr, rc in loop_sets[variant]]

            def fuzz(arm, sec):
                rec = run_one(harness, arm.name, int(sec), rd, seeds, dct, keep_going=True)
                for when, c in rec["crashes"]:
                    st["crashes"].append(c)
                    st["timed"].append((st["offset"] + when, c))
                    if st["found_at"] is None and matches(c, frames):
                        st["found_at"] = st["offset"] + when
                st["offset"] += rec["seconds"]
                st["cov"] = rec["cov"]
                for f in (rd / "crashes").iterdir():
                    f.rename(f.with_name("seen-" + f.name)) if f.name.startswith("crash-") else None
                return rec

            def reach_of(arm):
                # share of the current corpus that runs the arm's function, estimated on a fixed-size
                # random sample: replaying the whole growing corpus after every slice made loop jobs
                # spend more time probing than fuzzing (and hit the 6-hour limit)
                corpus = rd / "corpus"
                src_dir = corpus if corpus.exists() and any(corpus.iterdir()) else seeds
                files = sorted(src_dir.iterdir())
                if len(files) > a.reach_sample:
                    pick = np.random.default_rng(len(files)).choice(len(files), a.reach_sample, replace=False)
                    sample = rd / f"reach_sample_{len(files)}"
                    sample.mkdir(parents=True, exist_ok=True)
                    for i in pick:
                        link = sample / files[i].name
                        if not link.exists():
                            link.symlink_to(files[i].resolve())
                    src_dir, files = sample, [files[i] for i in pick]
                return max(focus_probe(harness, src_dir, arm.name, scratch=rd / "probe"), 0) / max(len(files), 1)

            def attribute(rec, arms_):
                names = {short_name(f) for _, c in rec["crashes"] for f in (c.frames[:3] if c else [])}
                return [x for x in arms_ if x.name in names]

            rd.mkdir(parents=True, exist_ok=True)
            alloc, events = run_loop(arms, a.seconds, a.slice, fuzz, reach_of, attribute, seed=t,
                                     log=rd / "loop.log", learn=variant != "loop_static")
            order = [e["arm"] for e in events]
            kinds = sorted({public_label(c) for c in st["crashes"] if c and c.frames and not matches(c, frames)})
            bug_arm = next((x for x in arms if x.name in frames), None)
            return {**base, "arm": variant, "trial": t, "harness": harness.name,
                    "focus": " | ".join(dict.fromkeys(order)), "bug_rank_in_forecast": rank_of_bug,
                    "forecast_size": len(ranking), "found": st["found_at"] is not None,
                    "time_to_find": st["found_at"], "seconds": round(st["offset"], 1), "cov": st["cov"],
                    "other_crash_kinds": len(kinds), "other_crashes": "; ".join(kinds[:5]),
                    "loop_arms": len(arms), "bug_in_arms": bug_arm is not None,
                    "bug_arm_seconds": round(bug_arm.seconds, 1) if bug_arm else None,
                    "bug_arm_q_end": round(alloc.q(bug_arm), 6) if bug_arm else None,
                    # compact replay of the loop's choices: [seconds so far, function, reach, posterior]
                    "loop_trace": json.dumps([[e["t"], e["arm"], e["reach"]] for e in events]),  # no posterior: a jump would hint where an unlisted crash was
                    "crash_log": crash_log(st["timed"]),
                    "bug_reach_end": end_reach(harness, rd / "corpus", oracle, rd / "probe_end")}

        afl_bins = (build_afl(r, src, hdir, a.work / "build_afl" / parent[:12], jobs=a.jobs)
                    if {"afl", "afl2", "afl4", "afl_aim", "afl_all", "afl_pick", "afl_loop", "afl_adapt", "afl_adapt_grow", "afl_rr", "afl_rr_pick"} & set(arms_run) else {})
        by_name = {x.name: x for x in bins}
        t_plan = time.monotonic()
        pick_w = (harness_weights(afl_bins, by_name, seeds, scores[:a.pick_top])
                  if {"afl_pick", "afl_loop", "afl_adapt", "afl_adapt_grow", "afl_rr_pick"} & set(arms_run) else {})
        # the seed passes behind the split are real work a user would wait for; recorded so the
        # report can say how much planning the forecast split costs (not charged to the budget)
        plan_seconds = round(time.monotonic() - t_plan, 1) if pick_w else 0.0

        def go_harness_loop(t):
            # the closed loop at harness level: each harness is an arm whose prior is the forecast
            # risk its seeds reach; slices of AFL++ time (resumed campaigns) go by Thompson sampling,
            # and time spent on a harness without a crash lowers its posterior, so the budget starts
            # where the forecast points and spreads out as those harnesses come up dry
            rd0 = a.work / "runs" / b.vuln_id / f"afl_loop_{t}"
            names = sorted(h for h in afl_bins if h in by_name)
            top = max(pick_w.values()) if pick_w else 1.0
            arms = [Arm(h, prior=harness_prior(pick_w.get(h, 0.0), top), reach=1.0) for h in names]
            seen = {h: set() for h in names}
            st = {"offset": 0.0, "timed": []}

            def fuzz(arm, sec):
                ab, cb = afl_bins[arm.name]
                rec = run_afl(ab, cb, by_name[arm.name], int(sec), rd0 / arm.name, seeds, dct, seen=seen[arm.name])
                # guard: a slice that ends early still uses up its budget, so the loop cannot spin
                rec["seconds"] = max(rec["seconds"], 0.5 * sec)
                # a new crash is dated to the end of the slice it appeared in (conservative)
                st["timed"] += [(st["offset"] + rec["seconds"], c) for _, c in rec["crashes"]]
                st["offset"] += rec["seconds"]
                return rec

            rd0.mkdir(parents=True, exist_ok=True)
            alloc, events = run_loop(arms, a.seconds, a.harness_slice, fuzz, lambda arm: 1.0, lambda rec, arms_: [],
                                     seed=t, log=rd0 / "loop.log", explore_every=a.explore_every)
            timed = sorted(st["timed"], key=lambda x: x[0])
            found_at = next((x for x, c in timed if matches(c, frames)), None)
            kinds = sorted({public_label(c) for _, c in timed if c and c.frames and not matches(c, frames)})
            share = sum(e["seconds"] for e in events if e["arm"] == harness.name) / max(st["offset"], 1)
            hd = rd0 / harness.name
            return {**base, "arm": "afl_loop", "trial": t, "harness": harness.name,
                    "focus": " | ".join(dict.fromkeys(e["arm"] for e in events)),
                    "bug_rank_in_forecast": rank_of_bug, "forecast_size": len(ranking),
                    "found": found_at is not None, "time_to_find": found_at, "seconds": round(st["offset"], 1),
                    "other_crash_kinds": len(kinds), "other_crashes": "; ".join(kinds[:5]),
                    "crash_log": crash_log(timed),
                    "bug_reach_end": end_reach(harness, hd / "corpus", oracle, hd / "probe_end") if hd.exists() else None,
                    "bug_harness_share": round(share, 3),
                    "loop_trace": json.dumps([[e["t"], e["arm"]] for e in events])}

        def go_adapt(t, arm="afl_adapt"):
            # the adaptive loop: every harness's AFL++ campaign stays alive and is paused between
            # slices; after one warm-up slice each, time goes by Thompson sampling of each harness's
            # recent discovery rate (new queue entries per second) times its forecast share
            # afl_rr / afl_rr_pick: the same pool, warm-up and slices without feedback (even or
            # forecast shares, interleaved), the ablation that isolates what feedback adds
            rd0 = a.work / "runs" / b.vuln_id / f"{arm}_{t}"
            names = sorted(h for h in afl_bins if h in by_name)
            hs = [Harness(h, weight=1 / len(names) if arm == "afl_rr" else pick_w.get(h, 1 / len(names))) for h in names]
            policy = {"afl_adapt": "adapt", "afl_adapt_grow": "adapt", "afl_rr": "even", "afl_rr_pick": "forecast"}[arm]
            sched = Scheduler(hs, floor=0.0, seed=t, policy=policy)  # pick_w already holds the even floor
            pool = AflPool({h: (*afl_bins[h], by_name[h]) for h in names}, rd0, seeds, dct, max_alive=a.max_alive)
            try:
                events = run_schedule(sched, a.seconds, lambda x, sec: pool.run(x.name, sec), grow=arm == "afl_adapt_grow")
            finally:
                pool.close()
            timed = sorted(pool.crashes, key=lambda x: x[0])
            found_at = next((w for w, c in timed if matches(c, frames)), None)
            kinds = sorted({public_label(c) for _, c in timed if c and c.frames and not matches(c, frames)})
            share = sum(e["seconds"] for e in events if e["harness"] == harness.name) / max(pool.elapsed, 1)
            hd = rd0 / harness.name
            return {**base, "arm": arm, "trial": t, "harness": harness.name,
                    "focus": " | ".join(f"{x.name}:{x.seconds / max(pool.elapsed, 1):.2f}" for x in hs),
                    "bug_rank_in_forecast": rank_of_bug, "forecast_size": len(ranking),
                    "found": found_at is not None, "time_to_find": found_at, "seconds": round(pool.elapsed, 1),
                    "other_crash_kinds": len(kinds), "other_crashes": "; ".join(kinds[:5]),
                    "crash_log": crash_log(timed),
                    "bug_reach_end": end_reach(harness, hd / "corpus", oracle, hd / "probe_end") if (hd / "corpus").exists() else None,
                    "bug_harness_share": round(share, 3), "plan_seconds": plan_seconds if arm != "afl_rr" else 0.0,
                    "restarts": pool.restarts,
                    "loop_trace": json.dumps([[e["t"], e["harness"], e["new"], e["fuzz"]] for e in events])}

        def go_multi(t, arm):
            # every harness gets AFL++ time in turn, nobody told which one holds the bug:
            # afl_all splits the budget evenly (the realistic default), afl_pick by how much
            # forecast risk each harness's seed inputs already reach
            rd0 = a.work / "runs" / b.vuln_id / f"{arm}_{t}"
            names = sorted(h for h in afl_bins if h in by_name)
            w = pick_w if arm == "afl_pick" else {h: 1 / len(names) for h in names}
            timed, offset, reach = [], 0.0, None
            for h in names:  # same order in both arms, so time to find compares budgets, not order
                sec = int(a.seconds * w.get(h, 0))
                if sec < 20:
                    continue
                ab, cb = afl_bins[h]
                rec = run_afl(ab, cb, by_name[h], sec, rd0 / h, seeds, dct)
                timed += [(offset + when, c) for when, c in rec["crashes"]]
                offset += rec["seconds"]
                if h == harness.name:
                    reach = end_reach(harness, rd0 / h / "corpus", oracle, rd0 / h / "probe_end")
            timed.sort(key=lambda x: x[0])
            found_at = next((x for x, c in timed if matches(c, frames)), None)
            kinds = sorted({public_label(c) for _, c in timed if c and c.frames and not matches(c, frames)})
            return {**base, "arm": arm, "trial": t, "harness": harness.name,
                    "focus": " | ".join(f"{h}:{w.get(h, 0):.2f}" for h in names),
                    "bug_rank_in_forecast": rank_of_bug, "forecast_size": len(ranking),
                    "found": found_at is not None, "time_to_find": found_at, "seconds": round(offset, 1),
                    "other_crash_kinds": len(kinds), "other_crashes": "; ".join(kinds[:5]),
                    "crash_log": crash_log(timed), "bug_reach_end": reach,
                    "bug_harness_share": round(w.get(harness.name, 0), 3),
                    "plan_seconds": plan_seconds if arm == "afl_pick" else 0.0}

        def go_afl(t, arm="afl", foci=None):
            # afl: plain AFL++ (with CmpLog) on the same harness and seeds, one process.
            # afl2: two AFL++ instances sharing a queue (the unaimed two-process control).
            # afl_aim: AFL++ plus libFuzzer slices aimed at the forecast, sharing inputs both ways.
            rd = a.work / "runs" / b.vuln_id / f"{arm}_{t}"
            if harness.name not in afl_bins:
                return {**base, "arm": arm, "trial": t, "harness": harness.name, "found": False,
                        "note": "AFL++ build failed"}
            ab, cb = afl_bins[harness.name]
            if arm == "afl":
                rec = run_afl(ab, cb, harness, a.seconds, rd, seeds, dct)
            else:
                plan = None
                if arm == "afl_aim":
                    plan = list(zip(foci, focus_budget(foci, prob, a.seconds, a.weighted)))
                rec = run_ensemble(ab, cb, harness, a.seconds, rd, seeds, dct, plan,
                                   secondaries=3 if arm == "afl4" else 1)
            timed = sorted(rec["crashes"], key=lambda x: x[0])
            found_at = next((w for w, c in timed if matches(c, frames)), None)
            kinds = sorted({public_label(c) for _, c in timed if c and c.frames and not matches(c, frames)})
            return {**base, "arm": arm, "trial": t, "harness": harness.name, "focus": " | ".join(foci or []),
                    "bug_rank_in_forecast": rank_of_bug, "forecast_size": len(ranking),
                    "found": found_at is not None, "time_to_find": found_at, "seconds": rec["seconds"],
                    "cov": rec["cov"], "other_crash_kinds": len(kinds), "other_crashes": "; ".join(kinds[:5]),
                    "crash_log": crash_log(timed), "bug_reach_end": end_reach(harness, rd / "corpus", oracle, rd / "probe_end")}

        def go(j):
            arm, t, foci = j
            if arm in POOL_ARMS:
                with pool_slots:
                    return go_adapt(t, arm)
            if arm in LOOPS:
                return go_loop(t, arm)
            if arm in ("afl", "afl2", "afl4", "afl_aim"):
                return go_afl(t, arm, [f for f in foci if f])
            if arm in ("afl_all", "afl_pick"):
                return go_multi(t, arm)
            if arm == "afl_loop":
                return go_harness_loop(t)
            rd = a.work / "runs" / b.vuln_id / f"{arm}_{t}"
            segs = focus_budget(foci, prob, a.seconds, a.weighted and arm in ("forecast", "hybrid"))
            if arm == "hybrid":
                foci, segs = hybrid_plan(foci, segs)
            found_at, crashes, cov, offset, timed = None, [], None, 0.0, []
            for focus, seg in zip(foci, segs):  # the forecast arm splits its budget over its foci, one corpus
                rec = run_one(harness, focus, seg, rd, seeds, dct, keep_going=True)
                for when, c in rec["crashes"]:
                    crashes.append(c)
                    timed.append((offset + when, c))
                    if found_at is None and matches(c, frames):
                        found_at = offset + when
                cov = rec["cov"]
                offset += rec["seconds"]
                for f in (rd / "crashes").iterdir():  # replay only this segment's new crashes next time
                    f.rename(f.with_name("seen-" + f.name)) if f.name.startswith("crash-") else None
            kinds = sorted({public_label(c) for c in crashes if c and c.frames and not matches(c, frames)})
            return {**base, "arm": arm, "trial": t, "harness": harness.name, "focus": " | ".join(x for x in foci if x),
                    "bug_rank_in_forecast": rank_of_bug, "forecast_size": len(ranking),
                    "found": found_at is not None, "time_to_find": found_at, "seconds": round(offset, 1),
                    "cov": cov, "other_crash_kinds": len(kinds), "other_crashes": "; ".join(kinds[:5]),
                    "crash_log": crash_log(timed), "bug_reach_end": end_reach(harness, rd / "corpus", oracle, rd / "probe_end")}
        # trials of the pool arms share the runner's memory: each keeps up to max_alive campaigns
        # (two sanitizer processes apiece), and four trials at once with max_alive 2 were 8
        # campaigns on a 7 GB runner (OOM-killed, exit 137)
        pool_slots = threading.BoundedSemaphore(pool_trials_at_once(a.pool_campaigns, a.max_alive))
        with ThreadPoolExecutor(a.jobs) as ex:
            res = list(ex.map(go, jobs))
        rows += res
        pd.DataFrame(rows).to_csv(csv_path, index=False)
        print(b.vuln_id, {arm: sum(x["found"] for x in res if x["arm"] == arm) for arm in arms_run}, flush=True)

    write_report(pd.DataFrame(rows), out / f"{name}.md", r.project, a)


def write_report(df: pd.DataFrame, path: Path, project: str, a) -> None:
    if "arm" not in df:
        df = pd.DataFrame(columns=["arm", "found", "vuln_id"])
    ran = df[df.arm != "skipped"]
    lines = [f"# Rediscovering known bugs: {project}", "",
             f"Each known OSS-Fuzz bug is fuzzed on the version just before its fix: {a.trials} trials x "
             f"{a.seconds}s per arm, same harness and seeds in every arm. 'Forecast' aims libFuzzer "
             "(-focus_function) at the top forecast functions from before the fix (up to "
             f"{a.segments}, budget split evenly, shared corpus), skipping functions every seed input already runs; "
             "'oracle' aims at the bug's own crash frame (an upper bound). libFuzzer runs in fork mode and keeps "
             "going after crashes, so shallow bugs in old versions do not end a trial. "
             "'loop' is the closed loop: 60-second focused slices over the top forecast functions, each slice "
             "given to the function where a crash is still most likely after the fuzzing evidence so far. "
             "'hybrid' alternates plain slices (half the time) with the forecast arm's aimed slices on one corpus. "
             "'afl' is plain AFL++ with CmpLog (one process); 'afl2' two AFL++ processes sharing a queue; "
             "'afl_aim' AFL++ plus libFuzzer slices aimed at the forecast (two processes), sharing inputs both ways."
             + (" Every arm runs with libFuzzer's value profile on." if getattr(a, "value_profile", False) else ""), ""]
    if len(ran):
        g = ran.groupby("arm").agg(trials=("found", "size"), found=("found", "sum"),
                                   other=("other_crash_kinds", "sum"))
        g["found rate"] = (g.found / g.trials).map("{:.0%}".format)
        lines += ["| arm | trials | rediscovered | other crash kinds | rate |", "|---|---|---|---|---|"]
        for arm in [x for x in ARMS if x in g.index]:
            s = g.loc[arm]
            lines.append(f"| {arm} | {s.trials} | {s.found} | {s.other} | {s['found rate']} |")
        bugs_found = ran[ran.found].groupby("arm").vuln_id.nunique()
        lines += ["", "Distinct bugs rediscovered at least once: " +
                  ", ".join(f"{arm} {bugs_found.get(arm, 0)}" for arm in ARMS if arm in g.index) +
                  f" (of {ran.vuln_id.nunique()} bugs run).", ""]
        lines += closeness_table(ran)
        lines += ["## Per bug", ""]
        for v, d in ran.groupby("vuln_id", sort=False):
            d0 = d.iloc[0]
            per = ", ".join(f"{arm} {int(d[d.arm == arm].found.sum())}/{int((d.arm == arm).sum())}"
                            for arm in ARMS if (d.arm == arm).any())
            rank = d0.bug_rank_in_forecast
            rank_s = f"rank {int(rank)} of {int(d0.forecast_size)}" if pd.notna(rank) else "not ranked"
            lines.append(f"- {v} ({d0.fix_date}, {d0.crash}, {d0.frames}): harness {d0.harness}; "
                         f"forecast focus `{(d[d.arm == 'forecast'].focus.iloc[0] if (d.arm == 'forecast').any() else '-')}`;"
                         f" bug frame {rank_s} in forecast. Found: {per}")
    sk = df[df.arm == "skipped"]
    if len(sk):
        for why, g in sk.groupby(sk["note"].fillna("no harness's seeds reach the crash state")):
            lines += ["", f"Skipped ({why}): " + ", ".join(g.vuln_id)]
    path.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
