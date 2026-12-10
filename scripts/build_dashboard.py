"""Build site/index.html: a single self-contained results page from committed results.

Usage: python scripts/build_dashboard.py [--out site/index.html]
No network, no JS libraries: charts are inline SVG generated here, with hover
tooltips (<title>) and a table view under each chart.
"""
from __future__ import annotations

import argparse
import html
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def md_table(path: Path, first_col: str) -> pd.DataFrame:
    """Parse the first markdown table whose header starts with `first_col` (or is blank)."""
    lines = path.read_text().splitlines()
    for i, ln in enumerate(lines):
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        if ln.startswith("|") and cells[0] == first_col and i + 1 < len(lines) and set(lines[i + 1]) <= set("|:- "):
            rows = []
            for row in lines[i + 2:]:
                if not row.startswith("|"):
                    break
                rows.append([c.strip() for c in row.strip().strip("|").split("|")])
            return pd.DataFrame(rows, columns=cells)
    raise ValueError(f"no table starting with {first_col!r} in {path}")


def esc(s) -> str:
    return html.escape(str(s))


def hbar_chart(rows: list[tuple[str, float, bool]], title: str, unit: str = "%", width: int = 560) -> str:
    """Horizontal bars, one per row: (label, value, highlight). Values are fractions."""
    bar_h, gap, left, right = 22, 10, 250, 56
    h = len(rows) * (bar_h + gap) + 10
    vmax = max(v for _, v, _ in rows) * 1.05
    plot_w = width - left - right
    out = [f'<svg viewBox="0 0 {width} {h}" role="img" aria-label="{esc(title)}" class="chart">']
    for i, (label, v, hi) in enumerate(rows):
        y = 5 + i * (bar_h + gap)
        w = max(2.0, v / vmax * plot_w)
        cls = "bar hi" if hi else "bar"
        out.append(f'<g class="row"><title>{esc(label)}: {v * 100:.1f}{unit}</title>'
                   f'<rect class="hit" x="0" y="{y - gap / 2}" width="{width}" height="{bar_h + gap}"/>'
                   f'<text class="lab" x="{left - 10}" y="{y + bar_h * 0.7}" text-anchor="end">{esc(label)}</text>'
                   f'<path class="{cls}" d="M{left},{y} h{w - 4} a4,4 0 0 1 4,4 v{bar_h - 8} a4,4 0 0 1 -4,4 h{-(w - 4)} z"/>'
                   f'<text class="val" x="{left + w + 6}" y="{y + bar_h * 0.7}">{v * 100:.1f}{unit}</text></g>')
    out.append("</svg>")
    return "".join(out)


