/* Dimension specs for reference-view fitting.
   Metres, Y up, +Z forward, origin on the ground at the centre of the footprint.
   Width is X, length is Z, height is Y. A part position is the centre of that part.
   Wheel-like parts may give `diameter` instead of width, height and length.
   Parts with overhang (awnings, cupcakes) may extend past the overall box. */
import { viewCamera, frameCameraToMesh } from './camera.mjs';
import { VIEW_ORDER } from './camera.mjs';

export function loadDimensionSpec(data) {
  if (!data || data.units !== 'm') throw new Error('dimension spec units must be m');
  const axes = data.axes || '';
  const modern = data.schema === 'modelforge-dims/1' || !!data.overall || !!data.bounding_box_xyz_m;
  if (!modern) {
    if (data.up !== 'Y' || data.forward !== '+Z') throw new Error('dimension spec axes must be Y up and +Z forward');
    if (data.origin !== 'ground-center') throw new Error('dimension spec origin must be ground-center');
  } else if (!/Y-up/i.test(axes) || !/\+Z/.test(axes) || !/\+X/.test(axes)) {
    throw new Error('dimension spec axes must be Y-up, +Z front, +X left');
  }
  if (modern) return fromSheetSpec(data);
  const { length, width, height } = data.size || {};
  if (!(length > 0 && width > 0 && height > 0)) throw new Error('dimension spec size needs length, width and height');
  const parts = (data.parts || []).map(normalizePart);
  return {
    id: data.id,
    provisional: data.provisional === true,
    units: 'm',
    up: 'Y',
    forward: '+Z',
    origin: 'ground-center',
    size: { length, width, height },
    parts,
    boundingBox: [width, height, length],
  };
}

function fromSheetSpec(data) {
  const box = data.bounding_box_xyz_m;
  const o = data.overall || {};
  const width = o.footprint_x || o.width || box[0];
  const length = o.footprint_z || o.length || box[2];
  const height = o.height_to_cupcake_top_y || o.height || box[1];
  const parts = (data.parts || []).map((p) => {
    const size = {
      width: p.size_xyz?.[0] || 0,
      height: p.size_xyz?.[1] || 0,
      length: p.size_xyz?.[2] || 0,
    };
    const position = (p.center_xyz || [0, 0, 0]).map((v) => (v == null ? null : v));
    return {
      id: String(p.name).toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''),
      name: p.name,
      kind: p.kind,
      position,
      size,
      bounds: p.bounds,
      pitch: p.pitch || 0,
      overhang: p.kind === 'awning' || p.kind === 'sign' || p.kind === 'prop' || p.kind === 'slab',
      mirrored_x: p.mirrored_x === true,
    };
  });
  return {
    id: data.id,
    provisional: false,
    units: 'm',
    up: 'Y',
    forward: '+Z',
    origin: 'ground-center',
    size: { length, width, height },
    parapet: o.height_to_parapet_top_y || height,
    parts,
    boundingBox: box,
    disagreements: data.view_disagreements || [],
    sheet: data.source?.sheet_size_px
      ? { width: data.source.sheet_size_px[0], height: data.source.sheet_size_px[1] }
      : null,
    scale: data.scale_px_per_m || null,
    viewExtents: data.view_px_extents || null,
  };
}

function normalizePart(part) {
  if (!part.id) throw new Error('dimension part needs an id');
  const size = Object.assign({}, part.size || {});
  if (size.diameter != null) {
    if (size.width == null) size.width = size.diameter;
    if (size.height == null) size.height = size.diameter;
    if (size.length == null) size.length = size.diameter;
  }
  size.length = size.length || 0;
  size.width = size.width || 0;
  size.height = size.height || 0;
  const position = part.position || [0, 0, 0];
  if (position.length !== 3) throw new Error('part position ' + part.id);
  return {
    id: part.id,
    position,
    size,
    pitch: part.pitch || 0,
    overhang: part.overhang === true,
  };
}

