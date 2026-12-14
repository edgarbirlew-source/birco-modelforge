/* Sweep, helix and shell primitives. Every shape is built as a lofted ring section along a path (no sphere clusters), with baked
   root-to-tip gradient and contact darkening in vertex colours (COLOR_0, white = open). */
import * as THREE from 'three';
import { headPoint, dirAE } from './head.mjs';

export class Builder {
  constructor() { this.pos = []; this.col = []; this.idx = []; }
  get vc() { return this.pos.length / 3; }
  geometry() { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(this.col, 3)); g.setIndex(this.idx); g.computeVertexNormals(); return g; }
  get tris() { return this.idx.length / 3; }
}
const V = (x, y, z) => new THREE.Vector3(x, y, z);
export function frames(P, n0) {
  const n = P.length, T = [], Ns = [], Bs = [];
  for (let i = 0; i < n; i++) T.push(P[Math.min(i + 1, n - 1)].clone().sub(P[Math.max(i - 1, 0)]).normalize());
  let N = n0.clone(); N.addScaledVector(T[0], -N.dot(T[0])); if (N.lengthSq() < 1e-8) N = Math.abs(T[0].y) < 0.9 ? V(0, 1, 0) : V(1, 0, 0), N.addScaledVector(T[0], -N.dot(T[0])); N.normalize();
  for (let i = 0; i < n; i++) {
    if (i > 0) { const ax = T[i - 1].clone().cross(T[i]); const l = ax.length(); if (l > 1e-6) N.applyAxisAngle(ax.multiplyScalar(1 / l), Math.acos(Math.max(-1, Math.min(1, T[i - 1].dot(T[i]))))); N.addScaledVector(T[i], -N.dot(T[i])).normalize(); }
    Ns.push(N.clone()); Bs.push(T[i].clone().cross(N).normalize());
  }
  return { T, N: Ns, B: Bs };
}
/* Elliptical tube along P. o: n0 (start normal), sides, w(t) half width along B, th(t) half thickness along N, col(t)->[r,g,b], ao (inner-side darkening 0..1), wob(t,a) radial wobble. */
export function sweep(B, P, o) {
  const n = P.length, sides = o.sides || 6, F = frames(P, o.n0 || V(0, 1, 0)), base = B.vc, i0 = B.idx.length;
  for (let i = 0; i < n; i++) {
    const t = i / (n - 1), w = o.w(t), th = o.th ? o.th(t) : w, c = o.col ? o.col(t) : [1, 1, 1];
    for (let a = 0; a < sides; a++) {
      const ang = (a / sides) * Math.PI * 2, cx = Math.cos(ang), sy = Math.sin(ang), k = o.wob ? o.wob(t, ang) : 1;
      const p = P[i].clone().addScaledVector(F.N[i], cx * th * k).addScaledVector(F.B[i], sy * w * k);
      const ao = o.ao === undefined ? 0.74 + 0.26 * (0.5 + 0.5 * cx) : 1 - o.ao * (0.5 - 0.5 * cx);
      B.pos.push(p.x, p.y, p.z); B.col.push(c[0] * ao, c[1] * ao, c[2] * ao);
    }
  }
  const tip = B.vc; const pe = P[n - 1].clone().addScaledVector(F.T[n - 1], Math.max(o.w(1), (o.th ? o.th(1) : o.w(1))) * 0.6); const ce = o.col ? o.col(1) : [1, 1, 1];
  B.pos.push(pe.x, pe.y, pe.z); B.col.push(ce[0], ce[1], ce[2]);
  for (let i = 0; i < n - 1; i++) for (let a = 0; a < sides; a++) {
    const a0 = base + i * sides + a, a1 = base + i * sides + (a + 1) % sides, b0 = a0 + sides, b1 = a1 + sides; B.idx.push(a0, a1, b0, a1, b1, b0);
  }
  const last = base + (n - 1) * sides; for (let a = 0; a < sides; a++) B.idx.push(last + a, tip, last + (a + 1) % sides);
  // winding check on the first quad: face normal must point away from the path
  const g = (k) => V(B.pos[k * 3], B.pos[k * 3 + 1], B.pos[k * 3 + 2]);
  const q0 = base + 0, q1 = base + 1 % sides, q2 = base + sides; const fn = g(q1).sub(g(q0)).cross(g(q2).sub(g(q0))), out = g(q0).sub(P[0]);
  if (fn.dot(out) < 0) for (let k = i0; k < B.idx.length; k += 3) { const t = B.idx[k + 1]; B.idx[k + 1] = B.idx[k + 2]; B.idx[k + 2] = t; }
}
/* Helix points around a path: radius r(t), number of turns, phase. Uses parallel-transport frames so it never kinks. */
export function helix(P, turns, r, phase, n0) {
  const F = frames(P, n0 || V(0, 1, 0)), out = [];
  for (let i = 0; i < P.length; i++) { const t = i / (P.length - 1), ph = (phase || 0) + turns * Math.PI * 2 * t, rr = r(t); out.push(P[i].clone().addScaledVector(F.N[i], Math.cos(ph) * rr).addScaledVector(F.B[i], Math.sin(ph) * rr)); }
  return out;
}
export function spline(pts, n) { return new THREE.CatmullRomCurve3(pts, false, 'catmullrom', 0.5).getPoints(n); }
/* Keep a point out of the head and neck so locks drape over them, not through. */
export function clearHead(p, clear, yMin) {
  const L = p.length(); if (L > 1e-4 && p.y > -1.25) { const rh = headPoint(p.clone().normalize()).length(); const m = rh + clear; if (L < m) p.multiplyScalar(m / L); }
  if (p.y < -0.7 && p.y > -2.4) { const hr = Math.hypot(p.x, p.z * 1.0); const nr = 0.5 + clear + (p.y < -1.3 ? (-1.3 - p.y) * 0.9 : 0); if (hr < nr && p.z < 0.3) { const k = nr / Math.max(hr, 1e-3); p.x *= k; p.z = Math.max(p.z * k, -nr); } }
  if (yMin !== undefined && p.y < yMin) p.y = yMin; return p;
}
/* Hair or cloth path that starts on the scalp and falls under gravity while hugging the head. */
export function flow(start, dir0, o) {
  const p = start.clone(), d = dir0.clone().normalize(), pts = [p.clone()], steps = o.steps || 12, st = o.step || 0.14;
  for (let k = 0; k < steps; k++) {
    const t = k / steps; d.y -= (o.g || 0.18) * (0.4 + t); if (o.side) d.x += o.side * 0.05; if (o.curl) { d.x += Math.sin(k * 1.3 + (o.ph || 0)) * o.curl; d.z += Math.cos(k * 1.1 + (o.ph || 0)) * o.curl * 0.6; } d.normalize();
    p.addScaledVector(d, st * (o.shrink ? 1 - 0.15 * t : 1)); clearHead(p, o.clear === undefined ? 0.07 : o.clear, o.yMin); pts.push(p.clone());
  }
  return pts;
}
/* Head-shaped cap from a hairline(az) (degrees) up to the crown. thick(az, el) in head radii, lump(az, el) bumps in head radii. Smooth hairline, no jagged edge. */
export function cap(B, o) {
  const NA = o.na || 56, NV = o.nv || 14, base = B.vc, i0 = B.idx.length;
  for (let j = 0; j <= NV; j++) for (let i = 0; i < NA; i++) {
    const az = -180 + (i / NA) * 360, hl = o.hairline(az), el = hl + (90 - hl) * (j / NV), dir = dirAE(az, el);
    let s = 1 + (typeof o.thick === 'function' ? o.thick(az, el) : o.thick) + (o.lump ? o.lump(az, el) : 0); if (o.scale) s *= o.scale;
    const p = headPoint(dir, s); if (o.yMul) p.y *= o.yMul; if (o.off) p.add(o.off);
    const v = j / NV, c = o.col ? o.col(az, el, v) : [1, 1, 1], g = 0.58 + 0.42 * Math.pow(Math.min(1, v * 1.6), 0.8);
    B.pos.push(p.x, p.y, p.z); B.col.push(c[0] * g, c[1] * g, c[2] * g);
  }
  for (let j = 0; j < NV; j++) for (let i = 0; i < NA; i++) { const a = base + j * NA + i, b = base + j * NA + (i + 1) % NA, c = a + NA, d = b + NA; B.idx.push(a, c, b, b, c, d); }
  // outward winding check at the middle of the cap
  const k = base + Math.floor(NV / 2) * NA, g3 = (q) => V(B.pos[q * 3], B.pos[q * 3 + 1], B.pos[q * 3 + 2]);
  const fn = g3(k + NA).sub(g3(k)).cross(g3(k + 1).sub(g3(k))); if (fn.dot(g3(k)) < 0) for (let q = i0; q < B.idx.length; q += 3) { const t = B.idx[q + 1]; B.idx[q + 1] = B.idx[q + 2]; B.idx[q + 2] = t; }
}
export function noise3(x, y, z) { return (Math.sin(x * 3.1 + y * 1.7) * Math.cos(z * 2.9 - x * 1.3) + Math.sin(y * 4.3 + z * 2.1) * 0.6 + Math.sin(x * 7.7 + z * 5.3 + y * 3.1) * 0.25) / 1.85; }
/* Soft ellipsoid (used for knots, buns, moustaches). */
export function ball(B, c, r, o) {
  o = o || {}; const nu = o.nu || 14, nv = o.nv || 9, base = B.vc, col = o.col || [1, 1, 1], q = new THREE.Quaternion().setFromEuler(new THREE.Euler(o.rx || 0, o.ry || 0, o.rz || 0));
  for (let j = 0; j <= nv; j++) for (let i = 0; i < nu; i++) {
    const th = (j / nv) * Math.PI, ph = (i / nu) * Math.PI * 2, p = V(Math.sin(th) * Math.cos(ph) * r[0], Math.cos(th) * r[1], Math.sin(th) * Math.sin(ph) * r[2]).applyQuaternion(q).add(c);
    const g = o.ao === undefined ? 1 : 1 - o.ao * (0.5 - 0.5 * Math.cos(th)); B.pos.push(p.x, p.y, p.z); B.col.push(col[0] * g, col[1] * g, col[2] * g);
  }
  const i0 = B.idx.length; for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = base + j * nu + i, b = base + j * nu + (i + 1) % nu, c2 = a + nu, d = b + nu; B.idx.push(a, b, c2, b, d, c2); }
  const k = base + Math.floor(nv / 2) * nu, g3 = (n) => V(B.pos[n * 3], B.pos[n * 3 + 1], B.pos[n * 3 + 2]); const fn = g3(k + 1).sub(g3(k)).cross(g3(k + nu).sub(g3(k))); if (fn.dot(g3(k).sub(c)) < 0) for (let n = i0; n < B.idx.length; n += 3) { const t = B.idx[n + 1]; B.idx[n + 1] = B.idx[n + 2]; B.idx[n + 2] = t; }
}
/* Grid shell: pt(u, v) -> Vector3 over (NU x NV); skip(u, v) drops a quad; closeU wraps u. */
export function grid(B, NU, NV, pt, o) {
  o = o || {}; const base = B.vc, i0 = B.idx.length, W = o.closeU ? NU : NU + 1;
  for (let j = 0; j <= NV; j++) for (let i = 0; i < W; i++) { const p = pt(i / NU, j / NV), c = o.col ? o.col(i / NU, j / NV) : [1, 1, 1]; B.pos.push(p.x, p.y, p.z); B.col.push(c[0], c[1], c[2]); }
  for (let j = 0; j < NV; j++) for (let i = 0; i < NU; i++) { if (o.skip && o.skip((i + 0.5) / NU, (j + 0.5) / NV)) continue; const a = base + j * W + i, b = base + j * W + (i + 1) % W, c = a + W, d = b + W; B.idx.push(a, c, b, b, c, d); }
  if (o.flip) for (let n = i0; n < B.idx.length; n += 3) { const t = B.idx[n + 1]; B.idx[n + 1] = B.idx[n + 2]; B.idx[n + 2] = t; }
}
