// ModelForge parametric component: F-350 driver-side front fender (fender_FL).
// One source of truth for the quad cage. Used by ModelForge Studio (browser preview)
// and by worker/build_fender.py (Blender Catmull-Clark master) via geometry/export_cage.mjs.
//
// Frames
//   Blueprint frame (input params): yff = metres back from front bumper face,
//     z = metres above ground, x = metres out from vehicle centre (magnitude).
//   Game frame (output, birco GLB contract): metres, Y up, nose toward -Z,
//     truck's right = +X, origin on the ground midway between the axles.
//     Driver side (left-hand-drive US truck) = -X.
//
// Provenance: every default below comes from car-game branch vehicle-assets-f350,
// assets/vehicles/f350/param/blueprint_f350.json. That blueprint was read off an
// AI-rendered reference sheet scaled to a RECALLED Ford overall length. None of these
// numbers is owner-measured or manufacturer-verified. Status is carried per parameter.

export const COMPONENT = {
  id: 'f350.fender_FL',
  name: 'Front fender, driver side',
  asset: 'f350',
  class: 'base',
  schema: 'birco-component/1',
};

const BP = 'blueprint_f350.json (AI sheet + recalled Ford figures)';
export const PARAMS = {
  y_front:      { v: 0.15,  min: 0.05, max: 0.40, unit: 'm', label: 'Front edge (yff)', src: BP + ' body.fender_front_yff', status: 'derived_from_ai_image' },
  y_rear:       { v: 1.68,  min: 1.50, max: 1.90, unit: 'm', label: 'Rear edge / door seam (yff)', src: BP + ' body.cab_front_yff 1.66 + 0.02 gap', status: 'derived_from_ai_image' },
  axle_y:       { v: 0.96,  min: 0.80, max: 1.10, unit: 'm', label: 'Front axle (yff)', src: BP + ' wheels.front_axle_yff', status: 'derived_from_ai_image' },
  axle_z:       { v: 0.505, min: 0.40, max: 0.65, unit: 'm', label: 'Axle height', src: BP + ' wheels.axle_z', status: 'derived_from_ai_image' },
  arch_r:       { v: 0.60,  min: 0.45, max: 0.75, unit: 'm', label: 'Wheel-arch radius', src: BP + ' body.front_arch_r', status: 'derived_from_ai_image' },
  bottom_z:     { v: 0.86,  min: 0.70, max: 1.00, unit: 'm', label: 'Fender bottom ahead of wheel', src: BP + ' body.fender_front_bottom_z', status: 'derived_from_ai_image' },
  rocker_z:     { v: 0.69,  min: 0.55, max: 0.90, unit: 'm', label: 'Rear lower corner (rocker)', src: BP + ' body.rocker_z', status: 'derived_from_ai_image' },
  top_front_z:  { v: 1.58,  min: 1.40, max: 1.75, unit: 'm', label: 'Fender top at front', src: BP + ' body.fender_top_front_z', status: 'derived_from_ai_image' },
  cowl_z:       { v: 1.73,  min: 1.55, max: 1.90, unit: 'm', label: 'Fender top at cowl', src: BP + ' body.cowl_z', status: 'derived_from_ai_image' },
  half_w:       { v: 1.00,  min: 0.90, max: 1.15, unit: 'm', label: 'Body half width (shoulder)', src: BP + ' body.half_w (Ford ~96 in over REAR fenders, recalled)', status: 'estimate' },
  hood_half_w:  { v: 0.925, min: 0.80, max: 1.00, unit: 'm', label: 'Hood seam half width', src: BP + ' hood.half_w 0.93', status: 'derived_from_ai_image' },
  nose_taper:   { v: 0.05,  min: 0.00, max: 0.12, unit: '',  label: 'Plan taper at nose (fraction)', src: 'build_f350.py plan taper 0.95..1.0', status: 'modeler_choice' },
  tumble_under: { v: 0.022, min: 0.00, max: 0.06, unit: 'm', label: 'Side tuck-under at bottom', src: 'modeler choice, not measured', status: 'modeler_choice' },
  crown:        { v: 0.010, min: 0.00, max: 0.03, unit: 'm', label: 'Top surface crown', src: 'modeler choice, not measured', status: 'modeler_choice' },
  arch_comp:    { v: 0.0123,  min: 0.00, max: 0.03, unit: 'm', label: 'Arch subdivision compensation', src: 'auto-fit: Catmull-Clark pulls the lip inside the cage (apprentice rule MF-R001)', status: 'modeler_choice' },
  lip_depth:    { v: 0.040, min: 0.01, max: 0.08, unit: 'm', label: 'Arch/bottom return flange', src: 'typical sheet-metal return, not measured', status: 'modeler_choice' },
};

