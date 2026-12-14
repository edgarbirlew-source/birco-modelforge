/* Town vehicles built from the lofted-shell primitives in vehicle.mjs. */
import * as THREE from 'three';
import { Builder, sweep, ball, grid } from './sweep.mjs';
import { roles, loft, put, wheel, arch, mountWheels, tube, ring, bodyShade, V, sm, M } from './vehicle.mjs';
const ROLES = ['body', 'accent', 'trim', 'dark', 'glass', 'tire', 'rim', 'lamp', 'tail', 'awning', 'awning2', 'wood', 'gold', 'pink', 'pink2'];
const sdl = (B, a, b, rad, col) => tube(B, [V(...a), V(...b)], rad, col, 5);
function xloft(B, len, hd, y0, y1, z, x, o) { const T = new Builder(); loft(T, [{ z: -len / 2, hw: hd, y0, y1 }, { z: len / 2, hw: hd, y0, y1 }], Object.assign({ n: 12, p: 3, dz: len / 3 }, o)); put(B, T, M(x || 0, 0, z, Math.PI / 2)); }
function archCut(spots, ra, hwSide) { return (x, y, z) => Math.abs(x) > hwSide * 0.78 && spots.some(([cz, r]) => Math.hypot(z - cz, y - r) < ra(r)); }

