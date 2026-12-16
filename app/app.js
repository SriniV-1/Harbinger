// Harbinger Time Machine: where did each failure sit in the ranking made before it happened?
const state = { data: null, di: 0, ranking: "harbinger", revealed: false };
const NAMES = { harbinger: "Harbinger", history_size: "Simple rule (past fixes, then size)", size: "Biggest code first", random: "Random" };
const $ = (id) => document.getElementById(id);
const fmtDate = (s) => new Date(s + "T00:00:00Z").toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric", timeZone: "UTC" });
const TICK_LABEL = { 0.001: "0.1%", 0.01: "1%", 0.05: "5%", 0.1: "10%", 0.5: "50%", 1: "100%" };

// Rank percentile on a log axis: the riskiest 0.05% sits at the left edge, everything at 100% on the right.
const PMIN = 0.0005, PAD_L = 150, PAD_R = 24, ROW = 26, TOP = 40, W = 1100;
const xOf = (p) => PAD_L + (Math.log10(Math.max(p, PMIN)) - Math.log10(PMIN)) / (0 - Math.log10(PMIN)) * (W - PAD_L - PAD_R);
const jitter = (s) => { let h = 0; for (const c of s) h = (h * 31 + c.charCodeAt(0)) | 0; return ((h >>> 0) % 1000) / 1000 - 0.5; };
const kind = (f) => (f.crash && f.patch ? "both" : f.crash ? "crash" : "patch");
const topK = (n, frac) => Math.max(1, Math.ceil(frac * n));

function pooled() { // every date at once, for the headline
  const out = {};
  for (const k of Object.keys(NAMES)) {
    let h = 0, t = 0;
    for (const d of state.data.dates) for (const p of d.projects) {
      const k1 = topK(p.functions, 0.01);
      for (const f of p.failures) { t++; if (f.rank[k] <= k1) h++; }
    }
    out[k] = { h, t };
  }
  return out;
}

async function load() {
  const res = await fetch("data/time_machine.json");
  state.data = await res.json();
  const pl = pooled(), n0 = state.data.dates.length;
  $("headline").innerHTML = `Across all ${n0} quarterly forecasts since ${state.data.dates[0].date.slice(0, 4)}, Harbinger's top 1% held ` +
    `<b>${(100 * pl.harbinger.h / pl.harbinger.t).toFixed(1)}%</b> of the ${pl.harbinger.t.toLocaleString()} functions that broke, vs ` +
    `${(100 * pl.history_size.h / pl.history_size.t).toFixed(1)}% for the best simple baseline and ${(100 * pl.random.h / pl.random.t).toFixed(1)}% by chance.`;
  const n = state.data.dates.length;
  $("date").max = n - 1;
  state.di = Math.max(0, n - 5); // start a year before the newest forecast date
  $("date").value = state.di;
  $("n-projects").textContent = new Set(state.data.dates.flatMap((d) => d.projects.map((p) => p.project))).size;
  draw();
  if (window.drawOverview) window.drawOverview();
}

function current() { return state.data.dates[state.di]; }

function stats() {
  const d = current(); let fail = 0, t1 = 0, t5 = 0, scored = 0;
  for (const p of d.projects) {
    scored += p.functions;
    for (const f of p.failures) {
      fail++;
      const r = f.rank[state.ranking];
      if (r <= topK(p.functions, 0.01)) t1++;
      if (r <= topK(p.functions, 0.05)) t5++;
    }
  }
  return { fail, t1, t5, scored };
}

function tiles() {
  const s = stats();
  $("t-scored").textContent = s.scored.toLocaleString();
  $("t-fail").textContent = state.revealed ? s.fail.toLocaleString() : "?";
  $("t-top1").textContent = state.revealed ? `${s.t1} (${s.fail ? Math.round(100 * s.t1 / s.fail) : 0}%)` : "?";
  $("t-top5").textContent = state.revealed ? `${s.t5} (${s.fail ? Math.round(100 * s.t5 / s.fail) : 0}%)` : "?";
  const saved = state.ranking;
  const by = Object.keys(NAMES).map((k) => { state.ranking = k; return [k, stats().t1]; });
  state.ranking = saved;
  $("versus").innerHTML = state.revealed
    ? "Caught in the top 1% on this date: " + by.map(([k, v]) => `<span class="${k === state.ranking ? "cur" : ""}">${NAMES[k]} ${v}</span>`).join(" · ")
    : "";
}