export const STATUS_LABEL = {
  owner_measured: 'Owner measured',
  manufacturer: 'Manufacturer drawing',
  derived_from_ai_image: 'Derived from AI render (NOT verified)',
  estimate: 'Recalled estimate (NOT verified)',
  modeler_choice: 'Modeler choice (no reference)',
  unknown: 'Unknown',
};

export function defaults() {
  const o = {};
  for (const k in PARAMS) o[k] = PARAMS[k].v;
  return o;
}

// Game-frame conversion. Origin midway between axles: blueprint rear axle 5.47.
export const AXLE_MID_YFF = (0.96 + 5.47) / 2;
export const toGame = (x, yff, z, side = -1) => [side * x, z, yff - AXLE_MID_YFF];

const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;

// Row layout across the section (v index), from hood seam outward and down.
export const ROWS = ['hood_flange', 'hood_seam', 'top', 'shoulder', 'upper_side', 'side_1', 'side_2', 'side_3', 'lower_side', 'lip', 'return_flange'];
export const CREASE_ROWS = [1, 3, 9];      // hood-seam fold, shoulder line, wheel-lip fold
export const LIP_ROW = 9;

// Arch ends: the circle meets the fender bottom ahead of the wheel and the rocker line behind it.
export function archSpan(p) {
  const r2 = p.arch_r * p.arch_r;
  const df = p.bottom_z - p.axle_z, dr = p.rocker_z - p.axle_z;
  return [p.axle_y - Math.sqrt(Math.max(r2 - df * df, 0)), p.axle_y + Math.sqrt(Math.max(r2 - dr * dr, 0))];
}
export const ARCH_END_STATIONS = [2, 8];   // station indices of the arch ends (kept as sharp corners)
export const cornerVerts = () => ARCH_END_STATIONS.flatMap((i) => [[i, LIP_ROW], [i, LIP_ROW + 1]]);

export function stations(p) {
  const [a0, a1] = archSpan(p);
  const st = [p.y_front, lerp(p.y_front, a0, 0.5), a0];
  const thF = Math.atan2(p.bottom_z - p.axle_z, a0 - p.axle_y);  // angle at front arch end (near pi)
  const thR = Math.atan2(p.rocker_z - p.axle_z, a1 - p.axle_y);  // angle at rear arch end
  const n = 6;
  for (let k = 1; k < n; k++) {
    const th = thF + (thR - thF) * (k / n);
    st.push(p.axle_y + p.arch_r * Math.cos(th));
  }
  st.push(a1, lerp(a1, p.y_rear, 0.5), p.y_rear);
  return st;
}

export function lowerZ(p, y) {
  const [a0, a1] = archSpan(p);
  if (y <= a0) return p.bottom_z;
  if (y >= a1) return p.rocker_z;
  const d = y - p.axle_y;
  return p.axle_z + Math.sqrt(Math.max(p.arch_r * p.arch_r - d * d, 0));
}
export const topZ = (p, y) => lerp(p.top_front_z, p.cowl_z, clamp((y - p.y_front) / (p.y_rear - 0.02 - p.y_front), 0, 1));
const shoulderX = (p, y) => {
  const t = clamp((y - p.y_front) / 0.35, 0, 1);
  return p.half_w * (1 - p.nose_taper * (1 - Math.pow(t, 0.6)));
};

