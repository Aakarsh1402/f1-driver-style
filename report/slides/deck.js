/* Final deck (T28): navigation, builds, notes, and the charts. Every number drawn here comes from
   data.js, which scripts/83_deck_data.py writes from summary.csv and the result tables.
   Keys: → / space / click next, ← back, O overview, N notes, F full screen, C colours, Q the questions (↑ ↓ pick one). ?print draws every slide
   in its final state for a PDF (Chrome: print to PDF, or headless --print-to-pdf). */
"use strict";
const D = window.DECK;
const PARTS = ["The question", "Can you tell them apart?", "Is it the driver?", "How portable?", "Which approach?"];
const NS = "http://www.w3.org/2000/svg";
const PRINT = location.search.includes("print");
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();

/* ---------- small helpers ---------- */
function E(tag, attrs = {}, parent) {
  const e = document.createElementNS(NS, tag);
  for (const k in attrs) e.setAttribute(k, attrs[k]);
  if (parent) parent.appendChild(e);
  return e;
}
function T(parent, x, y, text, attrs = {}) { const t = E("text", { x, y, ...attrs }, parent); t.textContent = text; return t; }
function svg(box, w, h) { box.innerHTML = ""; return E("svg", { viewBox: `0 0 ${w} ${h}`, width: w, height: h }, box); }
const lin = (d0, d1, r0, r1) => v => r0 + (v - d0) / (d1 - d0) * (r1 - r0);
const path = pts => "M" + pts.map(p => p[0].toFixed(1) + "," + p[1].toFixed(1)).join("L");
const pct = (v, d = 1) => (100 * v).toFixed(d) + "%";
const fmtInt = v => Math.round(v).toLocaleString("en-GB");
function kick(root) { if (PRINT) { root.classList.add("drawn"); return; } requestAnimationFrame(() => requestAnimationFrame(() => root.classList.add("drawn"))); }
function countUp(el, to, fmt, dur = 1400, delay = 0) {
  if (PRINT) { el.textContent = fmt(to); return; }
  const t0 = performance.now() + delay;
  const tick = now => {
    const u = Math.min(1, Math.max(0, (now - t0) / dur)), e = 1 - Math.pow(1 - u, 3);
    el.textContent = fmt(to * e);
    if (u < 1) requestAnimationFrame(tick);
  };
  el.textContent = fmt(0); requestAnimationFrame(tick);
}
function axisX(g, x, y0, ticks, fmt, label) {
  const a = E("g", { class: "axis" }, g);
  for (const t of ticks) { E("line", { x1: x(t), x2: x(t), y1: y0, y2: y0 + 8 }, a); T(a, x(t), y0 + 32, fmt(t), { "text-anchor": "middle", "font-size": 20, class: "num" }); }
  if (label) T(a, (x(ticks[0]) + x(ticks[ticks.length - 1])) / 2, y0 + 68, label, { "text-anchor": "middle", "font-size": 22 });
}
function gridY(g, y, x0, x1, ticks, fmt) {
  const a = E("g", { class: "grid" }, g);
  for (const t of ticks) { E("line", { x1: x0, x2: x1, y1: y(t), y2: y(t) }, a); T(a, x0 - 14, y(t) + 7, fmt(t), { "text-anchor": "end", "font-size": 20, class: "num" }); }
}
function timeOnGrid(speed, length) {          // seconds since the line at each point: each bin's length over its speed
  const dx = length / speed.length; let t = 0;
  return speed.map(v => (t += dx / Math.max(v, 1) * 3.6));
}
function every(sl, ms, fn) { const id = setInterval(() => sl.classList.contains("active") ? fn() : clearInterval(id), ms); (sl._iv ||= []).push(id); return id; }

/* ---------- the charts, one per slide (data-draw) ---------- */
const DRAW = {};

DRAW.title = (box, sl) => {
  const lights = [...sl.querySelectorAll(".light")], title = sl.querySelector(".title-block");
  lights.forEach(l => l.classList.remove("on")); title.classList.remove("on");
  const s = svg(sl.querySelector(".bgtrace"), 1920, 300), sp = D.duel.drivers[0].speed;
  const x = lin(0, sp.length - 1, 0, 1920), y = lin(0, 340, 290, 10);
  E("path", { d: path(sp.map((v, i) => [x(i), y(v)])), fill: "none", stroke: css("--red"), "stroke-width": 3, opacity: .55,
              pathLength: 1, class: "draw", style: "--dur:4.5s" }, s);
  kick(s);
  if (PRINT) { title.classList.add("on"); return; }
  // Real F1 start: the five columns come on one at a time, one second apart (both
  // reds in a column together), then after a random hold of 0.2-3 s they all go
  // out at once. The hold is random so nobody can time the start.
  const cols = [...sl.querySelectorAll(".housing")], t0 = 700, hold = 200 + Math.random() * 2800;
  sl._t = cols.map((c, i) => setTimeout(() => c.querySelectorAll(".light").forEach(l => l.classList.add("on")), t0 + i * 1000));
  sl._t.push(setTimeout(() => { lights.forEach(l => l.classList.remove("on")); title.classList.add("on"); }, t0 + 4 * 1000 + hold));
};

DRAW.duel = (box, sl) => {
  const d = D.duel, [A, B] = d.drivers, W = 1728, H = 560;
  const s = svg(box, W, H);
  // track map, left column
  const xs = d.x, ys = d.y, minx = Math.min(...xs), maxx = Math.max(...xs), miny = Math.min(...ys), maxy = Math.max(...ys);
  const sc = Math.min(330 / (maxx - minx), 500 / (maxy - miny));
  const px = v => 20 + (v - minx) * sc + (330 - (maxx - minx) * sc) / 2, py = v => 515 - (v - miny) * sc;
  const pts = xs.map((v, i) => [px(v), py(ys[i])]);
  E("path", { d: path(pts) + "Z", fill: "none", stroke: css("--line2"), "stroke-width": 14, "stroke-linejoin": "round" }, s);
  E("path", { d: path(pts) + "Z", fill: "none", stroke: css("--text"), "stroke-width": 3, "stroke-linejoin": "round", pathLength: 1, class: "draw", style: "--dur:2.2s" }, s);
  E("rect", { x: pts[0][0] - 3, y: pts[0][1] - 16, width: 6, height: 32, fill: css("--red") }, s);
  // traces, right: a label above each panel
  const X0 = 420, X1 = W - 10, rows = [["SPEED  km/h", "speed", 0, 340, 0], ["THROTTLE  %", "throttle", 0, 100, 1], ["BRAKE", "brake", 0, 1, 2]];
  const n = A.speed.length, x = lin(0, n - 1, X0, X1);
  rows.forEach(([lab, key, lo, hi, r]) => {
    const top = 34 + r * 162, y = lin(lo, hi, top + 118, top + 8);
    E("rect", { x: X0, y: top, width: X1 - X0, height: 126, fill: css("--fill"), stroke: css("--line") }, s);
    T(s, X0, top - 9, lab, { "font-size": 17, "letter-spacing": "2", fill: css("--muted") });
    [B, A].forEach((dr, j) => E("path", { d: path(dr[key].map((v, i) => [x(i), y(v)])), fill: "none",
      stroke: j ? css("--drvA") : css("--drvB"), "stroke-width": 2.4, opacity: .95, pathLength: 1, class: "draw", style: `--dur:2.4s;--del:${.3 + r * .2}s` }, s));
  });
  // where their speeds differ most (smoothed over ~3% of the lap): shown with the names at build 1
  const diff = A.speed.map((v, i) => v - B.speed[i]), w = 4;
  const sm = diff.map((_, i) => { let a = 0, c = 0; for (let j = Math.max(0, i - w); j <= Math.min(n - 1, i + w); j++) { a += diff[j]; c++; } return a / c; });
  const iMax = sm.reduce((b, v, i) => Math.abs(v) > Math.abs(sm[b]) ? i : b, 0);
  const band = E("g", { class: "band" }, s);
  E("rect", { x: x(Math.max(0, iMax - 6)), y: 30, width: x(Math.min(n - 1, iMax + 6)) - x(Math.max(0, iMax - 6)), height: 456, fill: "rgba(255,214,10,.13)", stroke: css("--yellow"), "stroke-dasharray": "5 5" }, band);
  E("circle", { cx: pts[iMax][0], cy: pts[iMax][1], r: 26, fill: "none", stroke: css("--yellow"), "stroke-width": 4 }, band);
  const faster = sm[iMax] > 0 ? A.code : B.code;
  T(band, x(iMax), 516, `${faster} up to ${Math.abs(diff.slice(Math.max(0, iMax - 6), iMax + 7).reduce((m, v) => Math.abs(v) > Math.abs(m) ? v : m, 0)).toFixed(0)} km/h faster here, ${(iMax / (n - 1) * d.length_m / 1000).toFixed(2)} km into the lap`,
    { "text-anchor": "middle", "font-size": 20, fill: css("--yellow") });
  const cursor = E("line", { x1: X0, x2: X0, y1: 30, y2: 486, stroke: css("--text"), "stroke-width": 1.5, opacity: .5 }, s);
  const dotB = E("circle", { r: 13, fill: css("--drvB"), stroke: css("--bg"), "stroke-width": 2 }, s);
  const dotA = E("circle", { r: 13, fill: css("--drvA"), stroke: css("--bg"), "stroke-width": 2 }, s);
  kick(s);
  // both cars round the lap at 6x, each on its own clock; the interval is LEC's time minus SAI's at the same point
  const tA = timeOnGrid(A.speed, d.length_m).map((v, _, a) => v * A.lap_time / a[a.length - 1]);
  const tB = timeOnGrid(B.speed, d.length_m).map((v, _, a) => v * B.lap_time / a[a.length - 1]);
  const at = (t, tt) => { let i = tt.findIndex(v => v >= t); if (i < 1) return i < 0 ? n - 1 : 0; return i - 1 + (t - tt[i - 1]) / (tt[i] - tt[i - 1]); };
  const place = (dot, f) => { const i = Math.floor(f), u = f - i, p = pts[i], q = pts[Math.min(i + 1, n - 1)]; dot.setAttribute("cx", p[0] + u * (q[0] - p[0])); dot.setAttribute("cy", p[1] + u * (q[1] - p[1])); };
  const gapEl = sl.querySelector(".live-gap"), posEl = sl.querySelector(".live-km"), names = ["A", "B"];
  const speedUp = 6, t0 = performance.now() + 2400, gen = sl._gen;
  const loop = now => {
    if (!sl.classList.contains("active") || sl._gen !== gen) return;     // a redraw started a newer loop
    const t = Math.max(0, ((now - t0) / 1000 * speedUp) % (A.lap_time + 2));
    const fa = at(Math.min(t, A.lap_time), tA), fb = at(Math.min(t, B.lap_time), tB);
    place(dotA, fa); place(dotB, fb);
    cursor.setAttribute("x1", x(fa)); cursor.setAttribute("x2", x(fa));
    const i = Math.min(n - 1, Math.round(fa)), g = tA[i] - tB[i];
    gapEl.textContent = (g >= 0 ? names[1] : names[0]) + " +" + Math.abs(g).toFixed(3);
    posEl.textContent = (i / (n - 1) * d.length_m / 1000).toFixed(2) + " km";
    requestAnimationFrame(loop);
  };
  place(dotA, 0); place(dotB, 0);
  if (!PRINT) requestAnimationFrame(loop); else { gapEl.textContent = (A.lap_time - B.lap_time >= 0 ? B.code : A.code) + " +" + Math.abs(A.lap_time - B.lap_time).toFixed(3); posEl.textContent = "lap"; }
  const nA = sl.querySelector(".nameA"), nB = sl.querySelector(".nameB"), ask = sl.querySelector(".ask");
  sl._step = k => {
    nA.textContent = k >= 1 ? A.code : "DRIVER A"; nB.textContent = k >= 1 ? B.code : "DRIVER B";
    names[0] = k >= 1 ? A.code : "A"; names[1] = k >= 1 ? B.code : "B";
    ask.textContent = k >= 1 ? `${A.code} is blue, ${B.code} orange.` : "One is Leclerc. Which one?";
    band.style.opacity = k >= 1 ? 1 : 0;
  };
};

