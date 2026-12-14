/* Hair, head coverings and facial hair for the Lifeucate cast. Authored for a head of radius 1.0 at the head origin (+Z forward, +Y up);
   the game scales uniformly by the character's head radius. Curls are helical lofts, locks are tapered ribbons, braids are plaited tubes,
   buns and turbans are coiled lofts. All colour is white-to-grey vertex shading (root dark, tip light, contact dark): the game tints. */
import * as THREE from 'three';
import { headPoint, surfacePoint, dirAE, rng } from './head.mjs';
import { Builder, sweep, helix, spline, flow, cap, ball, grid, clearHead, noise3 } from './sweep.mjs';

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const sst = (a, b, x) => { const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
const rc = (t) => { const g = 0.6 + 0.4 * Math.pow(t, 0.75); return [g, g, g]; };
export const HL = {
  normal: (az) => { const a = Math.abs(az); return a < 50 ? 30 - a * 0.15 : a < 110 ? 22 - (a - 50) * 0.5 : -8 - (a - 110) * 0.4; },
  high: (az) => { const a = Math.abs(az); return a < 50 ? 40 : a < 110 ? 28 - (a - 50) * 0.3 : 5; },
  low: (az) => { const a = Math.abs(az); return a < 50 ? 24 : a < 100 ? 8 - (a - 50) * 0.1 : -20 - (a - 100) * 0.2; }
};
const faceZone = (az, el, faceAz, faceEl) => Math.abs(az) < faceAz && el < faceEl;

/* One ringlet: a helix around a short bent axis that leaves the scalp. */
function curl(B, az, el, o) {
  const s = surfacePoint(az, el, o.R || 1, o.push === undefined ? 0.02 : o.push), n = s.normal, len = o.len, n_ = o.n || 9;
  const P = []; for (let i = 0; i < n_; i++) { const t = i / (n_ - 1); P.push(s.pos.clone().addScaledVector(n, len * t).add(V(0, -(o.droop || 0.18) * len * t * t, 0))); }
  const H = spline(helix(P, o.turns || 1.5, (t) => o.r * (1 - 0.3 * t), o.phase || 0, V(0, 1, 0.01)), Math.round(n_ * 1.6));
  const base = o.col || rc; sweep(B, H, { sides: o.sides || 7, w: (t) => o.tr * (t < 0.15 ? 0.7 + 2 * t : 1) * (1 - 0.55 * Math.pow(t, 1.8)) + 0.004, col: (t) => { const c = base(0.25 + 0.75 * t); return c; }, n0: n });
}
/* A cascading ringlet strand: flows from the scalp and falls, with a helix of fixed pitch around it. */
function strand(B, az, el, o) {
  const s = surfacePoint(az, el, 1, 0.02), dir = s.normal.clone().multiplyScalar(0.7).add(V(0, -0.25, 0)).add(V(Math.sin(az * Math.PI / 180) * 0.25, 0, Math.cos(az * Math.PI / 180) * 0.1));
  const path = spline(flow(s.pos, dir, { steps: o.steps, step: o.step, g: o.g || 0.2, clear: 0.14, yMin: o.yMin, curl: 0.02, ph: o.ph }), o.n), len = o.steps * o.step;
  const H = spline(helix(path, Math.max(2, len / (o.pitch || 0.3)), (t) => o.r * (0.85 + 0.25 * Math.sin(t * 5)) * (1 - 0.2 * t), o.ph || 0, s.normal), Math.round(path.length * 1.35));
  sweep(B, H, { sides: 6, w: (t) => o.tr * (t < 0.1 ? 0.7 + 3 * t : 1) * (1 - 0.5 * Math.pow(t, 2)) + 0.004, col: (t) => rc(0.15 + 0.85 * t), n0: s.normal });
}
function lock(B, path, w, th, o) { sweep(B, path, Object.assign({ sides: 6, w: (t) => w * (t < 0.12 ? 0.55 + t * 3.7 : 1) * (1 - Math.pow(t, 3) * 0.96) + 0.003, th: (t) => th * (1 - Math.pow(t, 2.5) * 0.9) + 0.003, col: (t) => rc(t) }, o || {})); }

/* ------------------------------------------------------------------ styles */
const S = {};
S.buzz = () => { const B = new Builder(); cap(B, { hairline: HL.normal, thick: (az, el) => 0.028, lump: (az, el) => 0.006 * noise3(az * 0.1, el * 0.1, 1), na: 48, nv: 12 }); return B; };
S.curly_short = () => {
  const B = new Builder(), r = rng(7); cap(B, { hairline: HL.normal, thick: 0.06, na: 48, nv: 12, lump: (az, el) => 0.02 * noise3(az * 0.08, el * 0.1, 8) });
  const N = 30; for (let i = 0; i < N; i++) {
    const u = (i + 0.5) / N, el = 84 - 56 * Math.sqrt(u), az = i * 137.5 % 360 - 180; if (faceZone(az, el, 50, 40)) continue;
    curl(B, az, el, { len: 0.3 + r() * 0.08, r: 0.1, tr: 0.15, turns: 1.1, phase: r() * 6, push: 0.04 });
  }
  for (let i = 0; i < 12; i++) { const az = (i < 6 ? 1 : -1) * (64 + (i % 6) * 22) + (r() - 0.5) * 10, el = -2 + r() * 20; if (Math.abs(az) > 175) continue; curl(B, az, el, { len: 0.24, r: 0.09, tr: 0.13, turns: 1.0, phase: r() * 6, droop: 0.5 }); }
  for (let i = 0; i < 5; i++) curl(B, -28 + i * 14, 54 + (i % 2) * 7, { len: 0.3, r: 0.1, tr: 0.14, turns: 1.1, phase: i, push: 0.04 });
  return B;
};
S.afro_big = () => {
  const B = new Builder(), r = rng(21), off = V(0, 0.1, -0.16);
  const th = (az, el) => { const hl = HL.high(az); return 0.05 + 0.34 * sst(0, 1, (el - hl) / 38) * (1 + 0.08 * noise3(az * 0.05, el * 0.06, 2)); };
  cap(B, { hairline: HL.high, thick: th, off, na: 60, nv: 18, lump: (az, el) => 0.035 * noise3(az * 0.09, el * 0.11, 3) });
  const dome = (az, el) => headPoint(dirAE(az, el), 1 + th(az, el) + 0.03).add(off);
  for (let i = 0; i < 70; i++) {
    const az = r() * 360 - 180, el = -12 + r() * 100; if (el > 90 || faceZone(az, el, 56, 48) || el < HL.high(az) + 6) continue;
    const p = dome(az, el), n = dirAE(az, el), P = []; for (let k = 0; k < 8; k++) P.push(p.clone().addScaledVector(n, 0.2 * k / 7));
    sweep(B, helix(P, 1.2, () => 0.07, r() * 6, V(0, 1, 0.01)), { sides: 5, w: (t) => 0.12 * (1 - 0.5 * t) + 0.004, col: (t) => rc(0.3 + 0.7 * t), n0: n });
  }
  return B;
};
S.braids_long = () => {
  const B = new Builder(), r = rng(31); cap(B, { hairline: HL.normal, thick: 0.05, na: 48, nv: 12 });
  const braid = (az, el, dir, steps, wid) => {
    const s = surfacePoint(az, el, 1, 0.03), path = spline(flow(s.pos, dir, { steps, step: 0.17, g: 0.26, clear: 0.12, yMin: -2.15, ph: az }), 30);
    sweep(B, path, { sides: 6, w: (t) => wid * (t < 0.1 ? 0.6 + 4 * t : 1) * (1 - 0.35 * t * t) + 0.004, col: (t) => rc(0.2 + 0.8 * t), wob: (t, a) => 1 + 0.2 * Math.sin(t * 66 + a * 1.0), n0: s.normal });
    const e = path[path.length - 1]; ball(B, e.clone().add(V(0, -0.04, 0)), [wid * 1.15, wid * 1.0, wid * 1.15], { col: [0.5, 0.5, 0.5], nu: 8, nv: 5 });
  };
  const N = 16; for (let i = 0; i < N; i++) {
    const az = -158 + i * (316 / (N - 1)) + (r() - 0.5) * 5; if (Math.abs(az) < 50) continue;
    const a = az * Math.PI / 180; braid(az, 12 + (i % 3) * 6, V(Math.sin(a) * 0.5, -0.2, Math.cos(a) * 0.5), 11 + (i % 3), 0.085);
  }
  braid(-66, 30, V(-0.2, -0.5, 0.55), 11, 0.08); braid(66, 30, V(0.2, -0.5, 0.55), 11, 0.08); // front braids over the shoulders
  for (let i = 0; i < 5; i++) curl(B, -28 + i * 14, 60 + (i % 2) * 6, { len: 0.2, r: 0.07, tr: 0.1, turns: 1.0, phase: i * 1.7 });
  return B;
};
function bun(B, c, rad, turns, tr) {
  const P = [], N = 70; for (let i = 0; i < N; i++) { const t = i / (N - 1), th = Math.PI * (0.06 + 0.88 * t), ph = Math.PI * 2 * turns * t; P.push(c.clone().add(V(Math.sin(th) * Math.cos(ph) * rad, Math.cos(th) * rad * 0.9, Math.sin(th) * Math.sin(ph) * rad))); }
  ball(B, c, [rad * 0.82, rad * 0.78, rad * 0.82], { col: [0.62, 0.62, 0.62], nu: 14, nv: 9 });
  sweep(B, P, { sides: 6, w: () => tr, col: (t) => rc(0.3 + 0.6 * Math.sin(t * Math.PI)), n0: V(0, 1, 0) });
}
S.bun_top = () => {
  const B = new Builder(), r = rng(41); cap(B, { hairline: HL.normal, thick: 0.05, na: 48, nv: 12 });
  bun(B, V(0, 1.1, -0.34), 0.46, 3.4, 0.15);
  ball(B, V(0, 0.82, -0.52), [0.3, 0.1, 0.3], { col: [0.42, 0.42, 0.42] });
  [-1, 1].forEach((sd) => { const s = surfacePoint(sd * 58, 24, 1, 0.03), path = spline(flow(s.pos, V(sd * 0.1, -0.5, 0.35), { steps: 6, step: 0.13, g: 0.22, clear: 0.1 }), 14); lock(B, path, 0.11, 0.07, { n0: s.normal }); });
  for (let i = 0; i < 6; i++) curl(B, -26 + i * 10.5, 56 + (i % 2) * 6, { len: 0.15, r: 0.06, tr: 0.09, turns: 1.0, phase: i });
  return B;
};
S.bun_gray = () => {
  const B = new Builder(), r = rng(43); cap(B, { hairline: HL.normal, thick: 0.05, na: 48, nv: 12, lump: (az, el) => 0.012 * noise3(az * 0.08, el * 0.1, 4) });
  bun(B, V(0.0, 1.06, -0.4), 0.52, 4.0, 0.15);
  [-1, 1].forEach((sd) => { for (let k = 0; k < 2; k++) { const s = surfacePoint(sd * (52 + k * 8), 30 - k * 8, 1, 0.03), path = spline(flow(s.pos, V(sd * 0.2, -0.4, 0.3), { steps: 6, step: 0.13, g: 0.2, clear: 0.1 }), 14); lock(B, path, 0.12, 0.07, { n0: s.normal }); } });
  for (let i = 0; i < 8; i++) curl(B, -32 + i * 9, 58 + (i % 2) * 6, { len: 0.15, r: 0.06, tr: 0.09, turns: 1.0, phase: i * 1.3 });
  return B;
};
S.wavy_swoop = () => {
  const B = new Builder(), r = rng(51); cap(B, { hairline: HL.high, thick: 0.07, na: 52, nv: 14, lump: (az, el) => 0.025 * noise3(az * 0.07, el * 0.09, 5) });
  const N = 9; for (let i = 0; i < N; i++) {
    const u = i / (N - 1), x0 = -0.6 + 1.2 * u, S0 = V(x0 * 0.9, 0.84 + 0.1 * (1 - Math.abs(u - 0.5) * 2), -0.1 + 0.2 * Math.abs(u - 0.5));
    const pts = [S0, S0.clone().add(V(0.04, 0.2, 0.3)), V(x0 * 0.9 + 0.15, 1.04 + 0.05 * Math.sin(u * 6), 0.72), V(x0 * 1.0 + 0.4, 0.95, 1.08), V(x0 * 1.0 + 0.62 + 0.1 * u, 0.7, 1.12 - 0.1 * u)];
    lock(B, spline(pts, 18), 0.2 - 0.04 * Math.abs(u - 0.5), 0.12, { sides: 6, n0: V(0, 1, 0.3) });
  }
  curl(B, 40, 60, { len: 0.3, r: 0.1, tr: 0.14, turns: 1.1 }); curl(B, 15, 63, { len: 0.3, r: 0.1, tr: 0.14, turns: 1.1, phase: 2 });
  for (let i = 0; i < 9; i++) { const az = 70 + i * 14, el = 2 + (i % 3) * 8; [az, -az].forEach((a, k) => { if (Math.abs(a) < 175) curl(B, a, el, { len: 0.26, r: 0.1, tr: 0.13, turns: 1.1, phase: i + k, droop: 0.5 }); }); }
  return B;
};
function longCurls(B, o) {
  const r = rng(o.seed); cap(B, { hairline: HL.normal, thick: 0.06, na: 48, nv: 12 });
  const rings = [[74, 6], [52, 8], [30, 9], [8, 9], [-6, 6]]; let k = 0;
  rings.forEach(([el, n], ri) => { for (let i = 0; i < n; i++) { const az = -180 + (i + (ri % 2) * 0.5) * (360 / n); if (faceZone(az, el, 56, 40) || (Math.abs(az) < 70 && el < 20 && Math.abs(az) < 62)) continue; strand(B, az, el, { steps: o.steps - (el > 60 ? 2 : 0), step: 0.15, n: 24, r: o.r, tr: o.tr, ph: k++ * 1.7 + r() * 3, yMin: o.yMin, pitch: o.pitch, g: 0.2 }); } });
}
S.curly_long = () => { const B = new Builder(); longCurls(B, { seed: 61, steps: 11, r: 0.09, tr: 0.125, yMin: -2.2, pitch: 0.34 }); return B; };
S.curly_ginger = () => { const B = new Builder(); longCurls(B, { seed: 71, steps: 8, r: 0.11, tr: 0.15, yMin: -1.7, pitch: 0.36 }); return B; };

/* ------------------------------------------------------------------ head coverings (white, tinted by the game) */
const H = {};
H.turban = () => {
  const B = new Builder();
  cap(B, { hairline: (az) => { const a = Math.abs(az); return a < 60 ? 33 : a < 110 ? 22 : 6; }, thick: 0.12, na: 48, nv: 10, col: () => [0.7, 0.7, 0.7] });
  const N = 110, P = []; for (let i = 0; i < N; i++) { const t = i / (N - 1), el = 16 + 66 * t * (1 - 0.1 * t), az = t * 360 * 4.2 + 20 * Math.sin(t * 9); P.push(headPoint(dirAE(az, el), 1.17 - 0.06 * t).add(V(0, 0.02 * Math.sin(t * 40), 0))); }
  sweep(B, P, { sides: 6, w: (t) => 0.22 * (1 - 0.45 * t), th: (t) => 0.11, col: (t) => { const g = 0.72 + 0.28 * Math.sin(t * 60) * Math.sin(t * 60); return [g, g, g]; }, n0: V(0, 1, 0), wob: (t, a) => 1 + 0.08 * Math.sin(t * 150 + a) });
  ball(B, V(0.34, 0.84, 0.72), [0.3, 0.24, 0.17], { rz: -0.4, col: [0.85, 0.85, 0.85] }); ball(B, V(0.05, 1.08, 0.18), [0.52, 0.24, 0.5], { col: [0.9, 0.9, 0.9] });
  return B;
};
H.hijab = () => {
  const B = new Builder();
  const hl = (az) => { const a = Math.abs(az); return a < 22 ? 42 : a < 62 ? 42 - sst(22, 62, a) * 64 : -22 - sst(62, 90, a) * 26; };
  cap(B, { hairline: hl, thick: (az, el) => 0.1 + 0.03 * Math.sin(az * 0.17 + el * 0.05), na: 60, nv: 14, col: () => [0.9, 0.9, 0.9], lump: (az, el) => 0.02 * Math.sin(az * 0.31) * Math.cos(el * 0.06) });
  // face-opening trim: a rolled hem following the cap edge
  const trim = []; for (let i = 0; i <= 40; i++) { const az = -64 + 128 * i / 40, a = Math.abs(az), el = a < 22 ? 42 : 42 - sst(22, 62, a) * 64; trim.push(headPoint(dirAE(az, Math.max(el, -22)), 1.13)); }
  sweep(B, trim, { sides: 6, w: () => 0.062, col: () => [1, 1, 1], n0: V(0, 0, 1) });
  // drape: bell with folds over neck and shoulders, open at the face
  const prof = [[0.98, 0.1], [1.12, -0.35], [1.16, -0.85], [1.28, -1.35], [1.36, -1.8], [1.3, -2.05]];
  grid(B, 72, 14, (u, v) => { const az = (u - 0.5) * 360 * Math.PI / 180, f = v * (prof.length - 1), k = Math.min(prof.length - 2, Math.floor(f)), t = f - k; const rr = prof[k][0] + (prof[k + 1][0] - prof[k][0]) * t, y = prof[k][1] + (prof[k + 1][1] - prof[k][1]) * t; const fold = 1 + 0.045 * Math.sin(az * 11 + y * 2.4) * (0.4 + v); return V(Math.sin(az) * rr * fold * 1.02, y, Math.cos(az) * rr * fold * 0.88 - 0.08); },
    { closeU: true, flip: true, skip: (u, v) => { const az = (u - 0.5) * 360, y = prof[0][1] + (prof[prof.length - 1][1] - prof[0][1]) * v; return Math.abs(az) < 62 && y > -0.82; }, col: (u, v) => { const g = 0.95 - 0.12 * v; return [g, g, g]; } });
  return B;
};
/* Facial hair: one smooth jaw shell with a mouth opening, plus moustache. */
const F = {};
F.mustache = () => { const B = new Builder(); [-1, 1].forEach((s) => { const p = surfacePoint(s * 9, -22, 1, 0.03).pos; ball(B, p, [0.2 * 1.5, 0.2 * 0.55, 0.2 * 0.8], { rz: s * 0.35, nu: 14, nv: 8 }); const e = surfacePoint(s * 20, -26, 1, 0.02).pos; ball(B, e, [0.13 * 1.6, 0.13 * 0.6, 0.13 * 0.8], { rz: s * 0.8, nu: 10, nv: 6 }); }); return B; };
F.beard = () => {
  const B = new Builder(), NU = 44, NV = 12, sm = (t) => t * t * (3 - 2 * t), pos = [], base = B.vc;
  const topF = (au) => -12 - 12 * (1 - au) - (au < 0.25 ? 4 * (1 - au / 0.25) : 0), botF = (au) => -72 + 44 * Math.pow(au, 1.5);
  for (let j = 0; j <= NV; j++) for (let i = 0; i <= NU; i++) {
    const u = i / NU, v = j / NV, az = (u - 0.5) * 176, au = Math.abs(az) / 88, top = topF(au), bot = botF(au), el = top + (bot - top) * v;
    const edge = Math.pow(Math.sin(Math.PI * Math.min(1, Math.max(0.02, v))), 0.45) * Math.pow(Math.sin(Math.PI * Math.min(1, Math.max(0.02, u))), 0.5);
    const full = 0.045 + 0.075 * Math.pow(1 - au, 0.7) * sm(Math.min(1, v * 1.4)), p = surfacePoint(az, el, 1, full * (0.35 + 0.65 * edge)).pos;
    const g = 0.62 + 0.38 * Math.pow(v, 0.6) * 1.0; B.pos.push(p.x, p.y, p.z); B.col.push(g, g, g);
  }
  for (let j = 0; j < NV; j++) for (let i = 0; i < NU; i++) {
    const az = ((i + 0.5) / NU - 0.5) * 176, au = Math.abs(az) / 88, el0 = topF(au) + (botF(au) - topF(au)) * ((j + 0.5) / NV); if (Math.abs(az) < 11 && el0 > -36 && el0 < -20) continue;
    const a0 = base + j * (NU + 1) + i; B.idx.push(a0, a0 + NU + 1, a0 + 1, a0 + 1, a0 + NU + 1, a0 + NU + 2);
  }
  // flip winding if the shell faces inward
  const k = base + 6 * (NU + 1) + 22, g3 = (n) => V(B.pos[n * 3], B.pos[n * 3 + 1], B.pos[n * 3 + 2]); const fn = g3(k + NU + 1).sub(g3(k)).cross(g3(k + 1).sub(g3(k))); if (fn.dot(g3(k)) < 0) for (let n = 0; n < B.idx.length; n += 3) { const t = B.idx[n + 1]; B.idx[n + 1] = B.idx[n + 2]; B.idx[n + 2] = t; }
  [-1, 1].forEach((s) => { const p = surfacePoint(s * 9, -23, 1, 0.04).pos; ball(B, p, [0.3, 0.1, 0.15], { rz: s * 0.35, nu: 14, nv: 8 }); });
  return B;
};
export const HAIR_STYLES = { buzz: S.buzz, curly_short: S.curly_short, afro_big: S.afro_big, braids_long: S.braids_long, bun_top: S.bun_top, bun_gray: S.bun_gray, wavy_swoop: S.wavy_swoop, curly_long: S.curly_long, curly_ginger: S.curly_ginger };
export const HEADWEAR = { turban: H.turban, hijab: H.hijab };
export const FACIAL = { mustache: F.mustache, beard: F.beard };
