/* Low-poly mesh core for the chibi kit. A Mesh collects triangles with atlas UVs, baked shading (COLOR_0) and optional rigid-or-blended bone weights.
   grid() is the one primitive: a (nu x nv) parametric surface with smooth analytic normals, per-quad atlas cells (flat swatches or painted tiles)
   and per-vertex baked shading. Everything else (tubes, balls, strips, discs) is built on it. */
import * as THREE from 'three';
import { cellUV } from './atlas.mjs';
export const V = (x, y, z) => new THREE.Vector3(x, y, z);
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const sm = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
export const lerp = (a, b, t) => a + (b - a) * t;
export class Mesh {
  constructor() { this.pos = []; this.nrm = []; this.uv = []; this.col = []; this.idx = []; this.wj = []; this.ww = []; this.keys = new Map(); this.skinned = false; }
  get tris() { return this.idx.length / 3; }
  get verts() { return this.pos.length / 3; }
  vertex(key, p, n, uv, shade, w) {
    if (key && this.keys.has(key)) return this.keys.get(key);
    const i = this.verts; this.pos.push(p.x, p.y, p.z); this.nrm.push(n.x, n.y, n.z); this.uv.push(uv[0], uv[1]); this.col.push(shade, shade, shade);
    if (w) { this.skinned = true; this.wj.push(w); } else this.wj.push(null); if (key) this.keys.set(key, i); return i;
  }
  /* copy another mesh in, optionally transformed (4x4) and re-weighted: w = bone name or fn(position)->[[bone, weight], ...] */
  add(o, m, w) {
    const nm = m ? new THREE.Matrix3().getNormalMatrix(m) : null, base = this.verts, flipW = m && m.determinant() < 0;
    for (let i = 0; i < o.verts; i++) {
      const p = V(o.pos[i * 3], o.pos[i * 3 + 1], o.pos[i * 3 + 2]), n = V(o.nrm[i * 3], o.nrm[i * 3 + 1], o.nrm[i * 3 + 2]); if (m) { p.applyMatrix4(m); n.applyMatrix3(nm).normalize(); }
      this.pos.push(p.x, p.y, p.z); this.nrm.push(n.x, n.y, n.z); this.uv.push(o.uv[i * 2], o.uv[i * 2 + 1]); this.col.push(o.col[i * 3], o.col[i * 3 + 1], o.col[i * 3 + 2]);
      const ww = w ? (typeof w === 'string' ? [[w, 1]] : w(p, i)) : o.wj[i]; if (ww) this.skinned = true; this.wj.push(ww);
    }
    for (let t = 0; t < o.idx.length; t += 3) flipW ? this.idx.push(o.idx[t] + base, o.idx[t + 2] + base, o.idx[t + 1] + base) : this.idx.push(o.idx[t] + base, o.idx[t + 1] + base, o.idx[t + 2] + base); return this;
  }
  transform(m) { const r = new Mesh(); r.add(this, m); return r; }
}
/* P(i, j) -> Vector3, i in [0, nu) around (wraps when closeU) or [0, nu] across, j in [0, nv] along.
   o.cell(i, j) -> palette name for quad (i, j), or o.uvAt(i, j) -> [u, v] per grid point (painted tiles). o.shade(p, n) -> baked light (1 = open). o.w -> weights fn(p).
   o.out(p, j) gives the outward direction used to orient normals and winding. */
