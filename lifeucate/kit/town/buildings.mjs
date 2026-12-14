/* Buildings. Front faces +Z. Origin is the front-centre of the footprint, on the ground.
   The mass sits in -Z. Invented only: no lettering, no brands. */
import * as THREE from 'three';
import { Node, addWall, addOpening, stamp } from './mesh.mjs';

const JOB = 'MF-UCATE-20261213-BLDG';

function asset(id, nodes, extras) {
  return { id, job: JOB, kind: 'building', nodes, extras: Object.assign({ job: JOB, atlas: 'town-atlas-v1', origin: 'front-centre', front: '+Z' }, extras) };
}

function slope(node, tile, x0, x1, z0, z1, y0, y1, thick = 0.12) {
  const a = new THREE.Vector3(x0, y0, z0), b = new THREE.Vector3(x1, y0, z0), c = new THREE.Vector3(x1, y1, z1), d = new THREE.Vector3(x0, y1, z1);
  const n = new THREE.Vector3().subVectors(c, a).cross(new THREE.Vector3().subVectors(d, a)).normalize();
  if (n.y < 0) n.negate();
  const o = n.clone().multiplyScalar(thick);
  const p = [], nm = [];
  const push = (u, v, w) => {
    const nn = new THREE.Vector3().subVectors(v, u).cross(new THREE.Vector3().subVectors(w, u)).normalize();
    for (const q of [u, v, w]) { p.push(q.x, q.y, q.z); nm.push(nn.x, nn.y, nn.z); }
  };
  const A = a.clone().add(o), B = b.clone().add(o), C = c.clone().add(o), D = d.clone().add(o);
  push(A, B, C); push(A, C, D);
  push(a, c, b); push(a, d, c);
  push(a, b, B); push(a, B, A);
  push(b, c, C); push(b, C, B);
  push(c, d, D); push(c, D, C);
  push(d, a, A); push(d, A, D);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nm, 3));
  node.add(stamp(g, tile, { mode: 'tile', su: 0.42, sv: 0.3, ao: 'soft' }));
}

function gableFill(node, tile, x, z0, z1, y, rise, thick) {
  const zM = (z0 + z1) / 2;
  const a = new THREE.Vector3(x, y, z0), b = new THREE.Vector3(x, y, z1), c = new THREE.Vector3(x, y + rise, zM);
  const p = [], nm = [];
  const push = (u, v, w) => {
    const nn = new THREE.Vector3().subVectors(v, u).cross(new THREE.Vector3().subVectors(w, u)).normalize();
    for (const q of [u, v, w]) { p.push(q.x, q.y, q.z); nm.push(nn.x, nn.y, nn.z); }
  };
  push(a, b, c);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nm, 3));
  node.add(stamp(g, tile, { mode: 'stretch', ao: 'soft' }));
  node.solid(thick, 0.08, 0.08, x, y + rise, zM, 'white', { sharp: true, ao: 'none' });
}

function shutters(paint, x, y, z, h, signZ = 1) {
  [-1, 1].forEach((s) => {
    paint.solid(0.22, h, 0.06, x + s * 0.62, y, z + signZ * 0.02, 'shutter', { seg: 1, r: 0.02, ao: 'soft' });
    for (let i = 0; i < 4; i++) paint.solid(0.16, 0.025, 0.03, x + s * 0.62, y - h * 0.32 + i * h * 0.2, z + signZ * 0.05, 'shutter', { sharp: true, ao: 'none' });
  });
}

function flowers(node, x, y, z, n, spread) {
  for (let i = 0; i < n; i++) {
    const t = n === 1 ? 0.5 : i / (n - 1);
    const px = x + (t - 0.5) * spread;
    const tile = i % 2 ? 'flower' : 'mustard';
    node.sph(0.1, px, y, z, tile, { seg: 6, segh: 5, ao: 'none', mode: 'stretch' });
    node.sph(0.08, px + 0.05, y - 0.04, z + 0.04, 'leaf', { seg: 5, segh: 4, ao: 'none', mode: 'stretch' });
  }
}

