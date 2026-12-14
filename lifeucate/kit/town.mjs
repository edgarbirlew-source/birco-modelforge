/* Town kit baked by ModelForge: layered-canopy trees, park bench, hydrant, street lamp, and the two-storey porch house.
   Frames: ground origin y=0, +Z is the front/facing side, units are game metres (the game scales trees uniformly). Roles are tinted in game. */
import * as THREE from 'three';
import { noise3, sweep, Builder } from './sweep.mjs';
import { V, sm, hash, gridO, bbox, lathe, roofPlane, bag, place, grid, put } from './geom.mjs';
import { tube } from './vehicle.mjs';

/* ---------------------------------------------------------------- tree */
function clump(B, c, r, o) {
  o = o || {}; const sx = o.sx || 1, sy = o.sy || 0.86, sd = o.seed || 0, NU = 20, NV = 12;
  gridO(B, NU, NV, (u, v) => {
    const th = v * Math.PI, ph = u * Math.PI * 2, d = V(Math.sin(th) * Math.cos(ph), Math.cos(th), Math.sin(th) * Math.sin(ph));
    const k = 1 + 0.07 * noise3(d.x * 1.4 + sd, d.y * 1.6, d.z * 1.6 + sd * 0.7) + 0.035 * Math.sin(ph * 5 + sd) * Math.sin(th * 2);
    return V(c.x + d.x * r * sx * k, c.y + d.y * r * sy * k, c.z + d.z * r * sx * k);
  }, { closeU: true, ref: c, col: (u, v) => { const th = v * Math.PI, ny = Math.cos(th), g = 0.5 + 0.5 * sm(-1, 0.75, ny) + (o.lift || 0); return [g, g, g]; } });
}
export function tree(variant) {
  const P = bag(['trunk', 'leaf', 'leaf2']), tall = variant === 'tall';
  lathe(P.trunk, [[0.5, 0], [0.34, 0.18], [0.24, 0.6], [0.19, 1.3], [0.17, 2.0], [0.15, 2.7]], 12, [0, 0, 0], { sub: 2, shade: (y) => 0.55 + 0.45 * sm(0, 2.2, y) });
  // roots and two branches into the crown
  for (let i = 0; i < 4; i++) { const a = i * 1.7 + 0.4; tube(P.trunk, [V(Math.cos(a) * 0.2, 0.35, Math.sin(a) * 0.2), V(Math.cos(a) * 0.46, 0.08, Math.sin(a) * 0.46), V(Math.cos(a) * 0.7, 0.0, Math.sin(a) * 0.7)], 0.07, [0.7, 0.7, 0.7], 5); }
  const H = tall ? 1.35 : 1;
  tube(P.trunk, [V(0.02, 1.8, 0), V(0.35, 2.3 * H, 0.1), V(0.7, 2.75 * H, 0.15)], 0.09, [0.8, 0.8, 0.8], 5); tube(P.trunk, [V(-0.02, 1.9, 0), V(-0.3, 2.4 * H, -0.1), V(-0.62, 2.85 * H, -0.2)], 0.08, [0.8, 0.8, 0.8], 5);
  const tiers = tall
    ? [[2.5, 0.95, 5, 0.8, 0], [3.4, 0.78, 5, 0.74, 1], [4.3, 0.55, 4, 0.66, 0], [5.1, 0.3, 3, 0.55, 1]]
    : [[2.2, 1.15, 6, 0.9, 0], [3.0, 0.8, 5, 0.85, 1], [3.7, 0.45, 3, 0.75, 0]];
  tiers.forEach(([y, R, n, r, alt], ti) => { for (let i = 0; i < n; i++) { const a = (i / n) * Math.PI * 2 + ti * 0.7 + alt * 0.4, rr = R * (0.85 + 0.3 * hash(i, ti)); clump(ti >= 1 ? P.leaf2 : P.leaf, V(Math.cos(a) * rr, y + 0.25 * hash(i, ti + 5), Math.sin(a) * rr), r * (0.9 + 0.2 * hash(i + 3, ti)), { seed: i + ti * 7, sy: 0.82 }); } });
  const top = tiers[tiers.length - 1]; clump(P.leaf2, V(0.05, top[0] + 0.62, 0), top[3] * 0.95, { seed: 33, sy: 0.9, lift: 0.04 });
  clump(P.leaf, V(0, tiers[0][0] + 0.35, 0), tiers[0][1] * 0.95, { seed: 21, sy: 0.8 });
  if (tall) clump(P.leaf, V(0, 3.4, 0), 0.95, { seed: 25, sy: 1.0 });
  return P;
}

/* ---------------------------------------------------------------- bench: 1.7 wide, seat y .52, along x, front +Z */
export function bench() {
  const P = bag(['wood', 'iron']); const sl = (y, z, h, d, rx) => bbox(P.wood, V(0, y, z), [1.78, h, d], 0.025, [1, 1, 1], { rx });
  [-0.19, 0, 0.19].forEach((z) => sl(0.53, z, 0.065, 0.16, 0.0));
  [0.66, 0.84, 1.02].forEach((y, i) => sl(y, -0.27 - i * 0.03, 0.15, 0.045, -0.15));
  [-0.8, 0.8].forEach((x) => {
    const c = [0.9, 0.9, 0.9];
    tube(P.iron, [V(x, 0, 0.26), V(x, 0.26, 0.24), V(x, 0.5, 0.2)], 0.034, c, 6); // front leg
    tube(P.iron, [V(x, 0, -0.3), V(x, 0.28, -0.26), V(x, 0.5, -0.22), V(x, 0.78, -0.3), V(x, 1.08, -0.38)], 0.034, c, 6); // rear leg into back post
    tube(P.iron, [V(x, 0.5, 0.22), V(x, 0.5, -0.22)], 0.03, c, 6);
    tube(P.iron, [V(x, 0.7, 0.3), V(x, 0.7, 0.14), V(x, 0.66, -0.2)], 0.028, c, 6); // arm rest
    bbox(P.iron, V(x, 0.72, 0.3), [0.08, 0.05, 0.12], 0.02, c, {});
    tube(P.iron, [V(x, 0.7, 0.3), V(x, 0.62, 0.33), V(x, 0.56, 0.28), V(x, 0.6, 0.24)], 0.02, c, 5);
    bbox(P.iron, V(x, 0.03, 0.27), [0.1, 0.06, 0.16], 0.02, c, {}); bbox(P.iron, V(x, 0.03, -0.3), [0.1, 0.06, 0.16], 0.02, c, {});
  });
  return P;
}

