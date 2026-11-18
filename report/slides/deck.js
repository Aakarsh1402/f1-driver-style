/* Final deck (T28): navigation, builds, notes, and the charts. Every number drawn here comes from
   data.js, which scripts/83_deck_data.py writes from summary.csv and the result tables.
   Keys: → / space / click next, ← back, O overview, N notes, F full screen. ?print draws every slide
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
function every(sl, ms, fn) { const id = setInterval(() => sl.classList.contains("active") ? fn() : clearInterval(id), ms); return id; }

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
  lights.forEach((l, i) => setTimeout(() => l.classList.add("on"), 500 + i * 600));
  setTimeout(() => { lights.forEach(l => l.classList.remove("on")); title.classList.add("on"); }, 500 + 5 * 600 + 900);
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
  const speedUp = 6, t0 = performance.now() + 2400;
  const loop = now => {
    if (!sl.classList.contains("active")) return;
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
  const t0 = performance.now() + 700;
  const loop = now => { const t = Math.max(0, (now - t0) / 1000); frame(t); if (t * rate < 1 && sl.classList.contains("active")) requestAnimationFrame(loop); };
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
  T(g, x(hi), y0 + 62, `says ${A.code} →`, { "text-anchor": "end", "font-size": 22, fill: css("--drvA") });
  T(g, x(lo), y0 + 62, `← says ${B.code}`, { "text-anchor": "start", "font-size": 22, fill: css("--drvB") });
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
  const L = 560, R = W - 260, x = lin(.45, 1, L, R), rowH = 44;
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
  C.forEach((c, i) => {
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
  sl.querySelector(".score-sum").textContent = `${c("met")} met · ${c("partly")} partly · ${c("not met")} not met`;
};

DRAW.metrics = (box, sl) => {
  const L = D.ladder, W = 860, H = 620, s = svg(box, W, H), g = E("g", {}, s), x = lin(.45, 1, 90, W - 30), y = lin(.45, 1, H - 80, 20);
  gridY(g, y, 90, W - 30, [.5, .6, .7, .8, .9, 1], v => (100 * v).toFixed(0) + "%");
  axisX(g, x, H - 80, [.5, .6, .7, .8, .9, 1], v => (100 * v).toFixed(0) + "%", "single-lap (balanced) accuracy");
  T(g, 24, 40, "macro-F1", { "font-size": 20 });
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
function drawAll() {                                  // every slide in its final state (overview and print)
  slides.forEach(sl => { const f = DRAW[sl.dataset.draw]; sl._step = null; if (f) f(sl.querySelector(".fig"), sl); applyStep(sl, nsteps(sl)); });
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
    top.innerHTML = `<span class="tag">${sl.dataset.tag || ((part ? "Part " + part + " · " : "") + PARTS[part])}</span><span class="lap">LAP <b>${String(i + 1).padStart(2, "0")}</b>/${String(slides.length).padStart(2, "0")}</span>`;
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
  if (replay) {
    sl._step = null;
    const f = DRAW[sl.dataset.draw];
    if (f) f(sl.querySelector(".fig"), sl);
  }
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
  on("b-prev", prev); on("b-next", next); on("b-over", () => toggleOverview()); on("b-theme", cycleTheme); on("b-full", toggleFull); on("b-notes", toggleNotes);
  document.addEventListener("fullscreenchange", () => document.getElementById("b-full").setAttribute("aria-pressed", !!document.fullscreenElement));
  show((parseInt(location.hash.slice(1)) || 1) - 1);
}
