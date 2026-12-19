/* Build a mesh whose faces carry the reference-view paintings.
   Each view is trimmed and copied into a free tile of the shared atlas.
   Front, side and back cameras are the orthographic views. The three-quarter
   sheet is kept for the hero comparison; the mesh is judged against it. */
import fs from 'node:fs';
import path from 'node:path';
import * as THREE from 'three';
import { Node } from '../mesh.mjs';
import { decodePNG, encodePNG } from '../png.mjs';
import { ATLAS, GRID, uvRect } from '../atlas.mjs';
import { contentBox } from './intake.mjs';
import { bakeProjection } from './project.mjs';
import { loadDimensionSpec, partBox, camerasForSpec, resolvedBounds } from './dimensions.mjs';

const REFS = path.join(path.dirname(new URL(import.meta.url).pathname), '..', '..', '..', 'refs');

function loadPanels(name) {
  const img = decodePNG(fs.readFileSync(path.join(REFS, name)));
  const pw = Math.floor(img.width / 4);
  const views = {};
  ['front', 'threeQuarter', 'side', 'back'].forEach((label, i) => {
    const rgba = Buffer.alloc(pw * img.height * 4);
    for (let y = 0; y < img.height; y++) {
      img.rgba.copy(rgba, y * pw * 4, (y * img.width + i * pw) * 4, (y * img.width + i * pw + pw) * 4);
    }
    const bg = [rgba[0], rgba[1], rgba[2]];
    views[label] = { rgba, width: pw, height: img.height, background: bg };
  });
  return views;
}

function loadSheet(name) {
  const img = decodePNG(fs.readFileSync(path.join(REFS, name)));
  const pw = Math.floor(img.width / 4);
  const views = {};
  ['front', 'threeQuarter', 'side', 'back'].forEach((label, i) => {
    const rgba = Buffer.alloc(pw * img.height * 4);
    for (let y = 0; y < img.height; y++) {
      img.rgba.copy(rgba, y * pw * 4, (y * img.width + i * pw) * 4, (y * img.width + i * pw + pw) * 4);
    }
    views[label] = trim({ rgba, width: pw, height: img.height });
  });
  return views;
}

function trim(view) {
  const bg = [view.rgba[0], view.rgba[1], view.rgba[2]];
  const box = contentBox(view.rgba, view.width, view.height, bg, 18);
  const w = box.x1 - box.x0 + 1, h = box.y1 - box.y0 + 1;
  const rgba = Buffer.alloc(w * h * 4);
  for (let y = 0; y < h; y++) {
    view.rgba.copy(rgba, y * w * 4, ((box.y0 + y) * view.width + box.x0) * 4, ((box.y0 + y) * view.width + box.x0 + w) * 4);
  }
  return { rgba, width: w, height: h, background: bg };
}

function blit(atlas, atlasW, col, row, image) {
  const tile = atlasW / GRID;
  const x0 = col * tile, y0 = row * tile;
  for (let y = 0; y < tile; y++) {
    const sy = Math.min(image.height - 1, Math.floor((y + 0.5) * image.height / tile));
    for (let x = 0; x < tile; x++) {
      const sx = Math.min(image.width - 1, Math.floor((x + 0.5) * image.width / tile));
      const s = (sy * image.width + sx) * 4;
      const d = ((y0 + y) * atlasW + (x0 + x)) * 4;
      atlas[d] = image.rgba[s];
      atlas[d + 1] = image.rgba[s + 1];
      atlas[d + 2] = image.rgba[s + 2];
      atlas[d + 3] = 255;
    }
  }
}

function gridFace(parts, origin, axisU, axisV, nu, nv, rect, normal) {
  const base = parts.pos.length / 3;
  for (let j = 0; j <= nv; j++) {
    for (let i = 0; i <= nu; i++) {
      const s = i / nu, t = j / nv;
      parts.pos.push(
        origin[0] + axisU[0] * s + axisV[0] * t,
        origin[1] + axisU[1] * s + axisV[1] * t,
        origin[2] + axisU[2] * s + axisV[2] * t,
      );
      parts.nrm.push(normal[0], normal[1], normal[2]);
      parts.uv.push(
        rect.u0 + s * (rect.u1 - rect.u0),
        rect.v0 + (1 - t) * (rect.v1 - rect.v0),
      );
      parts.col.push(1, 1, 1);
    }
  }
  const stride = nu + 1;
  for (let j = 0; j < nv; j++) {
    for (let i = 0; i < nu; i++) {
      const a = base + j * stride + i;
      parts.idx.push(a, a + 1, a + stride, a + 1, a + stride + 1, a + stride);
    }
  }
}

