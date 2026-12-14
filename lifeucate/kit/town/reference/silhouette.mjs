/* Fit a mesh's axis scale so its orthographic outline matches the four reference masks. */
import { rasterMesh, iou } from './raster.mjs';

function scaleMesh(mesh, sx, sy, sz) {
  const positions = new Float32Array(mesh.positions.length);
  for (let i = 0; i < positions.length; i += 3) {
    positions[i] = mesh.positions[i] * sx;
    positions[i + 1] = mesh.positions[i + 1] * sy;
    positions[i + 2] = mesh.positions[i + 2] * sz;
  }
  return { positions, normals: mesh.normals, uvs: mesh.uvs, indices: mesh.indices };
}

export function viewMasks(mesh, cameras, width, height) {
  const masks = {};
  for (const [name, camera] of Object.entries(cameras)) masks[name] = rasterMesh(mesh, camera, width, height).mask;
  return masks;
}

export function scoreScale(mesh, masks, cameras, width, height) {
  let sum = 0, n = 0;
  for (const name of Object.keys(masks)) {
    if (!cameras[name]) continue;
    const got = rasterMesh(mesh, cameras[name], width, height).mask;
    sum += iou(got, masks[name]);
    n++;
  }
  return n ? sum / n : 0;
}

export function extentsOf(mesh) {
  const p = mesh.positions;
  const min = [Infinity, Infinity, Infinity], max = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < p.length; i += 3) {
    for (let k = 0; k < 3; k++) {
      if (p[i + k] < min[k]) min[k] = p[i + k];
      if (p[i + k] > max[k]) max[k] = p[i + k];
    }
  }
  return { min, max, size: [max[0] - min[0], max[1] - min[1], max[2] - min[2]] };
}

/** Scale and seat a mesh on the dimension spec. X matches width, Y height, Z length. Ground at y=0, centre at x=0,z=0. */
export function scaleToSpec(mesh, spec) {
  const e = extentsOf(mesh);
  const sx = spec.size.width / e.size[0];
  const sy = spec.size.height / e.size[1];
  const sz = spec.size.length / e.size[2];
  const positions = new Float32Array(mesh.positions.length);
  const cx = (e.min[0] + e.max[0]) / 2, cy = e.min[1], cz = (e.min[2] + e.max[2]) / 2;
  for (let i = 0; i < positions.length; i += 3) {
    positions[i] = (mesh.positions[i] - cx) * sx;
    positions[i + 1] = (mesh.positions[i + 1] - cy) * sy;
    positions[i + 2] = (mesh.positions[i + 2] - cz) * sz;
  }
  return { positions, normals: mesh.normals, uvs: mesh.uvs, indices: mesh.indices, scale: [sx, sy, sz] };
}

/**
 * Fit a silhouette without leaving the dimension spec.
 * The search may move each axis by at most `slack` (default 2%) from the spec size.
 */
export function fitConstrained(mesh, spec, masks, cameras, opt = {}) {
  const slack = opt.slack ?? 0.02;
  const width = opt.width ?? 48;
  const height = opt.height ?? 48;
  const samples = opt.samples ?? 3;
  const seated = scaleToSpec(mesh, spec);
  let best = { score: -1, scale: [1, 1, 1], mesh: seated };
  for (let ix = 0; ix < samples; ix++) {
    for (let iy = 0; iy < samples; iy++) {
      for (let iz = 0; iz < samples; iz++) {
        const sx = 1 - slack + (2 * slack) * ix / (samples - 1);
        const sy = 1 - slack + (2 * slack) * iy / (samples - 1);
        const sz = 1 - slack + (2 * slack) * iz / (samples - 1);
        const candidate = scaleMesh(seated, sx, sy, sz);
        const size = extentsOf(candidate).size;
        if (size[0] > spec.size.width * (1 + slack + 1e-6)) continue;
        if (size[1] > spec.size.height * (1 + slack + 1e-6)) continue;
        if (size[2] > spec.size.length * (1 + slack + 1e-6)) continue;
        const score = scoreScale(candidate, masks, cameras, width, height);
        if (score > best.score) best = { score, scale: [sx, sy, sz], mesh: candidate };
      }
    }
  }
  return best;
}

/** Grid search over independent X, Y, Z scales. Returns the scale with the best mean IoU. */
export function fitAxisScale(mesh, masks, cameras, opt = {}) {
  const width = opt.width ?? 64;
  const height = opt.height ?? 64;
  const samples = opt.samples ?? 5;
  const min = opt.min ?? 0.5;
  const max = opt.max ?? 2.5;
  let best = { score: -1, scale: [1, 1, 1] };
  for (let ix = 0; ix < samples; ix++) {
    for (let iy = 0; iy < samples; iy++) {
      for (let iz = 0; iz < samples; iz++) {
        const sx = min + (max - min) * ix / (samples - 1);
        const sy = min + (max - min) * iy / (samples - 1);
        const sz = min + (max - min) * iz / (samples - 1);
        const score = scoreScale(scaleMesh(mesh, sx, sy, sz), masks, cameras, width, height);
        if (score > best.score) best = { score, scale: [sx, sy, sz] };
      }
    }
  }
  return { ...best, mesh: scaleMesh(mesh, best.scale[0], best.scale[1], best.scale[2]) };
}