export function pickup() {
  const P = roles(ROLES), W = 2.1, hw = 1.05, r = 0.52, ra = r * 1.28, wz = [1.8, -1.55], wx = 0.92;
  const cut = archCut(wz.map((z) => [z, r]), () => ra - 0.01, hw);
  // rocker/cladding and main body; both get arch openings
  loft(P.accent, [{ z: -2.8, hw: 1.058, y0: 0.5, y1: 1.02 }, { z: 2.8, hw: 1.058, y0: 0.5, y1: 1.02 }], { n: 16, p: 5, dz: 0.2, endR: [0.35, 0.3], cut, shade: bodyShade(0.5, 1.0) });
  loft(P.body, [{ z: -2.85, hw, y0: 0.95, y1: 1.46 }, { z: -1.07, hw, y0: 0.95, y1: 1.46 }, { z: -1.0, hw, y0: 0.95, y1: 1.78 }, { z: 0.95, hw, y0: 0.95, y1: 1.79 }, { z: 1.25, hw: 1.04, y0: 0.95, y1: 1.76 }, { z: 2.2, hw: 1.01, y0: 0.95, y1: 1.7 }, { z: 2.85, hw: 0.97, y0: 0.95, y1: 1.58 }],
    { n: 24, p: 4.5, dz: 0.2, endR: [0.28, 0.4], cut, shade: bodyShade(0.95, 1.8) });
  // cab: glass greenhouse, soft roof, pillars
  loft(P.glass, [{ z: 1.1, hw: 0.84, y0: 1.7, y1: 2.04 }, { z: 0.66, hw: 0.88, y0: 1.7, y1: 2.5 }, { z: -0.7, hw: 0.88, y0: 1.7, y1: 2.5 }, { z: -0.96, hw: 0.84, y0: 1.7, y1: 2.2 }], { n: 20, p: 4, dz: 0.2, endR: [0.18, 0.12] });
  loft(P.body, [{ z: 0.9, hw: 0.9, y0: 2.3, y1: 2.54 }, { z: 0.5, hw: 0.94, y0: 2.36, y1: 2.62 }, { z: -0.72, hw: 0.94, y0: 2.36, y1: 2.62 }, { z: -1.04, hw: 0.9, y0: 2.28, y1: 2.5 }], { n: 22, p: 3.4, dz: 0.2, endR: [0.28, 0.22], shade: (y, r_, a) => 0.82 + 0.18 * Math.max(0, Math.sin(a)) });
  [-1, 1].forEach((s) => {
    tube(P.body, [V(s * 0.84, 1.72, 1.08), V(s * 0.9, 2.1, 0.8), V(s * 0.93, 2.46, 0.52)], 0.075, [0.92, 0.92, 0.92], 7);
    sdl(P.body, [s * 0.9, 1.74, -0.04], [s * 0.93, 2.5, -0.04], 0.06, [0.9, 0.9, 0.9]);
    tube(P.body, [V(s * 0.85, 1.72, -0.96), V(s * 0.9, 2.1, -0.9), V(s * 0.9, 2.44, -0.84)], 0.1, [0.9, 0.9, 0.9], 7);
    // seat backs, dark interior, steering wheel
    const sb = { n: 14, p: 3, dz: 0.2, endR: [0.05, 0.05] };
    loft(P.dark, [{ z: -0.45, hw: 0.3, cx: s * 0.42, y0: 1.75, y1: 2.32 }, { z: -0.7, hw: 0.3, cx: s * 0.42, y0: 1.75, y1: 2.34 }], sb);
    // door seams, handles, mirror
    sdl(P.dark, [s * 1.056, 1.0, 0.92], [s * 1.056, 1.74, 0.92], 0.014, [0.5, 0.5, 0.55]); sdl(P.dark, [s * 1.056, 1.0, -0.04], [s * 1.056, 1.74, -0.04], 0.014, [0.5, 0.5, 0.55]); sdl(P.dark, [s * 1.056, 1.0, -0.96], [s * 1.056, 1.74, -0.96], 0.014, [0.5, 0.5, 0.55]);
    ball(P.trim, V(s * 1.07, 1.6, 0.12), [0.03, 0.045, 0.16], { nu: 8, nv: 5, col: [1, 1, 1] }); ball(P.trim, V(s * 1.07, 1.6, -0.82), [0.03, 0.045, 0.16], { nu: 8, nv: 5, col: [1, 1, 1] });
    tube(P.dark, [V(s * 1.0, 2.02, 0.95), V(s * 1.16, 2.1, 0.92)], 0.025, [0.5, 0.5, 0.55], 6); ball(P.body, V(s * 1.19, 2.12, 0.91), [0.06, 0.16, 0.12], { nu: 10, nv: 7, col: [0.95, 0.95, 0.95] });
    // headlamp, ring, tail lamp, bed wall
    ball(P.lamp, V(s * 0.62, 1.36, 2.62), [0.17, 0.17, 0.1], { nu: 12, nv: 8, rx: 0, col: [1, 1, 1] }); ring(P.trim, V(s * 0.62, 1.36, 2.67), 0.2, 0.035, 'z');
    ball(P.tail, V(s * 0.84, 1.2, -2.8), [0.2, 0.09, 0.07], { nu: 10, nv: 6, col: [1, 1, 1] });
    loft(P.body, [{ z: -1.12, hw: 0.1, cx: s * 0.95, y0: 1.4, y1: 1.98 }, { z: -2.78, hw: 0.1, cx: s * 0.95, y0: 1.4, y1: 1.98 }], { n: 16, p: 3.5, dz: 0.4, endR: [0.08, 0.08], shade: bodyShade(1.4, 2.0) });
    loft(P.trim, [{ z: -1.12, hw: 0.125, cx: s * 0.95, y0: 1.93, y1: 2.04 }, { z: -2.78, hw: 0.125, cx: s * 0.95, y0: 1.93, y1: 2.04 }], { n: 12, p: 3, dz: 0.5, endR: [0.08, 0.08] });
  });
  loft(P.dark, [{ z: 0.75, hw: 0.78, y0: 1.76, y1: 2.02 }, { z: 0.95, hw: 0.78, y0: 1.76, y1: 2.02 }], { n: 14, p: 3, dz: 0.2, endR: [0.06, 0.06] }); ring(P.dark, V(0.42, 2.0, 0.55), 0.17, 0.03, 'z');
  loft(P.dark, [{ z: -1.12, hw: 0.86, y0: 1.44, y1: 1.52 }, { z: -2.75, hw: 0.86, y0: 1.44, y1: 1.52 }], { n: 12, p: 3, dz: 0.5, endR: [0.05, 0.05] });
  loft(P.body, [{ z: -2.74, hw: 0.95, y0: 1.4, y1: 1.97 }, { z: -2.88, hw: 0.95, y0: 1.4, y1: 1.97 }], { n: 20, p: 3.5, dz: 0.14, endR: [0.05, 0.05], shade: bodyShade(1.4, 2.0) });
  loft(P.body, [{ z: -1.1, hw: 0.86, y0: 1.4, y1: 2.1 }, { z: -1.2, hw: 0.86, y0: 1.4, y1: 2.1 }], { n: 20, p: 3.5, dz: 0.14, endR: [0.05, 0.05] });
  // bumpers, slot vent, bed liner rails
  xloft(P.trim, 2.3, 0.17, 0.66, 0.94, 2.82); xloft(P.trim, 2.3, 0.17, 0.66, 0.94, -2.86);
  xloft(P.dark, 1.1, 0.04, 1.14, 1.22, 2.76, 0, { p: 3 }); xloft(P.trim, 1.4, 0.04, 1.02, 1.08, 2.8, 0, { p: 3 });
  mountWheels(P, [[wx, wz[0]], [-wx, wz[0]], [wx, wz[1]], [-wx, wz[1]]], r, 0.34, hw);
  [-1, 1].forEach((s) => wz.forEach((z) => arch(P, s, hw, r, z, ra, 0.1)));
  return P;
}

