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
  node.add(stamp(g, tile, { mode: 'tile', su: 1.4, sv: 1.6, ao: 'soft' }));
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
    paint.solid(0.22, h, 0.06, x + s * 0.62, y, z + signZ * 0.02, 'shutter', { sharp: true, ao: 'soft' });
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

function railRun(paint, a, b, z) {
  paint.solid(b - a, 0.09, 0.09, (a + b) / 2, 1.12, z, 'white', { sharp: true, ao: 'soft' });
  paint.solid(b - a, 0.09, 0.09, (a + b) / 2, 0.68, z, 'white', { sharp: true, ao: 'soft' });
  const n = Math.max(2, Math.round((b - a) / 0.85));
  for (let i = 0; i <= n; i++) paint.cyl(0.035, 0.035, 0.4, a + (i / n) * (b - a), 0.9, z, 'white', { seg: 5, ao: 'none' });
}

function porch(paint, W, wallZ) {
  const zf = -0.08;
  paint.solid(W - 0.15, 0.16, 1.0, 0, 0.42, wallZ + 0.48, 'plank', { seg: 1, r: 0.04, ao: 'ground', su: 0.4, sv: 0.22 });
  [-4.2, -2.15, 2.15, 4.2].forEach((x) => {
    paint.solid(0.32, 0.12, 0.32, x, 0.52, zf, 'white', { seg: 2, r: 0.05, ao: 'soft' });
    paint.cyl(0.14, 0.17, 2.2, x, 1.64, zf, 'white', { seg: 6, ao: 'soft', mode: 'stretch' });
    paint.solid(0.3, 0.12, 0.3, x, 2.78, zf, 'white', { seg: 2, r: 0.04, ao: 'none' });
  });
  [-1, 1].forEach((s) => {
    paint.cyl(0.12, 0.15, 2.15, s * 4.35, 1.6, wallZ - 0.15, 'white', { seg: 8, ao: 'soft', mode: 'stretch' });
    paint.solid(0.08, 0.08, 0.85, s * 4.28, 1.12, wallZ + 0.15, 'white', { sharp: true, ao: 'soft' });
    paint.solid(0.08, 0.08, 0.85, s * 4.28, 0.68, wallZ + 0.15, 'white', { sharp: true, ao: 'soft' });
  });
  railRun(paint, -4.05, -0.75, zf);
  railRun(paint, 0.75, 4.05, zf);
  paint.solid(W + 0.2, 0.1, 1.1, 0, 2.92, wallZ + 0.42, 'shingle', { rot: [0.12, 0, 0], sharp: true, ao: 'soft', su: 1.4, sv: 1.2 });
  for (let i = 0; i < 3; i++) paint.solid(1.6, 0.1, 0.32, 0, 0.08 + i * 0.1, -0.2 - i * 0.18, 'stone', { sharp: true, ao: 'ground' });
}

