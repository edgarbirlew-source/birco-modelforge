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