export function foodTruck() {
  const P = roles(ROLES), W = 2.5, hw = 1.24, r = 0.55, ra = r * 1.3, wz = [1.85, -1.7], wx = 1.1;
  const sw = { x0: 0.0, z0: -2.55, z1: 0.25, y0: 1.95, y1: 3.0 }; // serving opening on +x
  const cutA = archCut(wz.map((z) => [z, r]), () => ra - 0.01, hw);
  const cutB = (x, y, z) => cutA(x, y, z) || (x > hw * 0.6 && z > sw.z0 && z < sw.z1 && y > sw.y0 && y < sw.y1);
  loft(P.accent, [{ z: -3.0, hw: 1.25, y0: 0.5, y1: 1.5 }, { z: 3.0, hw: 1.25, y0: 0.5, y1: 1.5 }], { n: 20, p: 4.5, dz: 0.2, endR: [0.5, 0.45], cut: cutA, shade: bodyShade(0.5, 1.5) });
  loft(P.body, [{ z: -3.05, hw, y0: 1.42, y1: 3.26 }, { z: 1.5, hw, y0: 1.42, y1: 3.28 }, { z: 2.1, hw: 1.2, y0: 1.42, y1: 3.1 }, { z: 3.0, hw: 1.15, y0: 1.42, y1: 2.9 }], { n: 28, p: 5, dz: 0.2, endR: [0.4, 0.6], cut: cutB, shade: (y) => 0.7 + 0.3 * sm(1.4, 2.8, y) });
  loft(P.awning, [{ z: -3.0, hw: 1.262, y0: 1.5, y1: 1.64 }, { z: 2.9, hw: 1.262, y0: 1.5, y1: 1.64 }], { n: 20, p: 4, dz: 0.3, endR: [0.4, 0.4] });
  loft(P.accent, [{ z: -3.0, hw: 1.285, y0: 3.14, y1: 3.38 }, { z: 1.7, hw: 1.285, y0: 3.14, y1: 3.38 }], { n: 20, p: 4, dz: 0.3, endR: [0.2, 0.3] });
  // cab glass: wide split windshield + side panes
  loft(P.glass, [{ z: 2.96, hw: 1.0, y0: 2.0, y1: 2.88 }, { z: 3.02, hw: 1.0, y0: 2.0, y1: 2.88 }], { n: 24, p: 4, dz: 0.1, endR: [0.2, 0.05] });
  tube(P.body, [V(0, 2.0, 3.12), V(0, 2.9, 3.1)], 0.06, [1, 1, 1], 7);
  [-1, 1].forEach((s) => {
    loft(P.glass, [{ z: 1.5, hw: 0.05, cx: s * 1.225, y0: 2.1, y1: 2.9 }, { z: 2.7, hw: 0.05, cx: s * 1.2, y0: 2.1, y1: 2.9 }], { n: 20, p: 3.2, dz: 0.2, endR: [0.1, 0.1] });
    tube(P.body, [V(s * 1.24, 2.0, 2.0), V(s * 1.24, 2.95, 2.0)], 0.06, [1, 1, 1], 6);
    ball(P.lamp, V(s * 0.85, 1.55, 2.98), [0.19, 0.19, 0.1], { nu: 12, nv: 8, col: [1, 1, 1] }); ring(P.trim, V(s * 0.85, 1.55, 3.02), 0.22, 0.04, 'z');
    ball(P.tail, V(s * 0.9, 1.3, -3.02), [0.2, 0.12, 0.07], { nu: 10, nv: 6, col: [1, 1, 1] });
    tube(P.dark, [V(s * 1.15, 2.4, 2.8), V(s * 1.38, 2.5, 2.75)], 0.03, [0.5, 0.5, 0.55], 6); ball(P.accent, V(s * 1.42, 2.5, 2.74), [0.06, 0.2, 0.13], { nu: 10, nv: 7, col: [1, 1, 1] });
  });
  xloft(P.dark, 1.5, 0.04, 1.08, 1.2, 3.02, 0, { p: 3 }); xloft(P.trim, 1.6, 0.05, 1.3, 1.38, 3.04, 0, { p: 3 });
  xloft(P.trim, 2.6, 0.2, 0.62, 0.96, 3.02); xloft(P.trim, 2.6, 0.2, 0.62, 0.96, -3.08);
  // serving window: dark interior panel, frame, wooden counter, cups, menu board
  const mid = (sw.z0 + sw.z1) / 2, len = sw.z1 - sw.z0;
  const D = new Builder(); grid(D, 1, 1, (u, v) => V(0.85, sw.y0 + v * (sw.y1 - sw.y0), sw.z0 + u * len), { col: () => [0.5, 0.5, 0.55], flip: true }); put(P.dark, D, new THREE.Matrix4());
  const fr = (a, b) => tube(P.trim, [V(...a), V(...b)], 0.055, [1, 1, 1], 7);
  fr([hw + 0.02, sw.y0, sw.z0], [hw + 0.02, sw.y0, sw.z1]); fr([hw + 0.02, sw.y1, sw.z0], [hw + 0.02, sw.y1, sw.z1]); fr([hw + 0.02, sw.y0, sw.z0], [hw + 0.02, sw.y1, sw.z0]); fr([hw + 0.02, sw.y0, sw.z1], [hw + 0.02, sw.y1, sw.z1]);
  loft(P.wood, [{ z: sw.z0 - 0.15, hw: 0.32, cx: hw + 0.28, y0: 1.9, y1: 2.0 }, { z: sw.z1 + 0.15, hw: 0.32, cx: hw + 0.28, y0: 1.9, y1: 2.0 }], { n: 14, p: 3, dz: 0.5, endR: [0.08, 0.08], shade: (y) => 0.8 + 0.2 * sm(1.9, 2.0, y) });
  [['gold', 0], ['awning', 1], ['pink2', 2], ['gold', 3], ['awning', 4]].forEach(([role, i]) => { const z = sw.z0 + 0.5 + i * 0.5; tube(P[role], [V(hw + 0.3, 2.0, z), V(hw + 0.3, 2.28, z)], 0.085 - (i % 2) * 0.01, [1, 1, 1], 10); });
  // striped awning over the counter: sloped stripes with scalloped valance
  const n = 8, wd = len / n; for (let i = 0; i < n; i++) { const role = i % 2 ? 'awning2' : 'awning', z0 = sw.z0 + i * wd, A = new Builder();
    grid(A, 1, 5, (u, v) => V(hw + 0.02 + v * 0.95, 3.14 - v * 0.5 - 0.07 * Math.sin(v * Math.PI), z0 + u * wd), { col: (u, v) => [0.85 + 0.15 * v, 0.85 + 0.15 * v, 0.85 + 0.15 * v] }); put(P[role], A, new THREE.Matrix4());
    ball(P[role], V(hw + 1.0, 2.62, z0 + wd / 2), [0.1, 0.17, wd * 0.52], { nu: 10, nv: 6, col: [1, 1, 1] }); }
  loft(P.dark, [{ z: -2.9, hw: 0.04, cx: hw + 0.02, y0: 1.8, y1: 2.7 }, { z: -2.9 + 0.55, hw: 0.04, cx: hw + 0.02, y0: 1.8, y1: 2.7 }], { n: 12, p: 3, dz: 0.3, endR: [0.05, 0.05] });
  // roof: vent, cupcake topper
  tube(P.trim, [V(-0.7, 3.3, -2.2), V(-0.7, 3.78, -2.2)], 0.2, [0.9, 0.9, 0.9], 12); tube(P.trim, [V(-0.7, 3.78, -2.2), V(-0.7, 3.88, -2.2)], 0.28, [0.7, 0.7, 0.7], 12);
  ball(P.gold, V(0, 3.56, -1.0), [0.5, 0.22, 0.5], { nu: 18, nv: 8, col: [1, 1, 1], ao: 0.4 }); ball(P.pink, V(0, 3.9, -1.0), [0.46, 0.3, 0.46], { nu: 18, nv: 9, col: [1, 1, 1], ao: 0.3 }); ball(P.pink2, V(0, 4.18, -1.0), [0.3, 0.2, 0.3], { nu: 14, nv: 8, col: [1, 1, 1] }); ball(P.tail, V(0, 4.42, -1.0), [0.12, 0.12, 0.12], { nu: 10, nv: 6, col: [1, 1, 1] });
  mountWheels(P, [[wx, wz[0]], [-wx, wz[0]], [wx, wz[1]], [-wx, wz[1]]], r, 0.36, hw);
  [-1, 1].forEach((s) => wz.forEach((z) => arch(P, s, hw, r, z, ra, 0.1)));
  return P;
}