function draw(fromRight = false) {
  const d = current();
  $("date-out").textContent = d.date;
  $("date-big").textContent = fmtDate(d.date);
  // Before the reveal, rows are alphabetical so their order gives nothing away; after it, only projects
  // where something broke are shown, busiest first.
  const all = [...d.projects].sort((a, b) => a.project.localeCompare(b.project));
  const projects = state.revealed ? all.filter((p) => p.failures.length).sort((a, b) => b.failures.length - a.failures.length || a.project.localeCompare(b.project)) : all;
  const quiet = all.length - projects.length;
  const H = TOP + projects.length * ROW + 44;
  const ticks = [0.001, 0.01, 0.05, 0.1, 0.5, 1];
  let svg = `<svg viewBox="0 0 ${W} ${H}" xmlns="http://www.w3.org/2000/svg">`;
  svg += `<rect x="${xOf(PMIN)}" y="${TOP - 8}" width="${xOf(0.01) - xOf(PMIN)}" height="${projects.length * ROW + 8}" fill="var(--band1)"/>`;
  svg += `<rect x="${xOf(0.01)}" y="${TOP - 8}" width="${xOf(0.05) - xOf(0.01)}" height="${projects.length * ROW + 8}" fill="var(--band5)"/>`;
  svg += `<text class="bandlabel" x="${xOf(PMIN) + 6}" y="${TOP - 14}">top 1%</text>`;
  svg += `<text class="bandlabel" x="${xOf(0.01) + 6}" y="${TOP - 14}">top 5%</text>`;
  for (const t of ticks) {
    svg += `<line class="grid" x1="${xOf(t)}" x2="${xOf(t)}" y1="${TOP - 8}" y2="${TOP + projects.length * ROW}"/>`;
    svg += `<text x="${xOf(t)}" y="${H - 22}" text-anchor="middle">${TICK_LABEL[t]}</text>`;
  }
  svg += `<text x="${(xOf(PMIN) + xOf(1)) / 2}" y="${H - 7}" text-anchor="middle">rank within its project, made before the window (log scale) →</text>`;
  projects.forEach((p, i) => {
    const y = TOP + i * ROW + ROW / 2;
    const short = p.project.split("/")[1];
    svg += `<text class="pname" x="${PAD_L - 12}" y="${y + 4}" text-anchor="end">${short}</text>`;
    svg += `<line class="lane" x1="${xOf(PMIN)}" x2="${xOf(1)}" y1="${y}" y2="${y}"/>`;
    p.failures.forEach((f, j) => {
      const id = `${i}:${j}`;
      const pr = f.rank[state.ranking] / p.functions;
      const cx = state.revealed && !fromRight ? xOf(pr) : xOf(1);
      svg += `<circle class="f ${kind(f)}${state.revealed ? "" : " hidden"}" data-id="${id}" cx="${cx}" cy="${y + jitter(f.name + f.path) * 12}" r="5"/>`;
    });
  });
  svg += `</svg>`;
  $("plot").innerHTML = svg + (state.revealed && quiet ? `<p class="hint">${quiet} other projects had no failures in this window.</p>` : "");
  state.rows = projects;
  tiles();
  table(projects);
  if (window.drawWatch) window.drawWatch();
}

function move() { // animate dots to the selected ranking without redrawing
  document.querySelectorAll("#plot .f").forEach((el) => {
    const [i, j] = el.dataset.id.split(":").map(Number);
    const p = state.rows[i], f = p.failures[j];
    el.setAttribute("cx", state.revealed ? xOf(f.rank[state.ranking] / p.functions) : xOf(1));
    el.classList.toggle("hidden", !state.revealed);
  });
  tiles(); table(state.rows);
  if (window.drawWatch) window.drawWatch();
}

function table(projects) {
  if (!state.revealed) { $("table").innerHTML = `<p class="hint">Reveal the future to fill the table.</p>`; return; }
  let h = `<table><thead><tr><th>Project</th><th class="num">Functions</th><th class="num">Failures</th>` +
    Object.keys(NAMES).map((k) => `<th class="num">${NAMES[k]}: top 1%</th>`).join("") + `</tr></thead><tbody>`;
  for (const p of projects) {
    const k1 = topK(p.functions, 0.01);
    h += `<tr><td>${p.project}</td><td class="num">${p.functions.toLocaleString()}</td><td class="num">${p.failures.length}</td>` +
      Object.keys(NAMES).map((k) => `<td class="num">${p.failures.filter((f) => f.rank[k] <= k1).length}</td>`).join("") + `</tr>`;
  }
  $("table").innerHTML = h + `</tbody></table>`;
}

function tip(e) {
  const el = e.target.closest(".f");
  if (!el || el.classList.contains("hidden")) { $("tip").hidden = true; return; }
  const [i, j] = el.dataset.id.split(":").map(Number);
  const p = state.rows[i], f = p.failures[j];
  const what = f.crash && f.patch ? "crashed in automated testing and got a security fix" : f.crash ? "crashed in automated security testing" : "got a security fix";
  const ranks = Object.keys(NAMES).map((k) => `${NAMES[k]}: #${f.rank[k].toLocaleString()}`).join("<br>");
  $("tip").innerHTML = `<b>${f.name}</b> <span class="muted">${p.project} · ${f.path}</span><br>${what} within 90 days.<br>` +
    `<span class="muted">Rank of ${p.functions.toLocaleString()} functions, made beforehand:</span><br>${ranks}`;
  const box = $("plot").getBoundingClientRect(), wrap = el.closest(".plot-wrap").getBoundingClientRect();
  const r = el.getBoundingClientRect();
  $("tip").style.left = Math.min(r.left - wrap.left + 12, wrap.width - 370) + "px";
  $("tip").style.top = (r.top - wrap.top + 14) + "px";
  $("tip").hidden = false;
}

$("date").addEventListener("input", (e) => { state.di = +e.target.value; state.revealed = false; $("reveal").disabled = false; draw(); });
document.querySelectorAll("#time-machine .seg button").forEach((b) => b.addEventListener("click", () => {
  document.querySelectorAll("#time-machine .seg button").forEach((x) => { x.classList.toggle("on", x === b); x.setAttribute("aria-checked", x === b); });
  state.ranking = b.dataset.r; move();
}));
$("reveal").addEventListener("click", () => {
  state.revealed = true; $("reveal").disabled = true;
  draw(true); // dots start at the right edge, then fly to where the forecast had ranked them
  requestAnimationFrame(() => setTimeout(move, 60));
});
$("plot").addEventListener("mousemove", tip);
$("plot").addEventListener("click", (e) => {
  const el = e.target.closest(".f");
  if (!el || el.classList.contains("hidden") || !window.openDrill) return;
  const [i, j] = el.dataset.id.split(":").map(Number);
  const p = state.rows[i], f = p.failures[j];
  window.openDrill(p.project, f.path, f.name, state.di);
});
$("plot").addEventListener("mouseleave", () => ($("tip").hidden = true));
load();