// Cage in blueprint frame: grid[i][j] = [x, yff, z]
export function cageBlueprint(p) {
  const ys = stations(p);
  const [a0, a1] = archSpan(p);
  return ys.map((y) => {
    const zt = topZ(p, y), xs = shoulderX(p, y);
    let zl = lowerZ(p, y);
    const hw = Math.min(p.hood_half_w, xs - 0.04);
    const zSideTop = zt - 0.12;
    const side = (t) => [xs - p.tumble_under * t * t, lerp(zSideTop, zl, t)];
    const inArch = y > a0 + 1e-6 && y < a1 - 1e-6;
    if (inArch && p.arch_comp) {           // push arch cage rows outward so the LIMIT surface lands on arch_r
      const d = y - p.axle_y, rr = p.arch_r + p.arch_comp;
      zl = p.axle_z + Math.sqrt(Math.max(rr * rr - d * d, 0));
    }
    // return flange: inward (toward centre) for the arch and the bottom edge
    const rf = inArch ? [xs - p.tumble_under - p.lip_depth, zl + 0.006] : [xs - p.tumble_under - p.lip_depth, zl];
    const rows = [
      [hw - 0.01, zt - 0.03],
      [hw, zt],
      [lerp(hw, xs, 0.5), zt + p.crown],
      [xs - 0.012, zt - 0.025],
      [xs, zSideTop],
      side(0.25), side(0.5), side(0.75),
      side(0.93),
      [xs - p.tumble_under, zl],
      rf,
    ];
    return rows.map(([x, z]) => [x, y, z]);
  });
}

export function cageGame(p, side = -1) {
  return cageBlueprint(p).map((col) => col.map(([x, y, z]) => toGame(x, y, z, side)));
}

// ---- Catmull-Clark on a structured quad grid with boundary + crease rules -------------
// grid[i][j] (i = u station, j = v row). Boundaries (i=0, i=n-1, j=0, j=m-1) and creased
// rows follow the cubic B-spline curve rule; corners and crease/boundary crossings stay fixed.
// On a structured grid this matches Catmull-Clark (Blender Subdivision Surface with
// "Keep Corners" boundary handling and full-weight edge creases). Preview geometry only:
// the master is built by Blender (worker/build_fender.py) from the same cage.
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const sc = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
const avg = (...ps) => sc(ps.reduce(add), 1 / ps.length);

export function subdivideOnce(G, creaseRows, corners = []) {
  const n = G.length, m = G[0].length;
  const N = 2 * n - 1, M = 2 * m - 1;
  const cr = new Set(creaseRows);
  const cn = new Set(corners.map(([i, j]) => i + ',' + j));
  const rowSharp = (j) => j === 0 || j === m - 1 || cr.has(j);
  const colSharp = (i) => i === 0 || i === n - 1;
  const Q = Array.from({ length: N }, () => new Array(M));
  const F = (i, j) => avg(G[i][j], G[i + 1][j], G[i][j + 1], G[i + 1][j + 1]);
  for (let i = 0; i < n - 1; i++) for (let j = 0; j < m - 1; j++) Q[2 * i + 1][2 * j + 1] = F(i, j);
  // edges along u (constant j)
  for (let i = 0; i < n - 1; i++) for (let j = 0; j < m; j++) {
    const mid = avg(G[i][j], G[i + 1][j]);
    Q[2 * i + 1][2 * j] = rowSharp(j) ? mid : avg(G[i][j], G[i + 1][j], Q[2 * i + 1][2 * j - 1], Q[2 * i + 1][2 * j + 1]);
  }
  // edges along v (constant i)
  for (let i = 0; i < n; i++) for (let j = 0; j < m - 1; j++) {
    const mid = avg(G[i][j], G[i][j + 1]);
    Q[2 * i][2 * j + 1] = colSharp(i) ? mid : avg(G[i][j], G[i][j + 1], Q[2 * i - 1][2 * j + 1], Q[2 * i + 1][2 * j + 1]);
  }
  // vertices
  for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) {
    const P = G[i][j], rs = rowSharp(j), cs = colSharp(i);
    if ((rs && cs) || cn.has(i + ',' + j)) { Q[2 * i][2 * j] = P.slice(); continue; }
    if (rs) { Q[2 * i][2 * j] = sc(add(add(G[i - 1][j], G[i + 1][j]), sc(P, 6)), 1 / 8); continue; }
    if (cs) { Q[2 * i][2 * j] = sc(add(add(G[i][j - 1], G[i][j + 1]), sc(P, 6)), 1 / 8); continue; }
    const Fa = avg(Q[2 * i - 1][2 * j - 1], Q[2 * i + 1][2 * j - 1], Q[2 * i - 1][2 * j + 1], Q[2 * i + 1][2 * j + 1]);
    const Ra = avg(avg(P, G[i - 1][j]), avg(P, G[i + 1][j]), avg(P, G[i][j - 1]), avg(P, G[i][j + 1]));
    Q[2 * i][2 * j] = sc(add(add(Fa, sc(Ra, 2)), P), 1 / 4);
  }
  return { grid: Q, creaseRows: [...cr].map((j) => 2 * j), corners: corners.map(([i, j]) => [2 * i, 2 * j]) };
}

