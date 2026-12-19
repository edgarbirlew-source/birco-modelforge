/* Project painted reference views onto a mesh and bake one atlas.
   A texel is colored by every camera that faces it and is not occluded.
   The same bake is the LOD transfer: run it on the far mesh with the same views. */
import { projectPoint, toPixel } from './camera.mjs';
import { rasterMesh } from './raster.mjs';

function bary(px, py, ax, ay, bx, by, cx, cy) {
  const den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy);
  if (Math.abs(den) < 1e-8) return null;
  const w0 = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) / den;
  const w1 = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) / den;
  return [w0, w1, 1 - w0 - w1];
}

function sample(image, x, y) {
  const ix = Math.max(0, Math.min(image.width - 1, Math.round(x)));
  const iy = Math.max(0, Math.min(image.height - 1, Math.round(y)));
  const i = (iy * image.width + ix) * 4;
  return [image.rgba[i], image.rgba[i + 1], image.rgba[i + 2], image.rgba[i + 3]];
}

function nearBg(rgb, bg, tol) {
  if (!bg) return false;
  return Math.abs(rgb[0] - bg[0]) <= tol && Math.abs(rgb[1] - bg[1]) <= tol && Math.abs(rgb[2] - bg[2]) <= tol;
}

function viewWeight(camera, nx, ny, nz) {
  const facing = -(nx * camera.forward[0] + ny * camera.forward[1] + nz * camera.forward[2]);
  return facing > 0.2 ? facing : 0;
}

/** Bake view colors into an RGB atlas. UV (0,0) is the top-left, matching the town atlas. */
export function bakeProjection(mesh, views, cameras, opt = {}) {
  const size = opt.size ?? 64;
  const bias = opt.depthBias ?? 0.05;
  const tol = opt.backgroundTolerance ?? 8;
  const rgb = opt.rgb || Buffer.alloc(size * size * 3, 0);
  const covered = new Uint8Array(size * size);
  const zbuf = {};
  for (const name of Object.keys(views)) {
    if (!cameras[name]) continue;
    zbuf[name] = rasterMesh(mesh, cameras[name], views[name].width, views[name].height).depth;
  }
  const pos = mesh.positions, nrm = mesh.normals, uv = mesh.uvs, idx = mesh.indices;
  for (let t = 0; t < idx.length; t += 3) {
    const verts = [idx[t], idx[t + 1], idx[t + 2]];
    const p = verts.map((v) => [pos[v * 3], pos[v * 3 + 1], pos[v * 3 + 2]]);
    const n = verts.map((v) => [nrm[v * 3], nrm[v * 3 + 1], nrm[v * 3 + 2]]);
    const q = verts.map((v) => [uv[v * 2] * size, uv[v * 2 + 1] * size]);
    const minX = Math.max(0, Math.floor(Math.min(q[0][0], q[1][0], q[2][0])));
    const maxX = Math.min(size - 1, Math.ceil(Math.max(q[0][0], q[1][0], q[2][0])));
    const minY = Math.max(0, Math.floor(Math.min(q[0][1], q[1][1], q[2][1])));
    const maxY = Math.min(size - 1, Math.ceil(Math.max(q[0][1], q[1][1], q[2][1])));
    for (let y = minY; y <= maxY; y++) {
      for (let x = minX; x <= maxX; x++) {
        const w = bary(x + 0.5, y + 0.5, q[0][0], q[0][1], q[1][0], q[1][1], q[2][0], q[2][1]);
        if (!w || w[0] < -1e-3 || w[1] < -1e-3 || w[2] < -1e-3) continue;
        const world = [0, 0, 0], normal = [0, 0, 0];
        for (let k = 0; k < 3; k++) {
          world[0] += w[k] * p[k][0]; world[1] += w[k] * p[k][1]; world[2] += w[k] * p[k][2];
          normal[0] += w[k] * n[k][0]; normal[1] += w[k] * n[k][1]; normal[2] += w[k] * n[k][2];
        }
        const nl = Math.hypot(...normal) || 1;
        normal[0] /= nl; normal[1] /= nl; normal[2] /= nl;
        let acc = [0, 0, 0], weight = 0;
        for (const name of Object.keys(views)) {
          const camera = cameras[name];
          const image = views[name];
          if (!camera) continue;
          const face = viewWeight(camera, ...normal);
          if (!face) continue;
          const plane = projectPoint(camera, ...world);
          const pix = toPixel(camera, plane, image.width, image.height);
          if (pix.x < 0 || pix.y < 0 || pix.x >= image.width || pix.y >= image.height) continue;
          const di = Math.floor(pix.y) * image.width + Math.floor(pix.x);
          const occ = zbuf[name][di];
          if (!Number.isFinite(occ) || plane.depth > occ + bias) continue;
          const col = sample(image, pix.x, pix.y);
          if (nearBg(col, image.background, tol)) continue;
          acc[0] += col[0] * face; acc[1] += col[1] * face; acc[2] += col[2] * face;
          weight += face;
        }
        if (weight <= 0) continue;
        const o = (y * size + x) * 3;
        rgb[o] = Math.round(acc[0] / weight);
        rgb[o + 1] = Math.round(acc[1] / weight);
        rgb[o + 2] = Math.round(acc[2] / weight);
        covered[y * size + x] = 1;
      }
    }
  }
  return { rgb, covered, size };
}

/** Re-bake the far mesh from the same views. That is the LOD color transfer. */
export function transferLod(farMesh, views, cameras, opt = {}) {
  return bakeProjection(farMesh, views, cameras, opt);
}
