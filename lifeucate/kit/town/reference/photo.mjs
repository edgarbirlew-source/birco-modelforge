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

const REFS = path.join(path.dirname(new URL(import.meta.url).pathname), '..', '..', '..', 'refs');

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

export function paintReferenceAtlas(albedoPng) {
  const image = decodePNG(albedoPng);
  if (image.width !== ATLAS) throw new Error('atlas ' + image.width);
  const tiles = {};
  const assets = [];
  for (const [id, spec] of Object.entries(SLOTS)) {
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
