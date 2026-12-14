/* Chunky cartoon sneaker, authored in a unit shoe frame: length 1 along +Z (heel at z=-0.3, toe at z=+0.7), width 1 along X, height 1 along Y, sole bottom at y=0.
   The game scales it by (shoeWidth, shoeHeight, shoeLength), so one asset fits every age look and build. Parts are separate nodes tinted by role. */
import * as THREE from 'three';
import { Builder, sweep, ball } from './sweep.mjs';
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const key = (keys, t) => { if (t <= keys[0][0]) return keys[0][1]; for (let i = 1; i < keys.length; i++) if (t <= keys[i][0]) { const u = (t - keys[i - 1][0]) / (keys[i][0] - keys[i - 1][0]), e = u * u * (3 - 2 * u); return keys[i - 1][1] + (keys[i][1] - keys[i - 1][1]) * e; } return keys[keys.length - 1][1]; };
function sections(keys, wmul, lo, N = 18) {
  const z0 = -0.3, z1 = 0.7, out = [];
  for (let i = 0; i <= N; i++) { const t = i / N, e = Math.pow(Math.max(0, 1 - Math.pow(Math.abs(2 * t - 1), 2.6)), 1 / 2.6), wk = key([[0, 0.8], [0.2, 0.97], [0.5, 1], [0.78, 0.96], [1, 0.8]], t); out.push({ z: z0 + (z1 - z0) * t, w: 0.5 * wmul * wk * Math.pow(e, 0.6), h: key(keys, t) * Math.pow(e, 0.45), lo }); }
  return out;
}
function loftB(B, secs, n, pw, y0, col) {
  const base = B.vc, S = secs.length, i0 = B.idx.length;
  secs.forEach((s) => { for (let i = 0; i < n; i++) { const a = (i / n) * Math.PI * 2, c = Math.cos(a), sn = Math.sin(a), x = Math.sign(c) * Math.pow(Math.abs(c), 2 / pw) * s.w, up = Math.sign(sn) * Math.pow(Math.abs(sn), 2 / pw), y = (up >= 0 ? up * s.h : up * Math.abs(s.lo || 0)) + y0; B.pos.push(x, y, s.z); const g = col(y, up); B.col.push(g, g, g); } });
  for (let k = 0; k < S - 1; k++) for (let i = 0; i < n; i++) { const a = base + k * n + i, b = base + k * n + (i + 1) % n, c = a + n, d = b + n; B.idx.push(a, c, b, b, c, d); }
  const m = base + Math.floor(S / 2) * n + Math.floor(n / 4), g3 = (q) => V(B.pos[q * 3], B.pos[q * 3 + 1], B.pos[q * 3 + 2]); const nn = g3(m + n).sub(g3(m)).cross(g3(m + 1).sub(g3(m)));
  if (nn.y < 0) for (let q = i0; q < B.idx.length; q += 3) { const t = B.idx[q + 1]; B.idx[q + 1] = B.idx[q + 2]; B.idx[q + 2] = t; }
}
export function sneaker() {
  const parts = {};
  const P = (role) => (parts[role] = parts[role] || new Builder());
  // sole: thick rounded midsole with toe bumper and heel kick; darker toward the ground (baked contact shade)
  loftB(P('sole'), sections([[0, 0.34], [1, 0.34]], 1.09, 0, 14), 20, 3.2, 0, (y) => 0.7 + 0.3 * Math.min(1, y / 0.22));
  ball(P('sole'), V(0, 0.15, 0.66), [0.47, 0.17, 0.13], { nu: 11, nv: 7, col: [0.95, 0.95, 0.95] }); ball(P('sole'), V(0, 0.16, -0.24), [0.4, 0.17, 0.1], { nu: 11, nv: 7, col: [0.9, 0.9, 0.9] });
  // upper: puffed, higher at the ankle, soft shading under the lace line
  loftB(P('upper'), sections([[0, 0.7], [0.18, 0.86], [0.38, 0.76], [0.55, 0.56], [0.8, 0.46], [1, 0.36]], 1.0, 0.08, 14), 22, 2.5, 0.16, (y, up) => 0.78 + 0.22 * Math.min(1, Math.max(0, (y - 0.1) / 0.5)));
  ball(P('accent'), V(0, 0.4, 0.5), [0.44, 0.27, 0.22], { nu: 11, nv: 7, col: [1, 1, 1] }); // toe cap
  ball(P('accent'), V(0, 0.55, -0.22), [0.36, 0.3, 0.12], { nu: 11, nv: 7, col: [0.95, 0.95, 0.95] }); // heel counter
  ball(P('tongue'), V(0, 0.98, 0.0), [0.21, 0.22, 0.07], { rx: -0.75, nu: 11, nv: 7, col: [1, 1, 1] });
  for (let i = 0; i < 4; i++) { ball(P('lace'), V(0, 0.8 - i * 0.1, 0.12 + i * 0.12), [0.25, 0.034, 0.045], { rx: -0.5, nu: 10, nv: 6, col: [1, 1, 1] }); }
  ball(P('lace'), V(-0.1, 0.9, 0.04), [0.1, 0.04, 0.05], { rx: -0.6, rz: 0.5, nu: 8, nv: 6 }); ball(P('lace'), V(0.1, 0.9, 0.04), [0.1, 0.04, 0.05], { rx: -0.6, rz: -0.5, nu: 8, nv: 6 });
  const ring = []; for (let i = 0; i <= 24; i++) { const a = (i / 24) * Math.PI * 2; ring.push(V(Math.cos(a) * 0.34, 0.99 + Math.sin(a) * 0.04, -0.1 + Math.sin(a) * 0.4)); }
  sweep(P('collar'), ring, { sides: 6, w: () => 0.075, col: () => [0.9, 0.9, 0.9], n0: V(0, 1, 0) });
  [1, -1].forEach((q) => ball(P('stripe'), V(q * 0.5, 0.5, 0.1), [0.055, 0.17, 0.24], { nu: 11, nv: 7, rz: q * 0.1 }));
  return parts;
}