export function grid(M, nu, nv, P, o) {
  o = o || {}; const closeU = o.closeU !== false, ni = closeU ? nu : nu + 1, pts = [];
  for (let j = 0; j <= nv; j++) { const row = []; for (let i = 0; i < ni; i++) row.push(P(i, j)); pts.push(row); }
  const ctr = pts.map((r) => { const c = V(0, 0, 0); r.forEach((p) => c.add(p)); return c.multiplyScalar(1 / r.length); });
  const at = (i, j) => pts[clamp(j, 0, nv)][closeU ? ((i % nu) + nu) % nu : clamp(i, 0, nu)];
  const nrm = pts.map((row, j) => row.map((p, i) => {
    if (o.normal) return o.normal(at(i, j), i, j);
    const du = at(i + 1, j).clone().sub(at(i - 1, j)), dv = at(i, j + 1).clone().sub(at(i, j - 1)); let n = du.clone().cross(dv);
    return n.lengthSq() < 1e-14 ? null : n.normalize();
  }));
  nrm.forEach((row, j) => { if (row.some((n) => n)) { row.forEach((n, i) => { if (!n) row[i] = V(0, 0, 0); }); return; } const adj = nrm[j === 0 ? 1 : j - 1], s = V(0, 0, 0); adj.forEach((n) => n && s.add(n)); if (s.lengthSq() < 1e-12) s.set(0, 1, 0); s.normalize(); row.forEach((n, i) => (row[i] = s.clone())); });
  let vote = 0; pts.forEach((row, j) => row.forEach((p, i) => { const out = o.out ? o.out(p, j) : p.clone().sub(ctr[j]); vote += nrm[j][i].dot(out) * (nrm[j][i].lengthSq() > 0 ? 1 : 0); }));
  const sgn = vote < 0 ? -1 : 1; if (o.flip) { /* explicit override */ }
  const S = sgn * (o.flip ? -1 : 1), gid = (M.gid = (M.gid || 0) + 1);
  const wrapi = (i) => (closeU ? i % nu : i);
  for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) {
    const cname = o.cell ? o.cell(i, j) : null; if (cname === null && !o.uvAt) continue; const cuv = cname ? cellUV(cname) : null;
    const corner = (ii, jj) => {
      const iw = wrapi(ii), p = pts[jj][closeU ? iw : ii], n = nrm[jj][closeU ? iw : ii].clone().multiplyScalar(S), uv = cuv || o.uvAt(ii, jj);
      const key = cname ? `${gid}:${iw}:${jj}:${cname}` : `${gid}:${ii}:${jj}`; return M.vertex(key, p, n, uv, o.shade ? o.shade(p, n, jj, iw) : 1, o.w ? o.w(p) : null);
    };
    const a = corner(i, j), b = corner(i + 1, j), c = corner(i, j + 1), d = corner(i + 1, j + 1);
    const tri = (x, y, z) => { const px = (k) => V(M.pos[k * 3], M.pos[k * 3 + 1], M.pos[k * 3 + 2]), A = px(x), B = px(y), C = px(z), fn = B.clone().sub(A).cross(C.clone().sub(A)); if (fn.lengthSq() < 1e-14) return; const nn = V(M.nrm[x * 3] + M.nrm[y * 3] + M.nrm[z * 3], M.nrm[x * 3 + 1] + M.nrm[y * 3 + 1] + M.nrm[z * 3 + 1], M.nrm[x * 3 + 2] + M.nrm[y * 3 + 2] + M.nrm[z * 3 + 2]); if (fn.dot(nn) < 0) M.idx.push(x, z, y); else M.idx.push(x, y, z); };
    tri(a, b, c); tri(b, d, c);
  }
}
/* rings: [{ y, rx, rz, cx, cz }] bottom to top; N sides; angle 0 faces +Z. o.cell(j, i) names the swatch for the band between ring j and j+1. */
export function tube(M, rings, N, o) {
  o = o || {}; const mt = o.m;
  grid(M, N, rings.length - 1, (i, j) => { const r = rings[j], a = (i / N) * Math.PI * 2, p = V((r.cx || 0) + r.rx * Math.sin(a), r.y, (r.cz || 0) + r.rz * Math.cos(a)); return mt ? p.applyMatrix4(mt) : p; },
    Object.assign({}, o, { cell: o.cell ? (i, j) => o.cell(j, i) : null, shade: o.shade && ((p, n, j, i) => o.shade(p, n, j, i)) }));
}
/* hemispherical cap rings added in front of (dir -1) or behind (dir +1) a ring list */
export function capped(rings, startCap = 3, endCap = 3) {
  const out = rings.slice(), f = rings[0], l = rings[rings.length - 1], rA = (r) => (r.rx + r.rz) / 2;
  for (let k = 1; k <= startCap; k++) { const th = (Math.PI / 2) * (k / (startCap + 0.0)); out.unshift({ y: f.y - rA(f) * Math.sin(th) * 0.9 + 0, rx: f.rx * Math.cos(th), rz: f.rz * Math.cos(th), cx: f.cx, cz: f.cz }); }
  for (let k = 1; k <= endCap; k++) { const th = (Math.PI / 2) * (k / (endCap + 0.0)); out.push({ y: l.y + rA(l) * Math.sin(th) * 0.9, rx: l.rx * Math.cos(th), rz: l.rz * Math.cos(th), cx: l.cx, cz: l.cz }); }
  return out;
}
/* ellipsoid at c with radii r; nu around, nv rows pole to pole; optional matrix. Axis is Y. */
export function ball(M, c, r, nu, nv, o) {
  o = o || {}; const rings = []; for (let j = 0; j <= nv; j++) { const ph = -Math.PI / 2 + (j / nv) * Math.PI; rings.push({ y: c.y + r[1] * Math.sin(ph), rx: r[0] * Math.cos(ph), rz: r[2] * Math.cos(ph), cx: c.x, cz: c.z }); }
  tube(M, rings, nu, o);
}
/* flat or curved strip along a polyline: pts (Vector3[]) with half width hw(t) in the direction `side(t)` (Vector3), pushed from surface by caller. */
export function strip(M, pts, hw, side, o) {
  o = o || {}; const n = pts.length - 1; const P = (i, j) => { const t = j / n, s = side(t), w = hw(t) * (i === 0 ? -1 : 1); return pts[j].clone().addScaledVector(s, w); };
  grid(M, 1, n, P, Object.assign({ closeU: false }, o, { cell: () => o.name, out: o.out }));
}
/* filled disc (ellipse) patch mapped through proj(x, y) -> Vector3 (x, y in metres, tangent plane); rings*sectors tris. uv from tile. */
export function disc(M, hw, hh, sectors, rings, proj, o) {
  o = o || {}; grid(M, sectors, rings, (i, j) => { const a = (i / sectors) * Math.PI * 2, r = j / rings; return proj(Math.sin(a) * hw * r, Math.cos(a) * hh * r); },
    Object.assign({}, o, { cell: o.name ? () => o.name : null, uvAt: o.tile ? (i, j) => { const a = (i / sectors) * Math.PI * 2, r = j / rings; return o.tile(0.5 + 0.5 * Math.sin(a) * r, 0.5 - 0.5 * Math.cos(a) * r); } : null }));
}

