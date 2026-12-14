/* Swappable hands and shoes. Hand frame: wrist at the origin, fingers toward -Y, palm facing -X (toward the body) and thumb +Z for the LEFT hand; the right hand is the mirror.
   Shoe frame: origin on the floor under the ankle bone, +Z toward the toe. Both are authored in metres at the teen rest scale. */
import * as THREE from 'three';
import { Mesh, V, tube, tubeZ, ball, capped, sm, clamp } from './mesh.mjs';
const skinShade = (p, n) => 0.86 + 0.14 * (n.y * 0.5 + 0.5);
export function buildHand(o) {
  o = o || {}; const M = new Mesh(), sk = o.cell || 'skin2', fist = o.fist; const sh = (p, n) => 0.84 + 0.16 * (-n.x * 0.5 + 0.5) * 0 + 0.16 * (n.y * 0.5 + 0.5);
  ball(M, V(-0.003, -0.044, 0), [0.03, 0.054, 0.042], 9, 5, { cell: () => sk, shade: sh });
  const lens = [0.056, 0.066, 0.06, 0.047], zs = [-0.0265, -0.0088, 0.0088, 0.0265], curl = fist ? 0.045 : 0.026;
  zs.forEach((z, k) => { const rings = [], L = lens[k]; for (let s = 0; s <= 3; s++) { const t = s / 3; rings.push({ y: -0.09 - L * t, rx: 0.0112 * (1 - 0.15 * t), rz: 0.0112 * (1 - 0.1 * t), cx: -curl * t * t - 0.004, cz: z }); } tube(M, capped(rings.reverse(), 1, 2), 6, { cell: () => sk, shade: sh }); });
  const tr = []; for (let s = 0; s <= 2; s++) { const t = s / 2; tr.push({ y: -0.012 - 0.052 * t, rx: 0.0125 * (1 - 0.12 * t), rz: 0.0125 * (1 - 0.1 * t), cx: -0.01 - 0.012 * t, cz: 0.024 + 0.026 * t }); }
  const tm = new THREE.Matrix4().makeRotationX(0); tube(M, capped(tr.reverse(), 1, 2), 6, { cell: () => sk, shade: sh, m: tm });
  return M;
}
export function mirrorX(M) { return M.transform(new THREE.Matrix4().makeScale(-1, 1, 1)); }
/* styles: sneaker (rounded toe cap, tongue, laces, side flash), boot (tall shaft), loafer (low). cols: { upper, sole, accent } palette names. */
export function buildShoe(style, cols) {
  const M = new Mesh(), up = cols.upper, so = cols.sole || 'sole', ac = cols.accent || 'white', boot = style === 'boot', loaf = style === 'loafer', sneak = style === 'sneaker';
  const soleH = boot ? 0.034 : 0.03, s = boot ? 0.03 : loaf ? -0.03 : 0;
  const Z = [-0.074, -0.062, -0.03, 0.02, 0.07, 0.12, 0.165, 0.2, 0.222], RX = [0, 0.036, 0.046, 0.05, 0.054, 0.056, 0.05, 0.036, 0], TOP = [soleH + 0.03, 0.105 + s, 0.11 + s, 0.1 + s * 0.6, 0.085, 0.07, 0.058, 0.046, soleH + 0.02];
  const rings = Z.map((z, k) => { const end = k === 0 || k === Z.length - 1, top = TOP[k], bot = soleH - 0.006; return { z, rx: RX[k], ry: end ? 0 : (top - bot) / 2, cy: (top + bot) / 2 }; });
  tubeZ(M, rings, 12, { cell: (j) => (j >= 6 && !loaf ? (boot ? up : ac) : up), shade: (p, n) => 0.8 + 0.2 * clamp(n.y * 0.5 + 0.5) });
  const sr = Z.map((z, k) => { const end = k === 0 || k === Z.length - 1; return { z: z + (k === 0 ? -0.006 : k === Z.length - 1 ? 0.008 : 0), rx: end ? 0 : RX[k] + 0.006, ry: end ? 0 : soleH / 2, cy: soleH / 2 }; });
  tubeZ(M, sr, 12, { cell: () => so, shade: (p, n) => 0.84 + 0.16 * clamp(p.y / soleH) });
  if (boot) tube(M, [{ y: 0.07, rx: 0.046, rz: 0.044, cz: -0.02 }, { y: 0.1, rx: 0.047, rz: 0.045, cz: -0.02 }, { y: 0.14, rx: 0.05, rz: 0.048, cz: -0.02 }, { y: 0.16, rx: 0.05, rz: 0.048, cz: -0.02 }], 10, { cell: (j) => (j === 2 ? 'leather_dark' : up), shade: (p, n) => 0.82 + 0.18 * clamp(n.y * 0.5 + 0.5) });
  const collar = boot ? 'leather_dark' : loaf ? 'leather_dark' : ac;
  ball(M, V(0, 0.108 + s + (boot ? 0.07 : 0), -0.028 - (boot ? 0.0 : 0)), [0.033, 0.012, 0.034], 9, 3, { cell: () => collar, shade: () => 0.92 });
  if (!loaf) ball(M, V(0, 0.099 + s * 0.6 + (boot ? 0.0 : 0), 0.04), [0.022, 0.012, 0.045], 8, 3, { cell: () => (boot ? 'leather_dark' : ac), shade: () => 0.97 });
  if (sneak) { for (const z of [0.03, 0.062, 0.094]) ball(M, V(0, 0.094 - (z - 0.03) * 0.28 + 0.004, z), [0.028, 0.005, 0.0065], 6, 2, { cell: () => 'white', shade: () => 1 }); for (const sx of [1, -1]) ball(M, V(sx * 0.052, 0.058, 0.0), [0.0075, 0.016, 0.05], 6, 3, { cell: () => ac, shade: () => 1 }); }
  return M;
}
export const shoeDefs = { sneaker_green: ['sneaker', { upper: 'green', sole: 'sole', accent: 'cream' }], sneaker_white: ['sneaker', { upper: 'white', sole: 'sole', accent: 'orange' }], sneaker_purple: ['sneaker', { upper: 'purple', sole: 'sole', accent: 'white' }], sneaker_orange: ['sneaker', { upper: 'orange', sole: 'sole', accent: 'cream' }], boot_tan: ['boot', { upper: 'boot_tan', sole: 'leather_dark', accent: 'leather' }], boot_brown: ['boot', { upper: 'leather', sole: 'black', accent: 'leather_dark' }], loafer_brown: ['loafer', { upper: 'leather', sole: 'leather_dark', accent: 'leather' }] };