function railRun(paint, x0, z0, x1, z1) {
  const len = Math.hypot(x1 - x0, z1 - z0);
  if (len < 0.3) return;
  const mx = (x0 + x1) / 2, mz = (z0 + z1) / 2;
  const ang = Math.atan2(x1 - x0, z1 - z0);
  paint.solid(0.08, 0.08, len, mx, 1.15, mz, 'white', { rot: [0, ang, 0], sharp: true, ao: 'soft' });
  paint.solid(0.08, 0.08, len, mx, 0.7, mz, 'white', { rot: [0, ang, 0], sharp: true, ao: 'soft' });
  const n = Math.max(2, Math.floor(len / 0.28));
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    paint.cyl(0.035, 0.035, 0.42, x0 + (x1 - x0) * t, 0.92, z0 + (z1 - z0) * t, 'white', { seg: 6, ao: 'none' });
  }
}
function post(paint, x, z) {
  paint.solid(0.32, 0.12, 0.32, x, 0.52, z, 'white', { seg: 2, r: 0.06, ao: 'soft' });
  paint.cyl(0.1, 0.13, 2.05, x, 1.6, z, 'white', { seg: 10, ao: 'soft', mode: 'stretch' });
  paint.solid(0.3, 0.12, 0.3, x, 2.7, z, 'white', { seg: 2, r: 0.05, ao: 'none' });
}
/** Full-width porch that returns along both sides, with chunky columns and railings. */
function wrapPorch(paint, W, wallZ) {
  paint.solid(W - 0.3, 0.18, 1.05, 0, 0.42, wallZ + 0.55, 'plank', { seg: 2, r: 0.05, ao: 'ground', su: 0.28, sv: 0.16 });
  const frontZ = -0.16;
  const posts = [[-4.15, frontZ], [-2.3, frontZ], [1.15, frontZ], [4.15, frontZ], [-4.35, -0.55], [4.35, -0.55]];
  posts.forEach(([x, z]) => post(paint, x, z));
  railRun(paint, -4.05, frontZ, -2.45, frontZ);
  railRun(paint, 1.35, frontZ, 4.05, frontZ);
  railRun(paint, -4.15, frontZ, -4.35, -0.55);
  railRun(paint, 4.15, frontZ, 4.35, -0.55);
  paint.solid(W + 0.2, 0.12, 1.25, 0, 2.92, wallZ + 0.5, 'shingle', { rot: [0.14, 0, 0], seg: 2, r: 0.05, ao: 'soft', su: 0.35, sv: 0.22 });
  for (let i = 0; i < 3; i++) paint.solid(1.8, 0.12, 0.4, 0, 0.08 + i * 0.12, -0.08 - i * 0.2, 'stone', { seg: 1, r: 0.03, ao: 'ground' });
}
/** Projecting bay: three faces, chunky casing, its own little roof. */
function bay(shell, glass, glow, wallZ) {
  const x = 2.7, z0 = wallZ, depth = 0.55, y = 1.7, w = 1.7, h = 1.35;
  shell.solid(w + 0.2, 0.12, depth + 0.08, x, y - h / 2 - 0.02, z0 + depth / 2, 'white', { seg: 2, r: 0.04, ao: 'soft' });
  shell.solid(w + 0.28, 0.14, depth + 0.16, x, y + h / 2 + 0.08, z0 + depth / 2 + 0.04, 'shingle', { seg: 2, r: 0.04, ao: 'none', su: 0.3, sv: 0.2 });
  addOpening(shell, glass, glow, { plane: z0 + depth, u: x, v: y, w: w - 0.15, h: h - 0.15, frame: 'white', bar: 0.12 });
  addOpening(shell, glass, glow, { axis: 'x', sign: 1, plane: x + w / 2, u: z0 + depth / 2, v: y, w: depth - 0.08, h: h - 0.2, frame: 'white', bar: 0.1 });
  addOpening(shell, glass, glow, { axis: 'x', sign: -1, plane: x - w / 2, u: z0 + depth / 2, v: y, w: depth - 0.08, h: h - 0.2, frame: 'white', bar: 0.1 });
  [-1, 1].forEach((s) => shell.solid(0.1, h + 0.15, 0.1, x + s * (w / 2 + 0.02), y, z0 + depth, 'white', { seg: 2, r: 0.03, ao: 'soft' }));
}

