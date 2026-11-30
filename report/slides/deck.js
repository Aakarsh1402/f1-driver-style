/* Final deck (T28): navigation, builds, notes, and the charts. Every number drawn here comes from
   data.js, which scripts/83_deck_data.py writes from summary.csv and the result tables.
   Keys: → / space / click next, ← back, O overview, N notes, F full screen, C colours, Q the questions (↑ ↓ pick one). ?print draws every slide
   in its final state for a PDF (Chrome: print to PDF, or headless --print-to-pdf). */
"use strict";
const D = window.DECK;
const PARTS = ["", "Where we left off", "Since the mid-eval", "Is it the driver?", "How far it carries", "Which model, and why", "Limits and next steps"];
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
  E("path", { d: path(sp.map((v, i) => [x(i), y(v)])), fill: "none", stroke: css("--red"), "stroke-width": 3,
              pathLength: 1, class: "draw", style: "--dur:3s; opacity: var(--title-trace)" }, s);
  kick(s);
  if (PRINT) { title.classList.add("on"); return; }
  // Modelled on a real F1 start: the five columns come on one at a time (both reds
  // in a column together), then after a random hold they all go out at once. A real
  // start is 1 s per column and a 0.2-3 s hold; I halved the gap and shortened the
  // hold so the opening slide doesn't drag. Lights out lands at about 2.6-3.2 s.
  const cols = [...sl.querySelectorAll(".housing")], t0 = 300, gap = 500, hold = 300 + Math.random() * 600;
  sl._t = cols.map((c, i) => setTimeout(() => c.querySelectorAll(".light").forEach(l => l.classList.add("on")), t0 + i * gap));
  sl._t.push(setTimeout(() => { lights.forEach(l => l.classList.remove("on")); title.classList.add("on"); }, t0 + 4 * gap + hold));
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
    ask.innerHTML = k >= 1 ? `<span style="color:var(--drvA)">${A.code} is blue</span>, <span style="color:var(--drvB)">${B.code} is orange</span>.` : "One is Leclerc. Which one?";
    band.style.opacity = k >= 1 ? 1 : 0;
  };
};

DRAW.race = (box, sl) => {
  // three lanes, all start together and grow at the same rate: lap time stops near the coin flip
  // where we left off: the three models of the mid-eval headline, on the same laps
  const L = D.ladder, cnn = L.find(r => r.label === "1D CNN"), c0 = L.find(r => r.fam === "base"), lr = L.find(r => r.label === "Logistic regression");
  const lanes = [[`Lap time only`, c0, css("--base")], [`12 numbers per lap, logistic regression`, lr, css("--classical")],
                 [`The full traces, 1D CNN`, cnn, css("--modern")]];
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
    T(s, X0 + 20, y + 36, lab, { "font-size": 22, fill: css("--muted") });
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

const SHOWN = r => r.label !== "InceptionTime-lite";       // left out of the talk on purpose (1 Dec): it adds nothing to explain
DRAW.ladder = (box, sl) => {
  const L = D.ladder.filter(SHOWN), best = L[0];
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
    e.innerHTML = `<span class="sid mono">${h.id}</span><span class="sclaim">${h.claim.replace(" and InceptionTime-lite", "")}</span><span class="sv" style="color:${color[h.verdict] || "var(--muted)"};border-color:${color[h.verdict] || "var(--line2)"}">${h.verdict}</span>`;
    grid.appendChild(e);
  });
  kick(box);
  const c = k => D.scorecard.filter(h => h.verdict === k).length;
  sl.querySelector(".score-sum").textContent = `${c("met")} met · ${c("partly")} partly · ${c("not met")} not met · ${c("as expected")} as expected (a first attempt or a trap we predicted would fail)`;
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

/* ---------- the research questions, one click each (Q1-Q9 of research_questions.pdf, 8 Oct + 14 Oct) ---------- */
const P1 = v => (100 * v).toFixed(1) + "%";
const PT = v => (v >= 0 ? "+" : "−") + Math.abs(100 * v).toFixed(1);       // a difference, in points
const ciT = r => `[${(100 * r.lo).toFixed(1)}, ${(100 * r.hi).toFixed(1)}]`;
const pT = p => p < .001 ? "p < 0.001" : `p = ${+(+p).toPrecision(2)}`;
const ctl = lab => D.controls.find(r => r.label === lab);
const lad = lab => D.ladder.find(r => r.label === lab);
const SLIDE_NAME = { race: "the headline", ladder: "every model", pace: "lap time", controls: "the controls", carriers: "what carries it",
  seat: "seat placebo", trap: "the car trap", folds: "unseen circuits", portability: "portability", e18: "new teammate", follow: "new pairings",
  seasons: "2026 cars", attention: "braking zones", cnn: "why a CNN", curves: "learning curves", tradeoff: "cost", negatives: "what didn't work", rain: "rain", rnn: "the RNN", transformer: "the Transformer" };