/* ---------------------------------------------------------------- hydrant: height .85 */
export function hydrant() {
  const P = bag(['body', 'cap', 'dark']);
  lathe(P.body, [[0.27, 0], [0.27, 0.05], [0.22, 0.09], [0.18, 0.16], [0.17, 0.4], [0.2, 0.46], [0.19, 0.5], [0.16, 0.56], [0.17, 0.6]], 18, [0, 0, 0], { sub: 2 });
  lathe(P.cap, [[0.2, 0.58], [0.19, 0.66], [0.15, 0.74], [0.08, 0.8], [0.0, 0.83]], 18, [0, 0, 0], { sub: 2 });
  bbox(P.cap, V(0, 0.84, 0), [0.1, 0.05, 0.1], 0.02, [1, 1, 1], {});
  [[0.2, 0.36, 0, 'x', 1], [-0.2, 0.36, 0, 'x', -1]].forEach(([x, y, z, ax, sg]) => { lathe(P.body, [[0.09, 0], [0.09, 0.1], [0.11, 0.12]], 14, [x, y, z], { axis: 'x' }); });
  // side nozzles (axis x) with caps, and a front nozzle (axis z)
  const nz = (dir) => { const m = new THREE.Matrix4(); const T = new Builder(); lathe(T, [[0.085, 0.0], [0.085, 0.14], [0.115, 0.15], [0.115, 0.2], [0.0, 0.21]], 14, [0, 0, 0], { sub: 1 }); const R = dir === 'x' ? new THREE.Matrix4().makeRotationZ(-Math.PI / 2) : dir === '-x' ? new THREE.Matrix4().makeRotationZ(Math.PI / 2) : new THREE.Matrix4().makeRotationX(Math.PI / 2); R.setPosition(dir === 'x' ? 0.12 : dir === '-x' ? -0.12 : 0, 0.34, dir === 'z' ? 0.12 : 0); put(P.cap, T, R); };
  nz('x'); nz('-x'); nz('z');
  tube(P.dark, [V(0.19, 0.3, 0.05), V(0.28, 0.2, 0.08), V(0.3, 0.12, 0.0), V(0.2, 0.3, 0.05)], 0.012, [0.6, 0.6, 0.6], 4);
  return P;
}

/* ---------------------------------------------------------------- street lamp: 3.4 high, lantern at the top, arm toward +Z */
export function lamp() {
  const P = bag(['iron', 'glass', 'trim']);
  lathe(P.iron, [[0.3, 0], [0.3, 0.06], [0.24, 0.12], [0.22, 0.3], [0.17, 0.46], [0.13, 0.55], [0.1, 0.62], [0.085, 0.7], [0.07, 0.8]], 16, [0, 0, 0], { sub: 2 });
  lathe(P.iron, [[0.07, 0.8], [0.065, 2.2], [0.05, 3.0], [0.07, 3.04], [0.07, 3.1]], 12, [0, 0, 0], { sub: 1 });
  lathe(P.trim, [[0.1, 1.0], [0.1, 1.08]], 12, [0, 0, 0], {}); // collar ring
  lathe(P.trim, [[0.1, 2.2], [0.1, 2.28]], 12, [0, 0, 0], {});
  // scrolled brackets
  tube(P.iron, [V(0, 2.9, 0.0), V(0, 2.98, 0.22), V(0, 3.2, 0.3), V(0, 3.28, 0.22)], 0.025, [0.9, 0.9, 0.9], 5);
  tube(P.iron, [V(0, 2.9, 0.0), V(0, 2.98, -0.22), V(0, 3.2, -0.3), V(0, 3.28, -0.22)], 0.025, [0.9, 0.9, 0.9], 5);
  // lantern
  lathe(P.iron, [[0.17, 3.1], [0.19, 3.14], [0.22, 3.2]], 6, [0, 0, 0], { sub: 1 });
  lathe(P.glass, [[0.2, 3.2], [0.23, 3.5], [0.27, 3.74]], 6, [0, 0, 0], { sub: 1, shade: (y) => 0.9 + 0.1 * Math.sin((y - 3.2) * 3) });
  for (let i = 0; i < 6; i++) { const a = (i / 6) * Math.PI * 2; tube(P.iron, [V(Math.cos(a) * 0.2, 3.2, Math.sin(a) * 0.2), V(Math.cos(a) * 0.27, 3.74, Math.sin(a) * 0.27)], 0.014, [0.9, 0.9, 0.9], 4); }
  lathe(P.iron, [[0.32, 3.74], [0.28, 3.8], [0.18, 3.92], [0.08, 4.0], [0.0, 4.04]], 12, [0, 0, 0], { sub: 2 });
  lathe(P.iron, [[0.03, 4.0], [0.05, 4.06], [0.0, 4.16]], 8, [0, 0, 0], { sub: 1 });
  return P;
}
export const TOWN = { 'tree_round': () => tree('round'), 'tree_tall': () => tree('tall'), bench, hydrant, lamp };