export function house() {
  const shell = new Node('shell', 'paint'), porchN = new Node('porch', 'paint'), yard = new Node('yard', 'paint');
  const glass = new Node('glass', 'glass'), glow = new Node('window_lit', 'window_lit');
  const W = 9.2, D = 6, wallZ = -1.05, back = -D, eave = 5.25, rise = 1.85;
  shell.solid(W, 0.4, D, 0, 0.2, -D / 2, 'stone', { seg: 1, r: 0.05, ao: 'ground', su: 0.55, sv: 0.4 });
  addWall(shell, 'siding', { axis: 'z', sign: 1, plane: wallZ, u0: -W / 2, u1: W / 2, v0: 0.4, v1: eave, holes: [
    { u0: -0.65, u1: 0.65, v0: 0.45, v1: 2.7 },
    { u0: -3.55, u1: -2.35, v0: 1.15, v1: 2.55 },
    { u0: 2.35, u1: 3.55, v0: 1.15, v1: 2.55 },
    { u0: -3.5, u1: -2.4, v0: 3.55, v1: 4.85 },
    { u0: -0.7, u1: 0.7, v0: 3.6, v1: 4.75 },
    { u0: 2.4, u1: 3.5, v0: 3.55, v1: 4.85 },
  ], ao: 'ground' });
  addWall(shell, 'siding', { axis: 'z', sign: -1, plane: back, u0: -W / 2, u1: W / 2, v0: 0.4, v1: eave, ao: 'ground' });
  [-1, 1].forEach((s) => addWall(shell, 'siding', {
    axis: 'x', sign: s, plane: s * W / 2, u0: back + 0.1, u1: wallZ - 0.05, v0: 0.4, v1: eave,
    holes: [{ u0: -4.3, u1: -3.2, v0: 1.3, v1: 2.5 }, { u0: -4.2, u1: -3.15, v0: 3.6, v1: 4.8 }], ao: 'ground',
  }));
  addOpening(shell, glass, glow, { plane: wallZ, u: 0, v: 1.55, w: 1.15, h: 2.15, frame: 'woodDark', sill: 'wood', lit: false, inset: 0.08 });
  [[-2.95, 1.85], [2.95, 1.85], [-2.95, 4.2], [0, 4.18], [2.95, 4.2]].forEach(([x, y]) => {
    addOpening(shell, glass, glow, { plane: wallZ, u: x, v: y, w: 0.95, h: 1.2, frame: 'white', sill: 'white' });
    shutters(shell, x, y, wallZ, 1.15);
  });
  [-1, 1].forEach((s) => [1.9, 4.2].forEach((y) => addOpening(shell, glass, glow, { axis: 'x', sign: s, plane: s * W / 2, u: -3.75, v: y, w: 0.9, h: 1.1, frame: 'white' })));
  shell.solid(W + 0.28, 0.22, 0.22, 0, 2.95, wallZ + 0.04, 'white', { seg: 1, r: 0.05, ao: 'soft' });
  shell.solid(W + 0.22, 0.2, D - 0.15, 0, eave, -D / 2, 'white', { seg: 1, r: 0.04, ao: 'soft' });
  [-1, 1].forEach((sx) => [-1, 1].forEach((sz) => {
    const x = sx * (W / 2 + 0.04), z = sz > 0 ? wallZ : back;
    shell.solid(0.18, eave - 0.3, 0.18, x, eave / 2, z, 'white', { seg: 1, r: 0.04, ao: 'soft' });
  }));
  bay(shell, glass, glow, wallZ);
  slope(shell, 'shingle', -W / 2 - 0.12, W / 2 + 0.12, wallZ, (wallZ + back) / 2, eave, eave + rise);
  slope(shell, 'shingle', -W / 2 - 0.12, W / 2 + 0.12, back, (wallZ + back) / 2, eave, eave + rise);
  gableFill(shell, 'siding', -W / 2 - 0.02, back, wallZ, eave, rise, 0.08);
  gableFill(shell, 'siding', W / 2 + 0.02, back, wallZ, eave, rise, 0.08);
  const dormZ = wallZ - 0.55;
  shell.solid(1.7, 0.9, 0.9, 0, eave + 0.35, dormZ, 'siding', { seg: 1, r: 0.05, ao: 'soft' });
  slope(shell, 'shingle', -0.95, 0.95, dormZ + 0.5, dormZ, eave + 0.75, eave + 1.35, 0.08);
  slope(shell, 'shingle', -0.95, 0.95, dormZ - 0.5, dormZ, eave + 0.75, eave + 1.35, 0.08);
  addOpening(shell, glass, glow, { plane: dormZ + 0.45, u: 0, v: eave + 0.4, w: 0.7, h: 0.7, frame: 'white' });
  shell.solid(0.7, 1.7, 0.7, -2.4, eave + 0.7, -2.4, 'brick', { seg: 1, r: 0.05, ao: 'soft', su: 0.28, sv: 0.16 });
  shell.solid(0.95, 0.16, 0.95, -2.4, eave + 1.6, -2.4, 'stone', { seg: 1, r: 0.04, ao: 'none' });
  wrapPorch(porchN, W, wallZ);
  [-3.3, 3.3].forEach((x) => {
    shell.solid(1.15, 0.16, 0.28, x, 1.15, wallZ + 0.16, 'wood', { seg: 1, r: 0.03, ao: 'soft' });
    flowers(shell, x, 1.32, wallZ + 0.2, 4, 0.85);
  });
  [[-4.2, -0.35], [-3.2, -0.2], [3.2, -0.2], [4.2, -0.35], [-4.4, -0.7], [4.4, -0.7]].forEach(([x, z], i) => {
    const rad = 0.36 + (i % 2) * 0.06;
    yard.sph(rad, x, rad + 0.02, z, i % 2 ? 'foliageLite' : 'foliage', { seg: 8, segh: 6, ao: 'none', under: 0.62, mode: 'stretch' });
  });
  yard.solid(1.15, 0.05, 0.9, 0, 0.04, -0.35, 'paver', { sharp: true, ao: 'ground', su: 0.4, sv: 0.4 });
  yard.cyl(0.05, 0.05, 1.05, 3.6, 0.55, -0.15, 'woodDark', { seg: 6, ao: 'soft' });
  yard.solid(0.42, 0.32, 0.28, 3.6, 1.15, -0.15, 'truckBlue', { seg: 1, r: 0.05, ao: 'none' });
  return asset('house', [shell, porchN, yard, glass, glow], { footprint: [W, D] });
}

