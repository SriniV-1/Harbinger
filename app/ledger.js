// The Ledger: sealed weekly forecasts, re-verified in the browser from the sealed files themselves.
(() => {
  const $ = (id) => document.getElementById(id);
  const DAY = 86400000, GRACE_DAYS = 30;
  const OTS_MAGIC = "004f70656e54696d657374616d7073000050726f6f6600bf89e2e884e89294"; // OpenTimestamps header
  const TAG_BITCOIN = "0588960d73d71901", TAG_PENDING = "83dfe30d2ef90c8e";
  const st = { data: null, sel: 0, bytes: {} };
  const hex = (buf) => [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
  const sha = async (buf) => hex(await crypto.subtle.digest("SHA-256", buf));
  const fmt = (s) => new Date(s + "T00:00:00Z").toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });
  const daysTo = (s) => Math.ceil((new Date(s + "T00:00:00Z") - Date.now()) / DAY);
  const addDays = (s, n) => new Date(new Date(s + "T00:00:00Z").getTime() + n * DAY).toISOString().slice(0, 10);
  const short = (h) => h.slice(0, 12) + "…" + h.slice(-6);
  const url = (e, f) => `${st.data.forecasts_dir}/${e.date}/${f}`;

  async function get(e, f) {
    const k = e.date + "/" + f;
    if (!st.bytes[k]) { const r = await fetch(url(e, f)); if (!r.ok) throw new Error(`${f}: HTTP ${r.status}`); st.bytes[k] = await r.arrayBuffer(); }
    return st.bytes[k];
  }

  function tiles() {
    const es = st.data.entries, first = es[es.length - 1];
    $("lg-count").textContent = es.length;
    $("lg-files").textContent = es[0].files_forecast.toLocaleString();
    $("lg-projects").textContent = es[0].projects;
    $("lg-first").textContent = Math.max(0, daysTo(first.window_end));
    $("lg-scored").textContent = es.filter((e) => e.score).length;
  }

  function table() {
    const rows = st.data.entries.map((e, i) => {
      const scoreDay = addDays(e.window_end, GRACE_DAYS);
      const result = e.score
        ? `Top 1%: <b>${(e.score.Harbinger.recall_top1pct * 100).toFixed(1)}%</b> <span class="muted">vs ${(e.score["Past fix count"].recall_top1pct * 100).toFixed(1)}% past fixes</span>`
        : `<span class="countdown">scored ${fmt(scoreDay)} · in ${Math.max(0, daysTo(scoreDay))} days</span>`;
      return `<tr class="${i === st.sel ? "sel" : ""}"><td><b>${fmt(e.date)}</b></td><td>${fmt(e.date)} – ${fmt(e.window_end)}</td>` +
        `<td>${e.files_forecast.toLocaleString()} files · ${e.projects} projects</td><td><span class="pill" data-i="${i}">Sealed</span></td>` +
        `<td>${result}</td><td><button data-i="${i}">Verify</button></td></tr>`;
    });
    $("lg-table").innerHTML = `<table><thead><tr><th>Forecast</th><th>Window</th><th>Covers</th><th>Proof</th><th>Result</th><th></th></tr></thead><tbody>${rows.join("")}</tbody></table>`;
    $("lg-table").querySelectorAll("button").forEach((b) => b.addEventListener("click", () => { select(+b.dataset.i); verify(false); $("lg-verify-card").scrollIntoView({ behavior: "smooth" }); }));
  }

  function step(i, state, title, body) {
    const li = $("lg-steps").children[i];
    li.className = "done " + state;
    li.querySelector(".ic").textContent = state === "pass" ? "✓" : state === "fail" ? "✗" : "…";
    li.querySelector("b").textContent = title;
    li.querySelector(".body").innerHTML = body;
  }

  function resetSteps() {
    $("lg-steps").innerHTML = [1, 2, 3, 4].map(() => `<li><span class="ic">·</span><div><b>Waiting</b><div class="body"></div></div></li>`).join("");
  }

  const pause = (ms) => new Promise((r) => setTimeout(r, ms));

  async function verify(tamper) {
    const e = st.data.entries[st.sel];
    resetSteps();
    try {
      // 1. The forecast file matches the hash written in the manifest.
      let csv = await get(e, "forecast.csv");
      const manBuf = await get(e, "manifest.json");
      const man = JSON.parse(new TextDecoder().decode(manBuf));
      let note = "";
      if (tamper) {
        const text = new TextDecoder().decode(csv), lines = text.split("\n"), row = lines[1].split(",");
        const before = row[2]; row[2] = (parseFloat(before) + 0.0001).toPrecision(6); lines[1] = row.join(",");
        csv = new TextEncoder().encode(lines.join("\n")).buffer;
        note = `<br>Changed <code>${row[0]} ${row[1]}</code> from ${before} to ${row[2]} (one probability, +0.0001).`;
      }
      await pause(250);
      const h1 = await sha(csv), want1 = man.files["forecast.csv"], ok1 = h1 === want1;
      step(0, ok1 ? "pass" : "fail", ok1 ? "The forecast is exactly what was sealed" : "The forecast does NOT match what was sealed",
        `SHA-256 of forecast.csv (${(csv.byteLength / 1e6).toFixed(2)} MB, ${e.files_forecast.toLocaleString()} rows)<br>` +
        `<code class="${ok1 ? "eq" : "ne"}">${h1}</code><br>Recorded in manifest.json<br><code>${want1}</code>${note}`);
      await pause(450);
      // 2. The manifest is what the OpenTimestamps proof commits to.
      const ots = hex(await get(e, "manifest.json.ots"));
      const h2 = await sha(manBuf), inProof = ots.startsWith(OTS_MAGIC) && ots.slice(OTS_MAGIC.length + 4, OTS_MAGIC.length + 4 + 64);
      const ok2 = inProof === h2;
      step(1, ok2 ? "pass" : "fail", ok2 ? "The manifest is the one that was timestamped" : "The manifest does not match its timestamp proof",
        `SHA-256 of manifest.json<br><code class="${ok2 ? "eq" : "ne"}">${h2}</code><br>Digest committed inside manifest.json.ots<br><code>${inProof || "unreadable proof"}</code>`);
      await pause(450);
      // 3. Where the proof is anchored.
      const btc = ots.split(TAG_BITCOIN).length - 1, pend = ots.split(TAG_PENDING).length - 1;
      step(2, btc ? "pass" : "wait", btc ? "Anchored in a Bitcoin block" : "Submitted to OpenTimestamps; waiting for its Bitcoin block",
        btc ? `The proof contains ${btc} Bitcoin block attestation${btc > 1 ? "s" : ""}. Run <code>ots verify</code> to check the block header yourself.`
          : `The proof holds ${pend} calendar commitment${pend === 1 ? "" : "s"} made when the forecast was sealed. The weekly job upgrades it to a full Bitcoin proof once a block confirms it.`);
      const pill = $("lg-table").querySelector(`.pill[data-i="${st.sel}"]`);
      if (pill && ok2) { pill.textContent = btc ? "✓ Bitcoin-anchored" : "✓ Sealed · awaiting block"; pill.classList.add("ok"); }
      await pause(450);
      // 4. The code that produced it.
      const same = e.code_on_main !== e.code_commit;
      step(3, "pass", "The code that made it is pinned",
        `Commit <code>${short(man.code_commit)}</code>, trained on ${man.train_cutoffs.length} quarterly cutoffs, using OSV export <code>${short(man.osv_export_sha256)}</code> and pinned commits of all ${Object.keys(man.projects).length} projects.` +
        (same ? `<br>The same code (identical tree) is <code>${short(e.code_on_main)}</code> on main after a message-only history rewrite.` : ""));
    } catch (err) {
      step(0, "fail", "Could not load the sealed files", `${err.message}. Serve the repository root (see app/README) so ../forecasts is reachable.`);
    }
  }

  function top() {
    const e = st.data.entries[st.sel], proj = $("lg-project").value, rows = e.top[proj] || [];
    const max = Math.max(...rows.map((r) => r.p), 0.01);
    $("lg-top").innerHTML = rows.map((r) => `<div class="topbar"><span class="r">${r.rank}</span><code title="${r.file}">${r.file}</code>` +
      `<div><div class="b" style="width:${(r.p / max) * 100}%"></div></div><span class="v">${(r.p * 100).toFixed(1)}%</span></div>`).join("");
  }

  function select(i) {
    st.sel = i; const e = st.data.entries[i];
    $("lg-vdate").textContent = fmt(e.date); $("lg-wend").textContent = fmt(e.window_end);
    const keep = $("lg-project").value, names = Object.keys(e.top).sort();
    $("lg-project").innerHTML = names.map((n) => `<option ${n === keep ? "selected" : ""}>${n}</option>`).join("");
    if (!keep) $("lg-project").value = names.includes("curl/curl") ? "curl/curl" : names[0];
    $("lg-table").querySelectorAll("tr").forEach((tr, j) => tr.classList.toggle("sel", j - 1 === i));
    resetSteps(); top();
  }

  $("lg-run").addEventListener("click", () => verify(false));
  $("lg-tamper").addEventListener("click", () => verify(true));
  $("lg-project").addEventListener("change", top);

  fetch("data/ledger.json").then((r) => r.json()).then((d) => {
    st.data = d; tiles(); table(); select(0);
    if (!$("ledger").hidden) verify(false);
    window.addEventListener("hashchange", () => { if (location.hash === "#ledger") verify(false); });
  });
})();
