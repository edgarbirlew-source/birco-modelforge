/* Calibrated cameras for reference views.
   The object faces +Z (Lifeucate town: front is +Z, left is +X, Y up).
   The camera stands outside and looks at the origin.
   Azimuth 0 is the front, 45 is the front-left three-quarter, 90 is the left side, 180 is the back.
   Elevation lifts the camera. Views are orthographic so a silhouette can be measured in metres. */

export const VIEW_ORDER = ['front', 'threeQuarter', 'side', 'back'];

export const VIEW_POSES = {
  front: { azimuth: 0, elevation: 0 },
  threeQuarter: { azimuth: 45, elevation: 15 },
  side: { azimuth: 90, elevation: 0 },
  back: { azimuth: 180, elevation: 0 },
};

const rad = (d) => d * Math.PI / 180;

export function viewCamera(name, opt = {}) {
  const pose = VIEW_POSES[name];
  if (!pose) throw new Error('unknown view ' + name);
  const azimuth = opt.azimuth ?? pose.azimuth;
  const elevation = opt.elevation ?? pose.elevation;
  const distance = opt.distance ?? 10;
  const halfExtent = opt.halfExtent ?? 8;
  const target = opt.target || [0, 0, 0];
  const az = rad(azimuth);
  const el = rad(elevation);
  const eye = [
    target[0] + Math.sin(az) * Math.cos(el) * distance,
    target[1] + Math.sin(el) * distance,
    target[2] + Math.cos(az) * Math.cos(el) * distance,
  ];
  const fx = target[0] - eye[0], fy = target[1] - eye[1], fz = target[2] - eye[2];
  const len = Math.hypot(fx, fy, fz) || 1;
  const forward = [fx / len, fy / len, fz / len];
  let right = [forward[1] * 0 - forward[2] * 1, forward[2] * 0 - forward[0] * 0, forward[0] * 1 - forward[1] * 0];
  let rl = Math.hypot(right[0], right[1], right[2]);
  if (rl < 1e-8) right = [1, 0, 0];
  else right = right.map((v) => v / rl);
  const up = [
    right[1] * forward[2] - right[2] * forward[1],
    right[2] * forward[0] - right[0] * forward[2],
    right[0] * forward[1] - right[1] * forward[0],
  ];
  return { name, azimuth, elevation, distance, halfExtent, target, orthographic: true, eye, forward, right, up };
}

export function calibrateViews(overrides = {}) {
  const views = {};
  for (const name of VIEW_ORDER) views[name] = viewCamera(name, overrides[name] || overrides.all || {});
  return views;
}

/** Camera-plane coordinates. x is right, y is up, depth grows toward the scene. */
export function projectPoint(camera, x, y, z) {
  const rx = x - camera.eye[0], ry = y - camera.eye[1], rz = z - camera.eye[2];
  const dot = (a) => rx * a[0] + ry * a[1] + rz * a[2];
  return { x: dot(camera.right), y: dot(camera.up), depth: dot(camera.forward) };
}

export function frameCameraToMesh(camera, positions, margin = 0.02) {
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (let i = 0; i < positions.length; i += 3) {
    const p = projectPoint(camera, positions[i], positions[i + 1], positions[i + 2]);
    if (p.x < minX) minX = p.x;
    if (p.x > maxX) maxX = p.x;
    if (p.y < minY) minY = p.y;
    if (p.y > maxY) maxY = p.y;
  }
  const dx = (maxX - minX) * margin, dy = (maxY - minY) * margin;
  camera.frame = { minX: minX - dx, maxX: maxX + dx, minY: minY - dy, maxY: maxY + dy };
  return camera;
}

export function toPixel(camera, plane, width, height) {
  if (camera.frame) {
    const { minX, maxX, minY, maxY } = camera.frame;
    return {
      x: (plane.x - minX) / (maxX - minX) * width,
      y: (maxY - plane.y) / (maxY - minY) * height,
      depth: plane.depth,
    };
  }
  const nx = plane.x / camera.halfExtent;
  const ny = plane.y / camera.halfExtent;
  return {
    x: (nx * 0.5 + 0.5) * width,
    y: (0.5 - ny * 0.5) * height,
    depth: plane.depth,
  };
}