function awning(paint, axis, sign, plane, u, v, len, depth, stripes) {
  const w = len / stripes;
  for (let i = 0; i < stripes; i++) {
    const cu = u - len / 2 + (i + 0.5) * w;
    const tile = i % 2 ? 'awningCream' : 'awning';
    if (axis === 'z') {
      paint.solid(w * 0.96, 0.05, depth, cu, v - depth * 0.18, plane + sign * depth * 0.45, tile, { rot: [-sign * 0.4, 0, 0], sharp: true, ao: 'none', mode: 'stretch' });
      paint.sph(w * 0.42, cu, v - depth * 0.55, plane + sign * depth * 0.9, tile, { scale: [1, 0.65, 0.5], seg: 7, segh: 5, ao: 'none', mode: 'stretch' });
    } else {
      paint.solid(depth, 0.05, w * 0.96, plane + sign * depth * 0.45, v - depth * 0.18, cu, tile, { rot: [0, 0, -sign * 0.4], sharp: true, ao: 'none', mode: 'stretch' });
      paint.sph(w * 0.42, plane + sign * depth * 0.9, v - depth * 0.55, cu, tile, { scale: [0.5, 0.65, 1], seg: 7, segh: 5, ao: 'none', mode: 'stretch' });
    }
  }
}

function cupcake(node, x, y, z, s) {
  node.cyl(0.28 * s, 0.2 * s, 0.28 * s, x, y + 0.16 * s, z, 'gold', { seg: 12, ao: 'none', mode: 'stretch' });
  node.sph(0.3 * s, x, y + 0.42 * s, z, 'flower', { scale: [1, 0.8, 1], seg: 10, segh: 8, ao: 'none', mode: 'stretch' });
  node.sph(0.16 * s, x, y + 0.68 * s, z, 'awningCream', { seg: 8, segh: 6, ao: 'none', mode: 'stretch' });
  node.sph(0.07 * s, x, y + 0.86 * s, z, 'hydrant', { seg: 6, segh: 5, ao: 'none', mode: 'stretch' });
}