export function partBox(spec, id) {
  const part = spec.parts.find((p) => p.id === id || p.name === id);
  if (!part) throw new Error('no dimension part ' + id);
  const bounds = part.bounds;
  if (bounds && (bounds.x || bounds.y || bounds.z)) {
    const cx = part.position[0], cy = part.position[1], cz = part.position[2];
    const min = [
      bounds.x ? bounds.x[0] : (cx || 0) - part.size.width / 2,
      bounds.y ? bounds.y[0] : (cy || 0) - part.size.height / 2,
      bounds.z ? bounds.z[0] : (cz || 0) - part.size.length / 2,
    ];
    const max = [
      bounds.x ? bounds.x[1] : (cx || 0) + part.size.width / 2,
      bounds.y ? bounds.y[1] : (cy || 0) + part.size.height / 2,
      bounds.z ? bounds.z[1] : (cz || 0) + part.size.length / 2,
    ];
    return { id: part.id, center: part.position, size: part.size, pitch: part.pitch, min, max };
  }
  const [x, y, z] = part.position.map((v) => v || 0);
  const { length, width, height } = part.size;
  return {
    id: part.id,
    center: [x, y, z],
    size: part.size,
    pitch: part.pitch,
    min: [x - width / 2, y - height / 2, z - length / 2],
    max: [x + width / 2, y + height / 2, z + length / 2],
  };
}

/** Roof rise from a part named roof, or from the first part that has a pitch. */
export function roofRise(spec) {
  const roof = spec.parts.find((p) => p.id === 'roof') || spec.parts.find((p) => p.pitch);
  if (!roof || !roof.pitch) return 0;
  return Math.tan(roof.pitch * Math.PI / 180) * spec.size.length / 2;
}

/** Fill axes a sheet could not see. Front-only parts sit on the facade; the awning projects 0.55 m. */
export function resolvedBounds(spec, part) {
  const { length: L, width: W, height: H } = spec.size;
  const b = part.bounds || {};
  const cx = part.position[0], cy = part.position[1], cz = part.position[2];
  const x = b.x || (cx == null ? [-W / 2, W / 2] : [cx - part.size.width / 2, cx + part.size.width / 2]);
  const y = b.y || (cy == null ? [0, H] : [cy - part.size.height / 2, cy + part.size.height / 2]);
  let z = b.z;
  if (!z) {
    const front = L / 2;
    const stick = part.kind === 'awning' ? 0.12 : 0.02;
    z = [front - 0.04, front + stick];
  }
  if (!b.x && part.id && part.id.includes('side-awning')) {
    return { min: [W / 2, y[0], z[0]], max: [W / 2 + 0.12, y[1], z[1]] };
  }
  return { min: [x[0], y[0], z[0]], max: [x[1], y[1], z[1]] };
}

export function specPoints(spec) {
  const { length: L, width: W, height: H } = spec.size;
  const pts = [];
  for (const x of [-W / 2, W / 2]) {
    for (const y of [0, H]) {
      for (const z of [-L / 2, L / 2]) pts.push(x, y, z);
    }
  }
  for (const part of spec.parts) {
    const b = part.bounds;
    if (!b) continue;
    const xs = b.x || [-W / 2, W / 2];
    const ys = b.y || [0, H];
    const zs = b.z || [-L / 2, L / 2];
    pts.push(xs[0], ys[0], zs[0], xs[1], ys[1], zs[1]);
  }
  return pts;
}

/** Orthographic cameras framed to the dimension box, including overhanging parts. */
export function camerasForSpec(spec) {
  const { length: L, width: W, height: H } = spec.size;
  const target = [0, H / 2, 0];
  const distance = Math.max(L, W, H) * 4;
  const pad = 1.08;
  const half = {
    front: Math.max(W, H) / 2 * pad,
    back: Math.max(W, H) / 2 * pad,
    side: Math.max(L, H) / 2 * pad,
    threeQuarter: Math.max(Math.hypot(L, W), H) / 2 * pad,
  };
  const cameras = {};
  for (const name of VIEW_ORDER) {
    cameras[name] = viewCamera(name, { halfExtent: half[name], target, distance });
    frameCameraToMesh(cameras[name], specPoints(spec), 0.04);
  }
  if (spec.sheet && spec.scale && spec.viewExtents) {
    const pw = spec.sheet.width / 4;
    const ph = spec.sheet.height;
    const panel = { front: 0, side: 2, back: 3 };
    for (const name of ['front', 'side', 'back']) {
      const e = spec.viewExtents[name];
      const s = spec.scale[name];
      if (!e || !(s > 0)) continue;
      const cx = e.cx - panel[name] * pw;
      // projectPoint's plane axes are relative to the eye, not the world origin.
      const eyeY = cameras[name].eye[1];
      cameras[name].frame = {
        minX: -cx / s,
        maxX: (pw - cx) / s,
        minY: (e.gy - ph) / s - eyeY,
        maxY: e.gy / s - eyeY,
      };
    }
  }
  return cameras;
}