DRAW.race = (box, sl) => {
  // three lanes, all start together and grow at the same rate: lap time stops near the coin flip
  const L = D.ladder, best = L[0], c0 = L.find(r => r.fam === "base"), lr = L.find(r => r.label === "Logistic regression");
  const lanes = [[`Lap time only`, c0, css("--base")], [`12 numbers per lap · logistic regression`, lr, css("--classical")],
                 [`The full traces · ${best.label}`, best, css("--purple")]];
  const W = 1728, H = 560, X0 = 40, X1 = W - 40, x = lin(0, 1, X0, X1 - 190), s = svg(box, W, H);
  const defs = E("defs", {}, s), pat = E("pattern", { id: "chq", width: 16, height: 16, patternUnits: "userSpaceOnUse" }, defs);
  E("rect", { width: 16, height: 16, fill: "#fff" }, pat); E("rect", { width: 8, height: 8, fill: "#111" }, pat); E("rect", { x: 8, y: 8, width: 8, height: 8, fill: "#111" }, pat);
  E("rect", { x: X1 - 24, y: 20, width: 24, height: 3 * 150 + 10, fill: "url(#chq)" }, s);
  E("line", { x1: x(1), x2: x(1), y1: 20, y2: 480, stroke: css("--line2"), "stroke-width": 2 }, s);
  T(s, x(1), H - 30, "100%", { "text-anchor": "middle", "font-size": 22 });
  E("line", { x1: x(.5), x2: x(.5), y1: 10, y2: 480, stroke: css("--muted"), "stroke-width": 2, "stroke-dasharray": "8 8" }, s);
  T(s, x(.5), H - 30, "coin flip · 50%", { "text-anchor": "middle", "font-size": 22 });
  const bars = lanes.map(([lab, r, color], k) => {
    const y = 30 + k * 150;
    E("rect", { x: X0, y, width: X1 - X0, height: 110, fill: css("--fill"), stroke: css("--line") }, s);
    T(s, X0 + 20, y + 36, lab.toUpperCase(), { "font-size": 20, "letter-spacing": 2, fill: css("--muted") });
    const bar = E("rect", { x: X0, y: y + 52, width: 0, height: 44, fill: color }, s);
    const num = T(s, X0 + 14, y + 85, "", { "font-size": 36, "font-weight": 700, class: "num", fill: css("--text") });
    return { bar, num, v: r.v };
  });
  const rate = .55;                                   // accuracy per second
  const frame = t => bars.forEach(b => { const v = Math.min(b.v, t * rate); b.bar.setAttribute("width", x(v) - X0); b.num.setAttribute("x", x(v) + 14); b.num.textContent = (100 * v).toFixed(1) + "%"; });
  if (PRINT) { frame(9); return; }
  const t0 = performance.now() + 700, gen = sl._gen;
  const loop = now => { const t = Math.max(0, (now - t0) / 1000); frame(t); if (t * rate < 1 && sl.classList.contains("active") && sl._gen === gen) requestAnimationFrame(loop); };
  frame(0); requestAnimationFrame(loop);
};

DRAW.trap = (box, sl) => {
  const t = D.trap, n = t.drivers.length, c = 30, L = 78, Tp = 70, s = svg(box, L + n * c + 30, Tp + n * c + 20);
  const g = E("g", {}, s);
  const col = v => {                                  // dark → blue for small shares, → white near 1
    const rgb = n => css(n).split(",").map(Number), a = rgb("--heat-lo"), b = rgb("--heat-mid"), w = rgb("--heat-hi");
    const mix = (p, q, u) => p.map((x, k) => Math.round(x + (q[k] - x) * u));
    const m = v < .25 ? mix(a, b, Math.sqrt(v / .25)) : mix(b, w, (v - .25) / .75);
    return `rgb(${m})`;
  };
  t.drivers.forEach((dname, i) => {
    E("rect", { x: L - 14, y: Tp + i * c + 2, width: 6, height: c - 4, fill: t.colors[i] }, g);
    E("rect", { x: L + i * c + 2, y: Tp - 14, width: c - 4, height: 6, fill: t.colors[i] }, g);
    T(g, L - 22, Tp + i * c + c / 2 + 6, dname, { "text-anchor": "end", "font-size": 16, class: "num" });
    T(g, L + i * c + c / 2, Tp - 24, dname, { "text-anchor": "start", "font-size": 16, class: "num", transform: `rotate(-60 ${L + i * c + c / 2} ${Tp - 24})` });
    t.matrix[i].forEach((v, j) => {
      const mate = i !== j && t.teams[i] === t.teams[j];
      E("rect", { x: L + j * c + 1, y: Tp + i * c + 1, width: c - 2, height: c - 2, fill: col(v || 0),
                  class: "cell fade " + (mate ? "mate" : i === j ? "diag" : "other"), style: `--del:${(i + j) * .018}s` }, g);
    });
  });
  // team blocks
  let i0 = 0;
  for (let i = 1; i <= n; i++) if (i === n || t.teams[i] !== t.teams[i0]) {
    E("rect", { x: L + i0 * c, y: Tp + i0 * c, width: (i - i0) * c, height: (i - i0) * c, fill: "none", stroke: css("--yellow"), "stroke-width": 2.5, class: "block" }, g);
    i0 = i;
  }
  kick(s);
  sl._step = k => s.classList.toggle("focus", k >= 1);
};

DRAW.pipeline = (box, sl) => {
  sl.querySelectorAll("[data-count]").forEach((el, i) => countUp(el, +el.dataset.count, fmtInt, 1100, 150 + i * 250));
  const d = D.duel, A = d.drivers[0], n = A.speed.length, W = 1728, H = 450, s = svg(box, W, H);
  const xs = d.x, ys = d.y, minx = Math.min(...xs), maxx = Math.max(...xs), miny = Math.min(...ys), maxy = Math.max(...ys);
  const sc = Math.min(560 / (maxx - minx), 380 / (maxy - miny)), cx = W / 2 - (maxx - minx) * sc / 2;
  const from = xs.map((v, i) => [cx + (v - minx) * sc, 400 - (ys[i] - miny) * sc]);
  const base = 410, xl = lin(0, n - 1, 150, W - 20), to = xs.map((_, i) => [xl(i), base]);
  const line = E("path", { fill: "none", stroke: css("--text"), "stroke-width": 4, "stroke-linejoin": "round" }, s);
  const sf = E("rect", { width: 6, height: 30, fill: css("--red") }, s);
  const traces = E("g", {}, s);
  const rows = [["SPEED", "speed", 0, 340], ["THROTTLE", "throttle", 0, 100], ["BRAKE", "brake", 0, 1], ["GEAR", "gear", 1, 8], ["RPM", "rpm", 4000, 13000]];
  rows.forEach(([lab, k, lo, hi], r) => {
    const top = 8 + r * 78, y = lin(lo, hi, top + 66, top + 6);
    T(traces, 0, top + 42, lab, { "font-size": 17, "letter-spacing": 2, fill: css("--dim"), class: "fade", style: `--del:${r * .15}s` });
    E("path", { d: path(A[k].map((v, i) => [xl(i), y(v)])), fill: "none", stroke: r === 2 ? css("--red") : r === 0 ? css("--drvA") : css("--text"),
                "stroke-width": 2.2, pathLength: 1, class: "draw", style: `--dur:1.6s;--del:${r * .18}s` }, traces);
  });
  const ticks = E("g", { class: "fade" }, traces);
  [0, 256, 512, 768, 1023].forEach(g => { const xx = xl(g / 1023 * (n - 1)); E("line", { x1: xx, x2: xx, y1: base, y2: base + 12, stroke: css("--muted") }, ticks);
    T(ticks, xx, base + 36, g === 1023 ? "1024" : String(g), { "text-anchor": "middle", "font-size": 18, class: "num" }); });
  T(ticks, W - 20, base - 12, `${(d.length_m / 1000).toFixed(3)} km → 1024 points`, { "text-anchor": "end", "font-size": 18, fill: css("--muted") });
  const frame = u => {
    const e = u < .5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2;
    const p = from.map((q, i) => [q[0] + (to[i][0] - q[0]) * e, q[1] + (to[i][1] - q[1]) * e]);
    line.setAttribute("d", path(p)); sf.setAttribute("x", p[0][0] - 3); sf.setAttribute("y", p[0][1] - 15);
  };
  if (PRINT) { frame(1); traces.classList.add("drawn"); return; }
  frame(0);
  const t0 = performance.now() + 1500, dur = 1700;
  const loop = now => { const u = Math.min(1, Math.max(0, (now - t0) / dur)); frame(u); if (u < 1) requestAnimationFrame(loop); else traces.classList.add("drawn"); };
  requestAnimationFrame(loop);
};

