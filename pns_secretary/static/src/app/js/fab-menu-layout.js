/* SPDX-License-Identifier: Apache-2.0 */
/* Geometry from docs/design/pwa/fab-menu-layout.js — do not rewrite. */
(function (global) {
// FAB two-level menu — layout solver (FAN + LIST). No dependencies.
// Units: CSS px, degrees. Screen coords: x right, y down.
// Bearing β: compass (0 = N, clockwise). Tilt φ = β − 270 (0 = pointing W, 75 = cap).

const CFG = {
  h: 44,            // pill thickness (fallbacks 40, 36)
  g: 4,             // air between pills
  phiMax: 75,       // no pill steeper than this (never vertical)
  axis: 337.5,      // preferred deployment bearing (NNW)
  soloBearing: 315, // chosen kind rotates here when its siblings hide (FAN)
  listOverlap: 0.5, // LIST: child stack right edge = parent.left + parent.w * 0.5
};

const rad = d => d * Math.PI / 180;

// ---- geometry: pill = stadium (segment + radius h/2) --------------------------
function seg(R) { // R: {cx, cy, w, h, a}
  const hl = Math.max(0, (R.w - R.h) / 2), c = Math.cos(rad(R.a)), s = Math.sin(rad(R.a));
  return [[R.cx - hl * c, R.cy - hl * s], [R.cx + hl * c, R.cy + hl * s]];
}
function psd(p, a, b) {
  const dx = b[0] - a[0], dy = b[1] - a[1], L = dx * dx + dy * dy;
  let t = L ? ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L : 0; t = Math.max(0, Math.min(1, t));
  return Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy);
}
const ori = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
function ssd(a, b, c, d) {
  const o1 = ori(a, b, c), o2 = ori(a, b, d), o3 = ori(c, d, a), o4 = ori(c, d, b);
  if (o1 * o2 < 0 && o3 * o4 < 0) return 0;
  return Math.min(psd(a, c, d), psd(b, c, d), psd(c, a, b), psd(d, a, b));
}
const hitPills = (A, B, g) => { const [a, b] = seg(A), [c, d] = seg(B); return ssd(a, b, c, d) < A.h / 2 + B.h / 2 + g; };
const hitCircle = (R, C, g) => { const [a, b] = seg(R); return psd([C.cx, C.cy], a, b) < C.r + R.h / 2 + g; };
const hitAny = (R, obs, g) => obs.some(o => o.r != null ? hitCircle(R, o, g) : hitPills(R, o, g));

function corners(R) {
  const c = Math.cos(rad(R.a)), s = Math.sin(rad(R.a)), hw = R.w / 2, hh = R.h / 2;
  return [[-hw, -hh], [hw, -hh], [hw, hh], [-hw, hh]].map(([x, y]) => [R.cx + x * c - y * s, R.cy + x * s + y * c]);
}
// zone: {xMin,xMax,yMin,yMax, tx,ty,R}  (rect between app bar and dock ∩ thumb disk around FAB centre)
function overflow(R, Z) {
  return corners(R).reduce((s, [x, y]) => s
    + Math.max(0, Z.xMin - x) + Math.max(0, x - Z.xMax) + Math.max(0, Z.yMin - y) + Math.max(0, y - Z.yMax)
    + Math.max(0, Math.hypot(x - Z.tx, y - Z.ty) - Z.R), 0);
}

// Pill k on bearing β, inner end at distance r from pivot P, reading toward P.
function fanRect(P, beta, r, L, h) {
  const phi = beta - 270, d = r + L / 2;
  return { cx: P.x - d * Math.cos(rad(phi)), cy: P.y - d * Math.sin(rad(phi)), w: L, h, a: phi };
}
// Convergence point of a parent: FAB → its centre; pill → centre of its outer (tip) cap.
function tipCentre(R) {
  if (R.r != null) return { x: R.cx, y: R.cy };
  const p = seg(R)[0]; return { x: p[0], y: p[1] };
}
// Two stadiums Δ apart clear each other when r ≥ r*(Δ).
const rStar = (d, h, g) => (h + g) / (2 * Math.sin(rad(d) / 2)) - h / 2;

// ---- FAN ---------------------------------------------------------------------
// P: convergence point; Ls: pill lengths (document order, k=0 steepest); obs: parent shapes; Z: zone.
function solveFan(P, Ls, obs, Z, cfg = CFG) {
  const N = Ls.length, bMax = 270 + cfg.phiMax; let fallback = null;
  for (const bMin of [270, 240]) for (const h of [cfg.h, 40, 36]) {
    let best = null; const cache = {};
    const clear = (b, L) => { const k = b.toFixed(2) + '|' + L; if (cache[k] != null) return cache[k];
      let r = 0; while (r < 400 && hitAny(fanRect(P, b, r, L, h), obs, cfg.g)) r++; return (cache[k] = r); };
    const hi = N > 1 ? Math.min(45, (bMax - bMin) / (N - 1)) : 0;
    for (let d = hi; d >= (N > 1 ? 4 : 0); d -= 0.5) {
      const A = (N - 1) * d, c = N > 1 ? Math.min(cfg.axis, bMax - A / 2) : Math.min(cfg.axis, bMax);
      if (c - A / 2 < bMin - 1e-6) { if (N === 1) break; continue; }
      const bs = Ls.map((_, k) => c + A / 2 - k * d);
      let r = Math.max(N > 1 ? rStar(d, h, cfg.g) : 0, ...bs.map((b, k) => clear(b, Ls[k])));
      let rects, guard = 0;
      for (;;) { // common ring: grow r for everyone until no pair touches
        rects = bs.map((b, k) => fanRect(P, b, r, Ls[k], h));
        let bad = false;
        for (let i = 0; i < N && !bad; i++) for (let j = i + 1; j < N; j++) if (hitPills(rects[i], rects[j], cfg.g)) { bad = true; break; }
        if (!bad || guard++ > 600) break; r += 1;
      }
      const v = rects.reduce((s, R) => s + overflow(R, Z), 0), reach = r + Math.max(...Ls);
      const sol = { h, d, c, bs, r, rects, reach, v, score: reach + Math.abs(c - cfg.axis) };
      if (v < 0.5) { if (!best || sol.score < best.score) best = sol; }
      else if (!fallback || v < fallback.v) fallback = sol;
      if (N === 1) break;
    }
    if (best) return { ...best, ok: true };
  }
  return { ...fallback, ok: false }; // least overflow; log it
}

// ---- LIST --------------------------------------------------------------------
// parent: {cx,cy,w,h}; topDown: document order from the top (kinds, and
// Crear / Modificar / Listar). Off, k=0 sits next to the mother.
function solveList(parent, Ls, Z, { topDown = false } = {}, cfg = CFG) {
  const h = cfg.h, g = cfg.g, N = Ls.length, H = N * h + (N - 1) * g;
  const left = parent.cx - parent.w / 2, top = parent.cy - parent.h / 2;
  let right = left + parent.w * cfg.listOverlap, bottom = top - g;
  if (bottom - H < Z.yMin) { bottom = Z.yMin + H; right = left - g; } // no room above → beside the parent
  const rects = Ls.map((L, k) => ({ cx: right - L / 2, cy: bottom - h / 2 - (topDown ? N - 1 - k : k) * (h + g), w: L, h, a: 0 }));
  return { rects, ok: bottom <= Z.yMax && right - Math.max(...Ls) >= Z.xMin };
}

// ---- both levels ---------------------------------------------------------------
// fab: {cx,cy,r}; kindLs/jobLs: measured pill widths; sel: chosen kind index or null.
function solveMenu({ layout, fab, kindLs, jobLs, sel, Z }, cfg = CFG) {
  const fabRect = { cx: fab.cx, cy: fab.cy, w: fab.r * 2, h: fab.r * 2, a: 0 };
  let L2, L3 = null, P3 = null;
  if (layout === 'fan') {
    L2 = solveFan({ x: fab.cx, y: fab.cy }, kindLs, [fab], Z, cfg);
    if (sel != null) {
      const o = L2.rects[sel];
      const solo = fanRect({ x: fab.cx, y: fab.cy }, cfg.soloBearing, L2.r, o.w, o.h); // same r, rotate to 315°
      L2 = { ...L2, rects: L2.rects.map((R, i) => i === sel ? solo : R) };
      P3 = tipCentre(solo);
      L3 = solveFan(P3, jobLs, [solo, fab], Z, cfg);
    }
  } else {
    L2 = solveList(fabRect, kindLs, Z, { topDown: true }, cfg);
    if (sel != null) {
      const nearest = L2.rects[L2.rects.length - 1]; // closest to the mother
      const solo = listSolo(nearest, L2.rects[sel]);
      L2 = { ...L2, rects: L2.rects.map((R, i) => i === sel ? solo : R) };
      P3 = { x: solo.cx, y: solo.cy };
      L3 = solveList(solo, jobLs, Z, { topDown: true }, cfg);
    }
  }
  return { L2, L3, P2: { x: fab.cx, y: fab.cy }, P3 };
}

// LIST: the chosen kind sits where the nearest sibling sat, same right edge.
function listSolo(nearest, chosen) {
  const right = nearest.cx + nearest.w / 2;
  return { cx: right - chosen.w / 2, cy: nearest.cy, w: chosen.w, h: nearest.h, a: 0 };
}

// Pill width: text + 2·18 padding (+ 20 icon + 8 gap at level 3). Measure after fonts load.
function measure(labels, { icon = false, font = '600 16px Roboto, sans-serif' } = {}) {
  const ctx = (measure._c ||= document.createElement('canvas').getContext('2d')); ctx.font = font;
  return labels.map(t => Math.ceil(ctx.measureText(t).width) + 36 + (icon ? 28 : 0));
}

// Apply to DOM. closedAt = pivot the item collapses onto when closed.
function applyItem(el, R, open, closedAt, i) {
  const x = open ? R.cx - R.w / 2 : closedAt.x - R.w / 2, y = open ? R.cy - R.h / 2 : closedAt.y - R.h / 2;
  el.style.setProperty('--w', R.w + 'px'); el.style.setProperty('--h', R.h + 'px');
  el.style.setProperty('--x', x + 'px'); el.style.setProperty('--y', y + 'px');
  el.style.setProperty('--a', R.a + 'deg'); el.style.setProperty('--i', i);
  el.dataset.open = open;
}

global.FabMenuLayout = {
    CFG: CFG,
    fanRect: fanRect,
    tipCentre: tipCentre,
    solveFan: solveFan,
    solveList: solveList,
    solveMenu: solveMenu,
    listSolo: listSolo,
    measure: measure,
    applyItem: applyItem
};
}(this));
