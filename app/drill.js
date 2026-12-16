// Time Machine drill-down: one function's risk over every forecast date, what happened, and why.
// Uses `state` from app.js (current date, reveal state). Details load per project on demand.
(() => {
  const el = (id) => document.getElementById(id);
  const cache = {};
  const slug = (p) => p.replace("/", "__");
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const KIND = { crash: "crashed under a fuzzer", patch: "got a security fix", both: "crashed under a fuzzer and got a security fix" };
  const pctTxt = (r, n) => { const q = (100 * r) / n; return q < 0.1 ? "top 0.1%" : q < 1 ? `top ${q.toFixed(1)}%` : `top ${Math.round(q)}%`; };
  const fmtD = (s) => new Date(s + "T00:00:00Z").toLocaleDateString("en-US", { month: "short", year: "numeric", timeZone: "UTC" });

  async function detail(project) {
    if (!cache[project]) cache[project] = fetch(`data/tm/${slug(project)}.json`).then((r) => r.json());
    return cache[project];
  }

  // Risk trajectory: rank percentile on a log axis (riskiest at the top), one point per forecast date.
  function chart(f, dates, di, revealed) {
    const W = 440, H = 190, L = 54, R = 26, T = 12, B = 30, PMIN = 0.0005;
    const x = (i) => L + (i / Math.max(1, dates.length - 1)) * (W - L - R);
    const y = (q) => T + ((Math.log10(Math.max(q, PMIN)) - Math.log10(PMIN)) / -Math.log10(PMIN)) * (H - T - B);
    let s = `<svg viewBox="0 0 ${W} ${H}" class="traj">`;
    s += `<rect x="${L}" y="${y(PMIN)}" width="${W - L - R}" height="${y(0.01) - y(PMIN)}" class="band1"/>`;
    for (const [q, t] of [[0.001, "0.1%"], [0.01, "1%"], [0.1, "10%"], [1, "100%"]]) {
      s += `<line class="grid" x1="${L}" x2="${W - R}" y1="${y(q)}" y2="${y(q)}"/><text x="${L - 6}" y="${y(q) + 4}" text-anchor="end">${t}</text>`;
    }
    s += `<text x="${L + 4}" y="${y(PMIN) + 12}" class="bandlabel">top 1%</text>`;
    [0, Math.floor((dates.length - 1) / 2), dates.length - 1].forEach((i) => {
      s += `<text x="${x(i)}" y="${H - 8}" text-anchor="${i === 0 ? "start" : i === dates.length - 1 ? "end" : "middle"}">${fmtD(dates[i])}</text>`;
    });
    s += `<line class="now" x1="${x(di)}" x2="${x(di)}" y1="${T}" y2="${H - B}"/>`;
    // Only dates up to the one being viewed are shown until the future is revealed.
    const pts = f.traj.filter(([d]) => revealed || d <= di);
    s += `<path class="line" d="${pts.map(([d, r, n], k) => `${k ? "L" : "M"}${x(d).toFixed(1)},${y(r / n).toFixed(1)}`).join("")}"/>`;
    const ev = Object.fromEntries(f.events.filter(([d]) => revealed || d < di).map(([d, k]) => [d, k]));
    for (const [d, r, n] of pts) {
      const k = ev[d];
      s += `<circle cx="${x(d)}" cy="${y(r / n)}" r="${k ? 6 : 3}" class="${k ? "ev " + k : "pt"}"><title>${fmtD(dates[d])}: rank ${r.toLocaleString()} of ${n.toLocaleString()}${k ? " — then " + KIND[k] : ""}</title></circle>`;
    }
    return s + `</svg>`;
  }

  async function openDrill(project, path, name, di) {
    const box = el("drill"), body = el("drill-body");
    if (el("tip")) el("tip").hidden = true;
    box.hidden = false;
    body.innerHTML = `<p class="hint">Loading…</p>`;
    const d = await detail(project);
    const f = d.functions[`${path}::${name}`];
    if (!f) { body.innerHTML = `<p class="hint">No detail saved for ${esc(name)}.</p>`; return; }
    const revealed = state.revealed;
    const here = f.traj.find(([dd]) => dd === di);
    const why = f.why[String(di)] || [];
    const evNow = f.events.find(([dd]) => dd === di);
    const happened = !revealed ? `<p class="hint">Reveal the future to see what happened next.</p>`
      : evNow ? `<p class="outcome ${evNow[1]}">In the 90 days after ${fmtD(d.dates[di])} it ${KIND[evNow[1]]}.</p>`
        : `<p class="outcome none">Nothing happened to it in the 90 days after ${fmtD(d.dates[di])}.</p>`;
    const past = f.events.filter(([dd]) => revealed || dd < di)
      .map(([dd, k]) => `<li><b>${fmtD(d.dates[dd])}</b> forecast, then ${KIND[k]} (rank ${f.traj.find(([x]) => x === dd)?.[1].toLocaleString() ?? "?"})</li>`).join("");
    const max = Math.max(...why.map((w) => w.weight), 0.01);
    body.innerHTML = `
      <p class="eyebrow">${esc(project)}</p>
      <h3><code>${esc(name)}</code></h3>
      <p class="muted small">${esc(path)} · <a href="https://github.com/${project}/blob/HEAD/${encodeURI(path)}" target="_blank" rel="noopener">file today on GitHub</a></p>
      ${here ? `<div class="bigrank"><b>#${here[1].toLocaleString()}</b> of ${here[2].toLocaleString()} functions on ${fmtD(d.dates[di])} <span class="muted">(${pctTxt(here[1], here[2])}, risk ${(100 * here[3]).toFixed(1)}%)</span></div>` : ""}
      ${happened}
      <h4>Rank on every forecast date</h4>
      ${chart(f, d.dates, di, revealed)}
      <p class="hint">Higher is riskier. Large dots: dates after which it ${revealed ? "actually failed" : "failed (shown up to today's date)"}.</p>
      <h4>Why it ranked here</h4>
      ${why.length ? `<ul class="why">${why.map((w) => `<li><span class="arrow ${w.up ? "up" : "down"}">${w.up ? "▲" : "▼"}</span><span>${esc(w.text)}</span><i style="width:${(70 * w.weight) / max}px"></i></li>`).join("")}</ul>
        <p class="hint">Largest feature contributions to this forecast (TreeSHAP); ▲ raised the risk, ▼ lowered it.</p>`
        : `<p class="hint">Reasons are saved for each project's top 25 and for every function that failed.</p>`}
      ${past ? `<h4>Failure history</h4><ul class="past">${past}</ul>` : ""}`;
  }

  function drawWatch() {
    if (!state.data) return;
    const d = state.data.dates[state.di], sel = el("w-project");
    const names = d.projects.map((p) => p.project).sort();
    const keep = sel.value && names.includes(sel.value) ? sel.value : names.includes("curl/curl") ? "curl/curl" : names[0];
    sel.innerHTML = names.map((n) => `<option ${n === keep ? "selected" : ""}>${n}</option>`).join("");
    el("w-date").textContent = new Date(d.date + "T00:00:00Z").toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric", timeZone: "UTC" });
    const p = d.projects.find((x) => x.project === keep);
    const top = p.top.harbinger.slice(0, 10);
    el("w-list").innerHTML = top.map((t) => `<li data-path="${esc(t.path)}" data-name="${esc(t.name)}">
        <code>${esc(t.name)}</code><span class="muted">${esc(t.path)}</span><span class="pv">${(100 * t.p).toFixed(1)}%</span>
        <span class="res">${state.revealed ? (t.failed ? `<b class="hit">failed</b>` : `<span class="muted">quiet</span>`) : ""}</span></li>`).join("");
    const hits = top.filter((t) => t.failed).length;
    el("w-hint").innerHTML = state.revealed
      ? `${hits} of these 10 failed in the next 90 days, out of ${p.functions.toLocaleString()} functions in ${esc(keep)}. Click any one for its history and reasons.`
      : `Click any function, here or a dot above, to see its risk over time and why it was flagged.`;
  }

  el("w-project").addEventListener("change", drawWatch);
  el("w-list").addEventListener("click", (e) => {
    const li = e.target.closest("li"); if (!li) return;
    openDrill(el("w-project").value, li.dataset.path, li.dataset.name, state.di);
  });
  el("drill-x").addEventListener("click", () => (el("drill").hidden = true));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") el("drill").hidden = true; });
  window.openDrill = openDrill;
  window.drawWatch = drawWatch;
  if (state.data) drawWatch();
})();
