// "The Wrong Answer": the same forecasts scored against fix sites, crash sites, either, or both.
(() => {
  const $ = (id) => document.getElementById(id);
  const DEFS = [
    ["patch", "Fix sites", "Functions a security fix changed"],
    ["crash", "Crash sites", "Functions in the fuzzer's crash stack"],
    ["either", "Either", "Fixed or crashed"],
    ["both", "Both", "Fixed and crashed"],
  ];
  const SERIES = [
    ["s1", "Trained on crash sites"],
    ["s2", "Trained on patch sites"],
    ["s3", "Baseline: fix history, then size"],
  ];
  const SHORT = { "Trained on crash sites": "Crash-trained model", "Trained on patch sites": "Patch-trained model",
    "Baseline: fix history, then size": "Best simple baseline (past fixes, then size)" };
  const pct = (v) => (v * 100).toFixed(1) + "%";
  const st = { data: null, budget: "top1", drawn: false };

  function overlap(o) {
    $("wa-either").textContent = o.either.toLocaleString();
    const w = (n) => (n / o.either) * 100;
    $("wa-overlap").innerHTML =
      `<div class="bar"><div class="seg-a" style="flex:${o.patch_only}"></div><div class="seg-b" style="flex:${o.both}"></div><div class="seg-c" style="flex:${o.crash_only}"></div></div>` +
      `<div class="labels"><div style="flex:${o.patch_only}"><b>${o.patch_only}</b>only patched</div>` +
      `<div style="flex:${Math.max(o.both, 180)}"><b>${o.both}</b>both (${w(o.both).toFixed(0)}%)</div>` +
      `<div style="flex:${o.crash_only}"><b>${o.crash_only}</b>only crashed</div></div>`;
  }

  const W = 1100, PAD_L = 210, PAD_R = 60, ROW = 70, TOP = 30;
  const xOf = (v, max) => PAD_L + (v / max) * (W - PAD_L - PAD_R);

  function rec(def, model) { return st.data.recall.find((r) => r.definition === def && r.model === model); }

  function plot() {
    const b = st.budget, max = b === "top1" ? 0.3 : 0.6, H = TOP + ROW * DEFS.length + 20;
    let s = `<svg viewBox="0 0 ${W} ${H}">`;
    for (let t = 0; t <= max + 1e-9; t += max / 6) {
      const x = xOf(t, max);
      s += `<line class="grid" x1="${x}" x2="${x}" y1="${TOP - 8}" y2="${H - 22}"/><text x="${x}" y="${H - 6}" text-anchor="middle">${Math.round(t * 100)}%</text>`;
    }
    DEFS.forEach(([d, name, sub], i) => {
      const y = TOP + i * ROW + ROW / 2 - 8;
      const vals = SERIES.map(([, m]) => rec(d, m)[b]);
      const lo = Math.min(...vals), hi = Math.max(...vals);
      s += `<text class="rowname" x="0" y="${y - 2}">${name}</text><text x="0" y="${y + 15}">${sub} (n=${rec(d, SERIES[0][1]).positives})</text>`;
      s += `<line class="span" x1="${xOf(lo, max)}" x2="${xOf(hi, max)}" y1="${y}" y2="${y}"/>`;
      SERIES.forEach(([cls, m], j) => {
        const v = vals[j], x = st.drawn ? xOf(v, max) : PAD_L;
        // Near-identical values would hide one dot under another: nudge later ones off the line.
        const clash = vals.slice(0, j).some((u) => Math.abs(xOf(u, max) - xOf(v, max)) < 10);
        s += `<circle class="m ${cls}" data-d="${d}" data-m="${m}" data-v="${v}" cx="${x}" cy="${y + (clash ? 9 : 0)}" r="7"/>`;
      });
      s += `<text class="val" x="${xOf(hi, max) + 12}" y="${y + 4}">${pct(hi)}</text>`;
    });
    $("wa-plot").innerHTML = s + "</svg>";
    if (!st.drawn) { requestAnimationFrame(() => setTimeout(() => {
      $("wa-plot").querySelectorAll(".m").forEach((c) => c.setAttribute("cx", xOf(+c.dataset.v, max))); st.drawn = true; }, 60)); }
  }

  function ci(def, cmp) { return st.data.ci.find((c) => c.definition === def && c.comparison === cmp && c.budget === (st.budget === "top1" ? "top 1%" : "top 5%")); }

  function verdicts() {
    const b = st.budget;
    const cards = DEFS.map(([d, name]) => {
      const best = SERIES.map(([, m]) => [m, rec(d, m)[b]]).sort((a, c) => c[1] - a[1])[0];
      const c1 = ci(d, "Trained on crash sites vs Baseline: fix history, then size");
      const c2 = ci(d, "Trained on patch sites vs Baseline: fix history, then size");
      const ml = [c1, c2].filter((c) => c.verdict === "first wins");
      let line;
      if (!ml.length) line = `No model beats the simple baseline: every gap is inside the 95% interval.` +
        (d === "patch" ? ` Scored this way, machine learning looks useless.` : ` Only ${rec(d, SERIES[0][1]).positives} failures, too few to separate them.`);
      else line = `${ml.map((c) => SHORT[c.comparison.split(" vs ")[0]]).join(" and ")} beat${ml.length > 1 ? "" : "s"} the baseline by ` +
        ml.map((c) => `${(c.diff * 100).toFixed(1)} points (CI ${(c.low * 100).toFixed(1)} to ${(c.high * 100).toFixed(1)})`).join("; ") + ".";
      const head = ml.length ? `${SHORT[best[0]].split(" (")[0].toLowerCase()} wins` : "a statistical tie";
      return `<div><b>${name}: ${head}</b>${line}</div>`;
    });
    $("wa-verdicts").innerHTML = cards.join("");
  }

  function table() {
    const rows = st.data.recall.map((r) => `<tr><td>${r.definition}</td><td>${r.model}</td><td>${r.positives}</td><td>${pct(r.top1)}</td><td>${pct(r.top5)}</td><td>${pct(r.lines20)}</td></tr>`);
    $("wa-table").innerHTML = `<table><thead><tr><th>Failure definition</th><th>Ranking</th><th>Failures</th><th>Top 1%</th><th>Top 5%</th><th>Top 20% of lines</th></tr></thead><tbody>${rows.join("")}</tbody></table>`;
  }

  function legend() {
    $("wa-legend").innerHTML = SERIES.map(([c, m]) => `<span><i class="dot ${c}" style="display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px"></i>${SHORT[m]}</span>`).join("");
  }

  function tip(e) {
    const el = e.target.closest(".m"); const t = $("wa-tip");
    if (!el) { t.hidden = true; return; }
    const r = rec(el.dataset.d, el.dataset.m), def = DEFS.find((x) => x[0] === el.dataset.d);
    t.innerHTML = `<b>${SHORT[el.dataset.m]}</b><br><span class="muted">Scored on ${def[1].toLowerCase()} (${r.positives} failures)</span><br>` +
      `Top 1%: ${pct(r.top1)} · Top 5%: ${pct(r.top5)}<br>Top 20% of lines: ${pct(r.lines20)}`;
    const card = el.closest(".card").getBoundingClientRect(), b = el.getBoundingClientRect();
    t.style.left = Math.min(b.left - card.left + 14, card.width - 330) + "px";
    t.style.top = (b.top - card.top + 14) + "px"; t.hidden = false;
  }

  document.querySelectorAll("#wrong-answer .seg button").forEach((b) => b.addEventListener("click", () => {
    document.querySelectorAll("#wrong-answer .seg button").forEach((x) => { x.classList.toggle("on", x === b); x.setAttribute("aria-checked", x === b); });
    st.budget = b.dataset.b; $("wa-budget-label").textContent = b.dataset.b === "top1" ? "1%" : "5%";
    st.drawn = false; plot(); verdicts();
  }));
  $("wa-plot").addEventListener("mousemove", tip);
  $("wa-plot").addEventListener("mouseleave", () => ($("wa-tip").hidden = true));

  // Router: one view at a time, chosen by the URL hash.
  function route() {
    const id = (location.hash || "#time-machine").slice(1);
    const view = document.getElementById(id);
    if (!view || !view.classList.contains("view")) return;
    document.querySelectorAll("main.view").forEach((m) => (m.hidden = m !== view));
    document.querySelectorAll("header nav a").forEach((a) => a.classList.toggle("on", a.getAttribute("href") === "#" + id));
    if (id === "wrong-answer" && st.data && !st.drawn) plot();
    window.scrollTo(0, 0);
  }
  window.addEventListener("hashchange", route);

  fetch("data/wrong_answer.json").then((r) => r.json()).then((d) => {
    st.data = d; overlap(d.overlap); legend(); verdicts(); table();
    if (!$("wrong-answer").hidden) plot();
  });
  route();
})();