function geoFrom(parts) {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(parts.pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(parts.nrm, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(parts.uv, 2));
  g.setAttribute('color', new THREE.Float32BufferAttribute(parts.col, 3));
  g.setIndex(parts.idx);
  return g;
}

function empty() {
  return { pos: [], nrm: [], uv: [], col: [], idx: [] };
}

/** A box. +Z is the front. Origin is the centre of the box. */
function addBox(node, sx, sy, sz, tiles, div) {
  const parts = empty();
  const hx = sx / 2, hy = sy / 2, hz = sz / 2;
  const [nu, nv] = div;
  gridFace(parts, [-hx, -hy, hz], [sx, 0, 0], [0, sy, 0], nu, nv, tiles.front, [0, 0, 1]);
  gridFace(parts, [hx, -hy, -hz], [-sx, 0, 0], [0, sy, 0], Math.max(4, nu >> 1), nv, tiles.back, [0, 0, -1]);
  gridFace(parts, [hx, -hy, hz], [0, 0, -sz], [0, sy, 0], Math.max(4, nu >> 1), nv, tiles.side, [1, 0, 0]);
  gridFace(parts, [-hx, -hy, -hz], [0, 0, sz], [0, sy, 0], Math.max(4, nu >> 1), nv, tiles.side, [-1, 0, 0]);
  const roof = tiles.roof || uvRect('cream');
  gridFace(parts, [-hx, hy, hz], [sx, 0, 0], [0, 0, -sz], 6, 6, roof, [0, 1, 0]);
  gridFace(parts, [-hx, -hy, -hz], [sx, 0, 0], [0, 0, sz], 2, 2, roof, [0, -1, 0]);
  node.add(geoFrom(parts));
}

function place(node, sx, sy, sz, x, y, z) {
  node.translation = [x, y, z];
  node._size = [sx, sy, sz];
}

function remap(geo, rect) {
  const uv = geo.attributes.uv;
  for (let i = 0; i < uv.count; i++) {
    uv.setXY(i, rect.u0 + uv.getX(i) * (rect.u1 - rect.u0), rect.v0 + (1 - uv.getY(i)) * (rect.v1 - rect.v0));
  }
  const col = new Float32Array(geo.attributes.position.count * 3);
  col.fill(1);
  geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
}

function building(id, job, size, tiles) {
  const [W, H, D] = size;
  const shell = new Node('shell', 'paint');
  addBox(shell, W, H, D, tiles, [18, 14]);
  place(shell, W, H, D, 0, H / 2, -D / 2);
  const glow = new Node('window_lit', 'window_lit');
  const g = empty();
  gridFace(g, [-0.12, H * 0.55, 0.04], [0.24, 0, 0], [0, 0.24, 0], 2, 2, uvRect('lamp'), [0, 0, 1]);
  glow.add(geoFrom(g));
  const far = new Node('lod1', 'paint');
  addBox(far, W, H, D, tiles, [20, 16]);
  place(far, W, H, D, 0, H / 2, -D / 2);
  return {
    id, job, kind: 'building',
    nodes: [shell, glow, far],
    extras: { job, atlas: 'town-atlas-v1', origin: 'front-centre', front: '+Z', footprint: [W, D], lod: true, reference: true },
  };
}

function vehicle(id, job, size, tiles) {
  const [L, W, H] = size;
  const body = new Node('body', 'paint');
  addBox(body, W, H * 0.92, L, tiles, [16, 12]);
  place(body, W, H * 0.92, L, 0, H * 0.46 + 0.02, 0);
  const glass = new Node('glass', 'glass');
  const g = empty();
  gridFace(g, [-W * 0.32, H * 0.55, L * 0.48], [W * 0.64, 0, 0], [0, H * 0.28, 0], 2, 2, tiles.front, [0, 0, 1]);
  glass.add(geoFrom(g));
  const mkWheel = (name, x, z) => {
    const n = new Node(name, 'paint');
    const geo = new THREE.CylinderGeometry(H * 0.22, H * 0.22, W * 0.12, 16);
    geo.rotateZ(Math.PI / 2);
    geo.translate(x, H * 0.22, z);
    const rect = uvRect('rubber');
    const uv = geo.attributes.uv;
    for (let i = 0; i < uv.count; i++) {
      uv.setXY(i, rect.u0 + uv.getX(i) * (rect.u1 - rect.u0), rect.v0 + uv.getY(i) * (rect.v1 - rect.v0));
    }
    const col = new Float32Array(geo.attributes.position.count * 3);
    col.fill(1);
    geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
    n.add(geo);
    return n;
  };
  const lampOf = (name, x, z) => {
    const n = new Node(name, 'lamp');
    const geo = new THREE.SphereGeometry(0.08, 10, 8);
    geo.translate(x, H * 0.42, z);
    const rect = uvRect('lamp');
    const uv = geo.attributes.uv;
    for (let i = 0; i < uv.count; i++) {
      uv.setXY(i, rect.u0 + uv.getX(i) * (rect.u1 - rect.u0), rect.v0 + uv.getY(i) * (rect.v1 - rect.v0));
    }
    const col = new Float32Array(geo.attributes.position.count * 3);
    col.fill(1);
    geo.setAttribute('color', new THREE.BufferAttribute(col, 3));
    n.add(geo);
    return n;
  };
  const xw = W * 0.38, zf = L * 0.32, zr = -L * 0.32;
  const far = new Node('lod1', 'paint');
  addBox(far, W, H, L, tiles, [20, 16]);
  place(far, W, H, L, 0, H / 2, 0);
  return {
    id, job, kind: 'vehicle',
    nodes: [
      body, glass, far,
      mkWheel('wheel_fl', xw, zf), mkWheel('wheel_fr', -xw, zf),
      mkWheel('wheel_rl', xw, zr), mkWheel('wheel_rr', -xw, zr),
      lampOf('lamp_front_l', W * 0.28, L * 0.5), lampOf('lamp_front_r', -W * 0.28, L * 0.5),
      lampOf('lamp_rear_l', W * 0.28, -L * 0.5), lampOf('lamp_rear_r', -W * 0.28, -L * 0.5),
    ],
    extras: { job, atlas: 'town-atlas-v1', lod: true, reference: true, size: [L, W, H] },
  };
}

const SLOTS = {
  bakery: { front: [0, 5], side: [1, 5], back: [2, 5], sheet: 'bakery-views.png', kind: 'building', size: [10, 5.2, 7], job: 'MF-UCATE-20261213-BLDG' },
  house: { front: [3, 5], side: [4, 5], back: [5, 5], sheet: 'house-views.png', kind: 'building', size: [9.2, 6.4, 6], job: 'MF-UCATE-20261213-BLDG' },
  pickup: { front: [6, 5], side: [7, 5], back: [0, 6], sheet: 'pickup-views.png', kind: 'vehicle', size: [5.2, 2.0, 1.8], job: 'MF-UCATE-20261213-VEH' },
  foodTruck: { front: [1, 6], side: [2, 6], back: [3, 6], sheet: 'foodtruck-views.png', kind: 'vehicle', size: [6.0, 2.2, 2.9], job: 'MF-UCATE-20261213-VEH' },
  hatchback: { front: [4, 6], side: [5, 6], back: [6, 6], sheet: 'hatchback-views.png', kind: 'vehicle', size: [4.0, 1.8, 1.5], job: 'MF-UCATE-20261213-VEH' },
  van: { front: [7, 6], side: [0, 7], back: [1, 7], sheet: 'van-views.png', kind: 'vehicle', size: [5.2, 2.0, 2.2], job: 'MF-UCATE-20261213-VEH' },
  bus: { front: [2, 7], side: [3, 7], back: [4, 7], sheet: 'bus-views.png', kind: 'vehicle', size: [9.5, 2.5, 3.0], job: 'MF-UCATE-20261213-VEH' },
};

function rectOf(c, r) {
  return uvRectAt(c, r);
}

function addQuad(parts, a, b, c, d, n, ua, ub, uc, ud) {
  const base = parts.pos.length / 3;
  const pts = [[a, ua], [b, ub], [c, uc], [d, ud]];
  for (const [p, uv] of pts) {
    parts.pos.push(p[0], p[1], p[2]);
    parts.nrm.push(n[0], n[1], n[2]);
    parts.uv.push(uv[0], uv[1]);
    parts.col.push(1, 1, 1);
  }
  parts.idx.push(base, base + 1, base + 2, base, base + 2, base + 3);
}

function gridQuad(parts, a, b, c, d, n, ua, ub, uc, ud, nu, nv) {
  const base = parts.pos.length / 3;
  const lerp = (p, q, t) => [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, p[2] + (q[2] - p[2]) * t];
  const lerp2 = (p, q, t) => [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t];
  for (let j = 0; j <= nv; j++) {
    for (let i = 0; i <= nu; i++) {
      const s = i / nu, t = j / nv;
      const p = lerp(lerp(a, b, s), lerp(d, c, s), t);
      const uv = lerp2(lerp2(ua, ub, s), lerp2(ud, uc, s), t);
      parts.pos.push(...p);
      parts.nrm.push(...n);
      parts.uv.push(...uv);
      parts.col.push(1, 1, 1);
    }
  }
  const stride = nu + 1;
  for (let j = 0; j < nv; j++) {
    for (let i = 0; i < nu; i++) {
      const k = base + j * stride + i;
      parts.idx.push(k, k + 1, k + stride + 1, k, k + stride + 1, k + stride);
    }
  }
}

function addSphere(parts, r, x, y, z, rect, seg, segh) {
  const geo = new THREE.SphereGeometry(r, seg, segh);
  geo.translate(x, y, z);
  const pos = geo.attributes.position, nrm = geo.attributes.normal, idx = geo.index.array;
  const base = parts.pos.length / 3;
  for (let i = 0; i < pos.count; i++) {
    parts.pos.push(pos.getX(i), pos.getY(i), pos.getZ(i));
    parts.nrm.push(nrm.getX(i), nrm.getY(i), nrm.getZ(i));
    const u = geo.attributes.uv.getX(i), v = geo.attributes.uv.getY(i);
    parts.uv.push(rect.u0 + u * (rect.u1 - rect.u0), rect.v0 + (1 - v) * (rect.v1 - rect.v0));
    parts.col.push(1, 1, 1);
  }
  for (let i = 0; i < idx.length; i++) parts.idx.push(base + idx[i]);
}

function bakerySpec() {
  return loadDimensionSpec(JSON.parse(fs.readFileSync(path.join(REFS, 'dims', 'bakery.json'), 'utf8')));
}

function shapedBakery() {
  const spec = bakerySpec();
  const W = spec.size.width, D = spec.size.length;
  // Wall sits inside the 5.06 m depth so the front awning can project ~0.48 m
  // and the whole building still matches bounding_box_xyz_m.
  const x0 = -3.031, x1 = 3.031, y0 = 0, y1 = spec.parapet || 5;
  const z0 = -2.45, z1 = 2.16, zAw = 2.64;
  const front = rectOf(0, 5), side = rectOf(1, 5), back = rectOf(2, 5);
  const aw = rectOf(5, 7), cup = rectOf(6, 7);
  const brick = uvRect('brick');
  const uv = (r, u0, v0, u1, v1) => {
    const du = r.u1 - r.u0, dv = r.v1 - r.v0;
    return [[r.u0 + u0 * du, r.v0 + v0 * dv], [r.u0 + u1 * du, r.v0 + v0 * dv], [r.u0 + u1 * du, r.v0 + v1 * dv], [r.u0 + u0 * du, r.v0 + v1 * dv]];
  };
  const shell = empty();
  const F = uv(front, 0, 0, 1, 1);
  const S = uv(side, 0, 0, 1, 1);
  const B = uv(back, 0, 0, 1, 1);
  const A = uv(aw, 0, 0, 1, 1);
  const brickUv = uv(brick, 0, 0, 1, 1);
  const roof = uv(uvRect('cream'), 0, 0, 1, 1);
  gridQuad(shell, [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], [0, 0, 1], ...F, 24, 18);
  gridQuad(shell, [x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [1, 0, 0], ...S, 16, 14);
  gridQuad(shell, [x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], [-1, 0, 0], ...brickUv, 8, 10);
  gridQuad(shell, [x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], [0, 0, -1], ...B, 14, 12);
  gridQuad(shell, [x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0], [0, 1, 0], ...roof, 8, 6);
  // Front awning projects toward +Z. Side lip wraps the +X corner.
  const ay0 = 2.93, ay1 = 4.09;
  const sx = 3.10;
  gridQuad(shell, [x0, ay0, zAw], [sx, ay0, zAw], [sx, ay1, zAw], [x0, ay1, zAw], [0, 0, 1], ...A, 20, 6);
  gridQuad(shell, [x0, ay1, zAw], [sx, ay1, zAw], [sx, ay1, z1], [x0, ay1, z1], [0, 1, 0], ...A, 20, 4);
  gridQuad(shell, [x0, ay0, z1], [sx, ay0, z1], [sx, ay0, zAw], [x0, ay0, zAw], [0, -1, 0], ...A, 20, 4);
  gridQuad(shell, [sx, ay0, z1], [sx, ay0, zAw], [sx, ay1, zAw], [sx, ay1, z1], [1, 0, 0], ...A, 4, 4);
  gridQuad(shell, [x0, ay0, zAw], [x0, ay0, z1], [x0, ay1, z1], [x0, ay1, zAw], [-1, 0, 0], ...A, 4, 4);
  gridQuad(shell, [sx, 3.00, z1], [sx, 3.00, z0], [sx, 4.15, z0], [sx, 4.15, z1], [1, 0, 0], ...A, 12, 4);
  gridQuad(shell, [x1, 4.15, z1], [x1, 4.15, z0], [sx, 4.15, z0], [sx, 4.15, z1], [0, 1, 0], ...A, 8, 3);
  // Cornice and the two parapet caps.
  gridQuad(shell, [-3.08, 4.10, 2.28], [3.08, 4.10, 2.28], [3.08, 4.30, 2.28], [-3.08, 4.30, 2.28], [0, 0, 1], ...brickUv, 16, 2);
  for (const cx of [-2.745, 2.745]) {
    gridQuad(shell, [cx - 0.285, 5.0, 2.16], [cx + 0.285, 5.0, 2.16], [cx + 0.285, 5.26, 2.16], [cx - 0.285, 5.26, 2.16], [0, 0, 1], ...brickUv, 3, 2);
    gridQuad(shell, [cx - 0.285, 5.26, 2.16], [cx + 0.285, 5.26, 2.16], [cx + 0.285, 5.26, 1.60], [cx - 0.285, 5.26, 1.60], [0, 1, 0], ...brickUv, 3, 2);
  }
  const trim = empty();
  const cupX = 2.07, cupR = 0.52, cupY = 5.04;
  addSphere(trim, cupR, cupX, cupY, 2.20, cup, 18, 14);
  addSphere(trim, 0.12, cupX, cupY + cupR * 0.72, 2.42, uvRect('brick'), 8, 6);
  const shellN = new Node('shell', 'paint');
  shellN.add(geoFrom(shell));
  const trimN = new Node('trim', 'paint');
  trimN.add(geoFrom(trim));
  const glow = new Node('window_lit', 'window_lit');
  const g = empty();
  const lamp = uv(uvRect('lamp'), 0, 0, 1, 1);
  gridQuad(g, [1.7, 2.15, z1 + 0.02], [2.4, 2.15, z1 + 0.02], [2.4, 2.70, z1 + 0.02], [1.7, 2.70, z1 + 0.02], [0, 0, 1], ...lamp, 2, 2);
  glow.add(geoFrom(g));
  const far = new Node('lod1', 'paint');
  const f = empty();
  gridQuad(f, [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], [0, 0, 1], ...F, 20, 16);
  gridQuad(f, [x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [1, 0, 0], ...S, 16, 14);
  gridQuad(f, [x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0], [0, 1, 0], ...roof, 10, 8);
  gridQuad(f, [x0, ay0, zAw], [x1, ay0, zAw], [x1, ay1, zAw], [x0, ay1, zAw], [0, 0, 1], ...A, 16, 6);
  addSphere(f, cupR * 0.9, cupX, cupY, 2.20, cup, 12, 10);
  far.add(geoFrom(f));
  const world = empty();
  for (const src of [shell, trim, g]) {
    const base = world.pos.length / 3;
    world.pos.push(...src.pos); world.nrm.push(...src.nrm); world.uv.push(...src.uv); world.col.push(...src.col);
    for (const i of src.idx) world.idx.push(base + i);
  }
  return {
    id: 'bakery', job: 'MF-UCATE-20261213-BLDG', kind: 'building',
    nodes: [shellN, trimN, glow, far],
    extras: { job: 'MF-UCATE-20261213-BLDG', atlas: 'town-atlas-v1', origin: 'ground-centre', front: '+Z', footprint: [W, D], lod: true, reference: true },
    world: {
      positions: new Float32Array(world.pos),
      normals: new Float32Array(world.nrm),
      uvs: new Float32Array(world.uv),
      indices: new Uint32Array(world.idx),
    },
  };
}

export function paintReferenceAtlas(albedoPng) {
  const image = decodePNG(albedoPng);
  if (image.width !== ATLAS) throw new Error('atlas ' + image.width);
  const tiles = {};
  const assets = [];
  for (const [id, spec] of Object.entries(SLOTS)) {
    if (id === 'bakery') continue;
    const views = loadSheet(spec.sheet);
    const rects = {};
    for (const face of ['front', 'side', 'back']) {
      const [c, r] = spec[face];
      blit(image.rgba, ATLAS, c, r, views[face]);
      rects[face] = uvRectAt(c, r);
    }
    rects.top = rects.front;
    tiles[id] = rects;
    const size = spec.kind === 'vehicle' ? [spec.size[0], spec.size[1], spec.size[2]] : spec.size;
    // vehicle() takes [L, W, H]; building() takes [W, H, D]
    const meshSize = spec.kind === 'vehicle' ? [spec.size[0], spec.size[1], spec.size[2]] : spec.size;
    assets.push(spec.kind === 'vehicle'
      ? vehicle(id, spec.job, [spec.size[0], spec.size[1], spec.size[2]], rects)
      : building(id, spec.job, spec.size, rects));
  }
  const shaped = shapedBakery();
  const views = loadPanels('bakery-views.png');
  const rgb = rgbOf(image.rgba);
  const dim = bakerySpec();
  const cameras = camerasForSpec(dim);
  const baked = bakeProjection(shaped.world, { front: views.front, side: views.side, back: views.back }, cameras, {
    size: ATLAS, rgb, depthBias: 0.06, backgroundTolerance: 18,
  });
  for (let i = 0; i < baked.covered.length; i++) {
    if (!baked.covered[i]) continue;
    image.rgba[i * 4] = rgb[i * 3];
    image.rgba[i * 4 + 1] = rgb[i * 3 + 1];
    image.rgba[i * 4 + 2] = rgb[i * 3 + 2];
  }
  // The cupcake is a solid frosting colour. Projecting the sign photo onto a sphere smears it.
  const cupRect = rectOf(6, 7);
  for (let y = Math.floor(cupRect.v0 * ATLAS); y < Math.ceil(cupRect.v1 * ATLAS); y++) {
    for (let x = Math.floor(cupRect.u0 * ATLAS); x < Math.ceil(cupRect.u1 * ATLAS); x++) {
      const d = (y * ATLAS + x) * 4;
      image.rgba[d] = 0xf0; image.rgba[d + 1] = 0xb4; image.rgba[d + 2] = 0xc8;
    }
  }
  delete shaped.world;
  assets.push(shaped);
  return { albedo: encodePNG(ATLAS, ATLAS, rgbOf(image.rgba)), assets };
}

function uvRectAt(c, r) {
  const pad = 1.5 / ATLAS;
  return { u0: c / GRID + pad, v0: r / GRID + pad, u1: (c + 1) / GRID - pad, v1: (r + 1) / GRID - pad };
}

function rgbOf(rgba) {
  const rgb = Buffer.alloc((rgba.length / 4) * 3);
  for (let i = 0, j = 0; i < rgba.length; i += 4, j += 3) {
    rgb[j] = rgba[i]; rgb[j + 1] = rgba[i + 1]; rgb[j + 2] = rgba[i + 2];
  }
  return rgb;
}

export function referenceAssetMap(albedoPng) {
  const painted = paintReferenceAtlas(albedoPng);
  const map = new Map(painted.assets.map((a) => [a.id, a]));
  return { albedo: painted.albedo, map };
}
