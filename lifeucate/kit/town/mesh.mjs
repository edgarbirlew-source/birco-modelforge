/* Parametric mesh helpers for the Lifeucate town kit: beveled boxes, tiled atlas UVs, vertex-colour AO. */
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import { mergeGeometries, mergeVertices } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { uvRect } from './atlas.mjs';

function clamp01(t) { return t < 0 ? 0 : t > 1 ? 1 : t; }

export function stamp(geo, tile, opt = {}) {
  const g = geo.index ? geo.toNonIndexed() : geo;
  const rect = uvRect(tile);
  const pos = g.attributes.position;
  if (!g.attributes.normal) g.computeVertexNormals();
  const nrm = g.attributes.normal;
  const uv = new Float32Array(pos.count * 2);
  const col = new Float32Array(pos.count * 3);
  let mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    if (x < mn[0]) mn[0] = x; if (x > mx[0]) mx[0] = x;
    if (y < mn[1]) mn[1] = y; if (y > mx[1]) mx[1] = y;
    if (z < mn[2]) mn[2] = z; if (z > mx[2]) mx[2] = z;
  }
  const mode = opt.mode || 'tile';
  const su = opt.su || 0.5, sv = opt.sv || 0.5;
  const inset = 0.06;
  const ground = opt.ao === 'ground' ? 0.7 : opt.ao === 'soft' ? 0.4 : 0;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
    const ax = Math.abs(nrm.getX(i)), ay = Math.abs(nrm.getY(i)), az = Math.abs(nrm.getZ(i));
    let a, b, a0, a1, b0, b1;
    if (ay >= ax && ay >= az) { a = x; b = z; a0 = mn[0]; a1 = mx[0]; b0 = mn[2]; b1 = mx[2]; }
    else if (ax >= az) { a = z; b = y; a0 = mn[2]; a1 = mx[2]; b0 = mn[1]; b1 = mx[1]; }
    else { a = x; b = y; a0 = mn[0]; a1 = mx[0]; b0 = mn[1]; b1 = mx[1]; }
    let u, v;
    if (mode === 'stretch') {
      u = a1 - a0 < 1e-5 ? 0.5 : (a - a0) / (a1 - a0);
      v = b1 - b0 < 1e-5 ? 0.5 : (b - b0) / (b1 - b0);
    } else {
      u = ((a / su) % 1 + 1) % 1;
      v = ((b / sv) % 1 + 1) % 1;
    }
    u = inset + u * (1 - 2 * inset);
    v = inset + v * (1 - 2 * inset);
    uv[i * 2] = rect.u0 + u * (rect.u1 - rect.u0);
    uv[i * 2 + 1] = rect.v0 + v * (rect.v1 - rect.v0);
    let ao = 1;
    if (ground) ao *= 0.55 + 0.45 * clamp01(y / ground);
    const ny = nrm.getY(i);
    ao *= 0.8 + 0.2 * (ny * 0.5 + 0.5);
    if (opt.under && ny < 0.2) ao *= opt.under;
    const c = Math.min(1, Math.max(0.32, ao));
    col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = c;
  }
  g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  return g;
}

export function put(geo, x, y, z, rot) {
  const q = new THREE.Quaternion();
  if (rot) q.setFromEuler(new THREE.Euler(rot[0] || 0, rot[1] || 0, rot[2] || 0));
  geo.applyMatrix4(new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), q, new THREE.Vector3(1, 1, 1)));
  return geo;
}

