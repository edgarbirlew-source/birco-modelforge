/* Shared primitives for the town kit: rounded boxes, lathes, outward-checked grid shells, shingled roof planes, placeable components.
   Everything bakes soft shading into COLOR_0 (white = role colour). */
import * as THREE from 'three';
import { Builder, sweep, grid } from './sweep.mjs';
import { put } from './vehicle.mjs';
export const V = (x, y, z) => new THREE.Vector3(x, y, z);
export const sm = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
export const hash = (a, b) => { const s = Math.sin(a * 127.1 + (b || 0) * 311.7) * 43758.5453; return s - Math.floor(s); };
/* grid whose faces point away from ref (a Vector3 inside the object, or fn(u,v) -> Vector3). */
export function gridO(B, NU, NV, pt, o) {
  o = Object.assign({}, o); const e = 1e-3, p = pt(0.5, 0.5), du = pt(0.5 + e, 0.5).sub(p), dv = pt(0.5, 0.5 + e).sub(p), n = dv.clone().cross(du);
  const ref = typeof o.ref === 'function' ? o.ref(0.5, 0.5) : o.ref; if (ref && n.dot(p.clone().sub(ref)) < 0) o.flip = !o.flip; grid(B, NU, NV, pt, o);
}
/* rounded box: centre c, size s, bevel b. Shared lattice vertices so the bevel is smooth. col: base colour; o.rx/ry/rz rotate about c; o.flat disables the baked vertical gradient. */
export function bbox(B, c, s, b, col, o) {
  o = o || {}; col = col || [1, 1, 1]; const hx = s[0] / 2, hy = s[1] / 2, hz = s[2] / 2;
  if (o.lo) { // cheap 12-triangle box with shared corners (soft shading), used for thin trim and glass
    const q0 = new THREE.Quaternion().setFromEuler(new THREE.Euler(o.rx || 0, o.ry || 0, o.rz || 0)), base0 = B.vc, i1 = B.idx.length;
    for (let i = 0; i < 8; i++) { const p = V(i & 1 ? hx : -hx, i & 2 ? hy : -hy, i & 4 ? hz : -hz).applyQuaternion(q0).add(c), sh = o.flat ? 1 : 0.84 + 0.16 * (i & 2 ? 1 : 0); B.pos.push(p.x, p.y, p.z); B.col.push(col[0] * sh, col[1] * sh, col[2] * sh); }
    [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]].forEach(([a, b2, c2, d]) => B.idx.push(base0 + a, base0 + b2, base0 + c2, base0 + a, base0 + c2, base0 + d));
    for (let t = i1; t < B.idx.length; t += 3) { const g = (n) => V(B.pos[n * 3], B.pos[n * 3 + 1], B.pos[n * 3 + 2]), a = g(B.idx[t]), bb = g(B.idx[t + 1]), cc = g(B.idx[t + 2]); if (bb.clone().sub(a).cross(cc.clone().sub(a)).dot(a.clone().add(bb).add(cc).multiplyScalar(1 / 3).sub(c)) < 0) { const tmp = B.idx[t + 1]; B.idx[t + 1] = B.idx[t + 2]; B.idx[t + 2] = tmp; } }
    return;
  }
  b = Math.min(b, hx * 0.9, hy * 0.9, hz * 0.9);
  const X = [-hx, -hx + b, hx - b, hx], Y = [-hy, -hy + b, hy - b, hy], Z = [-hz, -hz + b, hz - b, hz], id = new Map(), base = B.vc, i0 = B.idx.length;
  const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(o.rx || 0, o.ry || 0, o.rz || 0));
  const vert = (i, j, k) => {
    const key = i * 16 + j * 4 + k; if (id.has(key)) return id.get(key);
    const qv = V(X[i], Y[j], Z[k]), inn = V(Math.min(hx - b, Math.max(-hx + b, qv.x)), Math.min(hy - b, Math.max(-hy + b, qv.y)), Math.min(hz - b, Math.max(-hz + b, qv.z))), d = qv.clone().sub(inn), L = d.length();
    const p = L > 1e-6 ? inn.add(d.multiplyScalar(b / L)) : qv; const sh = o.flat ? 1 : 0.84 + 0.16 * ((p.y + hy) / s[1]); p.applyQuaternion(q).add(c);
    const v = B.vc; B.pos.push(p.x, p.y, p.z); B.col.push(col[0] * sh, col[1] * sh, col[2] * sh); id.set(key, v); return v;
  };
  const face = (fix, a, b2, sign) => { // fix: which axis is on the boundary (0..2), index 0 or 3
    for (let m = 0; m < 3; m++) for (let n = 0; n < 3; n++) {
      const idx = (u, v) => { const t = [0, 0, 0]; t[fix] = sign > 0 ? 3 : 0; t[a] = u; t[b2] = v; return vert(t[0], t[1], t[2]); };
      const p00 = idx(m, n), p10 = idx(m + 1, n), p01 = idx(m, n + 1), p11 = idx(m + 1, n + 1);
      const flipv = (fix === 1) === (sign > 0) ? 0 : 1; // winding fixed by axis parity, verified below
      if (!flipv) B.idx.push(p00, p10, p01, p10, p11, p01); else B.idx.push(p00, p01, p10, p10, p01, p11);
    }
  };
  face(0, 1, 2, 1); face(0, 1, 2, -1); face(1, 0, 2, 1); face(1, 0, 2, -1); face(2, 0, 1, 1); face(2, 0, 1, -1);
  // verify winding for every face against the box centre and flip the faces that are inside-out
  for (let t = i0; t < B.idx.length; t += 3) {
    const g = (n) => V(B.pos[n * 3], B.pos[n * 3 + 1], B.pos[n * 3 + 2]), a = g(B.idx[t]), bb = g(B.idx[t + 1]), cc = g(B.idx[t + 2]);
    if (bb.clone().sub(a).cross(cc.clone().sub(a)).dot(a.clone().add(bb).add(cc).multiplyScalar(1 / 3).sub(c)) < 0) { const tmp = B.idx[t + 1]; B.idx[t + 1] = B.idx[t + 2]; B.idx[t + 2] = tmp; }
  }
}
/* lathe about the Y axis at (x, y, z). prof: [[radius, y], ...] bottom to top (Catmull-Rom resampled by o.sub per segment when given). o.shade(yLocal) -> multiplier. o.axis: 'x'|'z' rotates the result. */
export function lathe(B, prof, seg, at, o) {
  o = o || {}; let pts = prof.map((p) => new THREE.Vector2(p[0], p[1]));
  if (o.sub) { const c = new THREE.SplineCurve(pts); pts = c.getPoints((pts.length - 1) * o.sub).map((p) => new THREE.Vector2(Math.max(0, p.x), p.y)); }
  const y0 = pts[0].y, y1 = pts[pts.length - 1].y, col = o.col || [1, 1, 1], T = new Builder();
  grid(T, seg, pts.length - 1, (u, v) => { const j = Math.round(v * (pts.length - 1)), a = u * Math.PI * 2, r = pts[j].x; return V(Math.cos(a) * r, pts[j].y, Math.sin(a) * r); }, { closeU: true, col: (u, v) => { const j = Math.round(v * (pts.length - 1)), g = o.shade ? o.shade(pts[j].y) : 0.78 + 0.22 * ((pts[j].y - y0) / Math.max(1e-6, y1 - y0)); return [col[0] * g, col[1] * g, col[2] * g]; } });
  const m = new THREE.Matrix4(); if (o.axis === 'x') m.makeRotationZ(-Math.PI / 2); else if (o.axis === 'z') m.makeRotationX(Math.PI / 2); m.setPosition(at[0], at[1], at[2]); // setPosition keeps rotation
  put(B, T, m);
}
/* shingled roof plane between an eave line (E0->E1) and a ridge line (R0->R1). rows courses, tab width, seed for per-shingle tint. Faces point away from `below`. */
export function roofPlane(B, E0, E1, R0, R1, o) {
  const rows = o.rows || 9, tab = o.tab || 0.5, len = E0.distanceTo(E1), nt = Math.max(2, Math.round(len / tab)), NU = nt * 2, NV = rows * 3;
  const at = (u, v) => E0.clone().lerp(E1, u).lerp(R0.clone().lerp(R1, u), v);
  const nrm = R0.clone().sub(E0).cross(E1.clone().sub(E0)); nrm.normalize(); if (nrm.dot(o.up || V(0, 1, 0)) < 0) nrm.negate();
  gridO(B, NU, NV, (u, v) => {
    const r = Math.min(rows - 1e-4, v * rows), row = Math.floor(r), f = r - row; // f: 0 at lower edge of course, 1 at the top (under next course)
    const off = (row % 2) * 0.5, ph = u * nt + off, tf = ph - Math.floor(ph), edge = Math.pow(Math.abs(tf - 0.5) * 2, 3); // tab edge scallop
    const lip = 0.075 * (1 - f) * (1 - f) * (1 - 0.5 * edge) + 0.01 * Math.sin(tf * Math.PI), p = at(u, v); const slope = f < 0.1 ? f / 0.1 : 1;
    return p.addScaledVector(nrm, lip * (0.25 + 0.75 * slope) * (o.relief || 1) + 0.0);
  }, { ref: o.below, col: (u, v) => {
    const r = Math.min(rows - 1e-4, v * rows), row = Math.floor(r), f = r - row, ph = u * nt + (row % 2) * 0.5, tile = Math.floor(ph), tint = 0.9 + 0.1 * hash(tile + (o.seed || 0), row), g = tint * (0.7 + 0.3 * sm(0, 0.55, f)) * (f < 0.07 ? 0.78 : 1); return [g, g, g];
  } });
}
/* components are role-bags of Builders placed with a transform */
export function bag(names) { const o = {}; names.forEach((n) => (o[n] = new Builder())); return o; }
export function place(dst, src, x, y, z, ry, s) {
  const m = new THREE.Matrix4().compose(V(x, y, z), new THREE.Quaternion().setFromAxisAngle(V(0, 1, 0), ry || 0), V(s || 1, s || 1, s || 1));
  Object.keys(src).forEach((k) => { if (src[k].idx.length && dst[k]) put(dst[k], src[k], m); });
}
export { Builder, sweep, grid, put };
