/* Garment pieces baked by ModelForge: collars, lapels and pockets. Frames are in units of the game's neck radius (collars) or head radius (pockets, lapels);
   the game scales uniformly and places them on the shell. Roles: cloth (tinted in game), trim (stitching and buttons, tinted). Soft shading in COLOR_0. */
import * as THREE from 'three';
import { Builder, sweep, grid } from './sweep.mjs';
import { V, sm, gridO, bag } from './geom.mjs';
import { tube } from './vehicle.mjs';
const arc = (a0, a1, r, y, n) => Array.from({ length: n + 1 }, (_, i) => { const a = a0 + (a1 - a0) * i / n; return V(Math.sin(a) * r, y, Math.cos(a) * r); });
/* neck band: ring of radius r around Y, front at +Z, with a gap of `gap` radians at the front */
function band(B, r, y, hh, th, gap, col) { const P = arc(gap / 2, Math.PI * 2 - gap / 2, r, y, 40); sweep(B, P, { n0: V(0, 1, 0), sides: 8, w: () => th, th: () => hh, col: (t) => { const s = 0.88 + 0.12 * Math.sin(t * Math.PI); return [s, s, s]; } }); }
/* a collar flap: flat tapered tongue following a path over the chest */
function flap(B, path, w0, w1, th) { sweep(B, path, { n0: V(0, 1, 0), sides: 8, w: (t) => w0 + (w1 - w0) * t, th: (t) => th * (1 - 0.3 * t), col: (t) => { const g = 0.95 - 0.12 * t; return [g, g, g]; } }); }
export function collarPolo() {
  const P = bag(['cloth', 'trim']); band(P.cloth, 1.0, 0.0, 0.2, 0.1, 0.55, 0);
  [1, -1].forEach((s) => { flap(P.cloth, [V(s * 0.35, 0.1, 0.98), V(s * 0.7, 0.02, 1.2), V(s * 1.05, -0.13, 1.3), V(s * 1.3, -0.3, 1.25)], 0.22, 0.12, 0.045); });
  // placket with two buttons below the gap
  gridO(P.cloth, 2, 8, (u, v) => V(-0.12 + u * 0.24, 0.0 - v * 1.1, 1.3 - v * 0.15 + 0.02 * Math.sin(u * Math.PI)), { ref: V(0, -0.5, 0), col: () => [0.9, 0.9, 0.9] });
  [0.3, 0.7].forEach((d) => tube(P.trim, [V(0, -d, 1.36 - d * 0.14), V(0, -d, 1.39 - d * 0.14)], 0.05, [1, 1, 1], 6));
  return P;
}
export function collarShirt() {
  const P = bag(['cloth', 'trim']); band(P.cloth, 1.0, 0.05, 0.3, 0.1, 0.5, 0);
  [1, -1].forEach((s) => { flap(P.cloth, [V(s * 0.3, 0.2, 1.0), V(s * 0.62, 0.1, 1.28), V(s * 0.98, -0.2, 1.5), V(s * 1.18, -0.55, 1.5)], 0.2, 0.09, 0.05); });
  tube(P.trim, [V(0, -0.15, 1.2), V(0, -0.15, 1.24)], 0.05, [1, 1, 1], 6);
  return P;
}
/* lapels: pair, frame in head radii centred on the sternum, y up; notch lapel with a rolled edge */
export function lapel() {
  const P = bag(['cloth', 'trim']);
  [1, -1].forEach((s) => {
    sweep(P.cloth, [V(s * 0.08, 0.06, 0.0), V(s * 0.17, -0.14, 0.01), V(s * 0.27, -0.38, 0.015), V(s * 0.3, -0.62, 0.0)], { n0: V(0, 0, 1), sides: 8, w: (t) => 0.09 + 0.1 * Math.sin(Math.min(1, t * 1.2) * Math.PI * 0.6), th: () => 0.022, col: (t) => { const g = 1 - 0.15 * t; return [g, g, g]; } });
    sweep(P.cloth, [V(s * 0.17, 0.1, 0.02), V(s * 0.23, 0.01, 0.025), V(s * 0.32, -0.08, 0.02)], { n0: V(0, 0, 1), sides: 8, w: (t) => 0.07 - 0.03 * t, th: () => 0.02, col: () => [0.96, 0.96, 0.96] }); // collar fall
  });
  return P;
}
/* kangaroo pocket: width 1 (x), height 0.5 (y, centred), curved to wrap a torso of radius ~0.8 (z forward = bulge), diagonal openings with rolled edges */
export function pocketKanga() {
  const P = bag(['cloth', 'trim']), R = 0.9;
  gridO(P.cloth, 16, 8, (u, v) => { const x = (u - 0.5), y = (v - 0.5) * 0.5, z = Math.sqrt(R * R - (x * 1.0) ** 2) - Math.sqrt(R * R - 0.25) + 0.035 * Math.sin(u * Math.PI) * Math.sin(v * Math.PI) + 0.015; return V(x, y * (1 - 0.18 * Math.abs(x) ) , z + 0.0); }, { ref: V(0, 0, -1), col: (u, v) => { const g = 0.88 + 0.12 * Math.sin(v * Math.PI) - 0.1 * Math.pow(Math.abs(u - 0.5) * 2, 3); return [g, g, g]; } });
  [1, -1].forEach((s) => sweep(P.trim, [V(s * 0.12, 0.16, 0.05), V(s * 0.3, 0.04, 0.045), V(s * 0.46, -0.12, 0.03)], { n0: V(0, 0, 1), sides: 6, w: () => 0.018, th: () => 0.016, col: () => [0.82, 0.82, 0.82] })); // rolled openings
  sweep(P.trim, [V(-0.5, 0.25, 0.012), V(0.5, 0.25, 0.012)], { n0: V(0, 0, 1), sides: 4, w: () => 0.012, th: () => 0.01, col: () => [0.8, 0.8, 0.8] });
  return P;
}
/* chest patch pocket with a rounded bottom, flap and a button: width 0.17 head radii at scale 1 (game scales by hd) */
export function pocketPatch() {
  const P = bag(['cloth', 'trim']);
  gridO(P.cloth, 8, 8, (u, v) => { const x = (u - 0.5) * 0.9, y = -v * 1.0 + 0.0, rr = v > 0.7 ? Math.cos((v - 0.7) / 0.3 * Math.PI / 2 * 0.6) : 1; return V(x * rr, y * 0.5 + 0.25, 0.025 * Math.sin(u * Math.PI) * (1 - 0.3 * v) + 0.01); }, { ref: V(0, 0, -1), col: (u, v) => { const g = 0.92 + 0.08 * Math.sin(u * Math.PI); return [g, g, g]; } });
  gridO(P.cloth, 8, 2, (u, v) => V((u - 0.5) * 0.95, 0.25 - v * 0.14, 0.032 - 0.004 * v), { ref: V(0, 0, -1), col: () => [1, 1, 1] });
  tube(P.trim, [V(0, 0.15, 0.04), V(0, 0.15, 0.06)], 0.035, [1, 1, 1], 6);
  return P;
}
export const GARMENTS = { collar_polo: collarPolo, collar_shirt: collarShirt, lapel, pocket_kanga: pocketKanga, pocket_patch: pocketPatch };