/** Loft a rounded (superellipse) tube through stations { z, hw, y0, y1 }. Outward faces. Step-van noses and other curved shells use this. */
export function loftTube(node, tile, stations, opt = {}) {
  const n = opt.samples || 16;
  const pow = opt.power || 3.2;
  const rings = stations.map((s) => {
    const hw = s.hw, hh = Math.max(0.04, (s.y1 - s.y0) / 2), cy = (s.y0 + s.y1) / 2;
    const ring = [];
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2;
      const c = Math.cos(a), sn = Math.sin(a);
      ring.push(new THREE.Vector3(
        hw * Math.sign(c || 1) * Math.abs(c) ** (2 / pow),
        cy + hh * Math.sign(sn || 1) * Math.abs(sn) ** (2 / pow),
        s.z,
      ));
    }
    return ring;
  });
  const pos = [], nm = [];
  const tri = (a, b, c, outward) => {
    let nn = new THREE.Vector3().subVectors(b, a).cross(new THREE.Vector3().subVectors(c, a));
    if (nn.dot(outward) < 0) { const t = b; b = c; c = t; nn = new THREE.Vector3().subVectors(b, a).cross(new THREE.Vector3().subVectors(c, a)); }
    if (nn.lengthSq() < 1e-12) return;
    nn.normalize();
    for (const q of [a, b, c]) { pos.push(q.x, q.y, q.z); nm.push(nn.x, nn.y, nn.z); }
  };
  for (let s = 0; s < rings.length - 1; s++) {
    for (let i = 0; i < n; i++) {
      const j = (i + 1) % n;
      const mid = new THREE.Vector3().copy(rings[s][i]).add(rings[s][j]).add(rings[s + 1][i]).multiplyScalar(1 / 3);
      const outward = new THREE.Vector3(mid.x, mid.y - (opt.outY || 1.2), 0);
      tri(rings[s][i], rings[s][j], rings[s + 1][j], outward);
      tri(rings[s][i], rings[s + 1][j], rings[s + 1][i], outward);
    }
  }
  if (opt.cap !== false) {
    const cap = (ring, zSign) => {
      const c = ring.reduce((a, p) => a.add(p), new THREE.Vector3()).multiplyScalar(1 / ring.length);
      for (let i = 0; i < n; i++) tri(c, ring[i], ring[(i + 1) % n], new THREE.Vector3(0, 0, zSign));
    };
    cap(rings[0], -1);
    cap(rings[rings.length - 1], 1);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nm, 3));
  node.add(stamp(g, tile, opt.stamp || { mode: 'tile', su: 0.45, sv: 0.28, ao: 'soft' }));
}

export function roundedBox(w, h, d, r = 0.08, seg = 2) {
  const lim = Math.min(w, h, d) * 0.5 - 1e-4;
  const rad = Math.min(Math.max(r, 0.001), Math.max(lim, 0.001));
  const s = rad < 0.02 ? 1 : seg;
  return new RoundedBoxGeometry(w, h, d, Math.max(1, s), rad);
}

export class Node {
  constructor(name, material = 'paint') {
    this.name = name;
    this.material = material;
    this.parts = [];
    this.translation = null;
    this.rotation = null;
  }
  add(geo) { if (geo) this.parts.push(geo); return this; }
  solid(w, h, d, x, y, z, tile, opt = {}) {
    if (w < 0.01 || h < 0.01 || d < 0.01) return this;
    const g = opt.sharp ? new THREE.BoxGeometry(w, h, d) : roundedBox(w, h, d, opt.r ?? 0.06, opt.seg ?? 2);
    put(g, x, y, z, opt.rot);
    this.add(stamp(g, tile, opt));
    return this;
  }
  cyl(r0, r1, h, x, y, z, tile, opt = {}) {
    const g = new THREE.CylinderGeometry(r0, r1, h, opt.seg || 10);
    if (opt.axis === 'x') g.rotateZ(Math.PI / 2);
    if (opt.axis === 'z') g.rotateX(Math.PI / 2);
    put(g, x, y, z, opt.rot);
    this.add(stamp(g, tile, opt));
    return this;
  }
  sph(r, x, y, z, tile, opt = {}) {
    const g = new THREE.SphereGeometry(r, opt.seg || 8, opt.segh || 6);
    if (opt.scale) g.scale(opt.scale[0], opt.scale[1], opt.scale[2]);
    put(g, x, y, z, opt.rot);
    this.add(stamp(g, tile, opt));
    return this;
  }
  bake() {
    if (!this.parts.length) return null;
    const geos = this.parts.map((g) => (g.index ? g.toNonIndexed() : g));
    let g = geos.length === 1 ? geos[0] : mergeGeometries(geos, false);
    g = mergeVertices(g, 1e-4);
    g.computeBoundingBox();
    return g;
  }
  tris() {
    const g = this.bake();
    if (!g) return 0;
    return g.index ? g.index.count / 3 : g.attributes.position.count / 3;
  }
}