export function house() {
  const shell = new Node('shell', 'paint'), porchN = new Node('porch', 'paint'), yard = new Node('yard', 'paint'), roof = new Node('roof', 'paint');
  const glass = new Node('glass', 'glass'), glow = new Node('window_lit', 'window_lit');
  const W = 9.2, D = 6, wallZ = -1.05, back = -D, eave = 5.25, rise = 1.85;
  shell.solid(W, 0.4, D, 0, 0.2, -D / 2, 'stone', { seg: 1, r: 0.05, ao: 'ground', su: 0.55, sv: 0.4 });
  addWall(shell, 'clapboard', { axis: 'z', sign: 1, plane: wallZ, u0: -W / 2, u1: W / 2, v0: 0.4, v1: eave, holes: [
    { u0: -0.65, u1: 0.65, v0: 0.45, v1: 2.7 },
    { u0: -3.55, u1: -2.35, v0: 1.15, v1: 2.55 },
    { u0: 2.35, u1: 3.55, v0: 1.15, v1: 2.55 },
    { u0: -3.5, u1: -2.4, v0: 3.55, v1: 4.85 },
    { u0: -0.7, u1: 0.7, v0: 3.6, v1: 4.75 },
    { u0: 2.4, u1: 3.5, v0: 3.55, v1: 4.85 },
  ], ao: 'ground' });
  addWall(shell, 'clapboard', { axis: 'z', sign: -1, plane: back, u0: -W / 2, u1: W / 2, v0: 0.4, v1: eave, ao: 'ground' });
  [-1, 1].forEach((s) => addWall(shell, 'clapboard', {
    axis: 'x', sign: s, plane: s * W / 2, u0: back + 0.1, u1: wallZ - 0.05, v0: 0.4, v1: eave,
    holes: [{ u0: -4.3, u1: -3.2, v0: 1.3, v1: 2.5 }, { u0: -4.2, u1: -3.15, v0: 3.6, v1: 4.8 }], ao: 'ground',
  }));
  addOpening(shell, glass, glow, { plane: wallZ, u: 0, v: 1.55, w: 1.15, h: 2.15, frame: 'woodDark', sill: 'wood', lit: false, inset: 0.08 });
  [[-2.95, 1.85], [2.95, 1.85], [-2.95, 4.2], [0, 4.18], [2.95, 4.2]].forEach(([x, y]) => {
    addOpening(shell, glass, glow, { plane: wallZ, u: x, v: y, w: 0.95, h: 1.2, frame: 'white', sill: 'white' });
    shutters(shell, x, y, wallZ, 1.15);
  });
  [-1, 1].forEach((s) => [1.9, 4.2].forEach((y) => addOpening(shell, glass, glow, { axis: 'x', sign: s, plane: s * W / 2, u: -3.75, v: y, w: 0.9, h: 1.1, frame: 'white' })));
  shell.solid(W + 0.25, 0.16, 0.2, 0, 2.95, wallZ + 0.02, 'white', { seg: 1, r: 0.04, ao: 'soft' });
  shell.solid(W + 0.16, 0.14, D - 0.2, 0, eave, -D / 2, 'white', { seg: 1, r: 0.03, ao: 'soft' });
  slope(roof, 'shingle', -W / 2 - 0.55, W / 2 + 0.55, wallZ + 0.45, (wallZ + back) / 2, eave - 0.05, eave + rise);
  slope(roof, 'shingle', -W / 2 - 0.55, W / 2 + 0.55, back - 0.2, (wallZ + back) / 2, eave - 0.05, eave + rise);
  roof.solid(W + 1.2, 0.1, 0.16, 0, eave - 0.02, wallZ + 0.42, 'white', { seg: 1, r: 0.03, ao: 'soft' });
  for (let i = 0; i < 5; i++) {
    const t = 0.18 + i * 0.14;
    const z0 = wallZ + 0.4, z1 = (wallZ + back) / 2;
    roof.solid(W + 0.4, 0.035, 0.07, 0, (eave - 0.02) + t * rise + 0.04, z0 + t * (z1 - z0), 'charcoal', { sharp: true, ao: 'none' });
  }
  gableFill(shell, 'clapboard', -W / 2 - 0.02, back, wallZ, eave, rise, 0.08);
  gableFill(shell, 'clapboard', W / 2 + 0.02, back, wallZ, eave, rise, 0.08);
  const dormZ = wallZ - 0.55;
  shell.solid(1.7, 0.9, 0.9, 0, eave + 0.35, dormZ, 'clapboard', { seg: 1, r: 0.05, ao: 'soft', su: 1.1, sv: 1.25 });
  slope(roof, 'shingle', -0.95, 0.95, dormZ + 0.5, dormZ, eave + 0.75, eave + 1.35, 0.08);
  slope(roof, 'shingle', -0.95, 0.95, dormZ - 0.5, dormZ, eave + 0.75, eave + 1.35, 0.08);
  addOpening(shell, glass, glow, { plane: dormZ + 0.45, u: 0, v: eave + 0.4, w: 0.7, h: 0.7, frame: 'white' });
  shell.solid(0.72, 2.3, 0.72, -2.5, 6.35, -2.55, 'brick', { seg: 1, r: 0.05, ao: 'soft', su: 0.35, sv: 0.18 });
  shell.solid(0.95, 0.16, 0.95, -2.5, 7.55, -2.55, 'stone', { seg: 1, r: 0.04, ao: 'none' });
  const bx = 3.25, bz = -0.32;
  shell.solid(1.55, 0.12, 0.62, bx, 1.02, bz, 'white', { seg: 1, r: 0.04, ao: 'soft' });
  shell.solid(1.7, 0.12, 0.72, bx, 2.46, bz, 'shingle', { seg: 1, r: 0.04, ao: 'none', su: 0.8, sv: 0.5 });
  [-1, 1].forEach((s) => shell.solid(0.12, 1.28, 0.72, bx + s * 0.74, 1.72, bz, 'clapboard', { sharp: true, ao: 'soft', su: 1.1, sv: 1.25 }));
  glow.solid(1.15, 0.95, 0.05, bx, 1.72, bz - 0.2, 'warmWin', { sharp: true, ao: 'none', mode: 'stretch' });
  addOpening(shell, glass, glow, { plane: bz + 0.36, u: bx, v: 1.72, w: 1.2, h: 1.05, frame: 'white', bar: 0.08, lit: false });
  [-1, 1].forEach((s) => shell.solid(0.14, eave - 0.6, 0.14, s * (W / 2 - 0.02), (eave + 0.2) / 2, wallZ + 0.04, 'white', { seg: 1, r: 0.03, ao: 'soft' }));
  porch(porchN, W, wallZ);
  const far = new Node('lod1', 'paint');
  far.solid(W, eave - 0.4, D, 0, eave / 2, -D / 2, 'clapboard', { seg: 2, r: 0.08, ao: 'ground', su: 1.1, sv: 1.25 });
  far.solid(W + 0.8, 0.35, D + 0.5, 0, eave + 0.55, -D / 2, 'shingle', { seg: 2, r: 0.06, ao: 'none', su: 1.15, sv: 0.9 });
  far.solid(W, 0.12, 1.2, 0, 2.9, -0.15, 'white', { seg: 1, r: 0.04, ao: 'none' });
  far.solid(W - 0.3, 0.1, 1.1, 0, 0.4, 0.2, 'plank', { seg: 1, r: 0.03, ao: 'ground' });
  [-3.5, 3.5].forEach((x) => far.cyl(0.12, 0.14, 2.0, x, 1.5, -0.05, 'white', { seg: 6, ao: 'none' }));
  far.solid(W + 0.4, 0.05, 1.6, 0, 0.03, 0.7, 'grass', { sharp: true, ao: 'ground', su: 0.8, sv: 0.8 });
  far.solid(0.7, 1.6, 0.7, -2.5, eave + 0.6, -2.4, 'brick', { seg: 2, r: 0.06, ao: 'none', su: 0.4, sv: 0.2 });
  far.solid(1.6, 0.8, 0.8, 0, eave + 0.3, wallZ - 0.4, 'clapboard', { seg: 2, r: 0.05, ao: 'none' });
  far.solid(3.2, 0.28, 0.35, 0, 0.22, 0.9, 'foliage', { seg: 1, r: 0.08, ao: 'none' });
  [-3.3, 3.3].forEach((x) => {
    shell.solid(1.05, 0.12, 0.22, x, 1.15, wallZ + 0.12, 'wood', { sharp: true, ao: 'soft' });
    flowers(shell, x, 1.28, wallZ + 0.16, 3, 0.7);
  });
  yard.solid(W + 1.6, 0.05, 2.4, 0, 0.025, 0.85, 'grass', { sharp: true, ao: 'ground', su: 0.9, sv: 0.9 });
  [[-3.3, 0.95], [-1.5, 1.15], [1.6, 1.15], [3.4, 0.95]].forEach(([x, z]) => {
    yard.sph(0.28, x, 0.28, z, 'foliage', { scale: [2.1, 0.7, 0.8], seg: 6, segh: 5, ao: 'none', mode: 'stretch' });
  });
  [[-4.2, -0.15], [4.2, -0.15]].forEach(([x, z]) => {
    yard.sph(0.42, x, 0.4, z, 'foliageLite', { seg: 8, segh: 6, ao: 'none', mode: 'stretch' });
  });
  yard.solid(1.15, 0.05, 0.9, 0, 0.04, -0.35, 'paver', { sharp: true, ao: 'ground', su: 0.4, sv: 0.4 });
  yard.cyl(0.05, 0.05, 1.05, 3.6, 0.55, -0.15, 'woodDark', { seg: 6, ao: 'soft' });
  yard.solid(0.42, 0.32, 0.28, 3.6, 1.15, -0.15, 'truckBlue', { seg: 1, r: 0.05, ao: 'none' });
  return asset('house', [shell, porchN, yard, roof, glass, glow, far], { footprint: [W, D], lod: true });
}