def line_chart(series: dict[str, list[tuple[float, float]]], colors: dict[str, str], title: str,
               xlabel: str, ylabel: str, xlog: bool = False, width: int = 560, height: int = 300) -> str:
    import math
    left, right, top, bottom = 48, 110, 14, 40
    xs = [x for pts in series.values() for x, _ in pts]
    fx = (lambda x: math.log10(x + 10)) if xlog else (lambda x: x)
    x0, x1 = fx(min(xs)), fx(max(xs))
    raw = max(y for pts in series.values() for _, y in pts)
    step = 0.1 if raw > 0.4 else 0.05
    ymax = math.ceil(raw / step + 1e-9) * step
    pw, ph = width - left - right, height - top - bottom
    X = lambda x: left + (fx(x) - x0) / (x1 - x0 or 1) * pw  # noqa: E731
    Y = lambda y: top + ph - y / ymax * ph  # noqa: E731
    out = [f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="{esc(title)}" class="chart">']
    for k in range(int(round(ymax / step)) + 1):
        yv = k * step
        out.append(f'<line class="grid" x1="{left}" x2="{left + pw}" y1="{Y(yv):.1f}" y2="{Y(yv):.1f}"/>'
                   f'<text class="tick" x="{left - 6}" y="{Y(yv) + 4:.1f}" text-anchor="end">{yv * 100:.0f}%</text>')
    ticks = sorted({x for x, _ in next(iter(series.values()))})
    for xv in ticks:
        out.append(f'<text class="tick" x="{X(xv):.1f}" y="{top + ph + 16}" text-anchor="middle">{xv:g}</text>')
    out.append(f'<text class="axis" x="{left + pw / 2}" y="{height - 4}" text-anchor="middle">{esc(xlabel)}</text>')
    label_y = []
    for name, pts in series.items():
        d = " ".join(f"{'M' if i == 0 else 'L'}{X(x):.1f},{Y(y):.1f}" for i, (x, y) in enumerate(pts))
        out.append(f'<path class="line" style="stroke:{colors[name]}" d="{d}"/>')
        for x, y in pts:
            out.append(f'<g class="pt"><title>{esc(name)}, {x:g}: {y * 100:.1f}%</title>'
                       f'<circle class="hit" cx="{X(x):.1f}" cy="{Y(y):.1f}" r="10"/>'
                       f'<circle class="dot" style="fill:{colors[name]}" cx="{X(x):.1f}" cy="{Y(y):.1f}" r="4"/></g>')
        ly = Y(pts[-1][1])
        while any(abs(ly - o) < 14 for o in label_y):
            ly += 14
        label_y.append(ly)
        out.append(f'<text class="lab end" x="{X(pts[-1][0]) + 8:.1f}" y="{ly + 4:.1f}">{esc(name)}</text>')
    out.append("</svg>")
    return "".join(out)


def table(df: pd.DataFrame) -> str:
    head = "".join(f"<th>{esc(c)}</th>" for c in df.columns)
    body = "".join("<tr>" + "".join(f"<td>{esc(v)}</td>" for v in r) + "</tr>" for r in df.itertuples(index=False))
    return f'<details><summary>Table view</summary><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></details>'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="site/index.html")
    args = ap.parse_args()
    res = ROOT / "results"
    # code horizon
    fl = md_table(res / "backtest_summary.md", "")
    fl = fl[fl[""].str.len() > 0]
    fn = md_table(res / "functions" / "summary_propagated.md", "")
    fn = fn[fn[""].str.len() > 0]
    gnn = md_table(res / "functions" / "gnn_summary_s0.md", "")
    gnn_row = gnn[gnn[""] == "Call-graph GNN"]
    rename = {"Foresight function model": "Foresight (LightGBM + call graph)",
              "Baseline: fix history, then size": "Past fixes, then biggest",
              "Baseline: function size (LOC)": "Biggest functions",
              "Baseline: function fix history": "Past fixes only",
              "Baseline: file fix history": "File's past fixes",
              "Baseline: file churn": "File churn"}
    fn_rows = [(rename[n], float(fn.set_index("").loc[n, "recall_top5pct"]), n == "Foresight function model")
               for n in rename]
    fn_rows.append(("Call-graph GNN (v1)", float(gnn_row["recall_top5pct"].iloc[0]), False))
    fn_rows.sort(key=lambda r: -r[1])
    fl_names = {"Foresight model": "Foresight", "Experimental: LambdaRank + isotonic": "Foresight ranker (experimental)",
                "Baseline: past fix count": "Past fix count", "Baseline: recent churn": "Recent churn"}
    fl_rows = [(fl_names.get(n, n), float(v), n == "Foresight model")
               for n, v in zip(fl[""], fl["recall_top5pct"])]
    fl_rows.sort(key=lambda r: -r[1])
    # network horizon
    de = pd.read_csv(res / "netsim" / "decoy_eval.csv")
    de = de[de["strategy"] != "none"].groupby(["strategy", "budget"])["caught"].mean().reset_index()
    names = {"stackelberg": "Game-theory plan", "predicted": "Predicted moves", "random": "Random",
             "busiest": "Busiest hosts"}
    palette = ["var(--s1)", "var(--s2)", "var(--s3)", "var(--s4)"]
    dser = {names[s]: list(zip(g["budget"], g["caught"])) for s, g in de.groupby("strategy")}
    dser = dict(sorted(dser.items(), key=lambda kv: -kv[1][-1][1]))
    dcol = {k: palette[i] for i, k in enumerate(dser)}
    hl = pd.read_csv(res / "netsim" / "halflife.csv")
    hm = hl.groupby(["strategy", "episodes"])["caught"].mean().reset_index()
    hser = {names[s]: list(zip(g["episodes"], g["caught"])) for s, g in hm.groupby("strategy")}
    hser = dict(sorted(hser.items(), key=lambda kv: -kv[1][0][1]))
    hcol = {k: dcol[k] for k in hser}
    budget5 = de[de.budget == 5].set_index("strategy")["caught"]

    css = """
:root{color-scheme:light;--bg:#fff;--card:#fff;--t1:#191919;--t2:#666;--grid:#e6e6e6;--neutral:#b4b4b4;
--s1:#257de0;--s2:#f47230;--s3:#00b894;--s4:#f2a600;--border:#e6e6e6}
@media (prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#111;--card:#191919;--t1:#efefef;--t2:#9c9c9c;
--grid:#2c2c2c;--neutral:#5c5c5c;--s1:#338ced;--s2:#e76624;--s3:#00a888;--s4:#d28e05;--border:#2c2c2c}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--t1);font:15px/1.5 system-ui,-apple-system,Segoe UI,sans-serif}
main{max-width:980px;margin:0 auto;padding:32px 20px 64px}h1{font-size:28px;margin:0 0 4px}h2{font-size:19px;margin:36px 0 6px}
.sub{color:var(--t2);margin:0 0 20px}.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}
.tile{border:1px solid var(--border);border-radius:10px;padding:14px 16px;background:var(--card)}
.tile b{display:block;font-size:30px;line-height:1.2}.tile span{color:var(--t2);font-size:13px}
.card{border:1px solid var(--border);border-radius:10px;padding:16px;background:var(--card);margin-top:12px}
.card h3{margin:0 0 2px;font-size:15px}.card p{margin:0 0 8px;color:var(--t2);font-size:13px}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:12px}
svg.chart{width:100%;height:auto;display:block;font-size:12px}
.bar{fill:var(--neutral)}.bar.hi{fill:var(--s1)}.row .hit,.pt .hit{fill:transparent}.row:hover .bar{opacity:.8}
.lab{fill:var(--t1)}.val,.tick,.axis{fill:var(--t2)}.grid{stroke:var(--grid);stroke-width:1}
.line{fill:none;stroke-width:2}.dot{stroke:var(--card);stroke-width:2}
details{margin-top:8px;font-size:13px}table{border-collapse:collapse;margin-top:6px}td,th{padding:3px 10px;border-bottom:1px solid var(--border);text-align:left}
.note{font-size:12px;color:var(--t2);margin-top:6px}a{color:var(--s1)}
"""
    fn_tbl = pd.DataFrame([(n, f"{v * 100:.1f}%") for n, v, _ in fn_rows], columns=["Ranking", "Fixed functions in top 5%"])
    fl_tbl = pd.DataFrame([(n, f"{v * 100:.1f}%") for n, v, _ in fl_rows], columns=["Ranking", "Fixed files in top 5%"])
    d_tbl = de.assign(strategy=de["strategy"].map(names), caught=(de["caught"] * 100).round(1).astype(str) + "%")
    h_tbl = hm.assign(strategy=hm["strategy"].map(names), caught=(hm["caught"] * 100).round(1).astype(str) + "%")
    body = f"""
<main>
<h1>Foresight</h1>
<p class="sub">Forecasts where the next security bug will land and where an attacker will move next, then tests decoys against attackers that learn. Every number below comes from walk-forward backtests (trained only on the past) or held-out simulated networks.</p>
<div class="tiles">
<div class="tile"><b>2.84M</b><span>function-level forecasts scored across 24 C/C++ projects and 19 quarters</span></div>
<div class="tile"><b>{fn_rows[0][1] * 100:.1f}%</b><span>of next-quarter security-fixed functions found in each project's top 5% (Foresight)</span></div>
<div class="tile"><b>{budget5['stackelberg'] * 100:.0f}%</b><span>of simulated intrusions caught by 5 game-theory decoys (random: {budget5['random'] * 100:.0f}%)</span></div>
<div class="tile"><b>~400-800</b><span>practice attacks before a learning attacker halves the decoys' catch rate</span></div>
</div>

<h2>Code: which functions get the next security fix?</h2>
<div class="grid2">
<div class="card"><h3>Share of next-quarter fixed functions in each project's top 5%</h3>
<p>724 fixed functions, 2.84M forecasts. Ties broken at random.</p>
{hbar_chart(fn_rows, "Function-level recall at top 5%")}
{table(fn_tbl)}
<div class="note">Foresight beats "past fixes only" by 13 points (95% CI +7.5 to +18.6) and is statistically tied with "past fixes, then biggest". The GNN lost to gradient-boosted trees.</div></div>
<div class="card"><h3>Share of next-quarter fixed files in each project's top 5%</h3>
<p>464 fixed files, 249k forecasts.</p>
{hbar_chart(fl_rows, "File-level recall at top 5%")}
{table(fl_tbl)}</div>
</div>

<h2>Network: decoys against simulated attackers</h2>
<div class="grid2">
<div class="card"><h3>Intrusions caught by decoys, by number of decoys</h3>
<p>30 held-out networks; planner and greedy attackers; random entry points.</p>
{line_chart(dser, dcol, "Catch rate by decoy budget", "Decoys placed", "Caught")}
{table(d_tbl)}</div>
<div class="card"><h3>Catch rate as a learning attacker practices</h3>
<p>Realistic decoys, 3 decoys, mean of 3 seeds, 15 held-out networks.</p>
{line_chart(hser, hcol, "Deception half-life", "Practice attacks (log scale)", "Caught", xlog=True)}
{table(h_tbl)}
<div class="note">A reinforcement-learning attacker learns to spot and route around decoys. Decoy placements need rotating well before an attacker could rehearse a few hundred intrusions.</div></div>
</div>

<h2>Sealed forecasts</h2>
<div class="card"><p>Each Monday a forecast is hashed and timestamped (OpenTimestamps) before the bugs it predicts are fixed, then scored when its 90-day window closes. First sealed forecast: December 21, 2026; first scores: March 2027.</p></div>
</main>"""
    page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Foresight results</title><style>{css}</style></head><body>{body}</body></html>"""
    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