/* tube along +Z: rings [{ z, rx, ry, cx, cy }] (cell(j, i) names the band), used for shoes. */
export function tubeZ(M, rings, N, o) {
  o = o || {}; grid(M, N, rings.length - 1, (i, j) => { const r = rings[j], a = (i / N) * Math.PI * 2; return V((r.cx || 0) + r.rx * Math.sin(a), (r.cy || 0) + r.ry * Math.cos(a), r.z); }, Object.assign({}, o, { cell: o.cell ? (i, j) => o.cell(j, i) : null }));
}
/* round tube along a 3D polyline (parallel-transport frames). r: number or fn(t) -> radius, or [rx(t), rz(t)] */
export function pipe(M, path, r, N, o) {
  o = o || {}; const n = path.length, T = [], Nn = [], Bn = []; for (let i = 0; i < n; i++) T.push(path[Math.min(i + 1, n - 1)].clone().sub(path[Math.max(i - 1, 0)]).normalize());
  let u = Math.abs(T[0].y) < 0.9 ? V(0, 1, 0) : V(1, 0, 0); let nn = u.clone().addScaledVector(T[0], -u.dot(T[0])).normalize();
  for (let i = 0; i < n; i++) { if (i) { const ax = T[i - 1].clone().cross(T[i]), l = ax.length(); if (l > 1e-6) nn.applyAxisAngle(ax.multiplyScalar(1 / l), Math.acos(clamp(T[i - 1].dot(T[i]), -1, 1))); nn.addScaledVector(T[i], -nn.dot(T[i])).normalize(); } Nn.push(nn.clone()); Bn.push(T[i].clone().cross(nn).normalize()); }
  const rr = typeof r === 'function' ? r : () => r;
  grid(M, N, n - 1, (i, j) => { const t = j / (n - 1), a = (i / N) * Math.PI * 2, rad = rr(t), rx = Array.isArray(rad) ? rad[0] : rad, rz = Array.isArray(rad) ? rad[1] : rad; return path[j].clone().addScaledVector(Nn[j], Math.cos(a) * rx).addScaledVector(Bn[j], Math.sin(a) * rz); },
    Object.assign({}, o, { out: o.out || ((p, j) => p.clone().sub(path[j])), cell: o.cell ? (i, j) => o.cell(j, i) : null }));
}
