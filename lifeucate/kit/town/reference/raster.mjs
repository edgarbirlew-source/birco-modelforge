/* Software rasterizer for orthographic reference cameras. No GPU. */
import { projectPoint, toPixel } from './camera.mjs';

function bary(px, py, ax, ay, bx, by, cx, cy) {
  const den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy);
  if (Math.abs(den) < 1e-8) return null;
  const w0 = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) / den;
  const w1 = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) / den;
  const w2 = 1 - w0 - w1;
  return [w0, w1, w2];
}

function facingCamera(camera, ax, ay, az, bx, by, bz, cx, cy, cz) {
  const e1 = [bx - ax, by - ay, bz - az];
  const e2 = [cx - ax, cy - ay, cz - az];
  const n = [
    e1[1] * e2[2] - e1[2] * e2[1],
    e1[2] * e2[0] - e1[0] * e2[2],
    e1[0] * e2[1] - e1[1] * e2[0],
  ];
  return n[0] * camera.forward[0] + n[1] * camera.forward[1] + n[2] * camera.forward[2] < 0;
}

/** Nearest-depth buffer and a 0/1 occupancy mask. */
export function rasterMesh(mesh, camera, width, height) {
  const depth = new Float32Array(width * height);
  depth.fill(Infinity);
  const mask = new Uint8Array(width * height);
  const pos = mesh.positions;
  const idx = mesh.indices;
  for (let t = 0; t < idx.length; t += 3) {
    const ia = idx[t] * 3, ib = idx[t + 1] * 3, ic = idx[t + 2] * 3;
    const A = [pos[ia], pos[ia + 1], pos[ia + 2]];
    const B = [pos[ib], pos[ib + 1], pos[ib + 2]];
    const C = [pos[ic], pos[ic + 1], pos[ic + 2]];
    if (!facingCamera(camera, ...A, ...B, ...C)) continue;
    const pa = toPixel(camera, projectPoint(camera, ...A), width, height);
    const pb = toPixel(camera, projectPoint(camera, ...B), width, height);
    const pc = toPixel(camera, projectPoint(camera, ...C), width, height);
    const minX = Math.max(0, Math.floor(Math.min(pa.x, pb.x, pc.x)));
    const maxX = Math.min(width - 1, Math.ceil(Math.max(pa.x, pb.x, pc.x)));
    const minY = Math.max(0, Math.floor(Math.min(pa.y, pb.y, pc.y)));
    const maxY = Math.min(height - 1, Math.ceil(Math.max(pa.y, pb.y, pc.y)));
    for (let y = minY; y <= maxY; y++) {
      for (let x = minX; x <= maxX; x++) {
        const w = bary(x + 0.5, y + 0.5, pa.x, pa.y, pb.x, pb.y, pc.x, pc.y);
        if (!w || w[0] < -1e-4 || w[1] < -1e-4 || w[2] < -1e-4) continue;
        const z = w[0] * pa.depth + w[1] * pb.depth + w[2] * pc.depth;
        const p = y * width + x;
        if (z < depth[p]) { depth[p] = z; mask[p] = 1; }
      }
    }
  }
  return { depth, mask, width, height };
}

export function iou(a, b) {
  let inter = 0, union = 0;
  for (let i = 0; i < a.length; i++) {
    const x = a[i] ? 1 : 0, y = b[i] ? 1 : 0;
    inter += x & y;
    union += x | y;
  }
  return union === 0 ? 1 : inter / union;
}
