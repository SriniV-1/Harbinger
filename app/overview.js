// Overview: the one-screen, plain-language summary. Numbers come from the same backtest data as the Time Machine.
(() => {
  const el = (id) => document.getElementById(id);
  const ROWS = [["harbinger", "Harbinger", "s1"], ["history_size", "Best simple rule: “whatever had bugs before, then the biggest”", "s3"],
    ["random", "Picking at random", "s4"]];

  function drawOverview() {
    const d = state.data; if (!d) return;
    const pl = pooled(), n = pl.harbinger.t;
    let preds = 0; const projects = new Set();
    for (const x of d.dates) for (const p of x.projects) { preds += p.functions; projects.add(p.project); }
    el("ov-preds").textContent = preds > 1e6 ? (preds / 1e6).toFixed(2) + "M" : preds.toLocaleString();
    el("ov-proj").textContent = projects.size;
    el("ov-fails").textContent = n.toLocaleString();
    el("ov-bars").innerHTML = ROWS.map(([k, label, cls]) => {
      const v = pl[k].h / n;
      const oneIn = v > 0 ? Math.round(1 / v) : null;
      return `<div class="bar-row"><div class="bl">${label}</div><div class="bt"><div class="bf ${cls}" style="width:${Math.max(0.6, v * 100 / 0.25)}%"></div></div>` +
        `<div class="bv"><b>${(100 * v).toFixed(1)}%</b><span>${oneIn ? `about 1 in ${oneIn}` : ""}</span></div></div>`;
    }).join("");
    el("ov-note").textContent = `Scored on ${n.toLocaleString()} functions in ${projects.size} projects that later crashed under automated testing or got a ` +
      `security fix, across ${d.dates.length} quarterly forecasts from ${d.dates[0].date.slice(0, 4)} to ${d.dates[d.dates.length - 1].date.slice(0, 4)}. ` +
      `Each forecast used only information available on its date.`;
  }
  window.drawOverview = drawOverview;
  if (typeof state !== "undefined" && state.data) drawOverview();
})();