export function subdivide(G, level, creaseRows = CREASE_ROWS, corners = cornerVerts()) {
  let g = G, c = creaseRows, k2 = corners;
  for (let k = 0; k < level; k++) ({ grid: g, creaseRows: c, corners: k2 } = subdivideOnce(g, c, k2));
  return { grid: g, creaseRows: c, corners: k2, lipRow: LIP_ROW * 2 ** level };
}

// Fit arch_comp so the subdivided lip matches arch_r at the export level (deterministic, 4 iterations).
export function fitArchCompensation(p, level = 2, side = -1) {
  const q = { ...p, arch_comp: 0 };
  for (let k = 0; k < 4; k++) {
    const m = measure(q, subdivide(cageGame(q, side), level), side);
    const top = m.landmarks.find((l) => l.name.startsWith('arch top'));
    q.arch_comp = clamp(q.arch_comp - top.delta, 0, 0.03);
  }
  return Math.round(q.arch_comp * 10000) / 10000;
}

// Apply per-vertex cage offsets {"i,j": [dx,dy,dz]} (game frame).
export function applyOffsets(G, offsets = {}) {
  return G.map((col, i) => col.map((P, j) => {
    const d = offsets[i + ',' + j];
    return d ? [P[0] + d[0], P[1] + d[1], P[2] + d[2]] : P.slice();
  }));
}

// Flat arrays for a renderer. Two-sided panel; faces wound so normals point outward on the driver side.
export function gridToMesh(G) {
  const n = G.length, m = G[0].length;
  const pos = new Float32Array(n * m * 3), uv = new Float32Array(n * m * 2), idx = [];
  for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) {
    const k = i * m + j; pos.set(G[i][j], k * 3); uv[k * 2] = i / (n - 1); uv[k * 2 + 1] = j / (m - 1);
  }
  for (let i = 0; i < n - 1; i++) for (let j = 0; j < m - 1; j++) {
    const a = i * m + j, b = (i + 1) * m + j, c = (i + 1) * m + j + 1, d = i * m + j + 1;
    idx.push(a, d, b, b, d, c);
  }
  return { positions: pos, uvs: uv, indices: idx, quads: (n - 1) * (m - 1) };
}

