/* The two-storey porch house baked by ModelForge. Footprint 9.2 x 6.0 centred on the origin, front (+Z) with a full-width columned porch, cross gable,
   shingled roofs, brick chimney, shuttered windows, panelled door. Ground y=0 (the game places a sidewalk pad at y<=0.5). Roles: wall trim roof brick stone door glass shutter wood brass iron. */
import * as THREE from 'three';
import { V, sm, hash, gridO, bbox, lathe, roofPlane, bag, place, put } from './geom.mjs';
import { tube } from './vehicle.mjs';
const W = 9.2, D = 6.0, Y0 = 0.78, EV = 3.4, EAVE = 5.9, RISE = 2.5, ROLES = ['wall', 'trim', 'roof', 'brick', 'stone', 'door', 'glass', 'shutter', 'wood', 'brass', 'iron'];
const white = [1, 1, 1];
/* clapboard wall: course height 0.3. Plane through (x0..x1) horizontally in 'a' and y0..y1; face points toward +normal side. */
function siding(B, P0, P1, y0, y1, nrm, ref) {
  const NV = Math.round((y1 - y0) / 0.3) * 3, lx = P1.clone().sub(P0).length();
  gridO(B, 2, NV, (u, v) => { const y = y0 + v * (y1 - y0), f = ((y - y0) / 0.3) % 1, lip = 0.05 * (f < 0.86 ? (0.18 + f * 0.9) : (1 - (f - 0.86) / 0.14) * 0.95); return V(P0.x + (P1.x - P0.x) * u, y, P0.z + (P1.z - P0.z) * u).addScaledVector(nrm, lip); }, { ref, col: (u, v) => { const y = y0 + v * (y1 - y0), f = ((y - y0) / 0.3) % 1, g = (f > 0.9 ? 0.78 : 0.94 + 0.06 * f) * (0.9 + 0.1 * sm(0, 1.2, y - 0.5 + 0.4)); return [g, g, g]; } });
}
function windowC(w, h, o) {
  o = o || {}; const P = bag(ROLES), t = 0.09;
  bbox(P.glass, V(0, 0, -0.02), [w, h, 0.05], 0.01, [0.85, 0.9, 1], { flat: true, lo: true });
  [[0, h / 2 + t / 2, w + 2 * t, t], [0, -h / 2 - t / 2, w + 2 * t, t]].forEach(([x, y, ww, hh]) => bbox(P.trim, V(x, y, 0.03), [ww, hh, 0.12], 0.025, white, { lo: true }));
  [-1, 1].forEach((s) => bbox(P.trim, V(s * (w / 2 + t / 2), 0, 0.03), [t, h, 0.12], 0.025, white, { lo: true }));
  bbox(P.trim, V(0, 0, 0.03), [0.05, h, 0.06], 0.012, white, { flat: true, lo: true }); bbox(P.trim, V(0, 0, 0.03), [w, 0.05, 0.06], 0.012, white, { flat: true, lo: true }); // mullions
  bbox(P.trim, V(0, h / 2 - h * 0.28, 0.03), [w, 0.04, 0.05], 0.01, white, { flat: true, lo: true });
  bbox(P.trim, V(0, -h / 2 - t - 0.04, 0.1), [w + 0.36, 0.07, 0.2], 0.03, white, { lo: true }); // sill
  bbox(P.trim, V(0, h / 2 + t + 0.06, 0.07), [w + 0.34, 0.12, 0.17], 0.03, white, { lo: true }); // cap
  if (o.shutters) [-1, 1].forEach((s) => { const x = s * (w / 2 + t + 0.26), sh = h + 0.1; bbox(P.shutter, V(x, 0, 0.03), [0.42, sh, 0.06], 0.02, white, { lo: true });
    gridO(P.shutter, 1, 20, (u, v) => V(x - 0.15 + u * 0.3, -sh / 2 + 0.1 + v * (sh - 0.2), 0.065 + 0.028 * (((v * 10) % 1) < 0.5 ? ((v * 10) % 1) * 2 : 2 - ((v * 10) % 1) * 2)), { ref: V(x, 0, -1), col: (u, v) => { const f = (v * 10) % 1, g = 0.75 + 0.25 * (f < 0.5 ? f * 2 : 1 - (f - 0.5) * 2); return [g, g, g]; } }); });
  return P;
}
function column(h) {
  const P = bag(ROLES);
  bbox(P.trim, V(0, 0.07, 0), [0.4, 0.14, 0.4], 0.03, white, { lo: true });
  lathe(P.trim, [[0.2, 0.14], [0.2, 0.2], [0.15, 0.26], [0.135, 0.36], [0.135, 0.9], [0.125, h * 0.55], [0.115, h - 0.28], [0.1, h - 0.2], [0.12, h - 0.16], [0.17, h - 0.1], [0.2, h - 0.06]], 12, [0, 0, 0], { sub: 2 });
  bbox(P.trim, V(0, h - 0.03, 0), [0.44, 0.07, 0.44], 0.025, white, { lo: true }); return P;
}
function door() {
  const P = bag(ROLES), w = 1.1, h = 2.15;
  bbox(P.door, V(0, h / 2, 0), [w, h, 0.08], 0.02, white, { lo: true });
  [[-0.25, 0.46, 0.4, 0.62], [0.25, 0.46, 0.4, 0.62], [-0.25, 1.28, 0.4, 0.9], [0.25, 1.28, 0.4, 0.9]].forEach(([x, y, pw, ph]) => { bbox(P.door, V(x, y + 0.2, 0.045), [pw, ph, 0.04], 0.02, [0.86, 0.86, 0.86], { lo: true }); });
  bbox(P.glass, V(0, h - 0.4, 0.05), [0.62, 0.38, 0.03], 0.01, [0.85, 0.9, 1], { flat: true, lo: true });
  bbox(P.brass, V(0.38, 1.05, 0.08), [0.06, 0.06, 0.06], 0.02, white, { lo: true }); bbox(P.brass, V(0.38, 1.05, 0.07), [0.05, 0.2, 0.03], 0.01, white, { lo: true }); bbox(P.brass, V(0, 0.18, 0.05), [0.8, 0.22, 0.02], 0.01, white, { lo: true });
  // casing, transom, sidelights
  const tt = 0.1; [-1, 1].forEach((s) => bbox(P.trim, V(s * (w / 2 + tt / 2 + 0.03), h / 2, 0.02), [tt, h, 0.12], 0.03, white, { lo: true }));
  bbox(P.trim, V(0, h + 0.03 + tt / 2, 0.02), [w + 0.4, tt, 0.12], 0.03, white, { lo: true });
  bbox(P.glass, V(0, h + 0.4, -0.01), [w + 0.02, 0.5, 0.04], 0.01, [0.85, 0.9, 1], { flat: true, lo: true }); bbox(P.trim, V(0, h + 0.4, 0.03), [0.04, 0.5, 0.05], 0.01, white, { lo: true }); bbox(P.trim, V(0, h + 0.7 + 0.05, 0.03), [w + 0.4, 0.1, 0.12], 0.03, white, { lo: true });
  [-1, 1].forEach((s) => { const x = s * (w / 2 + 0.34); bbox(P.glass, V(x, 1.3, -0.01), [0.26, 1.9, 0.04], 0.01, [0.85, 0.9, 1], { flat: true, lo: true }); bbox(P.trim, V(x + s * 0.17, 1.3, 0.02), [0.08, 1.95, 0.1], 0.025, white, { lo: true }); bbox(P.trim, V(x, 0.3, 0.02), [0.4, 0.1, 0.1], 0.02, white, { lo: true }); bbox(P.trim, V(x, 2.35, 0.02), [0.4, 0.1, 0.1], 0.02, white, { lo: true }); });
  return P;
}
function sconce() { const P = bag(ROLES); bbox(P.iron, V(0, 0, 0), [0.05, 0.22, 0.06], 0.015, white, { lo: true }); lathe(P.glass, [[0.07, -0.1], [0.1, 0.0], [0.12, 0.14]], 8, [0, 0.0, 0.12], { sub: 1 }); lathe(P.iron, [[0.1, 0.14], [0.0, 0.22]], 8, [0, 0.0, 0.12], {}); return P; }
function chimney() {
  const P = bag(ROLES), w = 1.0, d = 1.0, y0 = 0, y1 = 3.1, N = 20;
  const face = (p0, p1, n) => gridO(P.brick, 2, N * 3, (u, v) => { const y = y0 + v * (y1 - y0), f = (v * N) % 1, g = f; return V(p0.x + (p1.x - p0.x) * u, y, p0.z + (p1.z - p0.z) * u).addScaledVector(n, 0.025 * (0.15 + Math.min(1, f / 0.1) * (f < 0.88 ? 1 : 1 - (f - 0.88) / 0.12))); }, { ref: V(0, 1, 0), col: (u, v) => { const f = (v * N) % 1, g = (f < 0.1 ? 0.7 : 0.88 + 0.12 * hash(Math.floor(v * N), Math.floor(u * 4))) * (0.75 + 0.25 * v); return [g, g, g]; } });
  face(V(-w / 2, 0, d / 2), V(w / 2, 0, d / 2), V(0, 0, 1)); face(V(w / 2, 0, -d / 2), V(-w / 2, 0, -d / 2), V(0, 0, -1)); face(V(w / 2, 0, d / 2), V(w / 2, 0, -d / 2), V(1, 0, 0)); face(V(-w / 2, 0, -d / 2), V(-w / 2, 0, d / 2), V(-1, 0, 0));
  bbox(P.stone, V(0, y1 + 0.07, 0), [w + 0.34, 0.14, d + 0.34], 0.04, white, { lo: true }); bbox(P.stone, V(0, y1 + 0.2, 0), [w + 0.16, 0.14, d + 0.16], 0.04, white, { lo: true }); bbox(P.stone, V(0, y1 + 0.3, 0), [w + 0.02, 0.1, d + 0.02], 0.03, white, { lo: true });
  lathe(P.iron, [[0.3, y1 + 0.34], [0.26, y1 + 0.4], [0.22, y1 + 0.6], [0.26, y1 + 0.66], [0.28, y1 + 0.72]], 12, [0, 0, 0], { sub: 1 }); return P;
}
export function house() {
  const P = bag(ROLES), hw = W / 2, hd = D / 2, ref = V(0, 3, 0);
  // foundation and walls
  bbox(P.stone, V(0, 0.62, 0), [W + 0.2, 0.62, D + 0.2], 0.05, [0.9, 0.9, 0.9], { flat: true });
  siding(P.wall, V(-hw, 0, hd), V(hw, 0, hd), 0.93, EAVE, V(0, 0, 1), ref); siding(P.wall, V(hw, 0, -hd), V(-hw, 0, -hd), 0.93, EAVE, V(0, 0, -1), ref);
  // side walls with gable triangles
  [1, -1].forEach((sx) => {
    siding(P.wall, V(sx * hw, 0, sx > 0 ? hd : -hd), V(sx * hw, 0, sx > 0 ? -hd : hd), 0.93, EAVE, V(sx, 0, 0), ref);
    gridO(P.wall, 8, 6, (u, v) => { const z = (u - 0.5) * D * (sx > 0 ? -1 : 1), top = RISE * (1 - Math.abs(2 * u - 1)); return V(sx * hw + sx * 0.03 * (1 - v), EAVE + v * top, z); }, { ref, col: () => [0.92, 0.92, 0.92] });
  });
  // corner boards, belt course
  [-1, 1].forEach((kx) => [-1, 1].forEach((kz) => bbox(P.trim, V(kx * (hw + 0.03), (0.9 + EAVE) / 2, kz * (hd + 0.03)), [0.24, EAVE - 0.9, 0.24], 0.04, white, { flat: true })));
  bbox(P.trim, V(0, EV, hd + 0.07), [W + 0.34, 0.17, 0.2], 0.04, white, { lo: true }); bbox(P.trim, V(0, EV, -hd - 0.07), [W + 0.34, 0.17, 0.2], 0.04, white, { lo: true });
  [-1, 1].forEach((s) => bbox(P.trim, V(s * (hw + 0.07), EV, 0), [0.2, 0.17, D + 0.34], 0.04, white, { lo: true }));
  // windows
  const wc = windowC(1.05, 1.5, { shutters: true });
  [-3.4, 3.4].forEach((x) => place(P, wc, x, 2.15, hd + 0.04, 0)); [-3.4, 0, 3.4].forEach((x, i) => place(P, i === 1 ? windowC(0.9, 1.4, {}) : wc, x, 4.65, hd + 0.04, 0));
  const ws = windowC(0.95, 1.4, {}); [-1.3, 1.5].forEach((z) => [2.15, 4.65].forEach((y) => { place(P, ws, hw + 0.03, y, z, Math.PI / 2); place(P, ws, -hw - 0.03, y, z, -Math.PI / 2); }));
  place(P, windowC(0.9, 1.4, {}), 1.0, 2.25, -hd - 0.03, Math.PI); place(P, windowC(0.9, 1.4, {}), -2.6, 4.65, -hd - 0.03, Math.PI); place(P, windowC(0.9, 1.4, {}), 2.6, 4.65, -hd - 0.03, Math.PI);
  // door + lanterns
  place(P, door(), 0, Y0, hd + 0.05, 0); [-1.75, 1.75].forEach((x) => place(P, sconce(), x, 2.75, hd + 0.05, 0));
  // front gable triangle with an attic round window (cross gable centred over the door)
  const a = 2.3, RG = a, ov = 0.42, sl = RG / a;
  gridO(P.wall, 6, 6, (u, v) => { const x = (u - 0.5) * 2 * a, top = RG * (1 - Math.abs(2 * u - 1)); return V(x, EAVE + v * top, hd + 0.03 * (1 - v)); }, { ref, col: () => [0.93, 0.93, 0.93] });
  { const T = bag(ROLES); lathe(T.trim, [[0.4, 0], [0.4, 0.07], [0.3, 0.07]], 16, [0, 0, 0], { axis: 'z' }); const c = V(0, EAVE + 0.8, hd + 0.04);
    tube(P.trim, Array.from({ length: 17 }, (_, i) => V(c.x + Math.cos(i / 16 * 6.2832) * 0.42, c.y + Math.sin(i / 16 * 6.2832) * 0.42, c.z + 0.05)), 0.05, white, 6);
    lathe(P.glass, [[0, 0], [0.38, 0], [0.38, 0.02]], 16, [c.x, c.y, c.z + 0.01], { axis: 'z', col: [0.85, 0.9, 1], shade: () => 1 });
    tube(P.trim, [V(c.x - 0.38, c.y, c.z + 0.04), V(c.x + 0.38, c.y, c.z + 0.04)], 0.018, white, 4); tube(P.trim, [V(c.x, c.y - 0.38, c.z + 0.04), V(c.x, c.y + 0.38, c.z + 0.04)], 0.018, white, 4); }
  // roofs: main gable along x
  const ovm = 0.55, slm = RISE / hd, ye = EAVE - ovm * slm, xo = hw + 0.5;
  [1, -1].forEach((s) => roofPlane(P.roof, V(-xo, ye, s * (hd + ovm)), V(xo, ye, s * (hd + ovm)), V(-xo, EAVE + RISE, 0), V(xo, EAVE + RISE, 0), { rows: 10, tab: 0.55, seed: s * 3, below: V(0, EAVE, 0), up: V(0, 1, 0) }));
  tube(P.roof, [V(-xo - 0.02, EAVE + RISE + 0.04, 0), V(xo + 0.02, EAVE + RISE + 0.04, 0)], 0.1, [0.8, 0.8, 0.8], 6);
  // fascia along the main eaves and barge boards up the gable ends
  [1, -1].forEach((s) => { bbox(P.trim, V(0, ye - 0.1, s * (hd + ovm)), [W + 1.04, 0.2, 0.08], 0.02, white, { lo: true }); [1, -1].forEach((e) => s > 0 && tube(P.trim, [V(e * (xo + 0.03), ye - 0.1, s * (hd + ovm)), V(e * (xo + 0.03), EAVE + RISE - 0.02, 0)], 0.075, white, 4)); });
  // cross gable roof over the door
  const zf = hd + ov, zb = 0.4, ye2 = EAVE - ov * sl, xe = a + ov;
  [1, -1].forEach((s) => roofPlane(P.roof, V(s * xe, ye2, zf), V(s * xe, ye2, zb), V(0, EAVE + RG, zf), V(0, EAVE + RG, zb), { rows: 6, tab: 0.55, seed: 9 + s, below: V(0, EAVE, 1.5), up: V(0, 1, 0) }));
  tube(P.roof, [V(0, EAVE + RG + 0.04, zf + 0.02), V(0, EAVE + RG + 0.04, zb)], 0.09, [0.8, 0.8, 0.8], 6);
  [1, -1].forEach((s) => tube(P.trim, [V(s * xe, ye2 - 0.1, zf + 0.03), V(0, EAVE + RG - 0.02, zf + 0.03)], 0.075, white, 4));
  // chimney (rear left of the ridge)
  place(P, chimney(), -2.76, EAVE + 0.7, -0.72, 0);
  // porch: deck, skirting, columns, roof, rails, steps
  const pw = 8.6, pd = 2.5, pz0 = hd, dk = 0.78;
  bbox(P.wood, V(0, dk - 0.1, pz0 + pd / 2), [pw, 0.2, pd], 0.03, [0.85, 0.85, 0.85], { flat: true });
  gridO(P.wood, 56, 1, (u, v) => V(-pw / 2 + 0.05 + u * (pw - 0.1), dk + 0.002 - 0.012 * (((u * 28) % 1) < 0.08 ? 1 : 0), pz0 + 0.05 + v * (pd - 0.1)), { ref: V(0, 0, 3), flip: true, col: (u) => [0.9 + 0.1 * hash(Math.floor(u * 28), 2), 0.9 + 0.1 * hash(Math.floor(u * 28), 2), 0.9 + 0.1 * hash(Math.floor(u * 28), 2)] });
  bbox(P.trim, V(0, 0.45, pz0 + pd + 0.02), [pw + 0.1, 0.36, 0.08], 0.02, white, { lo: true }); [-1, 1].forEach((s) => bbox(P.trim, V(s * (pw / 2 + 0.02), 0.45, pz0 + pd / 2), [0.08, 0.36, pd], 0.02, white, { lo: true }));
  const ph = 3.15 - dk, colX = [-4.1, -2.1, 2.1, 4.1], cz = pz0 + pd - 0.22;
  colX.forEach((x) => place(P, column(ph - 0.16), x, dk, cz, 0));
  // porch roof (shed) and its beam
  const py0 = 3.2, py1 = 3.55, pzf = pz0 + pd + 0.38, pxo = pw / 2 + 0.35;
  roofPlane(P.roof, V(-pxo, py0 - 0.0, pzf), V(pxo, py0, pzf), V(-pxo, py1 + 0.15, pz0 + 0.02), V(pxo, py1 + 0.15, pz0 + 0.02), { rows: 5, tab: 0.55, seed: 21, below: V(0, py0 - 1, pz0 + 1), up: V(0, 1, 0) });
  bbox(P.trim, V(0, py0 - 0.12, pzf - 0.05), [pw + 0.8, 0.24, 0.1], 0.025, white, { lo: true }); bbox(P.trim, V(0, 3.0, cz), [pw - 0.1, 0.22, 0.34], 0.03, white, { lo: true });
  [-1, 1].forEach((s) => bbox(P.trim, V(s * pxo, (py0 + py1) / 2 - 0.05, (pzf + pz0) / 2), [0.08, 0.2, pzf - pz0], 0.02, white, { }));
  // railings with turned balusters
  const rail = (x0, z0, x1, z1) => {
    const L = Math.hypot(x1 - x0, z1 - z0), ang = Math.atan2(x1 - x0, z1 - z0), cx = (x0 + x1) / 2, cz2 = (z0 + z1) / 2;
    bbox(P.trim, V(cx, dk + 0.92, cz2), [0.1, 0.09, L], 0.03, white, { ry: ang - Math.PI * 0 }); bbox(P.trim, V(cx, dk + 0.12, cz2), [0.1, 0.1, L], 0.025, white, { ry: ang });
    const n = Math.max(2, Math.round(L / 0.2)); for (let i = 1; i < n; i++) { const t = i / n, x = x0 + (x1 - x0) * t, z = z0 + (z1 - z0) * t; tube(P.trim, [V(x, dk + 0.17, z), V(x, dk + 0.4, z), V(x, dk + 0.62, z), V(x, dk + 0.87, z)], 0.026, [0.9, 0.9, 0.9], 4); }
  };
  rail(-4.1, cz, -2.1, cz); rail(-2.1, cz, -1.15, cz); rail(1.15, cz, 2.1, cz); rail(2.1, cz, 4.1, cz); rail(-4.1, cz, -4.1, pz0 + 0.2); rail(4.1, cz, 4.1, pz0 + 0.2);
  [-1.15, 1.15].forEach((x) => bbox(P.trim, V(x, dk + 0.5, cz), [0.1, 1.0, 0.1], 0.03, white, { lo: true }));
  // steps with cheeks
  [0, 1, 2].forEach((i) => bbox(P.stone, V(0, 0.3 + i * 0.16 - 0.05, pz0 + pd + 0.38 - i * 0.3), [2.1, 0.2, 0.55], 0.04, [0.95, 0.95, 0.95], {})); [-1, 1].forEach((s) => bbox(P.trim, V(s * 1.1, 0.5, pz0 + pd + 0.25), [0.12, 0.7, 1.0], 0.03, white, { lo: true }));
  return P;
}
export const BUILDINGS = { house };
