// Experiment Lab: the known-bug rediscovery results, in plain words and two charts.
(() => {
  const el = (id) => document.getElementById(id);
  const COLOR = { none: "#9c9c9c", forecast: "#e76624", loop: "#338ced", oracle: "#00a888" };
  const SHORT = { none: "Blind", forecast: "Top picks", loop: "Harbinger loop", oracle: "Perfect aim" };
  const st = { data: null, proj: "all" };
  const pct = (v) => `${Math.round(100 * v)}%`;

  function view() { return st.proj === "all" ? st.data.pooled : st.data.projects.find((p) => p.project === st.proj); }

  function tiles(v) {
    el("lab-tiles").innerHTML = v.arms.map((a) => `<div class="tile"><div class="v" style="color:${a.arm === "loop" ? "var(--crash)" : "var(--ink)"}">${a.found} / ${a.runs}</div>` +
      `<div class="k"><i class="dot" style="background:${COLOR[a.arm]}"></i> ${a.label}: attempts that found their bug (${pct(a.rate)})</div></div>`).join("");
    const loop = v.arms.find((a) => a.arm === "loop"), top = v.arms.find((a) => a.arm === "forecast");
    const say = (a) => !a?.vs_blind ? "" : `${a.label} did better than blind testing on ${a.vs_blind.better} bug${a.vs_blind.better === 1 ? "" : "s"}, ` +
      `worse on ${a.vs_blind.worse}, and the same on ${a.vs_blind.same}` +
      (a.vs_blind.p < 0.05 ? ` (a real difference: p = ${a.vs_blind.p}).` : ` (not yet enough to call it a real difference; p = ${a.vs_blind.p}).`);
    el("lab-verdict").innerHTML = [say(loop), say(top)].filter(Boolean).join(" ") +
      ` ${v.bugs} bug${v.bugs === 1 ? "" : "s"} tested${v.skipped ? `; ${v.skipped} more were skipped because no test input reached the buggy code` : ""}.`;
  }

  function race(v, seconds) {
    const W = 1000, H = 330, L = 50, R = 170, T = 16, B = 36;
    const ymax = Math.max(0.1, ...v.arms.flatMap((a) => a.race.map(([, y]) => y)));
    const top = Math.min(1, Math.ceil(ymax * 10 + 0.5) / 10);
    const x = (s) => L + (s / seconds) * (W - L - R), y = (q) => H - B - (q / top) * (H - T - B);
    let s = `<svg viewBox="0 0 ${W} ${H}">`;
    for (let q = 0; q <= top + 1e-9; q += top / 4) s += `<line class="grid" x1="${L}" x2="${W - R}" y1="${y(q)}" y2="${y(q)}"/><text x="${L - 8}" y="${y(q) + 4}" text-anchor="end">${pct(q)}</text>`;
    for (let m = 0; m <= seconds / 60; m += 2) s += `<text x="${x(m * 60)}" y="${H - 12}" text-anchor="${m * 60 >= seconds ? "end" : "middle"}">${m} min</text>`;
    const ends = [];
    for (const a of v.arms) {
      // step line: the share only changes at the moment an attempt finds its bug
      const pts = a.race.map(([t, q], i) => (i ? `H${x(t).toFixed(1)} V${y(q).toFixed(1)}` : `M${x(t).toFixed(1)},${y(q).toFixed(1)}`));
      s += `<path d="${pts.join(" ")}" fill="none" stroke="${COLOR[a.arm]}" stroke-width="${a.arm === "loop" ? 3 : 2}" ${a.arm === "oracle" ? 'stroke-dasharray="6 5"' : ""} stroke-linejoin="round"/>`;
      ends.push([a, y(a.race[a.race.length - 1][1])]);
    }
    // direct labels at the line ends, nudged apart
    ends.sort((p, q) => p[1] - q[1]);
    for (let i = 1; i < ends.length; i++) ends[i][1] = Math.max(ends[i][1], ends[i - 1][1] + 16);
    for (let i = ends.length - 2; i >= 0; i--) ends[i][1] = Math.min(ends[i][1], ends[i + 1][1] - 16);
    for (const [a, yy] of ends) s += `<text class="endlab" x="${W - R + 10}" y="${yy + 4}">${SHORT[a.arm]} · ${pct(a.rate)}</text>`;
    s += `<rect id="lab-hit" x="${L}" y="${T}" width="${W - L - R}" height="${H - T - B}" fill="transparent"/>`;
    el("lab-race").innerHTML = s + "</svg>";
    el("lab-legend").innerHTML = v.arms.map((a) => `<span><i class="dot" style="background:${COLOR[a.arm]}"></i>${a.label}</span>`).join("");
    const hit = el("lab-hit");
    hit.addEventListener("mousemove", (e) => {
      const r = hit.getBoundingClientRect(), t = Math.round(((e.clientX - r.left) / r.width) * seconds / 30) * 30;
      const rows = v.arms.map((a) => { const p = a.race.find(([tt]) => tt === t) || a.race[a.race.length - 1]; return `${a.label}: <b>${pct(p[1])}</b>`; });
      const tip = el("lab-tip"), card = el("lab-race").closest(".card").getBoundingClientRect();
      tip.innerHTML = `<b>After ${(t / 60).toFixed(1)} minutes</b><br>${rows.join("<br>")}`;
      tip.style.left = Math.min(e.clientX - card.left + 14, card.width - 280) + "px"; tip.style.top = (e.clientY - card.top + 10) + "px"; tip.hidden = false;
    });
    hit.addEventListener("mouseleave", () => (el("lab-tip").hidden = true));
  }

  function grid(v) {
    const arms = v.arms.map((a) => a.arm);
    const head = `<tr><th>Bug</th><th>Kind</th>${v.arms.map((a) => `<th><i class="dot" style="background:${COLOR[a.arm]}"></i>${a.label}</th>`).join("")}<th>Harbinger's rank beforehand</th></tr>`;
    const rows = v.grid.map((g) => `<tr><td><b>${g.bug.split(":").pop()}</b><br><span class="muted">${g.date} · ${g.where}</span></td><td>${g.kind}</td>` +
      arms.map((a) => { const c = g.cells[a]; if (!c) return "<td>–</td>"; const f = c.found / c.of;
        return `<td><span class="cell" style="background:${f ? COLOR[a] : "transparent"};opacity:${f ? 0.35 + 0.65 * f : 1}">${c.found} of ${c.of}</span>${c.fastest != null ? `<br><span class="muted">first at ${Math.round(c.fastest)}s</span>` : ""}</td>`; }).join("") +
      `<td>${g.rank ? `#${g.rank} of ${g.of?.toLocaleString()} <span class="muted">(top ${Math.max(0.1, (100 * g.rank / g.of)).toFixed(1)}%)</span>` : "not ranked"}</td></tr>`);
    el("lab-grid").innerHTML = `<table><thead>${head}</thead><tbody>${rows.join("")}</tbody></table>`;
  }

  function draw() {
    const v = view(); if (!v) return;
    tiles(v); race(v, st.data.seconds); grid(v);
    el("lab-foot").textContent = `Each approach gets the same test inputs, the same build and the same 10 minutes of CPU per attempt, 3 attempts per bug. ` +
      `A bug counts as found when the crash matches the known bug's crash location. Bugs and forecasts are fixed in advance; nothing here is picked after the fact.`;
  }

  fetch("data/experiment_lab.json").then((r) => r.ok ? r.json() : null).then((d) => {
    if (!d || !d.pooled) { el("lab-verdict").textContent = "Results are still running."; return; }
    st.data = d;
    const opts = [["all", "All projects"], ...d.projects.map((p) => [p.project, p.project])];
    el("lab-proj").innerHTML = opts.map(([k, l]) => `<button data-p="${k}" class="${k === "all" ? "on" : ""}">${l}</button>`).join("");
    el("lab-proj").querySelectorAll("button").forEach((b) => b.addEventListener("click", () => {
      el("lab-proj").querySelectorAll("button").forEach((x) => x.classList.toggle("on", x === b)); st.proj = b.dataset.p; draw();
    }));
    draw();
  });
})();