// a dot per row with its 95% interval, and dashed reference lines (chance, the 8 Oct threshold)
function miniDots(box, rows, { lo = .45, hi = 1, refs = [], W = 980, Lw = 380, step = .1, tfmt = t => (100 * t).toFixed(0) + "%", vfmt = v => (100 * v).toFixed(1) }) {
  const rh = 38, H = 48 + rows.length * rh + 36, s = svg(box, W, H), g = E("g", {}, s), x = lin(lo, hi, Lw, W - 90);
  const ticks = []; for (let v = Math.ceil(lo / step - 1e-9) * step; v <= hi + 1e-9; v += step) ticks.push(+v.toFixed(3));
  const y0 = 48 + rows.length * rh;
  ticks.forEach(t => { E("line", { x1: x(t), x2: x(t), y1: 40, y2: y0, stroke: css("--line") }, g); T(g, x(t), y0 + 28, tfmt(t), { "text-anchor": "middle", "font-size": 18, class: "num" }); });
  refs.forEach((r, k) => { E("line", { x1: x(r.v), x2: x(r.v), y1: 22 + (r.dy || 0), y2: y0, stroke: r.c || css("--muted"), "stroke-width": 2, "stroke-dasharray": "6 5" }, g);
    T(g, x(r.v) + (r.left ? -8 : 8), 16 + (r.dy || 0), r.label, { "text-anchor": r.left ? "end" : "start", "font-size": 17, fill: r.c || css("--muted") }); });
  rows.forEach((r, i) => {
    const y = 48 + i * rh + rh / 2 - 4, del = .1 + i * .1, c = r.c || css("--modern");
    T(g, Lw - 18, y + 7, r.label, { "text-anchor": "end", "font-size": 21, fill: r.strong ? css("--text") : css("--text2"), "font-weight": r.strong ? 600 : 400 });
    if (r.lo != null) E("line", { x1: x(r.lo), x2: x(r.hi), y1: y, y2: y, stroke: c, "stroke-width": 3, "stroke-opacity": .55, class: "fade", style: `--del:${del + .3}s` }, g);
    E("circle", { cx: x(r.v), cy: y, r: r.strong ? 11 : 9, fill: c, stroke: css("--bg"), "stroke-width": 2, class: "pop", style: `--del:${del}s` }, g);
    T(g, x(r.hi ?? r.v) + 16, y + 7, vfmt(r.v), { "font-size": 20, "font-weight": 700, class: "num fade", fill: css("--text"), style: `--del:${del + .3}s` });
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
    { id: "Q5", q: "Classical or deep: which would we use?", v: "deep", exps: "E04, E11–E13, E24", go: ["ladder", "curves", "tradeoff"],
      a: `Deep, and the plain 1D CNN: ${(100 * (best.v - cnn.v)).toFixed(1)} points behind the best model, and the fastest deep model to train (${cost("M1:")} min).`,
      pred: "deep wins on accuracy (met); hand-built features win with 10–50 laps (not met); pretraining narrows the gap (not met); a small CNN matches a Transformer (met).",
      chart: b => miniDots(b, ["Triplet embedding", "Bidirectional GRU", "1D CNN", "Patch Transformer", "LR + corner features", "Logistic regression", "One global model"].map(l => {
        const r = lad(l); return { label: l + (r.seeds > 1 ? ` (${r.seeds} seeds)` : ""), ...r, c: r.label.startsWith("Triplet") ? C("--purple") : r.fam === "mo" ? C("--modern") : C("--classical"), strong: l === "1D CNN" }; }),
        { lo: .8, hi: 1 }),
      facts: [`With 10 laps per driver the CNN still leads hand-built features by <b>${PT(cnnC[0][0] - c2C[0][0])}</b> points; the curves never cross.`,
              `Pretraining, then fine-tuning: <b>${PT(ftC[0][0] - cnnC[0][0])}</b> points at 10 laps, ${PT(ftC[ftC.length - 1][0] - cnnC[cnnC.length - 1][0])} with every lap.`,
              `The patch Transformer: ~2 points lower at <b>${(cost("M2: patch Transformer, every") / cost("M1:")).toFixed(1)}×</b> the CNN's training time.`] },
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
              `On that index the faster driver usually scores <b>higher</b> (lower in only ${R.risk[0]} of ${R.risk[1]} pair-seasons), but since the index fails its check, we claim nothing either way.`] },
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
    panel.querySelectorAll(".rq-go").forEach(b => b.addEventListener("click", e => { e.stopPropagation(); jumpTo(+b.dataset.k); }));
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

/* ---------- 1 Dec: since the mid-eval, the three model slides, cost, choices, limits, next ---------- */
const fmtMin = v => v < 1 ? `${Math.round(v * 60)} s` : v < 120 ? `${Math.round(v)} min` : `${(v / 60).toFixed(1)} h`;
const sgn = v => (v >= 0 ? "+" : "−") + Math.abs(100 * v).toFixed(1);
const costOf = k => D.cost.find(c => c.model.startsWith(k));
const slideOf = d => slides.findIndex(s => s.dataset.draw === d);
const WORD = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"];
const ansHTML = a => { const [h, ...t] = a.split(" · "); return `<b>${h}</b>${t.length ? " · " + t.join(" · ") : ""}`; };

DRAW.progress = (box, sl) => {
  const R = D.rq, X = D.since, all = ctl("All lap information"), w = R.where, dr = R.drift, e17 = R.e17;
  const seatM = k => D.seat.reduce((a, r) => a + r[k], 0) / D.seat.length;
  const car = l => D.carriers.find(r => r.label === l).v, S26 = D.seasons.find(r => r.year === 2026), G3 = D.laps.GRU.find(p => p.n === 3);
  // the mid-eval deck's status slide (frozen 29 Oct), as the professor saw it on 4 Nov: label and how far along
  const Q = [
    ["Q1", "Same car, same session: who drove this lap?", "Done", 1, `Yes · ${P1(all.m)} on unseen circuits`],
    ["Q2", "Does it work on unseen circuits and seasons?", "Half done", .5, `Yes · ${P1(R.later.m1.v)} on later seasons`],
    ["Q3", "Does style follow a driver to a new team?", "Next", 0, `Partly · ${P1(e17.full.v)} on new pairings`],
    ["Q4", "Where on the lap does style live?", "First look", .25, `Braking zones · ${w.ig.toFixed(0)}% of attention`],
    ["Q5", "Classical or modern?", "Half done", .5, "Deep · the CNN is best value"],
    ["Q6", "Does a driver's style drift?", "Next", 0, `A little · −${(100 * dr.v).toFixed(1)} points in a season`],
    ["Q7", "Do long-term teammates converge?", "Half done", .5, "No"],
    ["Q8", "Is the faster teammate more consistent?", "Next", 0, "No · and the risk index failed"],
    ["Q9", "Is style more or less distinct in the rain?", "Next", 0, `No change · ${sgn(R.wet.same.v)} points`]];
  // added on 15 Nov: the questions a careful examiner would ask next
  const NEW = [
    ["N1", "Is it the seat rather than the driver?", `Driver · ${P1(seatM("real"))} vs placebo ${P1(seatM("placebo"))}`, "seat"],
    ["N2", "Could the car's sensor quirks do it alone?", `No · ${P1(car("The car's sensor quirks only (log. regression)"))}`, "carriers"],
    ["N3", "Is gear choice the car or the driver?", `Driver · gear alone ${P1(car("Gear only"))}`, "carriers"],
    ["N4", "How many laps does it take?", `Three · ${P1(G3.v)} with three laps`, "laps"],
    ["N5", "Are matched tyres a shortcut?", `No · ${P1(R.tyres.m.v)} on matched tyres`, "controls"],
    ["N6", "Are the 2026 cars harder to read?", `Not yet · ${P1(S26.m1)} within 2026`, "seasons"]];
  const FB = [
    ["Lap time: use F1, and show where it works", "pace", `macro-F1 ${P1(X.pace.c0_f1)}; it works only near a 1 s gap`],
    ["Weather: a classifier per condition, routed", "rain", `routing adds ${sgn(R.wet.routed.v)} points ${ciT(R.wet.routed)}`],
    ["Try an RNN: it suits sequences", "rnn", `LSTM and GRU built; the GRU gets ${P1(lad("Bidirectional GRU").v)}, level with the CNN`],
    ["Use the right type of Transformer", "transformer", `a patch Transformer: ${P1(X.transformer.uncapped)} on every lap`]];
  const ids = rqList().map(q => q.id);
  const cards = [...Q.map(q => ({ id: q[0], q: q[1], mid: q[2], f: q[3], now: q[4], go: () => { rqSel = ids.indexOf(q[0]); jumpTo(slideOf("rq")); } })),
                 ...NEW.map(q => ({ id: q[0], q: q[1], now: q[2], isNew: true, go: () => jumpTo(slideOf(q[3])) }))];
  box.innerHTML = "";
  const wrap = document.createElement("div"); wrap.className = "prog"; box.appendChild(wrap);
  const grid = document.createElement("div"); grid.className = "qgrid"; wrap.appendChild(grid);
  const inOverview = () => document.body.classList.contains("overview");
  cards.forEach(c => {
    const b = document.createElement("button"); b.className = "qcard" + (c.isNew ? " new" : "");
    b.innerHTML = `<div class="qh"><b>${c.id}</b><span>${c.q}</span></div><div class="qbar"><i></i></div><div class="qs"></div>`;
    b.addEventListener("click", e => { if (inOverview()) return; e.stopPropagation(); b.blur(); c.go(); });
    grid.appendChild(b); c.el = b;
  });
  const fb = document.createElement("div"); fb.className = "fb"; wrap.appendChild(fb);
  fb.innerHTML = `<div class="fbh">Your feedback at the mid-eval. Click one for its slide.</div>`;
  FB.forEach(f => {
    const b = document.createElement("button"), k = slideOf(f[1]);
    b.innerHTML = `<div class="fq">${f[0]}</div><div class="fa"></div><div class="fgo">→ slide ${k + 1}</div>`;
    b.addEventListener("click", e => { if (inOverview()) return; e.stopPropagation(); b.blur(); jumpTo(k); });
    fb.appendChild(b); f.el = b;
  });
  const nDone = Q.filter(q => q[3] >= 1).length, nZero = Q.filter(q => q[3] === 0).length;
  const T0 = `At the mid-eval, ${WORD[nDone]} of our ${WORD[Q.length]} questions ${nDone === 1 ? "was" : "were"} answered and ${WORD[nZero]} hadn't started`;
  const T1 = `Now all ${WORD[Q.length]} are answered, ${WORD[NEW.length]} more were added, and each piece of feedback has its own slide`;
  const title = sl.querySelector(".prog-title");
  sl._step = k => {
    const now = k >= 1;
    sl.classList.toggle("now", now); title.textContent = now ? T1 : T0;
    cards.forEach((c, i) => {
      const bar = c.el.querySelector(".qbar i"), st = c.el.querySelector(".qs");
      c.el.style.setProperty("--del", `${now ? .05 + i * .06 : 0}s`);
      if (now) { bar.style.width = "100%"; bar.style.background = "var(--green)"; st.innerHTML = ansHTML(c.now); }
      else if (!c.isNew) { bar.style.width = `${100 * c.f}%`; bar.style.background = c.f >= 1 ? "var(--green)" : "var(--yellow)";
        st.innerHTML = c.f ? `<b>${c.mid}</b>` : "Not started"; }
    });
    FB.forEach(f => f.el.querySelector(".fa").innerHTML = now ? `<b>Done:</b> ${f[2]}` : "To do");
  };
};

DRAW.rnn = (box, sl) => {
  const X = D.since, cnn = lad("1D CNN"), gru = lad("Bidirectional GRU"), lstm = lad("Bidirectional LSTM");
  const ls4 = costOf("M7-LSTM, stride-4"), ls1 = costOf("M7-LSTM, no stem"), cg = costOf("M7-GRU"), cc = costOf("M1:");
  box.innerHTML = `<div class="dots"></div><div class="arch" style="margin-top:28px"><div><b>Lap</b>10 channels × 1024 points</div><div><b>Stem</b>a stride-4 convolution: 256 steps of about 20 m</div>
    <div><b>Read both ways</b>an LSTM or a GRU, 64 units each way</div><div><b>Pool</b>mean and max over the lap</div><div><b>Head</b>softmax over the two teammates</div></div>
    <p class="note-line" style="font-size:21px">Both kinds of RNN: an <b>LSTM</b> keeps a separate memory cell with three gates; a <b>GRU</b> merges them into two gates, so it has fewer weights (${cg.params} against ${ls4.params}).</p>`;
  miniDots(box.querySelector(".dots"), [
    { ...cnn, label: "1D CNN, 3 seeds", c: css("--modern"), strong: true },
    { ...gru, label: "GRU with the stem, 3 seeds", c: css("--purple"), strong: true },
    { ...lstm, label: "LSTM over all 1024 points", c: css("--classical") },
    { v: ls4.acc, label: "LSTM with the stem", c: css("--classical") }], { lo: .9, hi: .96, step: .01, W: 1000, Lw: 360 });
  const g = X.gru_cnn;
  sl.querySelector(".side").innerHTML = `<div class="big">${sgn(g.v)}</div>
    <p>points, GRU minus CNN, paired over circuits: <b>[${sgn(g.lo)}, ${sgn(g.hi)}]</b>. Zero is inside, so they're level. Both LSTMs are level with the CNN too.</p>
    <h3>Why they tie, here</h3><p>The stem is itself a small convolution, so it already finds the corner-sized patterns the CNN uses. Reading them in order adds little, because a driver's style repeats corner by corner rather than building up over the lap.</p>
    <h3>Was it a good fit?</h3><p>Yes, but slow on a CPU without the stem. The LSTM over all 1024 points took <b>${fmtMin(ls1.minutes)}</b> to train, with the stem <b>${fmtMin(ls4.minutes)}</b>, for the same accuracy. The GRU took ${fmtMin(cg.minutes)} and ${cg.ms} ms a lap; the CNN ${fmtMin(cc.minutes)} and ${cc.ms} ms.</p>`;
};

DRAW.transformer = (box, sl) => {
  const X = D.since.transformer, tu = costOf("M2: patch Transformer, every"), cc = costOf("M1:"), tr = lad("Patch Transformer"), cnn = lad("1D CNN");
  const patchM = Math.round(16 / 1024 * D.duel.length_m / 10) * 10;
  box.innerHTML = `<div class="arch"><div><b>Lap</b>10 channels × 1024 points</div><div><b>64 patches</b>16 points each, about ${patchM} m</div><div><b>Embed</b>linear to 128 numbers, plus position</div>
    <div><b>3 layers</b>4-head self-attention</div><div><b>Average</b>over the patches</div><div><b>Head</b>softmax over the two teammates</div></div><div class="dots"></div>`;
  miniDots(box.querySelector(".dots"), [
    { ...cnn, label: "1D CNN, 3 seeds", c: css("--modern"), strong: true },
    { ...tr, label: "Transformer, every lap", c: css("--purple"), strong: true },
    { v: X.capped, label: "Transformer, ≤ 25 laps a session", c: css("--base") }], { lo: .88, hi: .95, step: .01, W: 1000, Lw: 360 });
  sl.querySelector(".side").innerHTML = `<h3 style="margin-top:0">What kind</h3><p>An encoder-only <b>patch Transformer</b>, the design used for time series (PatchTST) and images (ViT). Each patch is one token, and every token can attend to every other.</p>
    <h3>Why patches</h3><p>Attention compares every token with every other: over 1024 points that is ${fmtInt(1024 * 1024)} pairs per layer, over 64 patches ${fmtInt(64 * 64)}.</p>
    <h3>Why it trails, here</h3><p>It starts with no sense of "nearby", which a CNN has built in, so it has to learn that from our laps. It has <b>${tu.params}</b> weights against the CNN's ${cc.params}, and on validation its accuracy flattens while its training loss keeps falling.</p>
    <h3>Since the mid-eval</h3><p>Without the 25-lap cap it went from ${P1(X.capped)} to <b>${P1(X.uncapped)}</b>: more data helps it, but it took ${fmtMin(tu.minutes)} to train against the CNN's ${fmtMin(cc.minutes)}. We asked the TA which type was meant; with no answer yet, we didn't build a second one.</p>`;
};

DRAW.cnn = (box, sl) => {
  // what one output of the last convolution sees, sliding along the lap. Receptive field of models.py's CNN:
  // kernels 9, 7, 5, 5, 3 with strides 2, 2, 1, 2, 1 -> 69 of the 1024 points.
  const K = [9, 7, 5, 5, 3], ST = [2, 2, 1, 2, 1]; let rf = 1, jump = 1; K.forEach((k, i) => { rf += (k - 1) * jump; jump *= ST[i]; });
  const A = D.duel.drivers[0], n = A.speed.length, Lm = D.duel.length_m, rfM = Math.round(rf / 1024 * Lm / 10) * 10;
  const W = 1728, H = 270, s = svg(box, W, H), x = lin(0, n - 1, 0, W), y = lin(0, 340, 225, 15);
  E("path", { d: path(A.speed.map((v, i) => [x(i), y(v)])), fill: "none", stroke: css("--drvA"), "stroke-width": 3 }, s);
  const win = Math.max(2, Math.round(rf / 1024 * n)), r = E("rect", { y: 5, height: 225, width: x(win) - x(0), fill: "rgba(225,6,0,.16)", stroke: css("--red"), "stroke-width": 2 }, s);
  T(s, 0, 262, `LEC's speed around Montréal, 2023. Red: what one output sees, ${rf} of the 1024 points, about ${rfM} m.`, { "font-size": 20 });
  let i = 0; const stepf = () => { r.setAttribute("x", x(i)); i = (i + 1) % (n - win); };
  stepf(); if (!PRINT) every(sl, 40, stepf);
  const m1 = costOf("M1:"), cnn = lad("1D CNN"), tr = costOf("M2: patch Transformer, every");
  sl.querySelector(".cnn-why").innerHTML = `<div><h3>What it is, and what it scored</h3>
    <p>Five convolution blocks slide small filters along the lap (9, 7, 5, 5 and 3 points wide), halving its length three times. An average over the whole lap gives 64 numbers, and a softmax over the two teammates picks one.</p>
    <p style="margin-top:14px"><b>${P1(cnn.v)}</b> of single laps, 3 seeds. <b>${m1.params}</b> weights (the Transformer has ${tr.params}). <b>${fmtMin(m1.minutes)}</b> to train all five folds on a laptop, <b>${m1.ms} ms</b> a lap to run.</p></div>
    <div><h3>Why it fits our data</h3><ul>
    <li><b>Style is local.</b> One output sees about ${rfM} m: one corner's braking, turn-in and exit.</li>
    <li><b>The same filter reads every corner,</b> so a habit learned at one corner counts at all of them, including at circuits it never saw.</li>
    <li><b>Averaging over the lap</b> means corners don't have to line up between circuits.</li>
    <li><b>Small and fast,</b> so three seeds and every control fitted on two laptops.</li>
    <li><b>Its weak spot:</b> it never sees the whole lap at once. The RNNs and the Transformer do, and none did clearly better, so style here is mostly local.</li></ul></div>`;
};

DRAW.tradeoff = (box, sl) => {
  // E24's timed models, minus InceptionTime (left out of the talk). Rule: a model is tied with the CNN when its paired
  // difference with the CNN (T21's tiers) includes zero; ties go to the cheaper model; the rest follow by accuracy.
  const V = D.since.vs_cnn;
  const short = [["M1:", "1D CNN"], ["M7-GRU", "GRU"], ["M7-LSTM, no stem", "LSTM, all 1024 points"], ["M7-LSTM, stride-4", "LSTM with the stem"],
    ["M2: patch Transformer, every", "Transformer"], ["M2: patch Transformer, <=", "Transformer, capped"], ["M4", "Pretrained CNN"], ["C2", "Global log. regression"]];
  const nameOf = m => (short.find(([k]) => m.startsWith(k)) || [, m])[1];
  const C = D.cost.filter(c => !c.model.startsWith("M1b") && c.minutes != null).map(c => {
    const v = V[c.model] || {}, isCnn = c.model.startsWith("M1:");
    return { ...c, acc: c.model.startsWith("M7-GRU") ? lad("Bidirectional GRU").v : c.acc, name: nameOf(c.model), cnn: isCnn,
             tie: isCnn || (v.lo != null && v.lo <= 0 && v.hi >= 0) || v.lo > 0 };
  });
  const ranked = [...C.filter(c => c.tie).sort((a, b) => a.minutes - b.minutes), ...C.filter(c => !c.tie).sort((a, b) => b.acc - a.acc)], win = ranked[0];
  const W = 1000, H = 640, s = svg(box, W, H), g = E("g", {}, s), L = 90, R = W - 30;
  const lx = v => Math.log10(v), x = lin(lx(.1), lx(600), L, R), y = lin(.82, .95, H - 90, 20);
  gridY(g, y, L, R, [.82, .85, .88, .91, .94], v => (100 * v).toFixed(0) + "%");
  axisX(g, v => x(lx(v)), H - 90, [.1, 1, 10, 60, 300], fmtMin, "training time, all five folds (log scale)");
  const front = [...C].sort((a, b) => a.minutes - b.minutes).reduce((f, c) => (!f.length || c.acc > f[f.length - 1].acc) ? [...f, c] : f, []);
  E("path", { d: path(front.map(c => [x(lx(c.minutes)), y(c.acc)])), fill: "none", stroke: css("--line2"), "stroke-width": 2, "stroke-dasharray": "6 6", class: "fade", style: "--del:1.2s" }, g);
  // each dot carries its rank from the table; only the winner and the cheap classical model get a name (the deep models sit close together)
  ranked.forEach((c, i) => {
    const cx = x(lx(c.minutes)), cy = y(c.acc), big = c === win, cl = c.model.startsWith("C");
    E("circle", { cx, cy, r: big ? 16 : 11, fill: cl ? css("--classical") : big ? css("--purple") : c.tie ? css("--modern") : css("--base"),
                  stroke: css("--bg"), "stroke-width": 2, class: "pop", style: `--del:${.2 + i * .08}s` }, g);
    const lab = big ? `1 · ${c.name} ${(100 * c.acc).toFixed(1)}` : cl ? `${i + 1} · ${c.name} ${(100 * c.acc).toFixed(1)}` : String(i + 1);
    T(g, big ? cx - 24 : cl ? cx + 20 : cx, big ? cy + 36 : cl ? cy + 7 : cy - 19, lab, { "text-anchor": big ? "end" : cl ? "start" : "middle",
      "font-size": big ? 24 : 19, "font-weight": big || !cl ? 700 : 400, fill: big ? css("--text") : css("--text2"), class: "fade num", style: `--del:${.4 + i * .08}s` });
  });
  kick(s);
  const tri = lad("Triplet embedding");
  sl.querySelector(".side").innerHTML = `<table class="rank"><tr><th></th><th>Model</th><th style="text-align:right">Acc.</th><th style="text-align:right">Train</th><th style="text-align:right">ms/lap</th></tr>` +
    ranked.map((c, i) => `<tr class="${c === win ? "win" : c.tie ? "tie" : ""}"><td class="n">${i + 1}</td><td>${c.name}</td><td class="n">${(100 * c.acc).toFixed(1)}</td><td class="n">${fmtMin(c.minutes)}</td><td class="n">${/^\d/.test(c.ms) ? c.ms : "–"}</td></tr>`).join("") +
    `</table><p style="margin-top:18px"><b>How we rank:</b> the green rows are level with the CNN (their paired difference with it includes zero), and among those the cheapest wins. The rest follow by accuracy.</p>
    <p>The triplet embedding (${P1(tri.v)}, one seed) is the one model clearly above the CNN; we didn't time it.</p>`;
  sl.querySelector(".trade-title").textContent = win.cnn ? "Nothing we timed is clearly more accurate than the 1D CNN, and it trains fastest of the models it ties with"
    : `${win.name} gives the best accuracy for its cost`;
};

DRAW.design = (box, sl) => {
  const X = D.since, Dz = X.design, R = D.rq, e18 = g => D.e18.find(r => r.group === g).v;
  const rows = [
    ["Compare teammates only", "Name the driver among all twenty", "Among all drivers, a model mostly learns the car", `A CNN names the team from one lap ${P1(Dz.teamid)} of the time; chance is ${P1(Dz.teamid_chance)}`],
    ["Put every lap on distance, at 1024 points", "Time steps, or the 200 points we first proposed", "Point k is then the same place on track in every lap", `CNN ${P1(Dz.grid200)} at 200 points, ${P1(Dz.grid1024)} at 1024`],
    ["Subtract the session's average lap", "Feed the raw traces", "Removes the circuit, the weather and the day's grip, and uses no labels", `CNN ${P1(Dz.uncentred)} → ${P1(Dz.centred)}; logistic regression ${P1(Dz.lr_uncentred)} → ${P1(Dz.lr_centred)}`],
    ["Hold out whole circuits", "A random split of laps", "Laps of one race share fuel, tyres and traffic, so a random split leaks", "Every number in this talk is on circuits never trained on"],
    ["One shared model, a weight row per driver", "A separate classifier per pair", "Pools every pair's laps, and can score pairings it never saw", `New teammate: a pair classifier ${P1(e18("new teammate, same team"))}, the shared model ${P1(R.e17.full.v)}`],
    ["Drop the DRS channel", "Keep every sensor", "In races DRS opens only within 1 s of the car ahead, so it encodes traffic", "Removes a leak, so nothing to measure"],
    ["No time-warping", "Dynamic time warping as a baseline", "Warping lines corners up, which erases where a driver brakes", `Nearest neighbour ${P1(R.where.dtw[0].v)} → ${P1(R.where.dtw[1].v)} with ±250 m of warping`]];
  box.innerHTML = `<table class="dtab"><tr><th style="width:22%">What we did</th><th style="width:19%">The usual way</th><th style="width:30%">Why we didn't</th><th>What it bought us</th></tr>${
    rows.map((r, i) => `<tr style="--del:${.1 + i * .08}s"><td>${r[0]}</td><td>${r[1]}</td><td>${r[2]}</td><td class="ev">${r[3]}</td></tr>`).join("")}</table>
    <div class="recipe"><b>Training, the same for every deep model:</b> AdamW (learning rate 0.002 for the CNN, weight decay 0.01), batches of 256, at most 15 epochs, stopped once accuracy on three held-out validation circuits stopped improving for 2 epochs. Weight decay and early stopping are the regularisers, and stopping on unseen circuits aims at exactly what we test.</div>`;
  kick(box.querySelector(".dtab"));
};

DRAW.also = (box, sl) => {
  const R = D.rq, dr = R.drift, car = l => D.carriers.find(r => r.label === l).v, S26 = D.seasons.find(r => r.year === 2026);
  const old = D.seasons.filter(r => r.year < 2026).map(r => r.m1), neg = w => D.extras.negatives.find(n => n.what.startsWith(w)).line;
  const rows = [
    ["Does style drift within a season?", `A little: the other half of the season costs ${(100 * dr.v).toFixed(1)} points, and a year on a pair's classifier keeps ${P1(dr.ret.v)} of its accuracy.`],
    ["Do long-term teammates converge?", `No: ${R.converge[1].k} of ${R.converge[1].n} pairs move closer, ${pT(R.converge[1].p)}.`],
    ["Is the faster teammate steadier?", `No: ${R.steady[0].k} of ${R.steady[0].n} pair-seasons, ${pT(R.steady[0].p)}.`],
    ["A per-lap risk index", `It failed its own check: laps deleted at pace don't score higher (AUC ${R.auc.v.toFixed(2)}, where 0.5 means no relation).`],
    ["Self-supervised pretraining", `No help: ${neg("Self-supervised")}.`],
    ["Time-warping nearest neighbour (DTW)", `${P1(R.where.dtw[0].v)} → ${P1(R.where.dtw[1].v)} with warping, because it erases where you brake.`],
    ["A triplet embedding with prototypes", `${P1(lad("Triplet embedding").v)}, our best single number (one seed).`],
    ["Throttle clipped at 100", `${P1(car("Everything, throttle clipped at 100"))}: no drop, so the car's throttle quirks aren't the signal.`],
    ["The 2026 cars, within their own season", `${P1(S26.m1)}, inside 2018–25's range of ${P1(Math.min(...old))}–${P1(Math.max(...old))}.`],
    ["Eigen-braking-zones (PCA)", `${P1(lad("Eigen-braking-zones").v)}, below every other classical model.`],
    ["Best wet drive: Turkey 2021", `VER beat PER on ${R.wet.share}% of their wet laps, and all of his gain came in the braking zones.`]];
  const go = ["xdrift", "xconverge", "xsteady", "xrisk", "xpretrain", "xdtw", "xtriplet", "xclip", "xseasons", "xeigen", "xturkey"];
  box.innerHTML = ""; const g = document.createElement("div"); g.className = "also"; box.appendChild(g);
  rows.forEach((r, i) => {
    const e = document.createElement("div"); e.style.setProperty("--del", `${.1 + i * .06}s`); e.innerHTML = `<div class="aq">${r[0]}</div><div class="aa">${r[1]}</div>`;
    e.addEventListener("click", ev => { if (document.body.classList.contains("overview")) return; ev.stopPropagation(); const k = slideOf(go[i]); if (k >= 0) jumpTo(k); });
    g.appendChild(e);
  });
  kick(g);
};

DRAW.limits = (box, sl) => {
  const C = D.since.compute, A = D.since.data_access, R = D.rq, wet = D.rain.find(r => r.label === "CNN on wet laps only"), dry = D.rain.find(r => r.label === "CNN trained on dry laps");
  const mid = C.mid_neel + C.mid_aakarsh, tot = Math.round((mid + C.after_est) / 10) * 10;
  const rows = [
    ["Compute: no GPU", `About <b>${tot} hours</b> of laptop CPU in all: ${mid} h measured by the mid-eval (Neel ${C.mid_neel} h training the deep models, Aakarsh ${C.mid_aakarsh} h, mostly the download) and about ${C.after_est} h planned since, at most 8 threads, mostly overnight. So most models have one seed, tuning used fold 0 only, and two pretraining seeds (~${C.e11_cut_h} h) were cut.`],
    ["Data: a paid sign-in", `In ${A.since} F1 closed its timing feed, and FastF1 now needs an <b>${A.service}</b> account. We paid for a subscription${A.price ? ` (${A.price})` : ""} on Aakarsh's account; each sign-in lasts about ${A.token_days} days. Until then the ${A.blocked} were blocked.`],
    ["Few wet races", `A CNN trained on wet laps alone gets ${P1(wet.wet)} on wet races, below the dry-trained CNN's ${P1(dry.wet)}: too few wet laps to learn from.`],
    ["Small samples where it matters", `The new-teammate answer rests on ${R.e17.full.n} first-time pairings and ${R.e25.full.n} continuing 2026 pairs, so its intervals are wide.`],
    ["What the data can't see", `Throttle and brake come at about ${A.sample_hz} Hz, the brake only as on or off, with no steering and no distance to the wall. A real risk index needs those.`],
    ["Driver, or the driver's setup?", "Teammates share a car, but each picks some of its setup. A setup preference is still the driver's choice, but we can't separate it from technique."]];
  box.innerHTML = ""; const g = document.createElement("div"); g.className = "lims"; box.appendChild(g);
  rows.forEach((r, i) => { const e = document.createElement("div"); e.style.setProperty("--del", `${.1 + i * .1}s`); e.innerHTML = `<div class="ll">${r[0]}</div><div class="lt">${r[1]}</div>`; g.appendChild(e); });
  kick(g);
};

DRAW.future = (box, sl) => {
  const R = D.rq, w = R.where, S26 = D.seasons.find(r => r.year === 2026), port = s => D.portability.find(r => r.rung.startsWith(s)).share;
  const cnnC = D.curves.lines.find(l => l.model.startsWith("M1")).pts, k50 = D.curves.ks.indexOf("50"), stb = ctl("Pedals only");
  const rows = [
    ["Recognise a driver the model has never seen, from one session of laps", `The CNN gets ${P1(cnnC[k50][0])} from only 50 laps per driver and season, and the triplet embedding (${P1(lad("Triplet embedding").v)}) already decides by distance to a driver's prototype.`, "One retrain per held-out group of drivers: GPU time"],
    ["Which habits pay: tie style to lap time", `Style sits in the braking zones (${w.ig.toFixed(0)}% of the attribution), and in Turkey 2021 all of VER's gain over PER came there.`, "Time models per corner, and an engineer to check the readings"],
    ["Follow style through a rule change", `The 2026 cars keep ${(100 * port("new regulations")).toFixed(0)}% of the margin, and within 2026 teammates are as distinct as before (${P1(S26.m1)}).`, "The rest of the 2026 season, so the paid feed"],
    ["Junior series and simulators", `Speed and pedals alone get ${P1(stb.m)}, so the method doesn't need F1-only channels.`, "F2, F3 or sim-league data, from a partner who has it"]];
  box.innerHTML = `<table class="dtab"><tr><th style="width:28%">Direction</th><th style="width:46%">Why we think it can work</th><th>What it needs</th></tr>${
    rows.map((r, i) => `<tr style="--del:${.1 + i * .1}s"><td>${r[0]}</td><td>${r[1]}</td><td>${r[2]}</td></tr>`).join("")}</table>
    <div class="askline"><b>Worth writing up:</b> teammates as the control, plus the seat placebo and the sensor-only ceiling, make a clean test of whether it's really the driver.</div>
    <div class="askline" style="margin-top:12px"><b>Our ask:</b> GPU hours for the runs we cut, and an introduction to anyone working on motorsport data.</div>`;
  kick(box.querySelector(".dtab"));
};


/* ---------- detail slides: each item on slide 22 opens one (no number; → or B goes back) ---------- */
const HIDDEN = sl => sl.dataset.hidden === "1";
const sideOf = (sl, html) => { sl.querySelector(".side").innerHTML = html; };

DRAW.xdrift = (box, sl) => {
  const dr = D.rq.drift;
  miniSigns(box, [
    { label: "Pair-seasons where the other half of the season costs accuracy", k: dr.k, n: dr.n, p: dr.p },
    { label: "Drivers closer to their own other seasons than to their teammate", k: dr.self_k, n: dr.self_n, p: dr.self_p }], 1000);
  sideOf(sl, `<div class="big">−${(100 * dr.v).toFixed(1)}</div><p>points when a model is trained on one half of a season and tested on the other, compared with one trained on alternate races: <b>[−${(100 * dr.hi).toFixed(1)}, −${(100 * dr.lo).toFixed(1)}]</b>.</p>
    <h3>How we measured it</h3><p>A logistic regression per pair-season, trained on the early races and tested on the late ones (and the reverse), against one trained on odd races and tested on even ones. The difference is the drift.</p>
    <h3>A year later</h3><p>A pair's classifier reused the next season keeps <b>${P1(dr.ret.v)}</b> ${ciT(dr.ret)} of its accuracy (${dr.ret_n} pairs).</p>
    <h3>Not shown</h3><p>Drivers aren't clearly closer to their own other seasons than to their teammate: ${dr.self_k} of ${dr.self_n}, ${pT(dr.self_p)}.</p>`);
};

DRAW.xconverge = (box, sl) => {
  const C = D.rq.converge;
  miniSigns(box, C.map((m, i) => ({ label: `Pairs whose ${["logistic-regression accuracy falls", "style distance shrinks", "CNN accuracy falls"][i]} over the years`, k: m.k, n: m.n, p: m.p })), 1000);
  sideOf(sl, `<div class="big">No</div><p>On none of three measures do long-term teammates become harder to tell apart.</p>
    <h3>How we measured it</h3><p>Pairs who stayed together for two or more seasons. For each pair, the slope of each measure against seasons together. Converging would make the slopes negative; a sign test asks whether most pairs go that way.</p>
    <h3>Closest to a trend</h3><p>The style distance: ${C[1].k} of ${C[1].n} pairs move closer, ${pT(C[1].p)}. Not enough.</p>
    <h3>Why even a trend wouldn't prove copying</h3><p>Years together also bring car changes and experience; the 2022 rule change falls inside VER–PER and LEC–SAI.</p>`);
};

DRAW.xsteady = (box, sl) => {
  const St = D.rq.steady;
  miniSigns(box, St.map(m => ({ label: `Pair-seasons where the faster driver is ${m.what}`, k: m.k, n: m.n, p: m.p })), 1000);
  sideOf(sl, `<div class="big">No</div><p>The faster teammate is the steadier one in about half the pair-seasons, which is what chance gives.</p>
    <h3>How we measured it</h3><p>Faster: the lower median lap time in the race. Steadier lap to lap: a smaller spread of his clean-air race lap times. Steadier corner to corner: a smaller spread of his times through each braking zone.</p>
    <h3>The result</h3><p>${St[0].k} of ${St[0].n} (${pT(St[0].p)}) and ${St[1].k} of ${St[1].n} (${pT(St[1].p)}): neither is below 0.05.</p>`);
};

DRAW.xrisk = (box, sl) => {
  const A = D.since.auc_all, R = D.rq;
  miniDots(box, [
    { ...R.auc, label: "Qualifying, laps deleted at pace", c: css("--purple"), strong: true },
    { ...A.q, label: "Qualifying, every deleted lap", c: css("--base") },
    { ...A.rs, label: "Races and sprints, every deleted lap", c: css("--base") }],
    { lo: .2, hi: .7, step: .1, W: 1000, Lw: 400, refs: [{ v: .5, label: "0.5 = no relation", c: css("--yellow") }], tfmt: t => t.toFixed(1), vfmt: v => v.toFixed(3) });
  sideOf(sl, `<h3 style="margin-top:0">What the index is</h3><p>For each lap, two parts. <b>Commitment:</b> how late it brakes, how fast it carries through the apex and how early it gets back on the throttle, compared with the session's other laps at each corner. <b>Corrections:</b> quick lifts of the throttle that few drivers make at that spot. Risk is their average.</p>
    <h3>The check we wrote first</h3><p>Laps the stewards deleted for track limits should score higher on risk. The AUC is the chance a deleted lap outscores a kept one; 0.5 means no relation.</p>
    <h3>It failed</h3><p>Every version is at or below 0.5. Most deleted laps are abandoned, so slow; the fair test, laps deleted while still pushing, gives <b>${R.auc.v.toFixed(3)}</b>: no relation. So we claim nothing from the index, including that the faster driver usually scores higher on it (lower in only ${R.risk[0]} of ${R.risk[1]} pair-seasons).</p>`);
};

DRAW.xpretrain = (box, sl) => {
  const Cv = D.curves, keep = [["M1", "CNN from scratch", css("--modern"), 5], ["M4 fine", "Pretrained, then fine-tuned", css("--yellow"), 3.5], ["M4 probe", "Pretrained, frozen", css("--base"), 3.5]];
  lineChart(box, { xs: Cv.ks, xlab: Cv.ks, ylo: .55, yhi: 1, W: 1000, H: 600, xlabel: "training laps per driver and pair-season",
    lines: keep.map(([k, name, color, w], i) => ({ name, color, w, dy: [-12, 14, 0][i], pts: Cv.lines.find(l => l.model.startsWith(k)).pts.map(p => ({ v: p[0], lo: p[1], hi: p[2] })) })) });
  const g = k => Cv.lines.find(l => l.model.startsWith(k)).pts, sc = g("M1"), ft = g("M4 fine"), fr = g("M4 probe"), last = sc.length - 1;
  sideOf(sl, `<h3 style="margin-top:0">What we tried</h3><p>First train the CNN without labels: hide stretches of a lap and make it fill them in. Then fine-tune it to name the driver. The idea is that it learns what laps look like first, which should help when labelled laps are few.</p>
    <h3>What happened</h3><p>It stays below training from scratch at every size: <b>${P1(ft[0][0])}</b> against ${P1(sc[0][0])} with 10 laps per driver, <b>${P1(ft[last][0])}</b> against ${P1(sc[last][0])} with every lap. Frozen (only the last layer trained): ${P1(fr[last][0])}.</p>
    <h3>Our best explanation</h3><p>Filling in a lap rewards learning what every lap shares, the circuit and the car, not the small differences between two drivers.</p>
    <p class="small">One seed: two more would have cost about ${D.since.compute.e11_cut_h} hours to confirm a negative.</p>`);
};

DRAW.xdtw = (box, sl) => {
  const d = D.rq.where.dtw;
  miniDots(box, [
    { ...d[0], label: "Nearest neighbour on speed, no warping", c: css("--classical"), strong: true },
    { ...d[1], label: "… with up to ±250 m of warping", c: css("--base") },
    { ...lad("1D CNN"), label: "1D CNN, for reference", c: css("--modern") }], { lo: .5, hi: 1, step: .1, W: 1000, Lw: 400, refs: [{ v: .5, label: "chance" }] });
  sideOf(sl, `<h3 style="margin-top:0">What DTW is</h3><p>Dynamic time warping compares two sequences that may be out of step, by stretching and squeezing one along the track so that its corners line up with the other's. "Nearest neighbour with DTW" is a classic strong baseline for time series.</p>
    <h3>What happened</h3><p>Allowing warping lowers nearest neighbour from <b>${P1(d[0].v)}</b> to <b>${P1(d[1].v)}</b>.</p>
    <h3>Why</h3><p>Lining corners up moves them, and that hides exactly what separates two drivers: where each one brakes. So we kept DTW as a probe of this one idea, and dropped the warping augmentations our proposal planned.</p>`);
};

DRAW.xtriplet = (box, sl) => {
  const t = lad("Triplet embedding"), v = D.since.vs_cnn["M5: triplet embedding + prototypes"];
  miniDots(box, [
    { ...t, label: "Triplet embedding, 1 seed", c: css("--purple"), strong: true },
    { ...lad("Bidirectional GRU"), label: "GRU, 3 seeds", c: css("--modern") },
    { ...lad("1D CNN"), label: "1D CNN, 3 seeds", c: css("--modern") }], { lo: .9, hi: .97, step: .01, W: 1000, Lw: 360 });
  sideOf(sl, `<div class="big">${P1(t.v)}</div><p>of single laps, and ${P1(t.pairs)} on same-lap pairs.</p>
    <h3>How it works</h3><p>A CNN trained on three laps at a time: an anchor, another lap by the same driver, and a lap by someone else. It learns to put the first two close together and the third further away. Each driver's <b>prototype</b> is the average of his laps in that space; a new lap goes to the nearer of the two teammates' prototypes.</p>
    <h3>How sure are we?</h3><p>Against the CNN, paired over circuits: <b>${sgn(v.v)} points [${sgn(v.lo)}, ${sgn(v.hi)}]</b>, clearly above. But it's one seed, and we didn't time it.</p>
    <h3>Why it's interesting</h3><p>Deciding by distance to a prototype is exactly what you'd need to recognise a driver the model has never seen (slide 24).</p>`);
};

DRAW.xclip = (box, sl) => {
  const c = l => D.carriers.find(r => r.label === l);
  hbars(box, [{ label: "Everything", v: c("Everything").v }, { label: "Throttle clipped at 100", v: c("Everything, throttle clipped at 100").v },
    { label: "Sensor quirks only", v: c("The car's sensor quirks only (log. regression)").v, art: true }], { W: 1000, H: 380, L: 330, color: r => r.art ? css("--base") : css("--modern") });
  sideOf(sl, `<h3 style="margin-top:0">Why we tested it</h3><p>Some cars log full throttle as slightly more or less than 100. If the model used such quirks, it would be reading the car, not the driver.</p>
    <h3>What we did</h3><p>Capped every throttle value at 100 and retrained the CNN.</p>
    <h3>What happened</h3><p>No drop: <b>${P1(c("Everything, throttle clipped at 100").v)}</b> against ${P1(c("Everything").v)}. And a model given only the sensor quirks gets ${P1(c("The car's sensor quirks only (log. regression)").v)} (slide 10).</p>`);
};

DRAW.xeigen = (box, sl) => {
  miniDots(box, ["Lap time only", "Eigen-braking-zones", "Logistic regression", "1D CNN"].map(l => {
    const r = lad(l); return { ...r, label: l, c: l === "Eigen-braking-zones" ? css("--purple") : r.fam === "mo" ? css("--modern") : r.fam === "cl" ? css("--classical") : css("--base"), strong: l === "Eigen-braking-zones" }; }),
    { lo: .45, hi: 1, step: .1, W: 1000, Lw: 330, refs: [{ v: .5, label: "chance" }] });
  sideOf(sl, `<h3 style="margin-top:0">What it is</h3><p>PCA (principal component analysis) on the braking-zone traces: it finds the few shapes that explain most of the variation across all laps (the "eigen-zones"). Each lap is then described by 8 numbers, how much of each shape it has, and a logistic regression uses those.</p>
    <h3>What happened</h3><p><b>${P1(lad("Eigen-braking-zones").v)}</b>, below every other classical model.</p>
    <h3>Why</h3><p>The biggest shapes of variation are the ones every driver shares, like how sharp the corner is. The small differences between two teammates are not among them.</p>`);
};

DRAW.xturkey = (box, sl) => {
  const W = D.rq.wet;
  box.innerHTML = `<div class="turk"><div><b>${W.share}%</b><span>of the wet laps they both drove, Verstappen was faster</span></div>
    <div><b>${W.mean.toFixed(3)} s</b><span>his mean advantage per lap</span></div>
    <div><b>+${W.zones.toFixed(3)} s</b><span>gained in the braking zones alone: more than the whole gap, so he lost a little elsewhere</span></div></div>`;
  sideOf(sl, `<h3 style="margin-top:0">How the race was chosen</h3><p>By a rule fixed before we looked at any model: the race where one teammate pair had the most wet laps that passed our wet-lap filter. That was Turkey 2021, Pérez and Verstappen.</p>
    <h3>What it shows</h3><p>On a wet track the same picture holds as in the dry: the difference between the two drivers lives in the braking zones.</p>
    <h3>Careful</h3><p>It's one race, a case study to make the wet result concrete, not a test.</p>`);
};

DRAW.xseasons = (box, sl) => DRAW.seasons(box, sl);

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
const MAIN = slides.findIndex(s => s.dataset.draw === "close") + 1;   // slides after the close are backup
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
    const lap = document.createElement("div"); lap.className = "lapc";
    lap.innerHTML = i < MAIN ? `LAP <b>${String(i + 1).padStart(2, "0")}</b>/${String(MAIN).padStart(2, "0")}` : HIDDEN(sl) ? "DETAIL" : "BACKUP";
    const sec = document.createElement("div"); sec.className = "sectors";
    sec.innerHTML = PARTS.slice(1).map((p, k) => `<div class="${k + 1 < part ? "done" : k + 1 === part ? "now" : ""}"><span>${p}</span></div>`).join("");
    sl.appendChild(sec); sl.appendChild(lap);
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
  if (jumpBack && i !== jumpBack.to) jumpBack = null;   // wandered off: forget the way back
  document.getElementById("backlink").classList.toggle("on", !!jumpBack);
  cur = i; step = k; applyStep(sl, k);
  history.replaceState(null, "", "#" + (i + 1));
  const cnt = document.getElementById("count");
  if (cnt) cnt.innerHTML = i < MAIN ? `LAP <b>${String(i + 1).padStart(2, "0")}</b>/${String(MAIN).padStart(2, "0")}` : HIDDEN(sl) ? "DETAIL" : "BACKUP";
  const nb = document.getElementById("notesbox"), notes = sl.querySelector(".notes");
  nb.innerHTML = `<h3>Notes · slide ${i + 1}${k ? " · build " + k : ""}</h3>` + (notes ? notes.innerHTML : "<p>—</p>");
}
let jumpBack = null;                                   // a click-through (feedback, a question's evidence) remembers where it came from
function jumpTo(k) { jumpBack = { i: cur, k: step, to: k }; show(k); toast("→ at the end, or B, comes back"); }
function goBack() { if (!jumpBack) return false; const j = jumpBack; jumpBack = null; show(j.i, j.k); return true; }
function next() {
  if (step < nsteps(slides[cur])) return show(cur, step + 1, false);
  if (goBack()) return;
  if (HIDDEN(slides[cur])) { const a = slideOf("also"); return show(a, nsteps(slides[a])); }   // a detail slide opened some other way
  let j = cur + 1; while (j < slides.length && HIDDEN(slides[j])) j++;
  if (j < slides.length) show(j, 0);
}
function prev() {
  if (step > 0) return show(cur, step - 1, false);
  if (HIDDEN(slides[cur])) { if (!goBack()) { const a = slideOf("also"); show(a, nsteps(slides[a])); } return; }
  let j = cur - 1; while (j >= 0 && HIDDEN(slides[j])) j--;
  if (j >= 0) show(j, nsteps(slides[j]));
}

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
    else if (e.key === "q" || e.key === "Q") { const k = slides.findIndex(s => s.dataset.draw === "rq"); if (k >= 0 && k !== cur) jumpTo(k); }
    else if (e.key === "b" || e.key === "B") goBack();
    else if ((e.key === "ArrowUp" || e.key === "ArrowDown") && slides[cur]._pick) { e.preventDefault(); slides[cur]._pick(e.key === "ArrowUp" ? -1 : 1); }
    else if (e.key === "Home") show(0); else if (e.key === "End") { let j = slides.length - 1; while (j > 0 && HIDDEN(slides[j])) j--; show(j); }
  });
  document.querySelector(".stage").addEventListener("click", e => {
    if (document.body.classList.contains("overview")) {
      const sl = e.target.closest(".slide"); if (sl) { toggleOverview(false); show(slides.indexOf(sl)); }
    } else next();
  });
  // The control bar shows only while the mouse is within 120 px of it, so moving the
  // mouse while presenting doesn't flash it over the slide; it hides 0.4 s after leaving.
  const bar = document.querySelector(".controls"); let uiT;
  addEventListener("mousemove", e => {
    const r = bar.getBoundingClientRect();
    const dx = Math.max(r.left - e.clientX, 0, e.clientX - r.right), dy = Math.max(r.top - e.clientY, 0, e.clientY - r.bottom);
    clearTimeout(uiT);
    if (Math.hypot(dx, dy) < 120) document.body.classList.add("ui");
    else uiT = setTimeout(() => document.body.classList.remove("ui"), 400);
  });
  document.documentElement.addEventListener("mouseleave", () => { clearTimeout(uiT); document.body.classList.remove("ui"); });
  const on = (id, f) => { const b = document.getElementById(id); if (b) b.addEventListener("click", e => { e.stopPropagation(); f(); b.blur(); }); };
  on("b-prev", prev); on("b-next", next); on("b-over", () => toggleOverview()); on("b-theme", cycleTheme); on("b-full", toggleFull); on("b-notes", toggleNotes); on("b-rq", () => { const k = slides.findIndex(s => s.dataset.draw === "rq"); if (k >= 0 && k !== cur) jumpTo(k); }); on("backlink", goBack);
  document.addEventListener("fullscreenchange", () => document.getElementById("b-full").setAttribute("aria-pressed", !!document.fullscreenElement));
  show((parseInt(location.hash.slice(1)) || 1) - 1);
}