/** Solid cells of a wall rectangle with rectangular holes. u/v are the wall plane axes. */
export function wallRects(u0, u1, v0, v1, holes) {
  const us = [...new Set([u0, u1, ...holes.flatMap((h) => [Math.max(u0, Math.min(u1, h.u0)), Math.max(u0, Math.min(u1, h.u1))])])].sort((a, b) => a - b);
  const vs = [...new Set([v0, v1, ...holes.flatMap((h) => [Math.max(v0, Math.min(v1, h.v0)), Math.max(v0, Math.min(v1, h.v1))])])].sort((a, b) => a - b);
  const out = [];
  for (let i = 0; i < us.length - 1; i++) {
    for (let j = 0; j < vs.length - 1; j++) {
      const a = us[i], b = us[i + 1], c = vs[j], d = vs[j + 1];
      if (b - a < 0.02 || d - c < 0.02) continue;
      const cu = (a + b) / 2, cv = (c + d) / 2;
      if (holes.some((h) => cu > h.u0 && cu < h.u1 && cv > h.v0 && cv < h.v1)) continue;
      out.push({ u0: a - 0.006, u1: b + 0.006, v0: c - 0.006, v1: d + 0.006 });
    }
  }
  return out;
}

/**
 * Wall facing +axis (sign +1) or -axis. Outer skin sits on `plane`.
 * holes use u = the other horizontal axis (x if axis is z, z if axis is x) and v = y.
 */
export function addWall(node, tile, spec) {
  const { axis = 'z', sign = 1, plane, thick = 0.16, u0, u1, v0, v1, holes = [], ao = 'ground' } = spec;
  const rects = wallRects(u0, u1, v0, v1, holes);
  for (const r of rects) {
    const su = r.u1 - r.u0, sv = r.v1 - r.v0;
    const cu = (r.u0 + r.u1) / 2, cv = (r.v0 + r.v1) / 2;
    const inset = sign * thick * 0.5;
    const big = su > 1.2 && sv > 1.2;
    const suv = spec.su || 0.32, svv = spec.sv || 0.14;
    if (axis === 'z') node.solid(su, sv, thick, cu, cv, plane - sign * inset, tile, { sharp: !big, seg: 1, r: 0.05, ao, su: suv, sv: svv });
    else node.solid(thick, sv, su, plane - sign * inset, cv, cu, tile, { sharp: !big, seg: 1, r: 0.05, ao, su: suv, sv: svv });
  }
}

/** Frame, sill, glass and an emissive pane. Glass sits `inset` metres behind the outer frame. */
export function addOpening(paint, glass, glow, spec) {
  const { axis = 'z', sign = 1, plane, u, v, w, h, frame = 'white', sill = 'white', lit = true, inset = 0.08, bar = 0.11 } = spec;
  const depth = 0.1;
  const outer = plane + sign * 0.012;
  const bars = [
    [u, v + h / 2 - bar / 2, w, bar],
    [u, v - h / 2 + bar / 2, w, bar],
    [u - w / 2 + bar / 2, v, bar, h - bar * 2],
    [u + w / 2 - bar / 2, v, bar, h - bar * 2],
  ];
  for (const [cu, cv, bw, bh] of bars) {
    if (bw < 0.02 || bh < 0.02) continue;
    if (axis === 'z') paint.solid(bw, bh, depth, cu, cv, outer - sign * depth / 2, frame, { sharp: true, ao: 'soft' });
    else paint.solid(depth, bh, bw, outer - sign * depth / 2, cv, cu, frame, { sharp: true, ao: 'soft' });
  }
  const sillD = 0.1, sillH = 0.05;
  if (axis === 'z') paint.solid(w + 0.06, sillH, sillD, u, v - h / 2, outer + sign * 0.02, sill, { sharp: true, ao: 'soft', r: 0.01 });
  else paint.solid(sillD, sillH, w + 0.06, outer + sign * 0.02, v - h / 2, u, sill, { sharp: true, ao: 'soft' });
  const gz = plane - sign * inset;
  if (axis === 'z') {
    glass.solid(w - bar * 2, h - bar * 2, 0.02, u, v, gz, 'white', { sharp: true, ao: 'none', mode: 'stretch' });
    if (lit) glow.solid(w - bar * 2.2, h - bar * 2.2, 0.02, u, v, gz - sign * 0.03, 'warmWin', { sharp: true, ao: 'none', mode: 'stretch' });
  } else {
    glass.solid(0.02, h - bar * 2, w - bar * 2, gz, v, u, 'white', { sharp: true, ao: 'none', mode: 'stretch' });
    if (lit) glow.solid(0.02, h - bar * 2.2, w - bar * 2.2, gz - sign * 0.03, v, u, 'warmWin', { sharp: true, ao: 'none', mode: 'stretch' });
  }
}

export function trisOf(nodes) {
  return nodes.reduce((a, n) => a + n.tris(), 0);
}