// ---- Measurement (geometry gate) -----------------------------------------------------
// Works on a subdivided grid in the GAME frame; converts back to blueprint numbers.
export function measure(p, sub, side = -1) {
  const G = sub.grid, lip = sub.lipRow;
  const toBP = (P) => ({ x: side * P[0], yff: P[2] + AXLE_MID_YFF, z: P[1] });
  let minY = Infinity, maxY = -Infinity, minZ = Infinity, maxZ = -Infinity, maxX = 0;
  for (const col of G) for (const P of col) {
    const b = toBP(P);
    minY = Math.min(minY, b.yff); maxY = Math.max(maxY, b.yff); minZ = Math.min(minZ, b.z); maxZ = Math.max(maxZ, b.z); maxX = Math.max(maxX, b.x);
  }
  // arch: lip-row points that lie above the bottom line
  const [a0, a1] = archSpan(p);
  const devs = [];
  for (const col of G) {
    const b = toBP(col[lip]);
    if (b.yff > a0 + 0.02 && b.yff < a1 - 0.02) devs.push(Math.hypot(b.yff - p.axle_y, b.z - p.axle_z) - p.arch_r);
  }
  const archMax = devs.length ? Math.max(...devs.map(Math.abs)) : null;
  const archTop = Math.max(...G.map((c) => toBP(c[lip])).filter((b) => Math.abs(b.yff - p.axle_y) < 0.08).map((b) => b.z));
  const L = (name, target, value, tol, status) => ({ name, target, value, delta: value == null || target == null ? null : value - target, tol, status, pass: value == null || target == null ? null : Math.abs(value - target) <= tol });
  return {
    schema: 'birco-metrics/1',
    component: COMPONENT.id,
    landmarks: [
      L('front edge yff', p.y_front, minY, 0.005, PARAMS.y_front.status),
      L('rear edge yff', p.y_rear, maxY, 0.005, PARAMS.y_rear.status),
      L('lowest point z (rocker corner)', p.rocker_z, minZ, 0.005, PARAMS.rocker_z.status),
      L('highest point z (cowl corner)', p.cowl_z + p.crown, maxZ, 0.02, PARAMS.cowl_z.status),
      L('outer half width', p.half_w, maxX, 0.005, PARAMS.half_w.status),
      L('arch top z (axle_z + r)', p.axle_z + p.arch_r, archTop, 0.01, PARAMS.arch_r.status),
      L('arch radius, max deviation along lip', 0, archMax, 0.012, PARAMS.arch_r.status),
    ],
    extents_m: { length: maxY - minY, height: maxZ - minZ, half_width: maxX },
  };
}

// Canonical serialization for hashing (1 mm quantization, like geomhash.py).
export function canonicalGeometry(G, level, creaseRows) {
  const q = (v) => Math.round(v * 1000);
  return JSON.stringify({ level, crease: creaseRows, g: G.map((c) => c.map((P) => P.map(q))) });
}

export const SOCKETS = (p, side = -1) => ([
  { name: 'mount_hood_hinge', pos: toGame(p.hood_half_w, p.y_rear - 0.25, topZ(p, p.y_rear - 0.25) - 0.03, side), accepts: ['hood'], note: 'hood hinge bolt line, inner flange' },
  { name: 'mount_cowl', pos: toGame(p.half_w - 0.04, p.y_rear - 0.02, topZ(p, p.y_rear) - 0.06, side), accepts: ['cab'], note: 'rear upper bolt to cowl / A-pillar' },
  { name: 'mount_rocker', pos: toGame(p.half_w - 0.05, p.y_rear - 0.03, p.rocker_z + 0.04, side), accepts: ['cab'], note: 'rear lower bolt' },
  { name: 'mount_headlamp', pos: toGame(0.86, p.y_front + 0.02, 1.33, side), accepts: ['headlight'], note: 'headlamp wrap edge (blueprint front.headlight_x/z)' },
  { name: 'mount_bumper', pos: toGame(0.9, p.y_front + 0.05, p.bottom_z + 0.02, side), accepts: ['bumper_front'], note: 'lower front bracket' },
  { name: 'mount_flare', pos: toGame(p.half_w, p.axle_y, p.axle_z + p.arch_r, side), accepts: ['fender_flare'], note: 'optional flare, top of arch' },
  { name: 'ref_axle_FL', pos: toGame(0.94, p.axle_y, p.axle_z, side), accepts: [], note: 'wheel centre reference (front track 1.88 m / 2)' },
]);
