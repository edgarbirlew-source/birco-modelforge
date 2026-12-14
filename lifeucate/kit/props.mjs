/* Shopfront props baked by ModelForge: striped scalloped awning, flower planter, hanging shop sign, signboard frame, cupcake topper.
   Unit frames are noted per prop; the game scales non-uniformly to fit a facade. Roles are tinted in game (COLOR_0 carries soft shading). */
import * as THREE from 'three';
import { Builder, sweep, ball, grid, spline } from './sweep.mjs';
import { roles, loft, put, tube, V, sm, M } from './vehicle.mjs';
const PR = ['awning', 'awning2', 'iron', 'wood', 'pot', 'soil', 'leaf', 'bloom', 'bloom2', 'bloom3', 'gold', 'pink', 'pink2', 'tail', 'board', 'trim'];
const xl = (B, len, hd, y0, y1, z, x, o) => { const T = new Builder(); loft(T, [{ z: -len / 2, hw: hd, y0, y1 }, { z: len / 2, hw: hd, y0, y1 }], Object.assign({ n: 14, p: 3.2, dz: len / 3 }, o)); put(B, T, M(x || 0, 0, z, Math.PI / 2)); };
/* unit awning: x in [-0.5, 0.5], wall edge at z=0, y=0; slopes out to z=1 and down to y=-0.5. Eight stripes with billow, scalloped valance, iron ribs. */
export function awning() {
  const P = roles(PR), N = 8, sw = 1 / N;
  for (let i = 0; i < N; i++) {
    const role = i % 2 ? 'awning2' : 'awning', x0 = -0.5 + i * sw, A = new Builder();
    grid(A, 3, 8, (u, v) => V(x0 + u * sw, -0.5 * v - 0.035 * Math.sin(v * Math.PI) + 0.02 * Math.sin(u * Math.PI) * (0.3 + v) * -1, v), { col: (u, v) => { const g = 0.78 + 0.22 * v - 0.12 * Math.sin(u * Math.PI); return [g, g, g]; } });
    put(P[role], A, new THREE.Matrix4());
    // valance: hanging flap with a rounded scallop
    const Fv = new Builder(); grid(Fv, 3, 4, (u, v) => { const sc = Math.sin(u * Math.PI); return V(x0 + u * sw, -0.5 - 0.075 * v * (0.35 + 0.65 * sc) - 0.0, 1 + 0.015 * v * 2 - 0.0 * u); }, { col: (u, v) => { const g = 0.92 - 0.18 * v; return [g, g, g]; } });
    put(P[role], Fv, new THREE.Matrix4());
    ball(P[role], V(x0 + sw / 2, -0.545, 1.012), [sw * 0.5, 0.045, 0.03], { nu: 10, nv: 5, col: [1, 1, 1] });
  }
  for (let i = 0; i <= N; i += 2) tube(P.iron, [V(-0.5 + i * sw, 0.0, 0.005), V(-0.5 + i * sw, -0.26, 0.5), V(-0.5 + i * sw, -0.5, 1.0)], 0.006, [0.6, 0.6, 0.62], 4);
  xl(P.iron, 1.02, 0.012, -0.04, 0.0, 0.012, 0, { n: 8, p: 3 });
  return P;
}
/* unit planter: length 1 along x (pot only 0.36 deep, 0.3 high), flowers and leaves up to y~0.75. Base at y=0, centred. */
export function planter() {
  const P = roles(PR);
  xl(P.pot, 1.0, 0.19, 0.0, 0.3, 0, 0, { n: 16, p: 4, endR: [0.05, 0.05], shade: (y) => 0.68 + 0.32 * sm(0, 0.3, y) });
  xl(P.trim, 1.04, 0.2, 0.26, 0.31, 0, 0, { n: 14, p: 3 });
  xl(P.soil, 0.92, 0.15, 0.27, 0.34, 0, 0, { n: 12, p: 3 });
  const rng = (i) => { const s = Math.sin(i * 91.7 + 3.1) * 43758.5; return s - Math.floor(s); };
  for (let i = 0; i < 9; i++) {
    const x = -0.42 + (i / 8) * 0.84, z = (rng(i) - 0.5) * 0.14, lean = (rng(i + 20) - 0.5) * 0.14, h = 0.3 + rng(i + 40) * 0.26;
    sweep(P.leaf, [V(x, 0.3, z), V(x + lean * 0.5, 0.3 + h * 0.5, z + lean * 0.3), V(x + lean, 0.3 + h, z + lean * 0.6)], { n0: V(0, 0, 1), sides: 4, w: (t) => 0.014, th: (t) => 0.012, col: (t) => [0.7 + 0.3 * t, 0.7 + 0.3 * t, 0.7 + 0.3 * t], ao: 0.1 });
    const role = ['bloom', 'bloom2', 'bloom3'][i % 3], cx = x + lean, cy = 0.3 + h + 0.015, cz = z + lean * 0.6;
    ball(P[role], V(cx, cy, cz), [0.07, 0.055, 0.07], { nu: 8, nv: 5, col: [1, 1, 1], ao: 0.3 });
    for (let k = 0; k < 5; k++) { const a = (k / 5) * Math.PI * 2 + i; ball(P[role], V(cx + Math.cos(a) * 0.06, cy - 0.01, cz + Math.sin(a) * 0.06), [0.045, 0.03, 0.045], { nu: 6, nv: 3, col: [1, 1, 1], ao: 0.3 }); }
    ball(P.gold, V(cx, cy + 0.035, cz), [0.028, 0.02, 0.028], { nu: 5, nv: 3, col: [1, 1, 1] });
  }
  for (let i = 0; i < 5; i++) ball(P.leaf, V(-0.4 + i * 0.2, 0.37, (i % 2 ? 0.07 : -0.07)), [0.1, 0.05, 0.06], { nu: 8, nv: 5, col: [0.9, 0.9, 0.9], rz: (i - 2) * 0.2 });
  return P;
}
/* hanging shop sign: iron bracket from the wall (z=0) out to z=1.5 along +Z, two hangers, wooden board in the plane x=0 spanning z 0.3..1.4 and y -1.15..-0.35. Lettering planes sit at x=+-0.06 (board role). */
export function shopSign() {
  const P = roles(PR), iron = [0.7, 0.7, 0.72];
  tube(P.iron, [V(0, 0, 0), V(0, 0.02, 0.75), V(0, 0, 1.5)], 0.03, iron, 6); tube(P.iron, [V(0, -0.5, 0.02), V(0, -0.2, 0.7), V(0, -0.02, 1.3)], 0.022, iron, 5);
  ball(P.iron, V(0, 0, 1.53), [0.06, 0.06, 0.06], { nu: 8, nv: 5 });
  [0.45, 1.25].forEach((z) => tube(P.iron, [V(0, 0, z), V(0, -0.36, z)], 0.012, iron, 4));
  loft(P.wood, [{ z: 0.3, hw: 0.045, y0: -1.15, y1: -0.35 }, { z: 1.4, hw: 0.045, y0: -1.15, y1: -0.35 }], { n: 20, p: 3.2, dz: 0.2, endR: [0.03, 0.03], shade: (y) => 0.8 + 0.2 * sm(-1.15, -0.4, y) });
  [-1, 1].forEach((s) => { const F = new Builder(); loft(F, [{ z: 0.38, hw: 0.012, y0: -1.07, y1: -0.43 }, { z: 1.32, hw: 0.012, y0: -1.07, y1: -0.43 }], { n: 20, p: 6, dz: 0.1, endR: [0.0, 0.0] }); put(P.board, F, M(s * 0.05, 0, 0, 0)); });
  ball(P.gold, V(0, -0.37, 0.85), [0.07, 0.07, 0.1], { nu: 8, nv: 5 });
  return P;
}
/* unit fascia board: width 1 (x), height 1 (y), centred at origin, face toward +z at z~0.06 (board role, for the lettering), frame in trim, 0.1 deep */
export function signBoard() {
  const P = roles(PR);
  const T = new Builder(); loft(T, [{ z: -0.05, hw: 0.5, y0: -0.5, y1: 0.5 }, { z: 0.05, hw: 0.5, y0: -0.5, y1: 0.5 }], { n: 24, p: 5, dz: 0.05, endR: [0.02, 0.02], shade: (y) => 0.82 + 0.18 * sm(-0.5, 0.2, y) }); put(P.wood, T, new THREE.Matrix4());
  const F = new Builder(); loft(F, [{ z: 0, hw: 0.44, y0: -0.4, y1: 0.4 }, { z: 0.02, hw: 0.44, y0: -0.4, y1: 0.4 }], { n: 24, p: 8, dz: 0.02, endR: [0.0, 0.0] }); put(P.board, F, M(0, 0, 0.052, 0));
  return P;
}
/* cupcake topper: unit height ~1.6, base y=0, centred; wrapper (gold) with ridges, swirled frosting (pink), cherry (tail) */
export function cupcake() {
  const P = roles(PR);
  grid(P.gold, 28, 5, (u, v) => { const a = u * Math.PI * 2, r = (0.36 + 0.2 * v) * (1 + 0.05 * Math.sin(a * 12)); return V(Math.cos(a) * r, v * 0.62, Math.sin(a) * r); }, { closeU: true, col: (u, v) => { const g = 0.7 + 0.3 * v; return [g, g, g]; }, flip: true });
  grid(P.gold, 28, 1, (u, v) => V(Math.cos(u * Math.PI * 2) * 0.56 * (1 - v), 0.62 + 0.0 * v, Math.sin(u * Math.PI * 2) * 0.56 * (1 - v)), { closeU: true, col: () => [0.9, 0.9, 0.9] });
  const pts = []; for (let i = 0; i <= 28; i++) { const t = i / 28; pts.push(V(0, 0.62 + t * 0.9, 0)); }
  const sw = (n, rr, role, col, ph) => { const C = []; for (let i = 0; i <= n; i++) { const t = i / n, a = ph + t * Math.PI * 2 * 2.4; C.push(V(Math.cos(a) * rr * (1 - 0.8 * t), 0.7 + t * 0.78, Math.sin(a) * rr * (1 - 0.8 * t))); } sweep(P[role], C, { n0: V(0, 1, 0), sides: 8, w: (t) => 0.2 * (1 - 0.6 * t) + 0.05, th: (t) => 0.17 * (1 - 0.6 * t) + 0.05, col: (t) => [col * (0.8 + 0.2 * t), col * (0.8 + 0.2 * t), col * (0.8 + 0.2 * t)], ao: 0.35 }); };
  sw(26, 0.4, 'pink', 1, 0);
  ball(P.tail, V(0, 1.6, 0), [0.12, 0.12, 0.12], { nu: 10, nv: 7 }); tube(P.leaf, [V(0, 1.7, 0), V(0.05, 1.82, 0.02)], 0.012, [0.8, 0.8, 0.8], 4);
  return P;
}
export const PROPS = { awning, planter, shopsign: shopSign, signboard: signBoard, cupcake };
