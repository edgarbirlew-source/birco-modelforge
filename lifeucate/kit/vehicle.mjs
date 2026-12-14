/* Sculpted cartoon vehicles: lofted squircle body shells with real wheel-arch cut-outs, fender lips, pillars and glass, tyres with rims.
   Frame: +Z forward, +Y up, origin on the ground at the centre of the wheelbase, X across. Parts are role builders (body, accent, trim, dark, glass, tire, rim, lamp, tail, awning, awning2).
   Everything is original, rounded and friendly: no real grilles, badges or plates. Baked shading in COLOR_0 (white = paint colour). */
import * as THREE from 'three';
import { Builder, sweep, ball, grid } from './sweep.mjs';
const V = (x, y, z) => new THREE.Vector3(x, y, z);
const sp = (c, p) => Math.sign(c) * Math.pow(Math.abs(c), 2 / p);
const sm = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
export function roles(names) { const o = {}; names.forEach((n) => (o[n] = new Builder())); return o; }
function lerp(a, b, t) { return a + (b - a) * t; }
/* Loft squircle rings along Z through secs [{z,hw,y0,y1,cx}] (linear in between, resampled every dz), rounded ends, optional quad cut(x,y,z) and baked shade. */
export function loft(B, secs, o) {
  o = o || {}; const n = o.n || 28, pw = o.p || 4, dz = o.dz || 0.2, col = o.col || [1, 1, 1], er = o.endR === undefined ? [0.3, 0.3] : o.endR, rings = [];
  for (let i = 0; i < secs.length - 1; i++) { const a = secs[i], b = secs[i + 1], k = Math.max(1, Math.ceil(Math.abs(b.z - a.z) / dz)); for (let j = (i ? 1 : 0); j <= k; j++) { const t = j / k; rings.push({ z: lerp(a.z, b.z, t), hw: lerp(a.hw, b.hw, t), y0: lerp(a.y0, b.y0, t), y1: lerp(a.y1, b.y1, t), cx: lerp(a.cx || 0, b.cx || 0, t) }); } }
  const sign = rings[rings.length - 1].z >= rings[0].z ? 1 : -1, E = 5, zA = rings[0].z, zB = rings[rings.length - 1].z;
  const at = (z) => { for (let i = 0; i < secs.length - 1; i++) { const a = secs[i], b = secs[i + 1]; if ((z - a.z) * (z - b.z) <= 0 && a.z !== b.z) { const t = (z - a.z) / (b.z - a.z); return { z, hw: lerp(a.hw, b.hw, t), y0: lerp(a.y0, b.y0, t), y1: lerp(a.y1, b.y1, t), cx: lerp(a.cx || 0, b.cx || 0, t) }; } } return Object.assign({}, rings[0], { z }); };
  const zone = (zend, dir, len) => { const out = []; for (let k = 0; k <= E; k++) { const ang = (k / E) * Math.PI / 2, r = at(zend - dir * len * (1 - Math.sin(ang))), s = Math.max(0.04, Math.cos(ang)), ym = (r.y0 + r.y1) / 2, hh = (r.y1 - r.y0) / 2; out.push({ z: r.z, hw: r.hw * s, y0: ym - hh * s, y1: ym + hh * s, cx: r.cx }); } return out; };
  const inner = rings.filter((r) => Math.abs(r.z - zA) >= er[0] - 1e-6 && Math.abs(r.z - zB) >= er[1] - 1e-6 && (er[0] > 0 || true));
  const all = (er[0] > 0 ? zone(zA, -sign, er[0]).reverse().map((r, i, arr) => r) : []).concat(inner, er[1] > 0 ? zone(zB, sign, er[1]) : []);
  // the first zone must run from the tip (zA) inward: reverse() above placed the tip first
  const base = B.vc, i0 = B.idx.length, S = all.length;
  all.forEach((r, si) => { const ym = (r.y0 + r.y1) / 2, hh = (r.y1 - r.y0) / 2; for (let i = 0; i < n; i++) { const a = (i / n) * Math.PI * 2, x = r.cx + r.hw * sp(Math.cos(a), pw), y = ym + hh * sp(Math.sin(a), pw), sh = o.shade ? o.shade(y, r, a) : 1; B.pos.push(x, y, r.z); B.col.push(col[0] * sh, col[1] * sh, col[2] * sh); } });
  const p3 = (q) => V(B.pos[q * 3], B.pos[q * 3 + 1], B.pos[q * 3 + 2]);
  for (let k = 0; k < S - 1; k++) for (let i = 0; i < n; i++) {
    const a = base + k * n + i, b = base + k * n + (i + 1) % n, c = a + n, d = b + n;
    if (o.cut) { const m = p3(a).add(p3(b)).add(p3(c)).add(p3(d)).multiplyScalar(0.25); if (o.cut(m.x, m.y, m.z)) continue; }
    B.idx.push(a, c, b, b, c, d);
  }
  // end caps (tiny fans)
  [0, S - 1].forEach((k) => { const c0 = B.vc, r = all[k]; B.pos.push(r.cx, (r.y0 + r.y1) / 2, r.z); B.col.push(col[0] * 0.8, col[1] * 0.8, col[2] * 0.8); for (let i = 0; i < n; i++) { const a = base + k * n + i, b = base + k * n + (i + 1) % n; if (k === 0) B.idx.push(c0, a, b); else B.idx.push(c0, b, a); } });
  // outward winding check on a side quad near the middle (skip if cut)
  const km = Math.floor(S / 2), a = base + km * n, nn = p3(a + n).sub(p3(a)).cross(p3(a + 1).sub(p3(a))), cen = p3(a).sub(new THREE.Vector3(all[km].cx, (all[km].y0 + all[km].y1) / 2, all[km].z));
  if (nn.dot(cen) < 0) for (let q = i0; q < B.idx.length; q += 3) { const t = B.idx[q + 1]; B.idx[q + 1] = B.idx[q + 2]; B.idx[q + 2] = t; }
}
/* copy builder src into dst under a transform (3x3 rotation + translation) */
export function put(dst, src, m4) {
  const base = dst.vc, p = new THREE.Vector3(); for (let i = 0; i < src.pos.length; i += 3) { p.set(src.pos[i], src.pos[i + 1], src.pos[i + 2]).applyMatrix4(m4); dst.pos.push(p.x, p.y, p.z); }
  for (let i = 0; i < src.col.length; i++) dst.col.push(src.col[i]); const flip = m4.determinant() < 0; for (let i = 0; i < src.idx.length; i += 3) { if (flip) dst.idx.push(base + src.idx[i], base + src.idx[i + 2], base + src.idx[i + 1]); else dst.idx.push(base + src.idx[i], base + src.idx[i + 1], base + src.idx[i + 2]); }
}
const M = (x, y, z, ry) => new THREE.Matrix4().compose(V(x, y, z), new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), ry || 0), V(1, 1, 1));
/* chunky tyre + dished rim + hub + five soft spokes. Axle along +X (outer face at +x). */
export function wheel(P, r, w) {
  const T = new Builder(), R = new Builder(), R0 = r * 0.77, hr = r * 0.23;
  grid(T, 22, 10, (u, v) => { const a = u * Math.PI * 2, b = v * Math.PI * 2, rho = R0 + hr * sp(Math.cos(b), 3.2) * (1 + (Math.cos(b) > 0.8 ? 0.012 * Math.sign(Math.sin(u * 60)) : 0)), ax = (w / 2) * sp(Math.sin(b), 3); return V(ax, r + rho * Math.cos(a), rho * Math.sin(a)); }, { closeU: true, col: (u, v) => { const g = 0.55 + 0.45 * sm(0.0, 0.5, Math.abs(Math.cos(v * Math.PI * 2))) * 0 + 0.35 * Math.max(0, Math.cos(v * Math.PI * 2)); return [g, g, g]; } });
  grid(R, 16, 3, (u, v) => { const a = u * Math.PI * 2, rr = v * r * 0.6, x = w * 0.27 - 0.05 * (1 - v) * (1 - v) * (w / 0.3) - (v > 0.9 ? 0.03 * (v - 0.9) * 10 : 0); return V(x, r + rr * Math.cos(a), rr * Math.sin(a)); }, { closeU: true, col: (u, v) => [0.7 + 0.3 * v, 0.7 + 0.3 * v, 0.7 + 0.3 * v], flip: true });
  ball(R, V(w * 0.27 - 0.01, r, 0), [r * 0.18, r * 0.18, r * 0.18 * 0.55], { nu: 8, nv: 4, rz: Math.PI / 2, col: [1, 1, 1] });
  for (let k = 0; k < 5; k++) { const a = (k / 5) * Math.PI * 2 + 0.3; sweep(R, [V(w * 0.3, r + Math.cos(a) * r * 0.14, Math.sin(a) * r * 0.14), V(w * 0.31, r + Math.cos(a) * r * 0.34, Math.sin(a) * r * 0.34), V(w * 0.3, r + Math.cos(a) * r * 0.5, Math.sin(a) * r * 0.5)], { n0: V(1, 0, 0), sides: 4, w: (t) => r * 0.06 * (1 - 0.3 * t), th: () => w * 0.03, col: () => [0.82, 0.82, 0.82], ao: 0.1 }); }
  return { T, R };
}
/* wheel well and fender lip for a wheel at (cx, r, cz) on side s (+1 / -1). */
export function arch(P, s, cx, r, cz, ra, lip) {
  const pts = []; for (let i = 0; i <= 14; i++) { const th = -0.1 + (i / 14) * (Math.PI + 0.2); pts.push(V(s * cx, r + ra * Math.sin(th), cz + ra * Math.cos(th))); }
  sweep(P.body, pts, { n0: V(0, Math.sin(-0.1), Math.cos(-0.1)), sides: 6, w: () => lip, th: () => 0.055, col: (t) => [1, 1, 1], ao: 0.25 });
  // dark well: half-cylinder behind the opening, and an inner wall
  const Wd = new Builder(); grid(Wd, 12, 1, (u, v) => { const th = -0.1 + u * (Math.PI + 0.2); return V(s * (cx - 0.42 * v - 0.02), r + (ra - 0.04) * Math.sin(th), cz + (ra - 0.04) * Math.cos(th)); }, { col: () => [0.5, 0.5, 0.55], flip: s < 0 });
  grid(Wd, 12, 1, (u, v) => { const th = -0.1 + u * (Math.PI + 0.2), rr = (ra - 0.04) * (1 - v); return V(s * (cx - 0.44), r + rr * Math.sin(th), cz + rr * Math.cos(th)); }, { col: () => [0.35, 0.35, 0.4], flip: s > 0 });
  put(P.dark, Wd, new THREE.Matrix4());
}
export function mountWheels(P, spots, r, w, hw) {
  const { T, R } = wheel(P, r, w);
  spots.forEach(([x, z]) => { const s = x > 0 ? 1 : -1, m = s > 0 ? M(x, 0, z, 0) : M(x, 0, z, Math.PI); put(P.tire, T, m); put(P.rim, R, m); });
}
/* soft tube from a polyline (grab bars, rails, frames) */
export function tube(B, pts, rad, col, sides) { sweep(B, pts, { n0: V(0, 1, 0), sides: sides || 8, w: () => rad, th: () => rad, col: () => col || [1, 1, 1], ao: 0.3 }); }
export function ring(B, c, rad, tub, plane, col) { const pts = []; for (let i = 0; i <= 14; i++) { const a = (i / 14) * Math.PI * 2; pts.push(plane === 'z' ? V(c.x + Math.cos(a) * rad, c.y + Math.sin(a) * rad, c.z) : V(c.x, c.y + Math.sin(a) * rad, c.z + Math.cos(a) * rad)); } tube(B, pts, tub, col, 6); }
export const bodyShade = (y0, y1) => (y) => 0.66 + 0.34 * sm(y0, y0 + (y1 - y0) * 0.65, y);
export { V, sm, sp, lerp, M };
