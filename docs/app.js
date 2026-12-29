"use strict";
const $ = (id) => document.getElementById(id);
const usd = (n) => "$" + Math.round(n).toLocaleString("en-US");
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const getJSON = async (u) => { const r = await fetch(u); if (!r.ok) throw new Error(u); return r.json(); };

/* ---------- charts ---------- */
function drawBins(b) {
  const box = $("bins"), W = Math.max(320, box.clientWidth), H = W < 520 ? 270 : 340, L = 38, B = 46, T = 10;
  const n = W < 520 ? 12 : 20, x = (i) => L + (i * (W - L)) / n, y = (v) => T + (H - T - B) * (1 - v / 18), bw = (W - L) / n;
  const pts = (a) => a.slice(0, n).map((v, i) => `${x(i) + bw / 2},${y(v)}`);
  let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="In 2026, 17.1 percent of reaching offers were less than 1 percent above the cutoff, against 8.0 percent on average in 2022 to 2025. Other distances are close to earlier years.">`;
  for (const v of [0, 5, 10, 15]) s += `<line x1="${L}" x2="${W}" y1="${y(v)}" y2="${y(v)}" stroke="var(--line)"/><text x="${L - 8}" y="${y(v) + 5}" text-anchor="end">${v}%</text>`;
  b.after.slice(0, n).forEach((v, i) => { const w = Math.min(24, bw * .72), l = x(i) + (bw - w) / 2; s += `<path d="M${l} ${y(0)}V${y(v) + 4}q0-4 4-4h${w - 8}q4 0 4 4V${y(0)}z" fill="var(--blue)"/>`; });
  s += `<polygon points="${pts(b.high).join(" ")} ${pts(b.low).reverse().join(" ")}" fill="var(--gray)" opacity=".35"/><polyline points="${pts(b.before).join(" ")}" fill="none" stroke="var(--ink)" stroke-width="2" stroke-linejoin="round"/>`;
  s += `<text class="v" x="${x(1) + 4}" y="${y(b.after[0]) + 14}">${b.after[0].toFixed(0)}% in 2026</text>`;
  for (let i = 0; i <= n; i += n === 12 ? 3 : 5) s += `<text x="${x(i)}" y="${H - B + 20}" text-anchor="${i === n ? "end" : "middle"}">${i}%</text>`;
  s += `<text x="${(L + W) / 2}" y="${H - 4}" text-anchor="middle">Distance above the cutoff</text>`;
  for (let i = 0; i < n; i++) s += `<rect data-i="${i}" x="${x(i)}" y="${T}" width="${bw}" height="${H - T - B}" fill="transparent"/>`;
  box.innerHTML = s + "</svg>";
  const hide = () => box.querySelector(".tip")?.remove();
  box.onpointermove = box.onpointerdown = (e) => {
    const i = e.target.dataset?.i; hide(); if (i === undefined) return;
    const t = document.createElement("div"); t.className = "tip";
    t.innerHTML = `${i}% to ${+i + 1}% above<br>2026: ${b.after[i].toFixed(1)}%<br>Before: ${b.before[i].toFixed(1)}%`;
    t.style.left = Math.min(Math.max(x(+i) + bw / 2, 75), W - 75) + "px"; t.style.top = Math.max(y(Math.max(b.after[i], b.high[i])) - 8, 70) + "px"; box.append(t);
  };
  box.onpointerleave = hide;
  $("binsTable").innerHTML = "<tr><th>Above cutoff</th><th>2022-25</th><th>2026</th></tr>" + b.after.map((v, i) => `<tr><td>${i}% to ${i + 1}%</td><td>${b.before[i].toFixed(1)}%</td><td>${v.toFixed(1)}%</td></tr>`).join("");
}

function drawDots(id, rows, max) {
  const box = $(id), W = Math.max(320, box.clientWidth), narrow = W < 560, row = narrow ? 50 : 34, L = narrow ? 6 : 300, R = 64, min = -4;
  const x = (v) => L + ((v - min) / (max - min)) * (W - L - R), H = rows.length * row + 28;
  let s = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(rows.map((r) => `${r[0]}: ${r[1].toFixed(1)} points, range ${r[2].toFixed(1)} to ${r[3].toFixed(1)}`).join("; "))}">`;
  s += `<line x1="${x(0)}" x2="${x(0)}" y1="0" y2="${H - 24}" stroke="var(--gray)"/><text x="${x(0)}" y="${H - 6}" text-anchor="middle">No change</text>`;
  rows.forEach(([name, v, lo, hi, kind], i) => {
    const y = i * row + (narrow ? 34 : 18), c = kind === "main" || !kind ? "var(--blue)" : "var(--gray)";
    s += `<text class="v" x="${narrow ? 6 : 0}" y="${narrow ? y - 14 : y + 5}">${esc(name)}</text><line x1="${x(lo)}" x2="${x(hi)}" y1="${y}" y2="${y}" stroke="${c}" stroke-width="3" stroke-linecap="round"/><circle cx="${x(v)}" cy="${y}" r="6" fill="${c}" stroke="var(--bg)" stroke-width="2"/><text class="v" x="${W}" y="${y + 5}" text-anchor="end">${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v).toFixed(1)}</text>`;
  });
  box.innerHTML = s + "</svg>";
}

