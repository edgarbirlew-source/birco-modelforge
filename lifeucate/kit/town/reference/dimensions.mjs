/* Dimension specs for reference-view fitting.
   Metres, Y up, +Z forward, origin on the ground at the centre of the footprint.
   Width is X, length is Z, height is Y. A part position is the centre of that part.
   Wheel-like parts may give `diameter` instead of width, height and length.
   Parts with overhang (awnings, cupcakes) may extend past the overall box. */
import { viewCamera, frameCameraToMesh } from './camera.mjs';
import { VIEW_ORDER } from './camera.mjs';

export function loadDimensionSpec(data) {
  if (!data || data.units !== 'm') throw new Error('dimension spec units must be m');
  if (data.up !== 'Y' || data.forward !== '+Z') throw new Error('dimension spec axes must be Y up and +Z forward');
  if (data.origin !== 'ground-center') throw new Error('dimension spec origin must be ground-center');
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
  const part = spec.parts.find((p) => p.id === id);
  if (!part) throw new Error('no dimension part ' + id);
  const [x, y, z] = part.position;
  const { length, width, height } = part.size;
  return {
    id,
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

export function specPoints(spec) {
  const { length: L, width: W, height: H } = spec.size;
  const pts = [];
  for (const x of [-W / 2, W / 2]) {
    for (const y of [0, H]) {
      for (const z of [-L / 2, L / 2]) pts.push(x, y, z);
    }
  }
  for (const part of spec.parts) {
    const box = partBox(spec, part.id);
    pts.push(...box.min, ...box.max);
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
  return cameras;
}