function storey(shell, glass, glow, o) {
  const { W, D, H, wall, band, openings } = o;
  shell.solid(W, 0.28, D, 0, 0.14, -D / 2, 'stone', { seg: 1, r: 0.04, ao: 'ground' });
  addWall(shell, wall, { axis: 'z', sign: 1, plane: 0, u0: -W / 2, u1: W / 2, v0: 0.28, v1: H, holes: openings, ao: 'ground', su: 0.46, sv: 0.2 });
  addWall(shell, wall, { axis: 'z', sign: -1, plane: -D, u0: -W / 2, u1: W / 2, v0: 0.28, v1: H, ao: 'ground' });
  addWall(shell, wall, { axis: 'x', sign: 1, plane: W / 2, u0: -D + 0.05, u1: -0.05, v0: 0.28, v1: H, holes: o.sideHoles || [], ao: 'ground' });
  addWall(shell, wall, { axis: 'x', sign: -1, plane: -W / 2, u0: -D + 0.05, u1: -0.05, v0: 0.28, v1: H, ao: 'ground' });
  shell.solid(W + 0.2, 0.55, D + 0.12, 0, H - 0.55, -D / 2, band, { seg: 1, r: 0.05, ao: 'soft' });
  shell.solid(W + 0.45, 0.22, D + 0.35, 0, H + 0.02, -D / 2, 'cream', { seg: 1, r: 0.05, ao: 'soft' });
  shell.solid(W - 0.4, 0.35, D - 0.4, 0, H + 0.28, -D / 2, band, { seg: 1, r: 0.06, ao: 'none' });
}

export function bakery() {
  const shell = new Node('shell', 'paint'), trim = new Node('trim', 'paint'), glass = new Node('glass', 'glass'), glow = new Node('window_lit', 'window_lit');
  const W = 10, D = 7, H = 4.3;
  const holes = [
    { u0: -3.55, u1: -0.85, v0: 0.85, v1: 2.85 },
    { u0: -0.6, u1: 0.6, v0: 0.35, v1: 2.55 },
    { u0: 0.85, u1: 3.55, v0: 0.85, v1: 2.85 },
  ];
  storey(shell, glass, glow, { W, D, H, wall: 'brick', band: 'stone', openings: holes, sideHoles: [{ u0: -4.2, u1: -1.6, v0: 0.9, v1: 2.8 }] });
  holes.forEach((h) => {
    const u = (h.u0 + h.u1) / 2, v = (h.v0 + h.v1) / 2, w = h.u1 - h.u0, hh = h.v1 - h.v0;
    addOpening(shell, glass, glow, { plane: 0, u, v, w: w - 0.08, h: hh - 0.08, frame: 'woodDark', sill: 'wood' });
    for (let i = 0; i < 4; i++) {
      shell.sph(0.12, u - w * 0.3 + i * w * 0.2, v + 0.15, -0.22, i % 2 ? 'pastry' : 'gold', { seg: 6, segh: 5, ao: 'none', mode: 'stretch' });
      shell.sph(0.1, u - w * 0.28 + i * w * 0.18, v - 0.25, -0.24, 'wood', { scale: [1.2, 0.7, 0.8], seg: 5, segh: 4, ao: 'none', mode: 'stretch' });
    }
  });
  addOpening(shell, glass, glow, { axis: 'x', sign: 1, plane: W / 2, u: -2.9, v: 1.85, w: 2.3, h: 1.7, frame: 'woodDark', sill: 'wood' });
  awning(trim, 'z', 1, 0, -2.2, 3.15, 2.5, 0.85, 8);
  awning(trim, 'z', 1, 0, 2.2, 3.15, 2.5, 0.85, 8);
  awning(trim, 'x', 1, W / 2, -2.9, 3.15, 2.4, 0.8, 7);
  trim.solid(0.7, 0.9, 0.08, 1.7, 0.85, 0.42, 'charcoal', { seg: 1, r: 0.04, ao: 'soft' });
  trim.solid(0.86, 1.05, 0.06, 1.7, 0.9, 0.38, 'wood', { sharp: true, ao: 'none' });
  cupcake(trim, 3.4, H + 0.35, -1.3, 0.85);
  shell.solid(3.2, 0.9, 0.45, -2.2, 1.35, -0.55, 'wood', { seg: 2, r: 0.06, ao: 'none' });
  shell.solid(3.2, 0.9, 0.45, 2.2, 1.35, -0.55, 'wood', { seg: 2, r: 0.06, ao: 'none' });
  shell.solid(2.2, 0.8, 0.4, 0, 1.3, -4.6, 'woodDark', { seg: 2, r: 0.05, ao: 'none' });
  [-1.6, 1.6].forEach((x) => {
    trim.solid(0.55, 0.32, 0.55, x, 0.22, 0.28, 'stone', { seg: 1, r: 0.05, ao: 'ground' });
    flowers(trim, x, 0.48, 0.28, 3, 0.35);
    trim.sph(0.18, x, 0.55, 0.28, 'foliage', { seg: 6, segh: 5, ao: 'none', mode: 'stretch' });
  });
  return asset('bakery', [shell, trim, glass, glow], { footprint: [W, D] });
}