/* Compact cars from one parametric recipe: hatchback and boxy-friendly van. */
function compact(o) {
  const P = roles(ROLES), hw = o.W / 2, r = o.r, ra = r * 1.3, L = o.L / 2 - 0.02, wz = o.wz, wx = hw - o.ww / 2 + 0.04;
  const cut = archCut(wz.map((z) => [z, r]), () => ra - 0.01, hw);
  const y0 = r * 0.95;
  loft(P.body, o.body.map(([z, h1, w]) => ({ z, hw: hw * (w || 1), y0, y1: h1 })), { n: 24, p: o.p || 4.4, dz: 0.2, endR: [0.35, 0.3], cut, shade: bodyShade(y0, o.roof) });
  loft(P.accent, [{ z: -L, hw: hw + 0.008, y0: y0 - 0.14, y1: y0 + 0.28 }, { z: L, hw: hw + 0.008, y0: y0 - 0.14, y1: y0 + 0.28 }], { n: 14, p: 5, dz: 0.2, endR: [0.3, 0.3], cut, shade: bodyShade(y0 - 0.14, y0 + 0.28) });
  loft(P.glass, o.glass.map(([z, a, b, w]) => ({ z, hw: hw * w, y0: a, y1: b })), { n: 20, p: 4, dz: 0.2, endR: [0.16, 0.12] });
  if (o.roofL) loft(P.body, o.roofL.map(([z, a, b, w]) => ({ z, hw: hw * w, y0: a, y1: b })), { n: 22, p: 3.4, dz: 0.2, endR: [0.25, 0.22], shade: (y, r_, a) => 0.82 + 0.18 * Math.max(0, Math.sin(a)) });
  [-1, 1].forEach((s) => {
    (o.pillars || []).forEach(([a, b, rad]) => tube(P.body, a.map((q, i) => V(s * q[0], q[1], q[2])).concat(b ? [] : []), rad, [0.9, 0.9, 0.9], 7));
    if (o.sideGlass) { const g = o.sideGlass; loft(P.glass, [{ z: g[0], hw: 0.05, cx: s * (hw - 0.02), y0: g[2], y1: g[3] }, { z: g[1], hw: 0.05, cx: s * (hw - 0.02), y0: g[2], y1: g[3] }], { n: 14, p: 3.2, dz: 0.3, endR: [0.12, 0.12] }); }
    ball(P.lamp, V(s * o.lampX, o.lampY, L - 0.12), [0.15, 0.15, 0.09], { nu: 12, nv: 8 }); ring(P.trim, V(s * o.lampX, o.lampY, L - 0.08), 0.17, 0.03, 'z');
    ball(P.tail, V(s * (hw - 0.3), o.tailY, -L + 0.04), [0.19, 0.1, 0.06], { nu: 10, nv: 6 });
    ball(P.trim, V(s * (hw + 0.012), o.handleY, o.handleZ), [0.03, 0.04, 0.14], { nu: 8, nv: 5 });
    tube(P.dark, [V(s * (hw - 0.05), o.mirrorY, o.mirrorZ), V(s * (hw + 0.1), o.mirrorY + 0.04, o.mirrorZ - 0.02)], 0.022, [0.5, 0.5, 0.55], 5); ball(P.body, V(s * (hw + 0.13), o.mirrorY + 0.05, o.mirrorZ - 0.03), [0.05, 0.12, 0.09], { nu: 10, nv: 6 });
    o.seams.forEach((z) => sdl(P.dark, [s * (hw + 0.004), y0 + 0.2, z], [s * (hw + 0.004), o.belt - 0.02, z], 0.011, [0.5, 0.5, 0.55]));
  });
  xloft(P.trim, o.W + 0.04, 0.14, y0 - 0.12, y0 + 0.2, L - 0.02); xloft(P.trim, o.W + 0.04, 0.14, y0 - 0.12, y0 + 0.2, -L + 0.02);
  xloft(P.dark, o.W * 0.5, 0.04, o.lampY - 0.3, o.lampY - 0.2, L - 0.04, 0, { p: 3 });
  mountWheels(P, [[wx, wz[0]], [-wx, wz[0]], [wx, wz[1]], [-wx, wz[1]]], r, o.ww, hw);
  [-1, 1].forEach((s) => wz.forEach((z) => arch(P, s, hw, r, z, ra, 0.08)));
  return P;
}
export function hatchback() {
  return compact({ L: 3.7, W: 1.8, r: 0.42, ww: 0.26, wz: [1.15, -1.15], roof: 1.8, belt: 1.05, p: 4.2,
    body: [[-1.85, 1.08, 0.97], [-1.5, 1.12], [-0.4, 1.1], [0.6, 1.1], [1.2, 1.0], [1.85, 0.9, 0.96]],
    glass: [[0.6, 1.0, 1.36, 0.84], [0.2, 1.0, 1.78, 0.86], [-1.0, 1.0, 1.78, 0.86], [-1.6, 1.0, 1.5, 0.8]],
    roofL: [[0.3, 1.66, 1.82, 0.88], [-0.2, 1.7, 1.86, 0.92], [-1.1, 1.7, 1.86, 0.92], [-1.68, 1.5, 1.66, 0.84]],
    pillars: [[[[0.74, 1.02, 0.6], [0.78, 1.34, 0.34], [0.79, 1.64, 0.1]], null, 0.055], [[[0.8, 1.02, -0.5], [0.82, 1.4, -0.5], [0.82, 1.7, -0.5]], null, 0.045], [[[0.72, 1.02, -1.45], [0.76, 1.34, -1.4], [0.78, 1.56, -1.3]], null, 0.07]],
    lampX: 0.6, lampY: 0.84, tailY: 0.9, handleY: 1.0, handleZ: 0.0, mirrorY: 1.2, mirrorZ: 0.55, seams: [0.45, -0.5] });
}
export function van() {
  return compact({ L: 4.8, W: 2.1, r: 0.46, ww: 0.3, wz: [1.55, -1.5], roof: 2.9, belt: 1.7, p: 5,
    body: [[-2.4, 2.45, 0.98], [-2.0, 2.78], [1.0, 2.8], [1.7, 2.5], [2.4, 1.78, 0.94]],
    glass: [[2.1, 2.0, 2.1, 0.78], [2.0, 2.1, 2.22, 0.84], [1.9, 2.22, 2.32, 0.86], [1.76, 2.4, 2.5, 0.88], [1.64, 2.5, 2.58, 0.88]],
    sideGlass: [0.45, 1.5, 1.8, 2.3],
    lampX: 0.7, lampY: 0.95, tailY: 1.15, handleY: 1.5, handleZ: 0.6, mirrorY: 1.95, mirrorZ: 1.95, seams: [0.9, -1.2] });
}
export const VEHICLES = { pickup, foodtruck: foodTruck, hatchback, van };