function drawSplit([before, sel, rest]) {
  $("split").innerHTML = `<div style="flex:${before}"><span><b>65.4%</b>in 2025</span></div><div class="s" style="flex:${sel}"><span><b>+${sel}</b>lottery</span></div><div class="r" style="flex:${rest}"><span><b>+${rest}</b>all else</span></div><div style="flex:${100 - before - sel - rest}"></div>`;
}

let results;
const drawAll = () => { if (!results) return; drawBins(results.bins); drawDots("checks", results.checks, 12); drawDots("size", results.size.slice(2), 29); };
getJSON("data/results.json").then((r) => { results = r; drawSplit(r.level2); drawAll(); let w = innerWidth; addEventListener("resize", () => { if (innerWidth !== w) { w = innerWidth; drawAll(); } }); });

/* ---------- salary tool ---------- */
const ROMAN = ["I", "II", "III", "IV"], WORDS = ["1 entry", "2 entries", "3 entries", "4 entries"];
const state = { rows: null, area: 0, pay: 130000, soc: "" };
let index, lo = 0, hi = 1;

async function loadJob(code) {
  const rows = await getJSON(`data/soc/${code}.json`);
  if (code === state.soc) { state.rows = rows; setRange(); render(); }
}
const cuts = () => state.rows?.[state.area]?.[+document.querySelector("[name=yr]:checked").value] || 0;
function setRange() {
  const c = cuts(); if (!c) return;
  const gap = c[3] - c[2]; lo = Math.floor((c[0] - gap) / 1000) * 1000; hi = Math.ceil((c[3] + gap * 1.2) / 1000) * 1000; lo = Math.max(lo, 15000);
  Object.assign($("pay"), { min: lo, max: hi, step: 100 });
}
function render(fromText) {
  const c = cuts(), pay = state.pay;
  $("pay").disabled = !c;
  if (!fromText) $("payText").value = usd(pay);
  if (!c) { $("bands").innerHTML = ""; $("answer").innerHTML = '<div class="big">No official wage here</div><p>The Labor Department does not publish four levels for this job in this area. The level then depends on what the job requires.</p>'; return; }
  $("pay").value = pay; $("pay").setAttribute("aria-valuetext", usd(pay));
  let l = 0; c.forEach((v, i) => { if (pay >= v) l = i; });
  const x = (v) => (100 * (v - lo)) / (hi - lo), narrow = $("bands").clientWidth < 430;
  $("bands").innerHTML = c.map((v, i) => `<div class="${i === l ? "on" : ""}" style="left:${x(v)}%;width:calc(${x(c[i + 1] ?? hi) - x(v)}% - 2px);background:var(--b${i + 1})"></div><span style="left:${x(v)}%"><b>${ROMAN[i]}</b>${narrow ? "$" + Math.round(v / 1000) + "K" : usd(v)}</span>`).join("");
  const next = c[l + 1], below = pay < c[0];
  $("answer").innerHTML = `<div class="big">${WORDS[l]}, wage level ${ROMAN[l]}</div><p>` + (below
    ? `This is ${usd(c[0] - pay)} below level I. The rule still counts it as level I, but an employer must normally pay at least the required wage.`
    : next ? `Level ${ROMAN[l + 1]} starts at ${usd(next)}, which is ${usd(next - pay)} more.` : "This is the top level. More pay adds no more entries.") + "</p>";
}
function choose(input, list, on) {
  const pick = () => { const q = input.value.trim().toLowerCase(); const i = list.findIndex((r) => r[1].toLowerCase() === q); input.classList.toggle("bad", q !== "" && i < 0); input.setAttribute("aria-invalid", q !== "" && i < 0); if (i >= 0) on(i); };
  let last = input.value;
  input.addEventListener("focus", () => { last = input.value; input.value = ""; });
  input.addEventListener("input", () => { pick(); if (!input.classList.contains("bad") && input.value) last = input.value; else input.classList.remove("bad"); });
  input.addEventListener("blur", () => { pick(); if (input.classList.contains("bad") || !input.value) { input.value = last; input.classList.remove("bad"); input.setAttribute("aria-invalid", "false"); } });
}
getJSON("data/index.json").then((d) => {
  index = d;
  $("socs").innerHTML = d.socs.map((r) => `<option value="${esc(r[1])}">`).join("");
  $("areas").innerHTML = d.areas.map((r) => `<option value="${esc(r[1])}">`).join("");
  state.soc = "15-2051"; state.area = Math.max(0, d.areas.findIndex((r) => r[1].startsWith("New York-")));
  $("soc").value = d.socs.find((r) => r[0] === state.soc)[1]; $("area").value = d.areas[state.area][1];
  choose($("soc"), d.socs, (i) => { state.soc = d.socs[i][0]; loadJob(state.soc).catch(fail); });
  choose($("area"), d.areas, (i) => { state.area = i; setRange(); render(); });
  document.querySelectorAll("[name=yr]").forEach((r) => r.addEventListener("change", () => { setRange(); render(); }));
  $("pay").addEventListener("input", (e) => { state.pay = +e.target.value; render(); });
  $("payText").addEventListener("input", (e) => { const v = +e.target.value.replace(/[^0-9.]/g, ""); if (v > 0) { state.pay = v; render(true); } });
  $("payText").addEventListener("blur", () => render());
  addEventListener("resize", () => render(document.activeElement === $("payText")));
  return loadJob(state.soc);
}).catch(fail);
function fail() { $("answer").innerHTML = "<p>The wage table did not load. Please refresh the page.</p>"; }