export function shop(id, wall, band, awnA, awnB) {
  const shell = new Node('shell', 'paint'), trim = new Node('trim', 'paint'), glass = new Node('glass', 'glass'), glow = new Node('window_lit', 'window_lit');
  const W = 8, D = 6, H = 3.9;
  const holes = [
    { u0: -3.1, u1: -0.7, v0: 0.8, v1: 2.6 },
    { u0: -0.55, u1: 0.55, v0: 0.32, v1: 2.45 },
    { u0: 0.7, u1: 3.1, v0: 0.8, v1: 2.6 },
  ];
  storey(shell, glass, glow, { W, D, H, wall, band, openings: holes });
  holes.forEach((h) => addOpening(shell, glass, glow, { plane: 0, u: (h.u0 + h.u1) / 2, v: (h.v0 + h.v1) / 2, w: (h.u1 - h.u0) - 0.06, h: (h.v1 - h.v0) - 0.06, frame: 'white', sill: 'wood' }));
  const stripes = 8, len = 5.4, depth = 0.75, y = 2.85;
  for (let i = 0; i < stripes; i++) {
    const tile = i % 2 ? awnB : awnA;
    const x = -len / 2 + (i + 0.5) * (len / stripes);
    trim.solid(len / stripes * 0.94, 0.05, depth, x, y - 0.16, depth * 0.4, tile, { rot: [-0.4, 0, 0], sharp: true, ao: 'none', mode: 'stretch' });
    trim.sph((len / stripes) * 0.4, x, y - 0.48, depth * 0.85, tile, { scale: [1, 0.6, 0.45], seg: 6, segh: 5, ao: 'none', mode: 'stretch' });
  }
  [-2.2, 2.2].forEach((x) => {
    trim.solid(0.5, 0.28, 0.5, x, 0.2, 0.22, 'stone', { seg: 1, r: 0.04, ao: 'ground' });
    flowers(trim, x, 0.42, 0.22, 3, 0.3);
  });
  for (let i = 0; i < 6; i++) {
    const x = -W / 2 + 0.45 + i * (W - 0.9) / 5;
    shell.solid(0.22, 2.3, 0.16, x, 1.5, 0.06, 'cream', { seg: 2, r: 0.04, ao: 'soft' });
  }
  shell.solid(W * 0.62, 0.85, 0.4, 0, 1.15, -1.1, 'wood', { seg: 2, r: 0.06, ao: 'none' });
  shell.solid(W * 0.5, 0.7, 0.35, -1.4, 1.15, -3.4, 'woodDark', { seg: 2, r: 0.05, ao: 'none' });
  shell.solid(W * 0.5, 0.7, 0.35, 1.4, 1.15, -3.4, 'woodDark', { seg: 2, r: 0.05, ao: 'none' });
  shell.solid(1.4, 0.55, 0.4, 0, 0.85, -2.2, 'wood', { seg: 2, r: 0.05, ao: 'none' });
  shell.solid(1.3, 0.7, 0.4, 0, 1.15, -2.9, 'wood', { seg: 2, r: 0.05, ao: 'none' });
  shell.solid(0.9, 0.8, 0.35, 2.2, 1.2, -1.6, 'cream', { seg: 2, r: 0.04, ao: 'none' });
  shell.solid(1.05, 0.85, 0.4, 0, 1.35, -4.5, 'wood', { seg: 2, r: 0.05, ao: 'none' });
  shell.solid(0.7, 1.05, 0.35, -2.5, 1.25, -1.8, 'cream', { seg: 2, r: 0.04, ao: 'none' });
  for (let i = 0; i < 5; i++) shell.sph(0.11, -1.1 + i * 0.55, 1.65, -0.85, i % 2 ? 'pastry' : 'gold', { seg: 6, segh: 5, ao: 'none', mode: 'stretch' });
  return asset(id, [shell, trim, glass, glow], { footprint: [W, D] });
}

export function allBuildings() {
  return [
    house(),
    bakery(),
    shop('shop', 'siding', 'cream', 'awning', 'awningCream'),
    shop('shop_teal', 'teal', 'stone', 'awning', 'cream'),
    shop('shop_coral', 'coral', 'cream', 'mustard', 'cream'),
  ];
}