DRAW.pair = (box, sl) => {
  const [A, B] = D.duel.drivers, s = svg(box, 1728, 600), g = E("g", {}, s);
  const card = (dr, y, color) => {
    E("rect", { x: 0, y, width: 420, height: 170, fill: css("--panel"), stroke: css("--line") }, g);
    E("rect", { x: 0, y, width: 6, height: 170, fill: color }, g);
    T(g, 26, y + 40, `${dr.code} · lap ${D.duel.lap}`, { "font-size": 28, "font-weight": 700, fill: css("--text") });
    T(g, 26, y + 72, `Montréal 2023 · ${dr.lap_time.toFixed(3)} s`, { "font-size": 20, class: "num" });
    const x = lin(0, dr.speed.length - 1, 26, 394), yy = lin(0, 340, y + 158, y + 92);
    E("path", { d: path(dr.speed.map((v, i) => [x(i), yy(v)])), fill: "none", stroke: color, "stroke-width": 2 }, g);
  };
  card(A, 40, css("--drvA")); card(B, 330, css("--drvB"));
  // the model
  E("rect", { x: 560, y: 200, width: 300, height: 170, fill: css("--panel2"), stroke: css("--red"), "stroke-width": 2 }, g);
  T(g, 710, 270, "CNN", { "text-anchor": "middle", "font-size": 40, "font-weight": 700, fill: css("--text") });
  T(g, 710, 310, "never trained on Montréal", { "text-anchor": "middle", "font-size": 19 });
  T(g, 710, 340, "one score s per lap", { "text-anchor": "middle", "font-size": 19 });
  const arrow = (x1, y1, x2, y2, del) => E("path", { d: `M${x1},${y1}L${x2},${y2}`, stroke: css("--muted"), "stroke-width": 2.5, fill: "none", "marker-end": "url(#ah)", pathLength: 1, class: "draw", style: `--dur:.6s;--del:${del}s` }, g);
  const defs = E("defs", {}, s), m = E("marker", { id: "ah", viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto" }, defs);
  E("path", { d: "M0,0L10,5L0,10Z", fill: css("--muted") }, m);
  arrow(430, 125, 552, 255, .2); arrow(430, 415, 552, 320, .3); arrow(870, 285, 990, 285, .8);
  // the number line of s
  const lo = -34, hi = 34, x = lin(lo, hi, 1010, 1700), y0 = 285;
  E("line", { x1: x(lo), x2: x(hi), y1: y0, y2: y0, stroke: css("--line2"), "stroke-width": 3 }, g);
  E("line", { x1: x(0), x2: x(0), y1: y0 - 30, y2: y0 + 30, stroke: css("--text"), "stroke-width": 2 }, g);
  T(g, x(0), y0 + 62, "0", { "text-anchor": "middle", "font-size": 22, class: "num" });
  T(g, x(hi), y0 + 104, `says ${A.code} →`, { "text-anchor": "end", "font-size": 22, fill: css("--drvA") });
  T(g, x(lo), y0 + 104, `← says ${B.code}`, { "text-anchor": "start", "font-size": 22, fill: css("--drvB") });
  [[A, css("--drvA"), -1], [B, css("--drvB"), 1]].forEach(([dr, color, side], k) => {
    const gg = E("g", { class: "pop", style: `--del:${1.2 + k * .35}s` }, g);
    E("circle", { cx: x(dr.s), cy: y0, r: 15, fill: color, stroke: css("--bg"), "stroke-width": 2 }, gg);
    T(gg, x(dr.s), y0 + side * 46 + (side < 0 ? 0 : 14), `s(${dr.code} lap) = ${dr.s > 0 ? "+" : ""}${dr.s.toFixed(1)}`, { "text-anchor": "middle", "font-size": 24, fill: css("--text"), class: "num" });
  });
  // the pair comparison bracket, shown at step 2
  const br = E("g", { class: "pairbr" }, g);
  E("path", { d: `M${x(B.s)},${y0 - 95}L${x(B.s)},${y0 - 110}L${x(A.s)},${y0 - 110}L${x(A.s)},${y0 - 95}`, stroke: css("--green"), "stroke-width": 3, fill: "none" }, br);
  T(br, (x(A.s) + x(B.s)) / 2, y0 - 124, `${A.code} lap > ${B.code} lap  ✓`, { "text-anchor": "middle", "font-size": 24, fill: css("--green"), "font-weight": 700 });
  kick(s);
  sl._step = k => br.style.opacity = k >= 2 ? 1 : 0;
};

DRAW.folds = (box, sl) => {
  const F = D.meta.folds, all = F.flat().sort((a, b) => a.localeCompare(b));
  box.innerHTML = ""; const grid = document.createElement("div"); grid.className = "fold-grid"; box.appendChild(grid);
  const chips = Object.fromEntries(all.map(c => { const e = document.createElement("div"); e.className = "fchip"; e.textContent = c; grid.appendChild(e); return [c, e]; }));
  const lab = sl.querySelector(".fold-lab"), dots = [...sl.querySelectorAll(".fold-dots i")];
  let f = -1;
  const show = () => {
    f = (f + 1) % F.length;
    all.forEach(c => chips[c].classList.toggle("test", F[f].includes(c)));
    lab.textContent = `FOLD ${f + 1} / ${F.length}`; dots.forEach((d, i) => d.classList.toggle("on", i === f));
  };
  show(); if (!PRINT) every(sl, 1900, show);
};

DRAW.pace = (box, sl) => {
  const P = D.pace, W = 1100, H = 640, s = svg(box, W, H), g = E("g", {}, s);
  const gmax = Math.max(...P.map(p => p.gap)) * 1.05, x = lin(0, gmax, 90, W - 20), y = lin(.3, 1, H - 90, 20);
  gridY(g, y, 90, W - 20, [.3, .4, .5, .6, .7, .8, .9, 1], v => v.toFixed(1));
  axisX(g, x, H - 90, [0, .2, .4, .6, .8, 1.0, 1.2].filter(v => v <= gmax), v => v.toFixed(1), "teammates' pace gap  (s per lap)");
  E("line", { x1: 90, x2: W - 20, y1: y(.5), y2: y(.5), stroke: css("--muted"), "stroke-dasharray": "6 6" }, g);
  T(g, W - 24, y(.5) - 10, "chance", { "text-anchor": "end", "font-size": 18 });
  const m1 = E("g", { class: "m1dots" }, g);
  P.forEach((p, i) => {
    E("circle", { cx: x(p.gap), cy: y(p.c0), r: 7.5, fill: css("--base"), opacity: .85, class: "pop", style: `--del:${i * .012}s` }, g);
    const c = E("circle", { cx: x(p.gap), cy: y(p.c0), r: 7.5, fill: css("--modern"), class: "m1" }, m1);
    c.style.setProperty("--dy", `${y(p.m1) - y(p.c0)}px`); c.style.transitionDelay = `${i * .01}s`;
  });
  kick(s);
  sl._step = k => m1.classList.toggle("up", k >= 1);
};

DRAW.ladder = (box, sl) => {
  const L = D.ladder, best = L[0];
  countUp(sl.querySelector(".hero-num"), best.v * 100, v => v.toFixed(1) + "%", 1600, 300);
  sl.querySelector(".hero-pairs").textContent = pct(best.pairs);
  sl.querySelector(".hero-meta").textContent = `${best.label} · ${fmtInt(best.laps)} race laps · ${best.ps} pair-seasons · ${best.seeds} seed${best.seeds > 1 ? "s" : ""}`;
  box.innerHTML = "";
  const head = document.createElement("div"); head.className = "tw-row tw-head";
  head.innerHTML = "<span>POS</span><span></span><span>MODEL</span><span>SINGLE LAP · 95% CI</span><span style='text-align:right'>ACC</span><span>TIER</span><span>PAIRS</span><span>F1</span>";
  box.appendChild(head);
  const x = v => ((v - .45) / (1 - .45) * 96 + 2).toFixed(2) + "%";
  L.forEach((r, i) => {
    const e = document.createElement("div"); e.className = "tw-row" + (r.tier === 1 ? " best" : "") + (i && r.tier !== L[i - 1].tier ? " gap" : ""); e.style.setProperty("--del", `${.15 + i * .07}s`);
    const color = { cl: "var(--classical)", mo: "var(--modern)", base: "var(--base)" }[r.fam];
    e.innerHTML = `<span class="mono">${i + 1}</span><span class="stripe" style="background:${color}"></span><span>${r.label}</span>
      <span class="bar"><i class="ci" style="left:${x(r.lo)};width:calc(${x(r.hi)} - ${x(r.lo)})"></i><i class="pt" style="left:${x(r.v)};background:${color}"></i></span><b class="mono val">${r.v.toFixed(3)}</b>
      <span class="mono tier t${Math.min(r.tier, 4)}">${r.tier}</span><span class="mono">${r.pairs.toFixed(3)}</span><span class="mono">${r.f1.toFixed(3)}</span>`;
    box.appendChild(e);
  });
  kick(box);
};

/* ---------- reusable charts ---------- */
function lineChart(box, { xs, xlab, lines, ylo, yhi, yfmt = v => (100 * v).toFixed(0) + "%", W = 1100, H = 600, chance = .5, xlabel = "" }) {
  const s = svg(box, W, H), g = E("g", {}, s), L = 90, R = W - 280, x = lin(0, xs.length - 1, L, R), y = lin(ylo, yhi, H - 80, 20);
  const yt = []; for (let v = Math.ceil(ylo * 20) / 20; v <= yhi + 1e-9; v += .05) yt.push(+v.toFixed(2));
  gridY(g, y, L, R, yt.filter((_, i) => i % 2 === 0), yfmt);
  axisX(g, x, H - 80, xs.map((_, i) => i), i => xlab[i], xlabel);
  if (chance >= ylo) { E("line", { x1: L, x2: R, y1: y(chance), y2: y(chance), stroke: css("--muted"), "stroke-dasharray": "6 6" }, g); T(g, R, y(chance) - 10, "chance", { "text-anchor": "end", "font-size": 18 }); }
  lines.forEach((ln, k) => {
    const pts = ln.pts.map((p, i) => [x(i), y(p.v)]), del = .2 + k * .25;
    if (ln.pts[0].lo != null) E("path", { d: path(ln.pts.map((p, i) => [x(i), y(p.hi)])) + "L" + ln.pts.map((p, i) => [x(i), y(p.lo)]).reverse().map(q => q.join(",")).join("L") + "Z",
      fill: ln.color, "fill-opacity": .16, class: "fade", style: `--del:${del + .8}s` }, g);
    E("path", { d: path(pts), fill: "none", stroke: ln.color, "stroke-width": ln.w || 4, pathLength: 1, class: "draw", style: `--dur:1.4s;--del:${del}s` }, g);
    pts.forEach((q, i) => E("circle", { cx: q[0], cy: q[1], r: 6, fill: ln.color, class: "pop", style: `--del:${del + .1 * i}s` }, g));
    const last = pts[pts.length - 1];
    T(g, last[0] + 16, last[1] + 7 + (ln.dy || 0), ln.name + "  " + yfmt(ln.pts[ln.pts.length - 1].v), { "font-size": 20, fill: ln.color, class: "fade", style: `--del:${del + 1.2}s`, "font-weight": 600 });
  });
  kick(s); return s;
}

DRAW.laps = (box, sl) => {
  const Lp = D.laps, ns = Lp.GRU.map(p => p.n);
  lineChart(box, { xs: ns, xlab: ns.map(String), ylo: .85, yhi: 1, W: 1180, H: 640, chance: 0, xlabel: "laps in a row from one race, pooled into one decision", lines: [
    { name: "GRU", color: css("--purple"), pts: Lp.GRU, dy: -8 }, { name: "CNN", color: css("--modern"), pts: Lp.CNN, dy: 18 },
    { name: "Log. regression", color: css("--classical"), pts: Lp["C1-LR"] }] });
};

DRAW.controls = (box, sl) => {
  const C = D.controls, W = 1728, H = 660, s = svg(box, W, H), g = E("g", {}, s);
  const L = 560, R = W - 260, x = lin(.45, 1, L, R), rowH = 40;
  let yy = 30, prev = null;
  axisX(g, x, H - 70, [.5, .6, .7, .8, .9, 1], v => (100 * v).toFixed(0) + "%");
  E("line", { x1: x(.5), x2: x(.5), y1: 10, y2: H - 70, stroke: css("--muted"), "stroke-dasharray": "6 6" }, g);
  T(g, x(.5) + 8, H - 84, "chance", { "font-size": 18 });
  T(g, R + 30, 22, "LOG. REG.", { "font-size": 16, "letter-spacing": 2, fill: css("--classical") });
  T(g, R + 150, 22, "CNN", { "font-size": 16, "letter-spacing": 2, fill: css("--modern") });
  C.forEach((r, i) => {
    if (r.group !== prev) { yy += 12; T(g, 0, yy + 8, r.group.toUpperCase(), { "font-size": 16, "letter-spacing": 2, fill: css("--red") }); yy += 28; prev = r.group; }
    const del = .15 + i * .12, row = E("g", { class: "fade", style: `--del:${del}s` }, g);
    T(row, 24, yy + 8, r.label, { "font-size": 23, fill: css("--text") });
    E("line", { x1: L, x2: R, y1: yy, y2: yy, stroke: css("--line") }, row);
    const dot = (v, lo, hi, color, dy) => { if (v == null) return; E("line", { x1: x(lo), x2: x(hi), y1: yy + dy, y2: yy + dy, stroke: color, "stroke-width": 3 }, row);
      E("circle", { cx: x(v), cy: yy + dy, r: 9, fill: color, stroke: css("--bg"), "stroke-width": 1.5 }, row); };
    dot(r.c, r.c_lo, r.c_hi, r.base ? css("--base") : css("--classical"), -7); dot(r.m, r.m_lo, r.m_hi, css("--modern"), 7);
    T(row, R + 30, yy + 8, (100 * r.c).toFixed(1), { "font-size": 21, class: "num", fill: r.base ? css("--base") : css("--classical") });
    T(row, R + 150, yy + 8, r.m == null ? "n/a" : (100 * r.m).toFixed(1), { "font-size": 21, class: "num", fill: r.m == null ? css("--dim") : css("--modern") });
    yy += rowH;
  });
  kick(s);
};

function hbars(box, rows, { W = 1728, H = 640, L = 640, lo = .4, color = () => css("--modern"), del0 = .2 }) {
  const s = svg(box, W, H), g = E("g", {}, s), R = W - 150, x = lin(lo, 1, L, R), rh = Math.min(70, (H - 90) / rows.length);
  axisX(g, x, H - 70, [.4, .5, .6, .7, .8, .9, 1].filter(v => v >= lo), v => (100 * v).toFixed(0) + "%");
  E("line", { x1: x(.5), x2: x(.5), y1: 0, y2: H - 70, stroke: css("--muted"), "stroke-dasharray": "6 6" }, g);
  rows.forEach((r, i) => {
    const y = 10 + i * rh, del = del0 + i * .15, c = color(r);
    T(g, L - 20, y + rh / 2 + 8, r.label, { "text-anchor": "end", "font-size": 24, fill: css("--text") });
    E("rect", { x: L, y: y + 8, width: x(r.v) - L, height: rh - 22, fill: c, class: "growx", style: `--del:${del}s` }, g);
    if (r.lo != null) E("line", { x1: x(r.lo), x2: x(r.hi), y1: y + rh / 2 - 3, y2: y + rh / 2 - 3, stroke: css("--bg"), "stroke-width": 3, "stroke-opacity": .6, class: "fade", style: `--del:${del + .8}s` }, g);
    T(g, x(r.v) + 14, y + rh / 2 + 6, (100 * r.v).toFixed(1) + "%", { "font-size": 24, "font-weight": 700, class: "num fade", fill: css("--text"), style: `--del:${del + .6}s` });
  });
  kick(s); return s;
}

DRAW.carriers = (box, sl) => {
  const C = [...D.carriers].sort((a, b) => a.v - b.v);
  hbars(box, C, { color: r => r.kind === "artefact" ? css("--base") : r.label.startsWith("Gear") ? css("--yellow") : css("--modern") });
};

DRAW.e18 = (box, sl) => {
  const lab = { "same teammate (control)": "Same teammate (control)", "moved team": "Driver moved to a new team", "new teammate, same team": "New teammate, same car" };
  const rows = [...D.e18].sort((a, b) => b.v - a.v).map(r => ({ label: `${lab[r.group]} · ${r.n}`, v: r.v, g: r.group }));
  hbars(box, rows, { H: 420, L: 620, color: r => r.g.startsWith("same") ? css("--green") : r.g.startsWith("moved") ? css("--yellow") : css("--red") });
};

DRAW.negatives = (box, sl) => {
  box.innerHTML = ""; const list = document.createElement("div"); list.className = "neg-list"; box.appendChild(list);
  D.extras.negatives.forEach((n, i) => { const e = document.createElement("div"); e.className = "neg"; e.style.setProperty("--del", `${.1 + i * .12}s`);
    e.innerHTML = `<span class="nx">✕</span><span class="nw">${n.what}</span><span class="nl mono">${n.line}</span>`; list.appendChild(e); });
  kick(box);
};

DRAW.seat = (box, sl) => {
  const P = D.seat, W = 1100, H = 600, s = svg(box, W, H), g = E("g", {}, s), L = 300, R = W - 40, x = lin(.4, 1, L, R), rh = 62;
  axisX(g, x, H - 60, [.4, .5, .6, .7, .8, .9, 1], v => (100 * v).toFixed(0) + "%");
  E("line", { x1: x(.5), x2: x(.5), y1: 0, y2: H - 60, stroke: css("--muted"), "stroke-dasharray": "6 6" }, g);
  P.forEach((r, i) => {
    const y = 30 + i * rh, del = .2 + i * .15;
    E("rect", { x: 0, y: y - 18, width: 6, height: 36, fill: r.color }, g);
    T(g, 20, y + 8, `${r.label} · ${r.team} ${r.year}`, { "font-size": 22, fill: css("--text") });
    E("line", { x1: x(r.placebo), x2: x(r.real), y1: y, y2: y, stroke: css("--line2"), "stroke-width": 4, class: "draw", pathLength: 1, style: `--dur:.7s;--del:${del + .3}s` }, g);
    E("circle", { cx: x(r.placebo), cy: y, r: 11, fill: css("--base"), class: "pop", style: `--del:${del}s` }, g);
    E("circle", { cx: x(r.real), cy: y, r: 11, fill: css("--green"), class: "pop", style: `--del:${del + .9}s` }, g);
  });
  kick(s);
  const mean = k => P.reduce((a, r) => a + r[k], 0) / P.length;
  sl.querySelector(".seat-real").textContent = pct(mean("real")); sl.querySelector(".seat-plac").textContent = pct(mean("placebo"));
};

DRAW.attention = (box, sl) => {
  const d = D.duel, A = D.attention, W = 1728, H = 640, s = svg(box, W, H), g = E("g", {}, s);
  const xs = d.x, ys = d.y, minx = Math.min(...xs), maxx = Math.max(...xs), miny = Math.min(...ys), maxy = Math.max(...ys);
  const sc = Math.min(600 / (maxx - minx), 560 / (maxy - miny)), px = v => 200 + (v - minx) * sc, py = v => 600 - (v - miny) * sc;
  const pts = xs.map((v, i) => [px(v), py(ys[i])]);
  E("path", { d: path(pts) + "Z", fill: "none", stroke: css("--line2"), "stroke-width": 16, "stroke-linejoin": "round" }, g);
  E("path", { d: path(pts) + "Z", fill: "none", stroke: css("--text"), "stroke-width": 2.5, opacity: .6 }, g);
  const smax = Math.max(...A.zones.map(z => z.share)), fact = A.facts[0];
  A.zones.forEach((z, i) => {
    const p = pts[z.at], hot = fact && fact.zone === z.idx, del = .3 + i * .18;
    E("circle", { cx: p[0], cy: p[1], r: 12 + 26 * z.share / smax, fill: hot ? css("--yellow") : css("--red"), opacity: .35, class: "pop", style: `--del:${del}s` }, g);
    E("circle", { cx: p[0], cy: p[1], r: 9, fill: css("--text"), class: "pop", style: `--del:${del}s` }, g);
    T(g, p[0] + 22 + 26 * z.share / smax, p[1] + 8, `T${z.corner}`, { "font-size": 22, "font-weight": 700, fill: hot ? css("--yellow") : css("--text"), class: "fade", style: `--del:${del + .2}s` });
  });
  // bars: share of the attribution per braking zone
  const bx = 900, bw = 700, by = 40, bh = 58, bmax = Math.max(smax, .25);
  T(g, bx, by - 8, "SHARE OF THE CNN'S ATTRIBUTION · LEC vs SAI, MONTRÉAL 2023", { "font-size": 16, "letter-spacing": 2 });
  [...A.zones].sort((a, b) => b.share - a.share).forEach((z, i) => {
    const y = by + 20 + i * bh, hot = fact && fact.zone === z.idx;
    T(g, bx, y + 30, `T${z.corner}`, { "font-size": 24, "font-weight": 700, fill: hot ? css("--yellow") : css("--text") });
    const r = E("rect", { x: bx + 70, y: y + 8, width: bw * z.share / bmax, height: 32, fill: hot ? css("--yellow") : css("--red"), class: "growx", style: `--del:${.4 + i * .1}s` }, g);
    T(g, bx + 80 + bw * z.share / bmax, y + 32, pct(z.share), { "font-size": 20, class: "num", fill: css("--text") });
  });
  if (A.outside != null) {
    const y = by + 20 + A.zones.length * bh;
    T(g, bx, y + 30, "rest", { "font-size": 22, fill: css("--muted") });
    E("rect", { x: bx + 70, y: y + 8, width: bw * A.outside / bmax, height: 32, fill: css("--base"), class: "growx", style: `--del:1.1s` }, g);
    T(g, bx + 80 + bw * A.outside / bmax, y + 32, pct(A.outside) + "  everything outside the braking zones", { "font-size": 20, class: "num", fill: css("--muted") });
  }
  kick(s);
  if (fact) sl.querySelector(".att-fact").textContent = `T${fact.corner}: ${fact.text}`;
};

DRAW.portability = (box, sl) => {
  const P = D.portability, W = 1728, H = 640, s = svg(box, W, H), g = E("g", {}, s), L = 600, R = W - 200, x = lin(0, 1, L, R), rh = 125;
  axisX(g, x, H - 110, [0, .25, .5, .75, 1], v => (100 * v).toFixed(0) + "%", "share of the same-pair, same-season accuracy that survives (above chance)");
  P.forEach((r, i) => {
    const y = 40 + i * rh, del = .2 + i * .35;
    T(g, 0, y + 14, r.rung.replace(/\s*\(.*\)/, ""), { "font-size": 27, "font-weight": 700, fill: css("--text") });
    T(g, 0, y + 48, `${r.model === "M1" ? "CNN" : "log. regression"} · ${r.pairs} pairs · ${r.score.toFixed(3)} of ${r.bound.toFixed(3)}`, { "font-size": 19 });
    E("rect", { x: L, y: y - 6, width: R - L, height: 50, fill: css("--fill"), stroke: css("--line") }, g);
    E("rect", { x: L, y: y - 6, width: x(r.share) - L, height: 50, fill: i < 2 ? css("--green") : css("--yellow"), class: "growx", style: `--del:${del}s` }, g);
    E("line", { x1: x(r.lo), x2: x(r.hi), y1: y + 19, y2: y + 19, stroke: css("--bg"), "stroke-width": 3, opacity: .7, class: "fade", style: `--del:${del + .8}s` }, g);
    T(g, x(r.share) + 14, y + 32, pct(r.share, 0), { "font-size": 34, "font-weight": 700, class: "num fade", fill: css("--text"), style: `--del:${del + .6}s` });
    if (r.tc != null) {
      E("circle", { cx: x(r.tc), cy: y + 62, r: 9, fill: "none", stroke: css("--purple"), "stroke-width": 3, class: "pop", style: `--del:${del + 1.2}s` }, g);
      T(g, x(r.tc) + 16, y + 69, `team-centred input: ${pct(r.tc, 0)}`, { "font-size": 19, fill: css("--purple"), class: "fade", style: `--del:${del + 1.3}s` });
    }
  });
  kick(s);
};

DRAW.follow = (box, sl) => {
  const F = D.follow, W = 1728, H = 600, s = svg(box, W, H), g = E("g", {}, s);
  const A = [...F.first].sort((a, b) => a.dist - b.dist || a.season - b.season), L = 330, R = 1050, x = lin(.35, 1, L, R), rh = (H - 120) / A.length;
  axisX(g, x, H - 70, [.4, .5, .6, .7, .8, .9, 1], v => (100 * v).toFixed(0) + "%");
  E("line", { x1: x(.5), x2: x(.5), y1: 0, y2: H - 70, stroke: css("--muted"), "stroke-dasharray": "6 6" }, g);
  A.forEach((r, i) => {
    const y = 50 + i * rh, del = .15 + i * .08;
    T(g, L - 20, y + 7, `${r.pair.replace("/", "–")} ${r.season} · d${r.dist}`, { "text-anchor": "end", "font-size": 19, fill: css("--text2") });
    E("line", { x1: L, x2: R, y1: y, y2: y, stroke: css("--line") }, g);
    if (r.t1 != null) E("line", { x1: x(r.t1), x2: x(r.t1), y1: y - 13, y2: y + 13, stroke: css("--text"), "stroke-width": 3, class: "fade", style: `--del:${del + .6}s` }, g);
    E("circle", { cx: x(r.acc), cy: y, r: 9, fill: r.t1 == null ? css("--dim") : css("--modern"), class: "pop", style: `--del:${del}s` }, g);
  });
  T(g, L, H - 6, "● CNN on a pairing it never saw     | the same pair's own accuracy (T1)", { "font-size": 17 });
  // 2026 slopegraph
  const X0 = 1250, X1 = 1560, y2 = lin(.45, 1, H - 80, 40);
  T(g, X0, H - 40, "2025", { "text-anchor": "middle", "font-size": 20, class: "num" }); T(g, X1, H - 40, "2026", { "text-anchor": "middle", "font-size": 20, class: "num" });
  T(g, 0, 14, "FIRST-TIME PAIRINGS · CNN", { "font-size": 16, "letter-spacing": 2, fill: css("--red") });
  T(g, X0 - 20, 14, "2026 CARS · CONTINUING PAIRS", { "font-size": 16, "letter-spacing": 2, fill: css("--red") });
  const lab = [...F.reset].sort((a, b) => b.acc - a.acc); let lastY = -1e9;
  lab.forEach((r, i) => {
    const del = .8 + i * .1;
    E("line", { x1: X0, x2: X1, y1: y2(r.t1), y2: y2(r.acc), stroke: css("--modern"), "stroke-width": 3, pathLength: 1, class: "draw", style: `--dur:.9s;--del:${del}s` }, g);
    E("circle", { cx: X0, cy: y2(r.t1), r: 6, fill: css("--text") }, g); E("circle", { cx: X1, cy: y2(r.acc), r: 7, fill: css("--modern"), class: "pop", style: `--del:${del + .8}s` }, g);
    const ly = Math.max(y2(r.acc) + 6, lastY + 22); lastY = ly;
    T(g, X1 + 16, ly, r.pair.replace("/", "–"), { "font-size": 18, fill: css("--text2"), class: "fade", style: `--del:${del + .9}s` });
  });
  kick(s);
};

DRAW.rain = (box, sl) => {
  const Rn = D.rain, W = 1728, H = 560, s = svg(box, W, H), g = E("g", {}, s), L = 560, R = W - 160, x = lin(.7, 1, L, R), rh = 92;
  axisX(g, x, H - 60, [.7, .75, .8, .85, .9, .95, 1], v => (100 * v).toFixed(0) + "%");
  T(g, R, 16, "○ dry races   ● wet races", { "text-anchor": "end", "font-size": 20 });
  Rn.forEach((r, i) => {
    const y = 60 + i * rh, del = .2 + i * .25, cnn = r.label.startsWith("CNN");
    T(g, 0, y + 8, r.label, { "font-size": 25, fill: css("--text"), "font-weight": 600 });
    T(g, 0, y + 36, r.seeds > 1 ? `mean of ${r.seeds} seeds` : "one seed", { "font-size": 17 });
    E("line", { x1: L, x2: R, y1: y, y2: y, stroke: css("--line") }, g);
    if (r.dry != null) {
      E("line", { x1: x(r.dry), x2: x(r.wet), y1: y, y2: y, stroke: css("--line2"), "stroke-width": 5, pathLength: 1, class: "draw", style: `--dur:.8s;--del:${del + .3}s` }, g);
      E("circle", { cx: x(r.dry), cy: y, r: 12, fill: css("--bg"), stroke: cnn ? css("--modern") : css("--classical"), "stroke-width": 3, class: "pop", style: `--del:${del}s` }, g);
    }
    E("circle", { cx: x(r.wet), cy: y, r: 12, fill: cnn ? css("--modern") : css("--classical"), class: "pop", style: `--del:${del + .9}s` }, g);
    T(g, x(r.wet) + (r.dry != null && r.dry < r.wet ? 22 : -22), y - 18, (100 * r.wet).toFixed(1), { "text-anchor": r.dry != null && r.dry < r.wet ? "start" : "end", "font-size": 21, class: "num fade", fill: css("--text"), style: `--del:${del + 1}s` });
  });
  kick(s);
};

DRAW.seasons = (box, sl) => {
  const Sx = D.seasons, W = 1180, H = 620, s = svg(box, W, H), g = E("g", {}, s), L = 90, R = W - 190;
  const x = lin(0, Sx.length - 1, L, R), y = lin(.7, 1, H - 80, 20);
  gridY(g, y, L, R, [.7, .8, .9, 1], v => (100 * v).toFixed(0) + "%");
  axisX(g, x, H - 80, Sx.map((_, i) => i), i => String(Sx[i].year));
  const i26 = Sx.findIndex(r => r.year === 2026);
  if (i26 >= 0) { E("rect", { x: x(i26) - 50, y: 10, width: 100, height: H - 90, fill: "rgba(255,214,10,.08)", stroke: css("--yellow"), "stroke-dasharray": "5 5" }, g);
    T(g, x(i26), 34, "NEW CARS", { "text-anchor": "middle", "font-size": 16, "letter-spacing": 2, fill: css("--yellow") }); }
  [["lr", css("--classical"), "Log. regression"], ["m1", css("--modern"), "CNN"]].forEach(([k, color, name], j) => {
    const pts = Sx.map((r, i) => [x(i), y(r[k])]), del = .2 + j * .5;
    if (k === "m1") Sx.forEach((r, i) => E("line", { x1: x(i), x2: x(i), y1: y(r.m1 - 1.96 * r.m1_se), y2: y(r.m1 + 1.96 * r.m1_se), stroke: color, "stroke-width": 3, "stroke-opacity": .5, class: "fade", style: `--del:${del + 1}s` }, g));
    E("path", { d: path(pts), fill: "none", stroke: color, "stroke-width": 4, pathLength: 1, class: "draw", style: `--dur:1.6s;--del:${del}s` }, g);
    pts.forEach((q, i) => E("circle", { cx: q[0], cy: q[1], r: 7, fill: color, class: "pop", style: `--del:${del + .12 * i}s` }, g));
    T(g, pts[pts.length - 1][0] + 18, pts[pts.length - 1][1] + 7, name, { "font-size": 22, fill: color, "font-weight": 600, class: "fade", style: `--del:${del + 1.4}s` });
  });
  kick(s);
};

DRAW.cost = (box, sl) => {
  const C = D.cost.filter(c => c.minutes != null && c.model.startsWith("M")), W = 1250, H = 640, s = svg(box, W, H), g = E("g", {}, s), L = 100, R = W - 60;
  const lx = v => Math.log10(v), x = lin(lx(30), lx(600), L, R), y = lin(.89, .95, H - 90, 20);
  gridY(g, y, L, R, [.89, .90, .91, .92, .93, .94, .95], v => (100 * v).toFixed(0) + "%");
  axisX(g, v => x(lx(v)), H - 90, [30, 60, 120, 240, 480], v => v + " min", "training time for all 5 folds (log scale)");
  const short = { "M1": "1D CNN", "M7-GRU": "GRU", "M7-LSTM, no stem": "LSTM, every point", "M7-LSTM, stride-4 stem": "LSTM, stride-4 stem",
    "M2: patch Transformer, every lap": "Transformer", "M2: patch Transformer, <= 25 laps": "Transformer, capped", "M1b": "InceptionTime-lite", "M4": "pretrained" };
  const nameOf = m => { for (const k of Object.keys(short).sort((a, b) => b.length - a.length)) if (m.startsWith(k)) return short[k]; return m; };
  C.forEach((c0, i) => {
    let c = c0;
    if (c.model.startsWith("M7-GRU")) c = { ...c, acc: lad("Bidirectional GRU").v };   // E24 quotes seed 0; the ladder's 3-seed mean
    const cx = x(lx(c.minutes)), cy = y(c.acc), cnn = c.model.startsWith("M1:"), nm = nameOf(c.model);
    E("circle", { cx, cy, r: cnn ? 18 : 12, fill: cnn ? css("--purple") : css("--modern"), stroke: css("--bg"), "stroke-width": 2, class: "pop", style: `--del:${.2 + i * .1}s` }, g);
    const place = { "LSTM, stride-4 stem": [0, -16], "GRU": [0, -6], "InceptionTime-lite": [1, -14], "Transformer": [1, 7], "pretrained": [1, -14] }[nm];
    const left = place ? place[0] === 1 : cx > R - 260, up = place ? place[1] : 7;
    T(g, cx + (left ? -22 : 24), cy + up, nm + "  " + (100 * c.acc).toFixed(1), { "text-anchor": left ? "end" : "start", "font-size": cnn ? 26 : 20,
      fill: cnn ? css("--text") : "#ccc", "font-weight": cnn ? 700 : 400, class: "fade", style: `--del:${.4 + i * .1}s` });
  });
  kick(s);
};

DRAW.curves = (box, sl) => {
  const Cv = D.curves, col = [css("--classical"), "#8fc3ff", css("--modern"), css("--base"), css("--yellow")];
  const nm = ["C2 · 12 numbers", "C2 + corners", "CNN from scratch", "Pretrained, frozen", "Pretrained + tuned"];
  lineChart(box, { xs: Cv.ks, xlab: Cv.ks.map(k => k === "all" ? "all" : k), ylo: .55, yhi: 1, W: 1300, xlabel: "training laps per driver and pair-season",
    lines: Cv.lines.map((l, i) => ({ name: nm[i] || l.model, color: col[i], pts: l.pts.map(p => ({ v: p[0], lo: p[1], hi: p[2] })), dy: [14, -10, -12, 0, 14][i], w: i === 2 ? 5 : 3.5 })) });
};

DRAW.score = (box, sl) => {
  box.innerHTML = ""; const grid = document.createElement("div"); grid.className = "score-grid"; box.appendChild(grid);
  const color = { met: "var(--green)", partly: "var(--yellow)", "not met": "var(--red)", "as expected": "var(--muted)" };
  D.scorecard.forEach((h, i) => {
    const e = document.createElement("div"); e.className = "score-card"; e.style.setProperty("--del", `${.1 + i * .08}s`);
    e.innerHTML = `<span class="sid mono">${h.id}</span><span class="sclaim">${h.claim}</span><span class="sv" style="color:${color[h.verdict] || "var(--muted)"};border-color:${color[h.verdict] || "var(--line2)"}">${h.verdict}</span>`;
    grid.appendChild(e);
  });
  kick(box);
  const c = k => D.scorecard.filter(h => h.verdict === k).length;
  sl.querySelector(".score-sum").textContent = `${c("met")} met · ${c("partly")} partly · ${c("not met")} not met · ${c("as expected")} failed as expected`;
};

DRAW.metrics = (box, sl) => {
  const L = D.ladder, W = 860, H = 620, s = svg(box, W, H), g = E("g", {}, s), x = lin(.45, 1, 90, W - 30), y = lin(.45, 1, H - 80, 64);
  gridY(g, y, 90, W - 30, [.5, .6, .7, .8, .9, 1], v => (100 * v).toFixed(0) + "%");
  axisX(g, x, H - 80, [.5, .6, .7, .8, .9, 1], v => (100 * v).toFixed(0) + "%", "single-lap (balanced) accuracy");
  T(g, 24, 26, "macro-F1", { "font-size": 20 });
  E("line", { x1: x(.45), y1: y(.45), x2: x(1), y2: y(1), stroke: css("--muted"), "stroke-dasharray": "6 6" }, g);
  L.forEach((r, i) => E("circle", { cx: x(r.v), cy: y(r.f1), r: 10, fill: { cl: css("--classical"), mo: css("--modern"), base: css("--base") }[r.fam], stroke: css("--bg"), class: "pop", style: `--del:${.2 + i * .06}s` }, g));
  const c0 = L.find(r => r.fam === "base");
  T(g, x(c0.v) + 18, y(c0.f1) + 8, "lap time only", { "font-size": 20, fill: css("--text") });
  kick(s);
};

DRAW.cnn = (box, sl) => {
  // backup: what one output of the CNN sees, a window sliding along the lap (receptive field ~350 m)
  const A = D.duel.drivers[0], n = A.speed.length, W = 1728, H = 460, s = svg(box, W, H), x = lin(0, n - 1, 40, W - 40), y = lin(0, 340, 300, 30);
  E("path", { d: path(A.speed.map((v, i) => [x(i), y(v)])), fill: "none", stroke: css("--drvA"), "stroke-width": 3 }, s);
  const win = Math.round(350 / D.duel.length_m * n), r = E("rect", { y: 20, height: 290, width: x(win) - x(0), fill: "rgba(225,6,0,.18)", stroke: css("--red"), "stroke-width": 2 }, s);
  const out = E("circle", { cy: 400, r: 14, fill: css("--red") }, s), ln = E("line", { y1: 310, y2: 386, stroke: css("--red"), "stroke-width": 2 }, s);
  T(s, 40, 446, `one output of the last convolution sees ≈ 350 m of the ${(D.duel.length_m / 1000).toFixed(1)} km lap; the head averages all of them`, { "font-size": 22 });
  let i = 0; const step = () => { const xx = x(i); r.setAttribute("x", xx); out.setAttribute("cx", xx + (x(win) - x(0)) / 2); ln.setAttribute("x1", xx + (x(win) - x(0)) / 2); ln.setAttribute("x2", xx + (x(win) - x(0)) / 2); i = (i + 1) % (n - win); };
  step(); if (!PRINT) every(sl, 40, step);
};

/* ---------- the research questions, one click each (Q1-Q9 of research_questions.pdf, 8 Oct + 14 Oct) ---------- */
const P1 = v => (100 * v).toFixed(1) + "%";
const PT = v => (v >= 0 ? "+" : "−") + Math.abs(100 * v).toFixed(1);       // a difference, in points
const ciT = r => `[${(100 * r.lo).toFixed(1)}, ${(100 * r.hi).toFixed(1)}]`;
const pT = p => p < .001 ? "p < 0.001" : `p = ${+(+p).toPrecision(2)}`;
const ctl = lab => D.controls.find(r => r.label === lab);
const lad = lab => D.ladder.find(r => r.label === lab);
const SLIDE_NAME = { race: "the headline", ladder: "every model", pace: "lap time", controls: "the controls", carriers: "what carries it",
  seat: "seat placebo", trap: "the car trap", folds: "unseen circuits", portability: "portability", e18: "new teammate", follow: "new pairings",
  seasons: "2026 cars", attention: "braking zones", cnn: "the CNN's window", curves: "learning curves", cost: "cost", negatives: "what didn't work", rain: "rain" };

// a dot per row with its 95% interval, and dashed reference lines (chance, the 8 Oct threshold)
function miniDots(box, rows, { lo = .45, hi = 1, refs = [], W = 980, Lw = 380 }) {
  const rh = 38, H = 48 + rows.length * rh + 36, s = svg(box, W, H), g = E("g", {}, s), x = lin(lo, hi, Lw, W - 90);
  const ticks = []; for (let v = Math.ceil(lo * 10) / 10; v <= hi + 1e-9; v += .1) ticks.push(+v.toFixed(1));
  const y0 = 48 + rows.length * rh;
  ticks.forEach(t => { E("line", { x1: x(t), x2: x(t), y1: 40, y2: y0, stroke: css("--line") }, g); T(g, x(t), y0 + 28, (100 * t).toFixed(0) + "%", { "text-anchor": "middle", "font-size": 18, class: "num" }); });
  refs.forEach((r, k) => { E("line", { x1: x(r.v), x2: x(r.v), y1: 22 + (r.dy || 0), y2: y0, stroke: r.c || css("--muted"), "stroke-width": 2, "stroke-dasharray": "6 5" }, g);
    T(g, x(r.v) + (r.left ? -8 : 8), 16 + (r.dy || 0), r.label, { "text-anchor": r.left ? "end" : "start", "font-size": 17, fill: r.c || css("--muted") }); });
  rows.forEach((r, i) => {
    const y = 48 + i * rh + rh / 2 - 4, del = .1 + i * .1, c = r.c || css("--modern");
    T(g, Lw - 18, y + 7, r.label, { "text-anchor": "end", "font-size": 21, fill: r.strong ? css("--text") : css("--text2"), "font-weight": r.strong ? 600 : 400 });
    if (r.lo != null) E("line", { x1: x(r.lo), x2: x(r.hi), y1: y, y2: y, stroke: c, "stroke-width": 3, "stroke-opacity": .55, class: "fade", style: `--del:${del + .3}s` }, g);
    E("circle", { cx: x(r.v), cy: y, r: r.strong ? 11 : 9, fill: c, stroke: css("--bg"), "stroke-width": 2, class: "pop", style: `--del:${del}s` }, g);
    T(g, x(r.hi ?? r.v) + 16, y + 7, (100 * r.v).toFixed(1), { "font-size": 20, "font-weight": 700, class: "num fade", fill: css("--text"), style: `--del:${del + .3}s` });
  });
  kick(s);
}
// a sign test drawn as n cells, k of them filled: what the hypothesis predicted, against half (what chance gives)
function miniSigns(box, rows, W = 980) {
  const rh = 92, H = rows.length * rh + 26, s = svg(box, W, H), g = E("g", {}, s), L = 0, R = W - 300;
  rows.forEach((r, i) => {
    const y = i * rh + 30, sig = r.p < .05, c = sig ? css("--green") : css("--muted"), cw = (R - L) / r.n;
    T(g, L, y, r.label, { "font-size": 21, fill: css("--text2") });
    for (let j = 0; j < r.n; j++) E("rect", { x: L + j * cw + 1, y: y + 14, width: Math.max(1.5, cw - 3), height: 34, fill: j < r.k ? c : css("--line"),
      class: "pop", style: `--del:${.1 + i * .25 + j * (.6 / r.n)}s` }, g);
    const xh = L + (R - L) / 2;
    E("line", { x1: xh, x2: xh, y1: y + 6, y2: y + 56, stroke: css("--yellow"), "stroke-width": 2, "stroke-dasharray": "4 4" }, g);
    if (i === rows.length - 1) T(g, xh + 6, y + 72, "half: what chance gives", { "font-size": 15, fill: css("--yellow") });
    T(g, R + 20, y + 40, `${r.k} of ${r.n}`, { "font-size": 24, "font-weight": 700, class: "num", fill: css("--text") });
    T(g, R + 160, y + 40, pT(r.p), { "font-size": 19, class: "num", fill: sig ? css("--green") : css("--red") });
  });
  kick(s);
}
// shares of the lap, 0 to 100%
function miniShares(box, rows, W = 980) {
  const rh = 74, H = rows.length * rh + 40, s = svg(box, W, H), g = E("g", {}, s), L = 0, R = W - 110, x = lin(0, 1, L, R);
  rows.forEach((r, i) => {
    const y = i * rh + 8, del = .15 + i * .3;
    T(g, L, y + 18, r.label, { "font-size": 20, fill: css("--text2") });
    E("rect", { x: L, y: y + 28, width: R - L, height: 28, fill: css("--fill"), stroke: css("--line") }, g);
    E("rect", { x: L, y: y + 28, width: x(r.v) - L, height: 28, fill: r.c, class: "growx", style: `--del:${del}s` }, g);
    T(g, R + 14, y + 52, (100 * r.v).toFixed(1) + "%", { "font-size": 26, "font-weight": 700, class: "num fade", fill: css("--text"), style: `--del:${del + .6}s` });
  });
  kick(s);
}

function rqList() {
  const R = D.rq, cnn = lad("1D CNN"), best = D.ladder[0], C = css;
  const mo = D.ladder.filter(r => r.fam === "mo"), cl = D.ladder.filter(r => r.fam === "cl");
  const minMo = Math.min(...mo.map(r => r.v)), maxCl = Math.max(...cl.map(r => r.v));
  const all = ctl("All lap information"), clean = ctl("Clean-air laps only"), tyre = ctl("Same tyres as the teammate"),
        quali = ctl("Trained on races, tested on qualifying"), stb = ctl("Pedals only"), gear = ctl("Gears and RPM only");
  const seatM = k => D.seat.reduce((a, r) => a + r[k], 0) / D.seat.length;
  const e18 = g => D.e18.find(r => r.group === g).v;
  const port = D.portability.find(r => r.rung.startsWith("later"));
  const cv = name => D.curves.lines.find(l => l.model.startsWith(name)).pts, cnnC = cv("M1"), c2C = cv("C2, 12"), ftC = cv("M4 fine");
  const cost = k => D.cost.find(c => c.model.startsWith(k)).minutes;
  const rain = l => D.rain.find(r => r.label === l), rd = rain("CNN trained on dry laps"), rf = rain("CNN, dry then fine-tuned on wet");
  const cnnCI = { v: all.m, lo: all.m_lo, hi: all.m_hi };
  const w = R.where, dr = R.drift, e17 = R.e17, e25 = R.e25, att = D.attention.facts[0];
  return [
    { id: "Q1", q: "Can one lap tell two teammates apart?", v: "yes", exps: "E01–E03, E13", go: ["race", "ladder", "pace"],
      a: `Yes. One lap names the right teammate ${P1(all.m)} of the time on circuits the model never saw. Lap time alone: at most ${P1(R.c0.v)}.`,
      pred: "≥ 80% for both the classical and the deep branch; lap time alone ≤ 60%; permutation p ≤ 0.001. All three met.",
      chart: b => miniDots(b, [
        { ...R.c0, label: "Lap time only (best of 3)", c: C("--base") },
        { ...lad("One global model"), label: "One global log. regression", c: C("--classical") },
        { ...lad("Logistic regression"), label: "Logistic regression per pair", c: C("--classical") },
        { ...cnnCI, label: "1D CNN (3 seeds)", c: C("--modern"), strong: true },
        { ...best, label: "Triplet embedding (best)", c: C("--purple") }], { refs: [{ v: .5, label: "chance" }, { v: .8, label: "target 80%", c: C("--yellow") }] }),
      facts: [`Shuffled driver labels: permutation <b>p ≤ ${R.perm}</b> for every model.`,
              `Every deep model beats every classical one: the worst deep model gets <b>${P1(minMo)}</b>, the best classical one <b>${P1(maxCl)}</b>.`,
              `Scored against the teammate's same lap, the CNN is right <b>${P1(cnn.pairs)}</b> of the time.`] },
    { id: "Q1′", q: "… and is that really the driver's style?", v: "yes", exps: "E05–E07, E10, E32, E35", go: ["controls", "carriers", "seat", "trap"],
      a: `Yes. Without traffic, with matched tyres, on qualifying laps or with no gears and RPM, the CNN stays at ${(100 * stb.m).toFixed(0)}–${(100 * tyre.m).toFixed(0)}%.`,
      pred: "clean-air laps within 3 points; race → qualifying ≥ 75%; speed, throttle and brake only ≥ 75%. All met.",
      chart: b => miniDots(b, [
        { label: "All laps (reference)", v: all.m, lo: all.m_lo, hi: all.m_hi, strong: true },
        { label: "Clean-air laps only", v: clean.m, lo: clean.m_lo, hi: clean.m_hi },
        { label: "Same tyres as teammate", v: tyre.m, lo: tyre.m_lo, hi: tyre.m_hi },
        { label: "Trained on races, tested on quali", v: quali.m, lo: quali.m_lo, hi: quali.m_hi },
        { label: "Speed, throttle, brake only", v: stb.m, lo: stb.m_lo, hi: stb.m_hi }], { lo: .45, refs: [{ v: .5, label: "chance" }, { v: .75, label: "target 75%", c: C("--yellow") }] }),
      facts: [`Gears and RPM alone get <b>${P1(gear.m)}</b>, more than the pedals: gear choice carries much of it.`,
              `Among all ~20 drivers, <b>${P1(R.nway.team)}</b> of the CNN's errors name the teammate (chance ${P1(R.nway.chance)}): the car is a strong signal, so we compare teammates.`,
              `Seat placebo: a new driver in the same seat is spotted <b>${P1(seatM("real"))}</b>; the same driver across two periods <b>${P1(seatM("placebo"))}</b>.`] },
    { id: "Q2", q: "Does it work on circuits it has never seen?", v: "yes", exps: "E01–E03, E16", go: ["folds", "portability"],
      a: `Yes. ${P1(all.m)} on unseen circuits, and ${P1(R.later.m1.v)} on unseen circuits in seasons after the training data.`,
      pred: "≥ 80% on unseen circuits; ≥ 70% on unseen circuits in 2024–25 after training on 2018–23. Both met.",
      chart: b => miniDots(b, [
        { ...cnnCI, label: "Unseen circuits · CNN", strong: true },
        { label: "+ later seasons · CNN", ...R.later.m1 },
        { ...R.later.gru, label: "+ later seasons · GRU", c: C("--purple") },
        { ...R.later.c2, label: "+ later seasons · global LR", c: C("--classical") }],
        { refs: [{ v: .5, label: "chance" }, { v: .7, label: "target, later seasons 70%", c: C("--yellow"), dy: 20, left: true }, { v: .8, label: "target, circuits 80%", c: C("--yellow") }] }),
      facts: [`Five folds grouped by circuit: <b>every number in this talk</b> is on circuits the model never trained on.`,
              `In later seasons the CNN keeps <b>${P1(port.share)}</b> of its margin above chance.`] },
    { id: "Q3", q: "Does style follow a driver to a new team?", v: "partly", exps: "E17–E19, E25", go: ["portability", "e18", "follow", "seasons"],
      a: `Partly. On ${e17.full.n} pairings it never saw, the CNN is right ${P1(e17.full.v)} of the time, against ${P1(e17.full.seen)} for pairs it knows.`,
      pred: "sign-flip test p < 0.05 with speed, throttle and brake only, over ~16 pairings. Met on 11 pairings, but far from intact.",
      chart: b => miniDots(b, [
        { label: "Same pairs, seen in training", v: e17.full.seen, c: C("--green"), strong: true },
        { label: "New pairing · every channel", ...e17.full },
        { ...e17.car_agnostic, label: "New pairing · speed + pedals", c: C("--classical") },
        { label: "2026 cars · every channel", ...e25.full },
        { ...e25.car_agnostic, label: "2026 cars · speed + pedals", c: C("--classical") }], { lo: .35, refs: [{ v: .5, label: "chance" }] }),
      facts: [`Sign-flip tests: <b>${pT(e17.car_agnostic.p)}</b> (${e17.car_agnostic.n} new pairings), <b>${pT(e25.car_agnostic.p)}</b> (${e25.car_agnostic.n} pairs in the 2026 cars). Only ${R.e25_first} brand-new 2026 pairs: too few to test.`,
              `First attempt, kept on purpose: a pair's classifier reused with a new teammate falls to <b>${P1(e18("new teammate, same team"))}</b> (same teammate ${P1(e18("same teammate (control)"))}).`,
              `Centring each lap on the team's average lap does best: <b>${P1(e17.team_centred.v)}</b> on new pairings.`] },
    { id: "Q4", q: "Where in the lap does style live?", v: "yes", exps: "E15, E20–E22", go: ["attention", "cnn"],
      a: `In the braking zones. They are ${w.cover.toFixed(1)}% of the lap but get ${w.ig.toFixed(1)}% of the CNN's attribution.`,
      pred: "concentrated in braking zones, and the CNN agrees with a single-corner classifier on which corners matter. Met; the agreement is weak.",
      chart: b => miniShares(b, [
        { label: "Braking-zone windows: share of the lap's length", v: w.cover / 100, c: C("--base") },
        { label: "… share of how each lap differs from its session's average lap", v: w.dev / 100, c: C("--classical") },
        { label: "… share of the CNN's attribution (integrated gradients)", v: w.ig / 100, c: C("--purple") }]),
      facts: [`One braking zone on its own separates teammates <b>${P1(w.zone)}</b> of the time (median over ${w.zone_n} zones).`,
              `The CNN and a single-corner classifier agree, weakly: Spearman ρ = <b>+${w.rho.toFixed(2)}</b>, positive in ${Math.round(100 * w.rho_k / w.rho_n)}% of ${fmtInt(w.rho_n)} cells.`,
              `Readable: "<b>${att.text}</b>" into turn ${att.corner}, Montréal 2023. Letting corners shift in time (DTW) hurts: ${P1(w.dtw[0].v)} → ${P1(w.dtw[1].v)}.`] },
    { id: "Q5", q: "Classical or deep: which would we use?", v: "deep", exps: "E04, E11–E13, E24", go: ["ladder", "curves", "cost"],
      a: `Deep, and the plain 1D CNN: ${(100 * (best.v - cnn.v)).toFixed(1)} points behind the best model, and the fastest deep model to train (${cost("M1:")} min).`,
      pred: "deep wins on accuracy (met); hand-built features win with 10–50 laps (not met); pretraining narrows the gap (not met); a small CNN matches a Transformer (met).",
      chart: b => miniDots(b, ["Triplet embedding", "Bidirectional GRU", "1D CNN", "Patch Transformer", "LR + corner features", "Logistic regression", "One global model"].map(l => {
        const r = lad(l); return { label: l + (r.seeds > 1 ? ` (${r.seeds} seeds)` : ""), ...r, c: r.label.startsWith("Triplet") ? C("--purple") : r.fam === "mo" ? C("--modern") : C("--classical"), strong: l === "1D CNN" }; }),
        { lo: .8, hi: 1 }),
      facts: [`With 10 laps per driver the CNN still leads hand-built features by <b>${PT(cnnC[0][0] - c2C[0][0])}</b> points; the curves never cross.`,
              `Pretraining, then fine-tuning: <b>${PT(ftC[0][0] - cnnC[0][0])}</b> points at 10 laps, ${PT(ftC[ftC.length - 1][0] - cnnC[cnnC.length - 1][0])} with every lap.`,
              `Transformer and InceptionTime-lite: ~2 points lower at <b>${(cost("M2: patch Transformer, every") / cost("M1:")).toFixed(1)}×</b> and <b>${(cost("M1b") / cost("M1:")).toFixed(1)}×</b> the CNN's training time.`] },
    { id: "Q6", q: "Does a driver's style drift over time?", v: "partly", exps: "E27", go: ["portability"],
      a: `A little. Trained on one half of a season, a model loses ${(100 * dr.v).toFixed(1)} points on the other half; a year later it keeps ${P1(dr.ret.v)} of its accuracy.`,
      pred: "sign tests at p < 0.05 (added 14 Oct). Drift within a season: met. Closer to their own other seasons than to their teammate: not met.",
      chart: b => miniSigns(b, [
        { label: "Pair-seasons where training on the other half of the season costs accuracy", k: dr.k, n: dr.n, p: dr.p },
        { label: "Drivers closer to their own other seasons than to their teammate's", k: dr.self_k, n: dr.self_n, p: dr.self_p }]),
      facts: [`The drift is small: <b>${PT(dr.v)}</b> points ${ciT(dr)}.`,
              `A pair's classifier one year on (${dr.ret_n} pairs): <b>${P1(dr.ret.v)}</b> ${ciT(dr.ret)} of its accuracy that year.`,
              `Own seasons against the teammate's: +${dr.self.toFixed(3)} on average, but only ${dr.self_k} of ${dr.self_n} drivers (${pT(dr.self_p)}).`] },
    { id: "Q7", q: "Do long-term teammates converge?", v: "no", exps: "E28", go: ["negatives"],
      a: "No. Teammates who stay together don't become harder to tell apart, on any of three measures.",
      pred: "per pair, the slope over seasons together is below 0; sign test over pairs p < 0.05. Not met.",
      chart: b => miniSigns(b, R.converge.map((m, i) => ({ label: `Pairs whose ${["logistic-regression accuracy falls", "style distance shrinks", "CNN accuracy falls"][i]} over the years`, k: m.k, n: m.n, p: m.p }))),
      facts: [`Closest to a trend: the style distance, <b>${R.converge[1].k} of ${R.converge[1].n}</b> pairs (${pT(R.converge[1].p)}).`,
              "Years together also bring car changes and experience (2022's new rules fall inside VER–PER and LEC–SAI), so even a slope wouldn't prove copying."] },
    { id: "Q8", q: "Is the faster teammate the steadier one?", v: "no", exps: "E29", go: ["negatives"],
      a: "No. The faster teammate isn't reliably steadier, and our per-lap risk index failed its own check.",
      pred: "sign test over pair-seasons, p < 0.05. Not met for steadiness; the risk result isn't claimed.",
      chart: b => miniSigns(b, R.steady.map(m => ({ label: `Pair-seasons where the faster driver is ${m.what}`, k: m.k, n: m.n, p: m.p }))),
      facts: [`Risk index (late braking, apex speed, early throttle, corrections): laps deleted at pace should score higher. AUC <b>${R.auc.v.toFixed(3)}</b> [${R.auc.lo.toFixed(3)}, ${R.auc.hi.toFixed(3)}], where 0.5 means no relation.`,
              `So "the faster driver takes less risk" (${R.risk[0]} of ${R.risk[1]} pair-seasons) is not claimed.`] },
    { id: "Q9", q: "Is style clearer, or murkier, in the rain?", v: "no", vl: "no change", exps: "E30", go: ["rain"],
      a: `Neither, as far as we can see. On the same ${R.wet.same.n} pair-seasons, wet laps score ${PT(R.wet.same.v)} points against dry ${ciT(R.wet.same)}.`,
      pred: "descriptive only: there are few wet races.",
      chart: b => miniDots(b, [
        { label: "Dry-trained CNN · dry races", v: rd.dry, strong: true },
        { label: "Dry-trained CNN · wet races", v: rd.wet, lo: rd.wet_lo, hi: rd.wet_hi },
        { label: "Dry, fine-tuned on wet · wet", v: rf.wet, lo: rf.wet_lo, hi: rf.wet_hi, c: C("--purple") },
        { label: "Wet laps only · wet races", v: rain("CNN on wet laps only").wet, lo: rain("CNN on wet laps only").wet_lo, hi: rain("CNN on wet laps only").wet_hi, c: C("--base") }],
        { lo: .7, hi: 1 }),
      facts: [`The dots compare all dry races with all wet ones, which are different pairs; the like-for-like gap above is within noise.`,
              `Sending each lap to a wet or a dry model: <b>${PT(R.wet.routed.v)}</b> points ${ciT(R.wet.routed)}. Nothing gained.`,
              `Best wet drive (Turkey 2021): VER beat PER on ${R.wet.share}% of their wet laps, and all of his gain came in the braking zones.`] },
  ];
}

let rqSel = 0;
DRAW.rq = (box, sl) => {
  const Q = rqList(), chip = (v, l) => `<span class="rq-chip v-${v}">${l || v}</span>`;
  box.innerHTML = "";
  if (PRINT) {                                        // the PDF can't click: every short answer at once
    const grid = document.createElement("div"); grid.className = "rq-print"; box.appendChild(grid);
    Q.forEach(q => { const e = document.createElement("div"); e.className = "rq-pcard";
      e.innerHTML = `<div class="rq-ph"><b class="mono">${q.id}</b><span>${q.q}</span>${chip(q.v, q.vl)}</div><div class="rq-pa">${q.a}</div><div class="rq-px mono">${q.exps}</div>`; grid.appendChild(e); });
    return;
  }
  const wrap = document.createElement("div"); wrap.className = "rq"; box.appendChild(wrap);
  const list = document.createElement("div"); list.className = "rq-list"; wrap.appendChild(list);
  const panel = document.createElement("div"); panel.className = "rq-panel panel"; wrap.appendChild(panel);
  const pick = i => {
    rqSel = (i + Q.length) % Q.length; const q = Q[rqSel];
    list.querySelectorAll("button").forEach((b, j) => b.classList.toggle("sel", j === rqSel));
    const go = q.go.map(d => { const k = slides.findIndex(s => s.dataset.draw === d); return k < 0 ? "" :
      `<button class="rq-go" data-k="${k}"><span>→ slide ${k + 1} · ${SLIDE_NAME[d] || d}</span></button>`; }).join("");
    panel.innerHTML = `<div class="rq-top"><span class="rq-id mono">${q.id}</span><span class="rq-qq">${q.q}</span>${chip(q.v, q.vl)}</div>
      <div class="rq-a">${q.a}</div><div class="rq-pred"><b>Predicted on 8 Oct:</b> ${q.pred}</div>
      <div class="rq-chart"></div><ul class="rq-facts">${q.facts.map(f => `<li>${f}</li>`).join("")}</ul>
      <div class="rq-foot"><span class="mono rq-exps">${q.exps}</span>${go}</div>`;
    q.chart(panel.querySelector(".rq-chart"));
    panel.querySelectorAll(".rq-go").forEach(b => b.addEventListener("click", e => { e.stopPropagation(); rqBack = cur; show(+b.dataset.k); toast("Press Q to come back to the questions"); }));
    panel.classList.remove("in"); void panel.offsetWidth; panel.classList.add("in");
  };
  Q.forEach((q, i) => {
    const b = document.createElement("button"); b.style.setProperty("--del", `${.05 + i * .05}s`);
    b.innerHTML = `<b class="mono">${q.id}</b><span>${q.q}</span>${chip(q.v, q.vl)}`;
    b.addEventListener("click", e => { if (document.body.classList.contains("overview")) return; e.stopPropagation(); pick(i); b.blur(); });
    list.appendChild(b);
  });
  panel.addEventListener("click", e => { if (!document.body.classList.contains("overview")) e.stopPropagation(); });   // reading the panel shouldn't advance the deck
  sl._pick = d => pick(rqSel + d);
  pick(rqSel); kick(list);
};
let rqBack = null;
function toast(msg) { const el = document.getElementById("toast"); el.textContent = msg; el.classList.add("on"); clearTimeout(toastT); toastT = setTimeout(() => el.classList.remove("on"), 2200); }

/* ---------- colour schemes ---------- */
const THEMES = [["carbon", "Carbon"], ["white", "White · best in a bright room"], ["night", "Night race"], ["green", "Racing green"], ["projector", "Projector · maximum contrast"]];
let toastT;
function curTheme() { return document.documentElement.dataset.theme || "carbon"; }
function setTheme(t, announce) {
  if (!THEMES.some(([k]) => k === t)) t = "carbon";
  if (t === "carbon") delete document.documentElement.dataset.theme; else document.documentElement.dataset.theme = t;
  const name = THEMES.find(([k]) => k === t)[1];
  const b = document.getElementById("b-theme"); if (b) b.querySelector("span").innerHTML = `<i class="swatch"></i>colours: ${t}`;
  try { localStorage.setItem("f1-deck-theme", t); } catch (e) {}
  if (announce) {
    const el = document.getElementById("toast"); el.textContent = `Colour scheme: ${name}  ·  press C to change`;
    el.classList.add("on"); clearTimeout(toastT); toastT = setTimeout(() => el.classList.remove("on"), 1800);
  }
}
function cycleTheme() {
  const i = THEMES.findIndex(([k]) => k === curTheme());
  setTheme(THEMES[(i + 1) % THEMES.length][0], true);
  redraw();                                           // charts read their colours when drawn
}
function redraw() {
  if (document.body.classList.contains("overview")) drawAll(); else show(cur, step, true);
}
function paint(sl) {                                  // (re)draw one slide, stopping its old timers first so
  (sl._iv || []).forEach(clearInterval); (sl._t || []).forEach(clearTimeout);   // a redraw (theme, overview)
  sl._iv = []; sl._t = []; sl._gen = (sl._gen || 0) + 1; sl._step = null;      // never runs two animations
  const f = DRAW[sl.dataset.draw]; if (f) f(sl.querySelector(".fig"), sl);
}
function drawAll() {                                  // every slide in its final state (overview and print)
  slides.forEach(sl => { paint(sl); applyStep(sl, nsteps(sl)); });
}
(() => {
  const q = /[?&]theme=([a-z]+)/.exec(location.search); let saved = null;
  try { saved = localStorage.getItem("f1-deck-theme"); } catch (e) {}
  setTheme(q ? q[1] : saved || "carbon", false);
})();

/* ---------- navigation ---------- */
const slides = [...document.querySelectorAll(".slide")];
let cur = 0, step = 0;
function fit() {
  const r = document.documentElement.style;
  r.setProperty("--s", Math.min(innerWidth / 1920, innerHeight / 1080));
  r.setProperty("--ov", Math.max(.1, (document.documentElement.clientWidth - 48 - 3 * 18) / 4 / 1920));   // overview: 4 per row
}
function chrome() {
  slides.forEach((sl, i) => {
    const part = +sl.dataset.part;
    if (sl.dataset.chrome === "none") return;
    const top = document.createElement("div"); top.className = "chrome-top";
    top.innerHTML = `<span class="tag">${(PRINT && sl.dataset.tagPrint) || sl.dataset.tag || ((part ? "Part " + part + " · " : "") + PARTS[part])}</span><span class="lap">LAP <b>${String(i + 1).padStart(2, "0")}</b>/${String(slides.length).padStart(2, "0")}</span>`;
    const sec = document.createElement("div"); sec.className = "sectors";
    sec.innerHTML = PARTS.slice(1).map((p, k) => `<div class="${k + 1 < part ? "done" : k + 1 === part ? "now" : ""}"><span>${p}</span></div>`).join("");
    sl.prepend(top); sl.appendChild(sec);
  });
}
const nsteps = sl => +(sl.dataset.steps || 0);
function applyStep(sl, k) {
  sl.querySelectorAll("[data-step]").forEach(e => e.classList.toggle("on", +e.dataset.step <= k));
  if (sl._step) sl._step(k);
}
function show(i, k = 0, replay = true) {
  i = Math.max(0, Math.min(slides.length - 1, i));
  const sl = slides[i];
  slides.forEach((x, j) => x.classList.toggle("active", j === i));
  if (replay) paint(sl);
  cur = i; step = k; applyStep(sl, k);
  history.replaceState(null, "", "#" + (i + 1));
  const cnt = document.getElementById("count");
  if (cnt) cnt.innerHTML = `LAP <b>${String(i + 1).padStart(2, "0")}</b>/${String(slides.length).padStart(2, "0")}`;
  const nb = document.getElementById("notesbox"), notes = sl.querySelector(".notes");
  nb.innerHTML = `<h3>Notes · slide ${i + 1}${k ? " · build " + k : ""}</h3>` + (notes ? notes.innerHTML : "<p>—</p>");
}
function next() { if (step < nsteps(slides[cur])) show(cur, step + 1, false); else if (cur < slides.length - 1) show(cur + 1, 0); }
function prev() { if (step > 0) show(cur, step - 1, false); else if (cur > 0) show(cur - 1, nsteps(slides[cur - 1])); }

function toggleOverview(force) {
  const onNow = document.body.classList.toggle("overview", force);
  document.getElementById("b-over").setAttribute("aria-pressed", onNow);
  if (onNow) { drawAll(); slides[cur].scrollIntoView({ block: "center" }); } else show(cur, step, true);
}
function toggleFull() { document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen(); }
function toggleNotes() { const on = document.getElementById("notesbox").classList.toggle("on"); document.getElementById("b-notes").setAttribute("aria-pressed", on); }

chrome(); fit(); addEventListener("resize", fit);
if (PRINT) {
  document.body.classList.add("print");
  slides.forEach(sl => sl.classList.add("active")); drawAll();
} else {
  addEventListener("keydown", e => {
    if (["ArrowRight", "PageDown", " ", "Enter"].includes(e.key)) { e.preventDefault(); next(); }
    else if (["ArrowLeft", "PageUp", "Backspace"].includes(e.key)) { e.preventDefault(); prev(); }
    else if (e.key === "n" || e.key === "N") toggleNotes();
    else if (e.key === "o" || e.key === "O" || (e.key === "Escape" && document.body.classList.contains("overview"))) toggleOverview();
    else if (e.key === "f" || e.key === "F") toggleFull();
    else if (e.key === "c" || e.key === "C") cycleTheme();
    else if (e.key === "q" || e.key === "Q") { const k = slides.findIndex(s => s.dataset.draw === "rq"); if (k >= 0) show(k); }
    else if ((e.key === "ArrowUp" || e.key === "ArrowDown") && slides[cur]._pick) { e.preventDefault(); slides[cur]._pick(e.key === "ArrowUp" ? -1 : 1); }
    else if (e.key === "Home") show(0); else if (e.key === "End") show(slides.length - 1);
  });
  document.querySelector(".stage").addEventListener("click", e => {
    if (document.body.classList.contains("overview")) {
      const sl = e.target.closest(".slide"); if (sl) { toggleOverview(false); show(slides.indexOf(sl)); }
    } else next();
  });
  let uiT;                                            // the control bar shows while the mouse moves, then hides
  addEventListener("mousemove", () => { document.body.classList.add("ui"); clearTimeout(uiT); uiT = setTimeout(() => document.body.classList.remove("ui"), 2500); });
  const on = (id, f) => { const b = document.getElementById(id); if (b) b.addEventListener("click", e => { e.stopPropagation(); f(); b.blur(); }); };
  on("b-prev", prev); on("b-next", next); on("b-over", () => toggleOverview()); on("b-theme", cycleTheme); on("b-full", toggleFull); on("b-notes", toggleNotes); on("b-rq", () => { const k = slides.findIndex(s => s.dataset.draw === "rq"); if (k >= 0) show(k); });
  document.addEventListener("fullscreenchange", () => document.getElementById("b-full").setAttribute("aria-pressed", !!document.fullscreenElement));
  show((parseInt(location.hash.slice(1)) || 1) - 1);
}
