/* Tests for reference-view intake, camera calibration, silhouette fit and projection bake. */
import fs from 'node:fs';
import { encodePNG, decodePNG } from './kit/town/png.mjs';
import {
  viewCamera, calibrateViews, projectPoint,
  splitSheet, alignViews,
  viewMasks, fitAxisScale, fitConstrained, extentsOf,
  loadDimensionSpec, partBox, camerasForSpec, roofRise,
  bakeProjection, transferLod,
} from './kit/town/reference/index.mjs';

function fail(msg) { throw new Error(msg); }
function near(a, b, tol, msg) { if (Math.abs(a - b) > tol) fail(msg + ' ' + a + ' vs ' + b); }

function face(normal, origin, axisU, axisV, uvOrigin, uvSize, half) {
  const corner = (su, sv) => {
    const p = [
      origin[0] + axisU[0] * su * half + axisV[0] * sv * half,
      origin[1] + axisU[1] * su * half + axisV[1] * sv * half,
      origin[2] + axisU[2] * su * half + axisV[2] * sv * half,
    ];
    const q = [uvOrigin[0] + (su * 0.5 + 0.5) * uvSize, uvOrigin[1] + (sv * 0.5 + 0.5) * uvSize];
    return { p, n: normal, q };
  };
  const a = corner(-1, -1), b = corner(1, -1), c = corner(1, 1), d = corner(-1, 1);
  return [a, b, c, a, c, d];
}

function cubeMesh(scale = [1, 1, 1], half = 0.5) {
  const [sx, sy, sz] = scale;
  const faces = [
    face([0, 0, 1], [0, 0, half * sz], [1, 0, 0], [0, 1, 0], [0.05, 0.05], 0.4, half),
    face([0, 0, -1], [0, 0, -half * sz], [-1, 0, 0], [0, 1, 0], [0.55, 0.05], 0.4, half),
    face([1, 0, 0], [half * sx, 0, 0], [0, 0, -1], [0, 1, 0], [0.05, 0.55], 0.4, half),
    face([-1, 0, 0], [-half * sx, 0, 0], [0, 0, 1], [0, 1, 0], [0.55, 0.55], 0.4, half),
  ];
  const positions = [], normals = [], uvs = [], indices = [];
  let v = 0;
  for (const tri of faces.flat()) {
    positions.push(tri.p[0] * (tri.n[0] === 0 ? sx : 1), tri.p[1] * (tri.n[1] === 0 ? sy : 1), tri.p[2] * (tri.n[2] === 0 ? sz : 1));
    normals.push(...tri.n);
    uvs.push(...tri.q);
    indices.push(v++);
  }
  return { positions: new Float32Array(positions), normals: new Float32Array(normals), uvs: new Float32Array(uvs), indices: new Uint32Array(indices) };
}

function solid(w, h, rgb) {
  const rgba = Buffer.alloc(w * h * 4);
  for (let i = 0; i < w * h; i++) {
    rgba[i * 4] = rgb[0]; rgba[i * 4 + 1] = rgb[1]; rgba[i * 4 + 2] = rgb[2]; rgba[i * 4 + 3] = 255;
  }
  return { width: w, height: h, rgba, background: [0, 0, 0] };
}

const front = viewCamera('front', { halfExtent: 2, elevation: 0 });
near(front.azimuth, 0, 0, 'front azimuth');
near(front.eye[2], 10, 1e-6, 'front stands on +Z');
near(front.eye[0], 0, 1e-6, 'front is centered in X');
const q = viewCamera('threeQuarter', { halfExtent: 2 });
near(q.azimuth, 45, 0, 'three-quarter is 45 degrees');
near(q.eye[0], q.eye[2], 1e-6, '45 degree eye is equal in X and Z');
const side = viewCamera('side', { halfExtent: 2 });
if (side.eye[0] <= 0) fail('side camera is on +X');
const back = viewCamera('back', { halfExtent: 2 });
if (back.eye[2] >= 0) fail('back camera is on -Z');
const origin = projectPoint(front, 0, 0, 0);
near(origin.x, 0, 1e-6, 'origin x');
near(origin.y, 0, 1e-6, 'origin y');
const right = projectPoint(front, 1, 0, 0);
if (right.x <= 0) fail('front view +X is to the right');

const round = decodePNG(encodePNG(2, 1, Buffer.from([10, 20, 30, 40, 50, 60])));
if (round.rgba[0] !== 10 || round.rgba[4] !== 40 || round.rgba[3] !== 255) fail('png round trip');

const sheet = Buffer.alloc(8 * 2 * 4);
for (let i = 0; i < 4; i++) {
  for (let y = 0; y < 2; y++) for (let x = 0; x < 2; x++) {
    const p = (y * 8 + i * 2 + x) * 4;
    sheet[p] = i * 40; sheet[p + 1] = 10; sheet[p + 2] = 10; sheet[p + 3] = 255;
  }
}
const panels = splitSheet({ width: 8, height: 2, rgba: sheet }, 'row');
if (panels.front.rgba[0] !== 0 || panels.side.rgba[0] !== 80) fail('sheet split order');
const padded = Buffer.alloc(12 * 12 * 4, 255);
for (let y = 2; y < 10; y++) for (let x = 4; x < 8; x++) {
  const p = (y * 12 + x) * 4;
  padded[p] = 200; padded[p + 1] = 10; padded[p + 2] = 10; padded[p + 3] = 255;
}
const aligned = alignViews({
  front: { width: 12, height: 12, rgba: padded },
  threeQuarter: { width: 12, height: 12, rgba: padded },
  side: { width: 12, height: 12, rgba: padded },
  back: { width: 12, height: 12, rgba: padded },
}, { contentHeight: 16, tolerance: 8 });
if (aligned.views.front.height !== 16) fail('aligned height');
if (aligned.views.front.rgba[0] === 255 && aligned.views.front.rgba[1] === 255) fail('trim kept the background');