function awning(paint, axis, sign, plane, u, v, len, depth, stripes, lod) {
  const w = len / stripes;
  const seg = lod ? 5 : 6;
  for (let i = 0; i < stripes; i++) {
    const cu = u - len / 2 + (i + 0.5) * w;
    const tile = i % 2 ? 'awningCream' : 'awning';
    if (axis === 'z') {
      paint.solid(w * 0.98, 0.1, depth, cu, v - depth * 0.18, plane + sign * (depth * 0.42), tile, { rot: [sign * 0.55, 0, 0], seg: 1, r: 0.03, ao: 'none', mode: 'stretch' });
      if (!lod) paint.sph(w * 0.58, cu, v - depth * 0.55, plane + sign * depth * 0.95, tile, { scale: [1, 0.95, 0.7], seg, segh: 6, ao: 'none', mode: 'stretch' });
    } else {
      paint.solid(depth, 0.1, w * 0.98, plane + sign * (depth * 0.42), v - depth * 0.18, cu, tile, { rot: [0, 0, -sign * 0.48], seg: 1, r: 0.03, ao: 'none', mode: 'stretch' });
      if (!lod) paint.sph(w * 0.58, plane + sign * depth * 0.95, v - depth * 0.55, cu, tile, { scale: [0.7, 0.95, 1], seg, segh: 6, ao: 'none', mode: 'stretch' });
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

function shopWindow(shell, glass, glow, o) {
  addOpening(shell, glass, glow, Object.assign({}, o, { lit: false }));
  const { axis = 'z', sign = 1, plane, u, v, w = 1, h = 1 } = o;
  if (axis === 'z') {
    glow.solid(w * 0.78, h * 0.72, 0.05, u, v, plane - sign * 0.4, 'warmWin', { sharp: true, ao: 'none', mode: 'stretch' });
    shell.solid(0.07, h * 0.7, 0.06, u, v, plane + sign * 0.01, 'woodDark', { sharp: true, ao: 'none' });
  } else {
    glow.solid(0.05, h * 0.72, w * 0.78, plane + sign * 0.4, v, u, 'warmWin', { sharp: true, ao: 'none', mode: 'stretch' });
    shell.solid(0.06, h * 0.7, 0.07, plane + sign * 0.01, v, u, 'woodDark', { sharp: true, ao: 'none' });
  }
  if (o.skipPastry) return;
  const shelfY = v - h * 0.22;
  if (axis === 'z') shell.solid(w * 0.7, 0.06, 0.28, u, shelfY, plane - sign * 0.2, 'wood', { sharp: true, ao: 'none' });
  else shell.solid(0.28, 0.06, w * 0.7, plane - sign * 0.2, shelfY, u, 'wood', { sharp: true, ao: 'none' });
  for (let i = 0; i < 3; i++) {
    const tile = i === 1 ? 'gold' : 'pastry';
    const rad = i === 1 ? 0.22 : 0.16;
    if (axis === 'z') shell.sph(rad, u + (i - 1) * w * 0.24, shelfY + rad + 0.02, plane - sign * 0.18, tile, { seg: 6, segh: 5, ao: 'none', mode: 'stretch' });
    else shell.sph(rad, plane - sign * 0.18, shelfY + rad + 0.02, u + (i - 1) * w * 0.24, tile, { seg: 6, segh: 5, ao: 'none', mode: 'stretch' });
  }
}

export function bakery() {
  const shell = new Node('shell', 'paint'), trim = new Node('trim', 'paint'), glass = new Node('glass', 'glass'), glow = new Node('window_lit', 'window_lit');
  const W = 10, D = 7, H = 5.05;
  const frontHoles = [
    { u0: -3.9, u1: -1.35, v0: 0.85, v1: 2.85 },
    { u0: -0.7, u1: 0.7, v0: 0.35, v1: 2.6 },
    { u0: 1.35, u1: 3.9, v0: 0.85, v1: 2.85 },
  ];
  const brickUv = { su: 1.26, sv: 0.52 };
  shell.solid(W, 0.42, D, 0, 0.22, -D / 2, 'stone', { seg: 2, r: 0.08, ao: 'ground', su: 0.7, sv: 0.45 });
  addWall(shell, 'brick', { axis: 'z', sign: 1, plane: 0, thick: 0.24, u0: -W / 2, u1: W / 2, v0: 0.38, v1: 3.55, holes: frontHoles, ao: 'ground', ...brickUv });
  addWall(shell, 'brick', { axis: 'z', sign: -1, plane: -D + 0.12, thick: 0.24, u0: -W / 2, u1: W / 2, v0: 0.38, v1: 3.55, ao: 'ground', ...brickUv });
  addWall(shell, 'brick', { axis: 'x', sign: 1, plane: W / 2, thick: 0.24, u0: -D + 0.1, u1: -0.1, v0: 0.38, v1: 3.55, holes: [{ u0: -4.4, u1: -1.5, v0: 0.9, v1: 2.8 }], ao: 'ground', ...brickUv });
  addWall(shell, 'brick', { axis: 'x', sign: -1, plane: -W / 2, thick: 0.24, u0: -D + 0.1, u1: -0.1, v0: 0.38, v1: 3.55, ao: 'ground', ...brickUv });
  shell.solid(W + 0.16, 0.2, 0.38, 0, 3.62, -0.02, 'stone', { seg: 2, r: 0.06, ao: 'soft' });
  shell.solid(W + 0.02, 0.7, 0.32, 0, 4.05, -0.04, 'brick', { seg: 2, r: 0.07, ao: 'soft', ...brickUv });
  shell.solid(3.6, 0.42, 0.16, 0.1, 4.08, 0.1, 'cream', { seg: 2, r: 0.06, ao: 'none' });
  shell.solid(W + 0.28, 0.18, 0.4, 0, 4.48, -0.02, 'stone', { seg: 2, r: 0.06, ao: 'soft' });
  [-1, 1].forEach((s) => shell.solid(0.3, 1.15, D - 0.4, s * W / 2, 4.0, -D / 2 + 0.05, 'brick', { seg: 2, r: 0.06, ao: 'soft', ...brickUv }));
  shell.solid(W - 0.7, 0.12, D - 1.5, 0, 3.78, -D / 2 - 0.15, 'brick', { seg: 1, r: 0.03, ao: 'none', ...brickUv });
  for (let i = 0; i < 9; i++) trim.solid(0.2, 0.12, 0.14, -3.6 + i * 0.9, 3.5, 0.16, 'brick', { seg: 1, r: 0.03, ao: 'none', ...brickUv });
  [-W / 2, W / 2].forEach((x) => shell.solid(0.32, 3.3, 0.32, x, 2.05, 0.02, 'brick', { seg: 2, r: 0.08, ao: 'ground', ...brickUv }));
  shopWindow(shell, glass, glow, { plane: 0, u: -2.6, v: 1.85, w: 2.4, h: 1.85, frame: 'wood', sill: 'wood', bar: 0.1 });
  addOpening(shell, glass, glow, { plane: 0, u: 0, v: 1.4, w: 1.15, h: 2.15, frame: 'wood', sill: 'stone', bar: 0.09, lit: false });
  shell.solid(0.78, 0.72, 0.07, 0, 0.85, 0.04, 'wood', { seg: 2, r: 0.05, ao: 'soft' });
  shell.solid(0.08, 1.7, 0.07, 0, 1.45, 0.04, 'wood', { sharp: true, ao: 'none' });
  glow.solid(0.55, 0.85, 0.04, 0, 1.9, -0.14, 'warmWin', { sharp: true, ao: 'none', mode: 'stretch' });
  glass.solid(0.58, 0.82, 0.02, 0, 1.9, -0.02, 'white', { sharp: true, ao: 'none' });
  shopWindow(shell, glass, glow, { plane: 0, u: 2.6, v: 1.85, w: 2.4, h: 1.85, frame: 'wood', sill: 'wood', bar: 0.1 });
  shopWindow(shell, glass, glow, { axis: 'x', sign: 1, plane: W / 2, u: -2.95, v: 1.85, w: 2.6, h: 1.75, frame: 'woodDark', sill: 'wood', bar: 0.12 });
  awning(trim, 'z', 1, 0, -2.6, 3.2, 2.7, 1.75, 5);
  awning(trim, 'z', 1, 0, 2.6, 3.2, 2.7, 1.75, 5);
  awning(trim, 'x', 1, W / 2, -2.95, 3.2, 2.8, 1.6, 5);
  trim.solid(0.85, 1.15, 0.06, 1.35, 0.7, 1.55, 'woodDark', { rot: [0.5, 0.15, 0], seg: 1, r: 0.03, ao: 'soft' });
  trim.solid(0.68, 0.9, 0.03, 1.35, 0.74, 1.6, 'charcoal', { rot: [0.5, 0.15, 0], sharp: true, ao: 'none' });
  trim.solid(0.9, 0.22, 0.55, 0.1, 4.68, 0.06, 'stone', { seg: 2, r: 0.08, ao: 'soft' });
  cupcake(trim, 0.1, 4.82, 0.06, 1.35);
  [[-2.6, 0.55], [2.6, 0.55], [4.7, -1.4]].forEach(([x, z]) => {
    trim.solid(1.2, 0.38, 0.55, x, 0.28, z, 'wood', { seg: 2, r: 0.06, ao: 'ground' });
    trim.solid(1.05, 0.1, 0.42, x, 0.5, z, 'soil', { sharp: true, ao: 'none' });
    flowers(trim, x, 0.68, z + 0.05, 5, 0.85);
    trim.sph(0.22, x - 0.28, 0.72, z, 'foliage', { seg: 6, segh: 5, ao: 'none', mode: 'stretch' });
    trim.sph(0.2, x + 0.3, 0.7, z + 0.04, 'foliageLite', { seg: 6, segh: 5, ao: 'none', mode: 'stretch' });
  });
  trim.solid(W + 1.2, 0.06, 1.6, 0, 0.03, 0.7, 'paver', { sharp: true, ao: 'ground', su: 0.45, sv: 0.45 });
  const far = new Node('lod1', 'paint');
  far.solid(W, 3.2, D, 0, 1.9, -D / 2, 'brick', { seg: 2, r: 0.1, ao: 'ground', ...brickUv });
  far.solid(W + 0.2, 0.22, 0.4, 0, 3.65, 0.02, 'stone', { seg: 2, r: 0.05, ao: 'soft' });
  far.solid(W, 0.3, 0.32, 0, 3.9, 0, 'brick', { seg: 2, r: 0.05, ao: 'none', ...brickUv });
  far.solid(4.2, 0.4, 0.2, 0.15, 4.25, 0.1, 'cream', { seg: 2, r: 0.05, ao: 'none' });
  far.solid(W + 0.3, 0.16, 0.4, 0, 4.55, 0.04, 'stone', { seg: 1, r: 0.04, ao: 'none' });
  far.solid(2.5, 0.12, 1.4, -2.6, 3.05, 0.65, 'awning', { seg: 2, r: 0.04, ao: 'none' });
  far.solid(2.5, 0.12, 1.4, 2.6, 3.05, 0.65, 'awningCream', { seg: 2, r: 0.04, ao: 'none' });
  far.solid(2.4, 0.1, 1.2, W / 2, 3.05, -2.9, 'awning', { seg: 1, r: 0.04, ao: 'none' });
  far.solid(1.6, 1.2, 0.08, -2.6, 1.85, 0.05, 'warmWin', { sharp: true, ao: 'none', mode: 'stretch' });
  far.solid(1.6, 1.2, 0.08, 2.6, 1.85, 0.05, 'warmWin', { sharp: true, ao: 'none', mode: 'stretch' });
  far.solid(0.9, 1.8, 0.08, 0, 1.3, 0.06, 'wood', { sharp: true, ao: 'none' });
  far.cyl(0.35, 0.28, 0.3, 0.2, 5.05, 0.08, 'gold', { seg: 10, ao: 'none', mode: 'stretch' });
  far.sph(0.42, 0.2, 5.45, 0.08, 'flower', { seg: 10, segh: 8, ao: 'none', mode: 'stretch' });
  far.sph(0.18, 0.2, 5.85, 0.08, 'awningCream', { seg: 8, segh: 6, ao: 'none', mode: 'stretch' });
  return asset('bakery', [shell, trim, glass, glow, far], { footprint: [W, D], lod: true });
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