const cameras = calibrateViews({ all: { halfExtent: 2, elevation: 0, distance: 10 } });
const target = cubeMesh([1.5, 1, 0.5]);
const masks = viewMasks(target, cameras, 48, 48);
const fit = fitAxisScale(cubeMesh([1, 1, 1]), masks, cameras, { width: 48, height: 48, samples: 5, min: 0.5, max: 2.5 });
near(fit.scale[0], 1.5, 0.01, 'fit width');
near(fit.scale[1], 1, 0.01, 'fit height');
near(fit.scale[2], 0.5, 0.01, 'fit depth');
if (fit.score < 0.9) fail('fit score ' + fit.score);

const views = {
  front: solid(64, 64, [220, 40, 30]),
  side: solid(64, 64, [30, 160, 70]),
  back: solid(64, 64, [30, 60, 200]),
};
const painted = bakeProjection(cubeMesh([1, 1, 1]), views, cameras, { size: 32 });
function texel(u, v) {
  const x = Math.floor(u * 32), y = Math.floor(v * 32);
  const i = (y * 32 + x) * 3;
  return [painted.rgb[i], painted.rgb[i + 1], painted.rgb[i + 2]];
}
const frontCol = texel(0.25, 0.25);
const sideCol = texel(0.25, 0.75);
const backCol = texel(0.75, 0.25);
if (frontCol[0] < 180) fail('front face did not take the front paint ' + frontCol);
if (sideCol[1] < 120) fail('side face did not take the side paint ' + sideCol);
if (backCol[2] < 160) fail('back face did not take the back paint ' + backCol);
const lod = transferLod(cubeMesh([1, 1, 1]), views, cameras, { size: 32 });
const lx = Math.floor(0.25 * 32), ly = Math.floor(0.25 * 32);
const li = (ly * 32 + lx) * 3;
if (Math.abs(lod.rgb[li] - frontCol[0]) > 2) fail('lod transfer drifted');

const dim = loadDimensionSpec({
  id: 'box', units: 'm', up: 'Y', forward: '+Z', origin: 'ground-center',
  size: { length: 4, width: 2, height: 1 },
  parts: [
    { id: 'door', position: [0, 0.5, 2], size: { width: 0.9, height: 1, length: 0.05 } },
    { id: 'wheel', position: [0.8, 0.3, 1], size: { diameter: 0.6 } },
    { id: 'roof', pitch: 0 },
  ],
});
const door = partBox(dim, 'door');
near(door.center[2], 2, 1e-6, 'door is on the front');
near(door.size.height, 1, 1e-6, 'door height');
const wheel = partBox(dim, 'wheel');
near(wheel.size.width, 0.6, 1e-6, 'wheel diameter');
near(roofRise(dim), 0, 1e-6, 'flat roof');
const dimCams = camerasForSpec(dim);
if (dimCams.front.halfExtent < dim.size.width / 2) fail('front camera is smaller than the width');
if (dimCams.side.halfExtent < dim.size.length / 2) fail('side camera is smaller than the length');
near(dimCams.threeQuarter.azimuth, 45, 0, 'spec three-quarter stays at 45');
const seated = fitConstrained(cubeMesh([1, 1, 1]), dim, viewMasks(scaleToSized(dim), dimCams, 48, 48), dimCams, { width: 48, height: 48, slack: 0.02, samples: 3 });
const got = extentsOf(seated.mesh).size;
near(got[0], dim.size.width, 0.05, 'constrained width');
near(got[1], dim.size.height, 0.05, 'constrained height');
near(got[2], dim.size.length, 0.05, 'constrained length');
if (got[0] > dim.size.width * 1.021) fail('fit left the spec width');

function scaleToSized(spec) {
  const mesh = cubeMesh([1, 1, 1]);
  const p = mesh.positions;
  for (let i = 0; i < p.length; i += 3) {
    p[i] *= spec.size.width;
    p[i + 1] = (p[i + 1] + 0.5) * spec.size.height;
    p[i + 2] *= spec.size.length;
  }
  return mesh;
}

const bakery = loadDimensionSpec(JSON.parse(fs.readFileSync(new URL('./refs/dims/bakery.json', import.meta.url), 'utf8')));
near(bakery.boundingBox[0], 6.06, 0.001, 'bakery box width');
near(bakery.boundingBox[1], 5.61, 0.001, 'bakery box height');
near(bakery.boundingBox[2], 5.06, 0.001, 'bakery box depth');
near(bakery.parapet, 5, 0.001, 'bakery parapet');
const frontCam = camerasForSpec(bakery).front;
const ground = projectPoint(frontCam, 0, 0, 0);
const py = (frontCam.frame.maxY - ground.y) / (frontCam.frame.maxY - frontCam.frame.minY) * bakery.sheet.height;
near(py, bakery.viewExtents.front.gy, 1.5, 'front camera ground line');

console.log('reference views ok');
console.log('  three-quarter azimuth', q.azimuth, 'elevation', q.elevation);
console.log('  silhouette scale', fit.scale.map((v) => v.toFixed(2)).join(' x '), 'iou', fit.score.toFixed(3));
console.log('  baked front', frontCol.join(','), 'side', sideCol.join(','), 'back', backCol.join(','));
