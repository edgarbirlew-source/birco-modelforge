// ModelForge flora builder: variant (core.mjs resolveVariant) -> plain typed-array meshes with wind attributes.
// Parts: bark, leaf, flower. Every vertex carries the shared wind convention (see wind.mjs header):
//   wa = branch pivot xyz + branch phase, wb = leaf pivot xyz + leaf phase (-1 on wood), wc = level, stiffness, trunk weight, mass.
// No three.js here, so tests and the GLB exporter run in Node.
import { rng, hash, hex } from './core.mjs';

const V = {
  add: (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]], sub: (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]],
  mul: (a, s) => [a[0] * s, a[1] * s, a[2] * s], dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2],
  cross: (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]],
  len: a => Math.hypot(a[0], a[1], a[2]), norm: a => { const l = Math.hypot(a[0], a[1], a[2]) || 1; return [a[0] / l, a[1] / l, a[2] / l]; },
  lerp: (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t]
};
export { V };
const dirFrom = (polar, az) => [Math.sin(polar) * Math.cos(az), Math.cos(polar), Math.sin(polar) * Math.sin(az)];

class Part {
  constructor(name) { this.name = name; this.p = []; this.n = []; this.c = []; this.i = []; this.wa = []; this.wb = []; this.wc = []; this.br = []; this.uv = []; }
  get count() { return this.p.length / 3; }
  v(pos, nor, col, w, uv) { this.uv.push(uv ? uv[0] : 0, uv ? uv[1] : 0); this.p.push(...pos); this.n.push(...nor); this.c.push(...col); this.wa.push(...w.a); this.wb.push(...w.b); this.wc.push(...w.c); this.br.push(w.branch ?? 0); return this.count - 1; }
  tri(a, b, c) { this.i.push(a, b, c); }
  out() {
    return { name: this.name, positions: new Float32Array(this.p), normals: new Float32Array(this.n), colors: new Float32Array(this.c),
      indices: new Uint32Array(this.i), windA: new Float32Array(this.wa), windB: new Float32Array(this.wb), windC: new Float32Array(this.wc), branch: new Float32Array(this.br), uvs: new Float32Array(this.uv) };
  }
}

// tube along a polyline, closed at both ends (flat base cap, pointed tip) so pieces are watertight
function tube(part, pts, radii, sides, colFn, wFn) {
  const n = pts.length; let ref = Math.abs(V.dot(V.norm(V.sub(pts[1], pts[0])), [0, 1, 0])) > 0.9 ? [1, 0, 0] : [0, 1, 0];
  const rings = [];
  for (let k = 0; k < n; k++) {
    const t = V.norm(V.sub(pts[Math.min(n - 1, k + 1)], pts[Math.max(0, k - 1)]));
    let u = V.norm(V.cross(ref, t)); const w = V.cross(t, u); ref = w; // parallel-transport-ish frame
    const ring = [];
    for (let s = 0; s < sides; s++) {
      const a = (s / sides) * Math.PI * 2; const nr = V.add(V.mul(u, Math.cos(a)), V.mul(w, Math.sin(a)));
      const pos = V.add(pts[k], V.mul(nr, radii[k]));
      ring.push(part.v(pos, nr, colFn(pos, nr, k / (n - 1)), wFn(pos, k / (n - 1))));
    }
    rings.push(ring);
  }
  for (let k = 0; k < n - 1; k++) for (let s = 0; s < sides; s++) {
    const a = rings[k][s], b = rings[k][(s + 1) % sides], c = rings[k + 1][s], d = rings[k + 1][(s + 1) % sides];
    part.tri(a, b, c); part.tri(b, d, c);
  }
  // base cap
  const t0 = V.norm(V.sub(pts[0], pts[1])); const cb = part.v(pts[0], t0, colFn(pts[0], t0, 0), wFn(pts[0], 0));
  for (let s = 0; s < sides; s++) part.tri(cb, rings[0][(s + 1) % sides], rings[0][s]);
  // tip cap (closed)
  const tn = V.norm(V.sub(pts[n - 1], pts[n - 2])); const tipPos = V.add(pts[n - 1], V.mul(tn, radii[n - 1] * 0.8));
  const ct = part.v(tipPos, tn, colFn(tipPos, tn, 1), wFn(tipPos, 1));
  for (let s = 0; s < sides; s++) part.tri(ct, rings[n - 1][s], rings[n - 1][(s + 1) % sides]);
}

// crown envelope: horizontal radius fraction (0..1) at relative height y in the crown (0 = crown base, 1 = top)
function envelope(shape, y) {
  y = Math.min(1, Math.max(0, y));
  switch (shape) {
    case 'pyramidal': return Math.max(0.05, 1 - y) * 0.95 + 0.05;
    case 'pine': return Math.sin(Math.PI * Math.min(1, y * 0.9 + 0.1)) * 0.9 + 0.1;
    case 'spreading': return Math.pow(Math.sin(Math.PI * (0.25 + y * 0.75)), 0.6);
    case 'layered': return Math.pow(Math.sin(Math.PI * (0.15 + y * 0.85)), 0.5);
    case 'vase': return 0.35 + 0.65 * Math.pow(y, 0.6) * (y < 0.85 ? 1 : (1 - (y - 0.85) * 3));
    default: return Math.pow(Math.sin(Math.PI * Math.min(1, 0.05 + y)), 0.8); // ovate
  }
}

export const LEAF_SHAPES = {
  // outline in leaf space (x across, y along from petiole), unit length
  ovate: [[0, 0], [0.22, 0.25], [0.28, 0.5], [0.18, 0.78], [0, 1], [-0.18, 0.78], [-0.28, 0.5], [-0.22, 0.25]],
  palmate: [[0, 0], [0.18, 0.2], [0.45, 0.35], [0.3, 0.5], [0.42, 0.75], [0.15, 0.68], [0, 1], [-0.15, 0.68], [-0.42, 0.75], [-0.3, 0.5], [-0.45, 0.35], [-0.18, 0.2]],
  oblong: [[0, 0], [0.15, 0.15], [0.2, 0.5], [0.15, 0.85], [0, 1], [-0.15, 0.85], [-0.2, 0.5], [-0.15, 0.15]],
  diamond: [[0, 0], [0.24, 0.45], [0, 1], [-0.24, 0.45]],
  small: [[0, 0], [0.25, 0.35], [0.2, 0.75], [0, 1], [-0.2, 0.75], [-0.25, 0.35]],
  needle: null
};
// per-species presentation (modelling choices, not botanical data): leaf outline, typical leaf length, flower style
export const LOOK = {
  red_maple: { leaf: 'palmate', leaf_len: 0.09, sprig: 0.55, flower: 'tuft', flower_size: 0.035 },
  live_oak: { leaf: 'oblong', leaf_len: 0.07, sprig: 0.32, flower: 'none' },
  southern_magnolia: { leaf: 'oblong', leaf_len: 0.2, sprig: 0.8, flower: 'cup6', flower_size: 0.22, glossy: true },
  loblolly_pine: { leaf: 'needle', leaf_len: 0.18, sprig: 0.6, flower: 'none' },
  flowering_dogwood: { leaf: 'ovate', leaf_len: 0.1, sprig: 0.5, flower: 'bract4', flower_size: 0.09 },
  crapemyrtle: { leaf: 'small', leaf_len: 0.06, sprig: 0.3, flower: 'panicle', flower_size: 0.2 },
  pink_muhly: { leaf: 'blade', leaf_len: 0.7, flower: 'plume', flower_size: 0.35 }
};

function jitterCol(rgb, R, amt) { const f = 1 + (R.next() - 0.5) * amt; return [rgb[0] * f, rgb[1] * f, rgb[2] * f]; }
const mix = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];

// opt: { lod: 0|1, snowCut } ; returns { parts:[...], skeleton, leafPoints, flowerPoints, stats }
export function buildPlant(sp, variant, opt = {}) {
  const P = variant.params, S = variant.state, C = S.cond; const lod = opt.lod || 0;
  const R = rng(hash(sp.id + ':build:' + P.seed));
  const look = LOOK[sp.id] || { leaf: 'ovate', leaf_len: 0.08, flower: 'tuft', flower_size: 0.04 };
  const bark = new Part('bark'), leaf = new Part('leaf'), flower = new Part('flower');
  const H = P.height_m, Wc = P.canopy_width_m; const up = [0, 1, 0];
  const barkRgb0 = hex(sp.colours.bark); const barkRgb = C.bark_tint ? mix(barkRgb0, C.bark_tint, C.bark_mix) : barkRgb0;
  const leafPoints = [], flowerPoints = [], skeleton = [];
  const snow = S.snow, frost = S.frost; const SNOW = [0.93, 0.95, 0.98], FROST = [0.82, 0.88, 0.93];
  const surf = (rgb, nrm) => { // snow sits on upward faces, frost tints everything a little
    let c = rgb; if (snow && nrm[1] > 0.25) c = mix(c, SNOW, Math.min(1, (nrm[1] - 0.25) * 1.6)); if (frost) c = mix(c, FROST, 0.35 + 0.2 * Math.max(0, nrm[1])); return c; };
  // leaf colour for this variant (season + seed shift + condition)
  const baseLeaf = (() => {
    let c = S.leaf_rgb; const shift = P.leaf_colour * 0.12; c = [c[0] * (1 + shift * 0.5), c[1] * (1 + shift), c[2] * (1 - shift * 0.3)];
    if (C.tint) c = mix(c, C.tint, C.tint_mix); return c; })();
  const leafColour = () => {
    let c = baseLeaf; if (S.autumn_mix > 0) { const a = S.autumn_rgbs[Math.floor(R.next() * S.autumn_rgbs.length)]; c = mix(c, a, S.autumn_mix * (0.6 + 0.4 * R.next())); }
    return jitterCol(c, R, 0.25); };
  const flowerRgbs = (sp.colours.flower || ['#ffffff']).map(hex); const flowerRgb = flowerRgbs[Math.min(flowerRgbs.length - 1, P.flower_colour)];

  if (sp.form === 'grass') return grassClump(sp, P, S, C, look, R, { bark, leaf, flower, surf, leafColour, flowerRgb, flowerPoints, leafPoints, lod });

  const leafAmount = S.leaf_amount * C.leaf_mul * P.leaf_density * P.canopy_density;
  const showFlowers = S.flowering && look.flower !== 'none' && C.flower_mul > 0;
  const flowerAmt = showFlowers ? P.flower_density * C.flower_mul : 0;
  const stiff = { trunk: 1, limb: 0.55, twig: 0.3 };

  // ---- trunks ----
  const nTrunks = Math.max(1, P.trunks || 1);
  const shape = P.crown_shape; const excurrent = shape === 'pyramidal' || shape === 'pine';
  const topF = { pyramidal: 0.97, pine: 0.97, ovate: 0.72, spreading: 0.42, layered: 0.62, vase: 0.62 }[shape] || 0.7;
  const crownBase = Math.min(0.85, P.crown_base + (P.pruning === 'raised_crown' ? 0.18 : 0) + C.raise_crown);
  const leanDir = dirFrom(P.lean_deg * Math.PI / 180 + C.lean_add * Math.PI / 180, P.lean_azimuth_deg * Math.PI / 180);
  const stumpH = 0.35 + 0.15 * R.next();
  const trunkLen = C.stump ? stumpH : H * topF * (C.broken_top ? 0.72 : 1);
  const r0 = Math.max(0.01, P.trunk_dbh_m / 2) / (nTrunks > 1 ? Math.sqrt(nTrunks) * 0.85 : 1);
  const trunks = [];
  for (let t = 0; t < nTrunks; t++) {
    const az = (t / nTrunks) * Math.PI * 2 + R.range(-0.3, 0.3);
    const splay = nTrunks > 1 ? R.range(0.18, 0.32) : 0; const base = nTrunks > 1 ? [Math.cos(az) * r0 * 1.2, 0, Math.sin(az) * r0 * 1.2] : [0, 0, 0];
    const tdir = V.norm(V.add(V.add(up, V.mul([Math.cos(az), 0, Math.sin(az)], Math.sin(splay))), V.mul(V.sub(leanDir, up), 1)));
    const segs = lod ? 6 : 12; const pts = [], radii = []; const ph = R.range(0, 6.28), ph2 = R.range(0, 6.28);
    const len = C.stump ? stumpH : trunkLen * (nTrunks > 1 ? R.range(0.85, 1) : 1);
    for (let k = 0; k <= segs; k++) {
      const f = k / segs; const y = f * len;
      const wob = P.trunk_curvature * 0.06 * len; const side = [Math.sin(ph + f * 3.1) * wob * f, 0, Math.cos(ph2 + f * 2.7) * wob * f];
      pts.push(V.add(V.add(base, V.mul(tdir, y)), side));
      const flare = 1 + P.root_flare * 1.1 * Math.pow(Math.max(0, 1 - y / (r0 * 6 + 0.15)), 2);
      const taper = excurrent ? (1 - f * 0.92) : (1 - f * 0.55);
      radii.push(Math.max(0.004, r0 * taper * flare));
    }
    trunks.push({ pts, radii, len });
    const col = (pos, nrm, f) => surf(jitterCol(barkRgb, R, 0.18), nrm);
    tube(bark, pts, radii, lod ? 7 : (r0 > 0.05 ? 14 : 9), col, pos => ({ a: [0, 0, 0, 0], b: [0, 0, 0, -1], c: [0, stiff.trunk, Math.min(1, Math.max(0, pos[1] / H)), 0] }));
    if (C.stump) { // fresh cut face colour on top
      const top = pts[pts.length - 1]; const cut = [0.78, 0.62, 0.42]; const ci = bark.v(V.add(top, [0, 0.002, 0]), up, cut, { a: [0, 0, 0, 0], b: [0, 0, 0, -1], c: [0, 1, 0, 0] });
      const s0 = bark.count; const sides = 14;
      for (let s = 0; s < sides; s++) { const a = s / sides * Math.PI * 2; bark.v(V.add(top, [Math.cos(a) * radii[radii.length - 1] * 0.92, 0.002, Math.sin(a) * radii[radii.length - 1] * 0.92]), up, cut, { a: [0, 0, 0, 0], b: [0, 0, 0, -1], c: [0, 1, 0, 0] }); }
      for (let s = 0; s < sides; s++) bark.tri(ci, s0 + (s + 1) % sides, s0 + s);
    }
  }
  if (C.stump) return finish();

  // point + radius on trunk t at absolute height fraction
  const onTrunk = (t, f) => { const T = trunks[t]; const x = Math.min(T.pts.length - 1.001, f * (T.pts.length - 1)); const k = Math.floor(x), u = x - k; return { p: V.lerp(T.pts[k], T.pts[k + 1], u), r: T.radii[k] + (T.radii[k + 1] - T.radii[k]) * u }; };

  // ---- limbs ----
  let nLimbs = Math.round(P.branch_count * (1 + C.extra_branches) * (lod ? 0.7 : 1));
  const limbs = []; const golden = 2.39996;
  for (let i = 0; i < nLimbs; i++) {
    const t = i % nTrunks; const T = trunks[t];
    let fh; // height fraction along trunk
    if (shape === 'pine') fh = crownBase / topF + (1 - crownBase / topF) * Math.pow((i + R.next() * 0.6) / nLimbs, 0.8);
    else if (nTrunks > 1) fh = 0.55 + 0.45 * ((Math.floor(i / nTrunks) + R.next()) / Math.ceil(nLimbs / nTrunks));
    else fh = Math.min(0.98, crownBase / topF + (1 - crownBase / topF) * ((i + R.range(0.1, 0.9)) / nLimbs) * (excurrent ? 0.97 : 1));
    if (fh > 1) fh = 0.98;
    const { p: basePt, r: baseR } = onTrunk(t, fh);
    const yAbs = basePt[1]; const yCrown = (yAbs - crownBase * H) / ((1 - crownBase) * H);
    const az = i * golden + R.range(-0.35, 0.35) + (nTrunks > 1 ? (t / nTrunks) * 6.28 : 0);
    // polar angle from vertical: archetype angle, upper limbs steeper on excurrent forms, layered = near horizontal
    let polar = P.branch_angle_deg * Math.PI / 180; if (excurrent) polar *= 1 - 0.35 * Math.max(0, yCrown); if (shape === 'vase') polar = (P.branch_angle_deg + 10 * R.next()) * Math.PI / 180;
    if (!excurrent && shape !== 'vase' && shape !== 'spreading' && fh > 0.9 && nTrunks === 1) polar *= 0.45; // leader continuation
    const reach = (Wc / 2) * envelope(shape, yCrown) * P.branch_length * R.bell(0.85, 1.1);
    let L = Math.max(0.15, reach / Math.max(0.35, Math.sin(polar)));
    if (shape === 'spreading') L *= 1.05; if (shape === 'vase') L = Math.max(L, (H - yAbs) * 0.9);
    if (excurrent) L = Math.min(L, reach * 1.15 + 0.2);
    limbs.push({ t, fh, basePt, baseR, az, polar, L, yCrown, id: i + 1 });
  }
  // remove limbs for storm/decay/thinning/pruning (leaving short broken stubs where damage, not pruning, removed them)
  const stubs = new Set();
  const nRemove = C.remove_limbs + Math.round(limbs.length * ((P.pruning === 'thinned' ? 0.3 : 0) + C.thin));
  for (let k = 0; k < nRemove && limbs.length > 3; k++) {
    const j = Math.floor(R.next() * limbs.length); const l = limbs[j];
    if (k < C.remove_limbs) { l.L = Math.min(l.L, 0.25 + R.next() * 0.3); l.broken = true; stubs.add(l.id); } else limbs.splice(j, 1);
  }

  const leafScale = (look.leaf_len * P.leaf_size) * (lod ? 1.8 : 1);
  const leafShape = LEAF_SHAPES[look.leaf] || LEAF_SHAPES.ovate;
  // canopy bound used to place leaves: ellipsoid-ish volume, for topiary forms a clipped shell
  const topiary = P.pruning === 'topiary_round' || P.pruning === 'topiary_square' || P.pruning === 'hedge';

  const twigs = [];
  for (const l of limbs) {
    const dir0 = dirFrom(l.polar, l.az); const segs = lod ? 4 : 7; const pts = [], radii = [];
    const r0l = Math.min(l.baseR * 0.8, Math.max(0.006, P.trunk_dbh_m * 0.18 * Math.sqrt(l.L / Math.max(1, Wc * 0.5))));
    const droop = shape === 'pyramidal' || shape === 'pine' ? 0.25 : shape === 'layered' ? 0.08 : -0.15; // negative = curves upward
    const pivot = [...l.basePt];
    for (let k = 0; k <= segs; k++) {
      const f = k / segs; const s = f * l.L;
      let p = V.add(pivot, V.mul(dir0, s)); p = V.add(p, [0, -droop * f * f * l.L * 0.5, 0]);
      if (shape === 'spreading') p = V.add(p, [0, (Math.sin(f * Math.PI) * 0.12 - f * f * 0.12) * l.L, 0]);
      pts.push(p); radii.push(Math.max(0.003, r0l * (1 - f * 0.8)));
    }
    l.pts = pts;
    const zw = Math.min(1, Math.max(0, pivot[1] / H)); const ph = R.next();
    const wl = () => ({ a: [...pivot, ph], b: [0, 0, 0, -1], c: [1, stiff.limb, zw, 0], branch: l.id });
    tube(bark, pts, radii, lod ? 5 : (r0l > 0.03 ? 8 : 6), (pos, nrm) => surf(jitterCol(barkRgb, R, 0.18), nrm), wl);
    skeleton.push({ id: l.id, level: 1, pivot, tip: pts[pts.length - 1], length: l.L, broken: !!l.broken });
    if (l.broken) continue;
    // secondary branches (level 2, ride the limb pivot per the convention) carry the foliage clusters
    const nTw = lod ? 3 : Math.max(3, Math.round(3 + l.L * 0.9));
    const side0 = V.norm(V.cross(dir0, up));
    for (let k = 0; k < nTw; k++) {
      const f = 0.3 + 0.7 * (k + R.next() * 0.8) / nTw; const x = f * segs; const a = Math.floor(Math.min(segs - 1, x));
      const bp = V.lerp(pts[a], pts[a + 1], x - a); const sgn = k % 2 ? 1 : -1; const rise = shape === 'pine' || shape === 'pyramidal' ? R.range(-0.15, 0.25) : R.range(0.15, 0.7);
      const tdir = V.norm(V.add(V.add(V.mul(dir0, 0.55), V.mul(side0, sgn * R.range(0.5, 0.9))), [0, rise, 0]));
      const tl = Math.max(0.2, Math.min(l.L * 0.55, 0.3 + l.L * 0.35)) * R.bell(0.7, 1.2);
      const bend = [R.range(-0.1, 0.1), R.range(0, 0.15), R.range(-0.1, 0.1)];
      const tp = [bp, V.add(V.add(bp, V.mul(tdir, tl * 0.5)), V.mul(bend, tl * 0.5)), V.add(V.add(bp, V.mul(tdir, tl)), V.mul(bend, tl))];
      const tr = Math.max(0.003, r0l * 0.45 * (1 - f * 0.5));
      tube(bark, tp, [tr, tr * 0.65, tr * 0.3], lod ? 3 : 5, (pos, nrm) => surf(jitterCol(barkRgb, R, 0.18), nrm), () => ({ a: [...pivot, ph], b: [0, 0, 0, -1], c: [2, stiff.twig, zw, 0], branch: l.id }));
      twigs.push({ base: bp, mid: tp[1], tip: tp[2], dir: tdir, len: tl, pivot, ph, zw, id: l.id });
    }
    twigs.push({ base: pts[Math.floor(segs * 0.5)], mid: pts[Math.floor(segs * 0.75)], tip: pts[segs], dir: dir0, len: l.L * 0.5, pivot, ph, zw, id: l.id });
  }
  // leader top: foliage at the top of each trunk so the crown closes
  for (const T of trunks) { const top = T.pts[T.pts.length - 1], below = T.pts[Math.max(0, T.pts.length - 3)]; twigs.push({ base: below, mid: V.lerp(below, top, 0.5), tip: top, dir: up, len: V.len(V.sub(top, below)), pivot: [...below], ph: R.next(), zw: Math.min(1, below[1] / H), id: 0 }); }

  // ---- foliage: sprig cards (one textured card = a real-size sprig of leaves drawn by sprig.mjs from the species leaf
  //      outline), budget from crown size, capped so LOD0 stays under 100k triangles (rule R8) ----
  if (leafAmount > 0.01 && twigs.length) {
    const crownH = Math.max(0.5, H * (1 - crownBase)); const sprig = (look.sprig || 0.5) * P.leaf_size * (lod ? 1.7 : 1);
    const room = (lod ? 20000 : 92000) - bark.i.length / 3 - (flowerAmt > 0.01 ? 6000 : 0);
    // cards needed to clothe the crown shell: shell area / card area, times density
    const shell = Math.PI * (Wc / 2) * (crownH + Wc / 2) * 1.2; const need = shell / (sprig * sprig * 0.45) * 2.2 * leafAmount;
    const total = Math.max(0, Math.min(Math.round(need), Math.floor(room / 2), lod ? 6000 : 36000));
    const rc = 0.3 + 0.07 * Wc;
    for (let q = 0; q < total; q++) {
      const tw = twigs[q % twigs.length]; const u = R.range(0.3, 1.1);
      const c = u < 0.5 ? V.lerp(tw.base, tw.mid, u * 2) : V.lerp(tw.mid, tw.tip, Math.min(1, (u - 0.5) * 2));
      const dr = V.norm([R.range(-1, 1), R.range(-0.45, 1), R.range(-1, 1)]); const rr = rc * Math.pow(R.next(), 0.5) * (0.6 + 0.5 * u);
      let at = V.add(c, V.mul(dr, rr)); if (topiary) at = clipTopiary(at, P, H, Wc, crownBase);
      sprigCard(leaf, at, V.norm(V.add(V.mul(tw.dir, 0.7), dr)), sprig * R.bell(0.8, 1.2), leafColour(), surf, R, { pivot: tw.pivot, ph: tw.ph, zw: tw.zw, id: tw.id });
      if (q % 23 === 0) leafPoints.push(at);
    }
  }
  // ---- flowers ----
  if (flowerAmt > 0.01 && twigs.length) {
    const per = { cup6: 0.35, panicle: 1.6, bract4: 9, tuft: 7 }[look.flower] || 3;
    const nF = Math.round(per * twigs.length * flowerAmt * (lod ? 0.4 : 1));
    for (let q = 0; q < nF; q++) {
      const tw = twigs[Math.floor(R.next() * twigs.length)]; const rc = 0.2 + 0.05 * Wc;
      let at = V.add(V.lerp(tw.mid, tw.tip, R.range(0.2, 1.1)), V.mul(V.norm([R.range(-1, 1), R.range(0, 1), R.range(-1, 1)]), rc * Math.sqrt(R.next())));
      flowerShape(flower, look, at, flowerRgb, surf, R, { pivot: tw.pivot, ph: tw.ph, zw: tw.zw, id: tw.id }); flowerPoints.push(at);
    }
  }
  return finish();

  function finish() {
    const parts = [bark, leaf, flower].filter(p => p.count).map(p => p.out());
    if (C.fallen) for (const part of parts) fallOver(part, P.lean_azimuth_deg);
    const tris = parts.reduce((s, p) => s + p.indices.length / 3, 0);
    return { parts, skeleton, leafPoints, flowerPoints, stats: { triangles: tris, vertices: parts.reduce((s, p) => s + p.positions.length / 3, 0), limbs: skeleton.length, stubs: [...stubs] } };
  }
}

function clipTopiary(at, P, H, Wc, crownBase) {
  const cy = H * (crownBase + (1 - crownBase) / 2), ry = H * (1 - crownBase) / 2, rx = Wc / 2;
  const d = [at[0] / rx, (at[1] - cy) / ry, at[2] / rx];
  if (P.pruning === 'topiary_round') { const l = V.len(d) || 1; return [at[0] / l, cy + (at[1] - cy) / l, at[2] / l]; }
  const m = Math.max(Math.abs(d[0]), Math.abs(d[1]), Math.abs(d[2])) || 1; // square / hedge: push to box faces
  return [at[0] / m, cy + (at[1] - cy) / m, at[2] / m];
}

function sprigCard(part, at, dir, len, rgb, surf, R, w) {
  // card from the attach point outward along the sprig, random roll; uv v=0 at the stem end
  const axis = V.norm(V.add(dir, [R.range(-0.3, 0.3), R.range(-0.4, 0.1), R.range(-0.3, 0.3)]));
  let across = V.cross(axis, V.norm([R.range(-1, 1), R.range(-1, 1), R.range(-1, 1)])); if (V.len(across) < 0.1) across = V.cross(axis, [0, 1, 0]); across = V.mul(V.norm(across), len * 0.42);
  const nrm = V.norm(V.cross(across, axis)); const nUp = nrm[1] < 0 ? V.mul(nrm, -1) : nrm; const col = surf(rgb, nUp);
  const base = V.sub(at, V.mul(axis, len * 0.35)); const tip = V.add(base, V.mul(axis, len));
  const ww = { a: [...w.pivot, w.ph], b: [...base, R.next()], c: [3, 0, w.zw, 0], branch: w.id };
  const shade = mix(col, [col[0] * 0.75, col[1] * 0.8, col[2] * 0.75], 0.7);
  const a = part.v(V.sub(base, across), nUp, shade, ww, [0, 0]), b = part.v(V.add(base, across), nUp, shade, ww, [1, 0]);
  const c = part.v(V.add(tip, across), nUp, col, ww, [1, 1]), d = part.v(V.sub(tip, across), nUp, col, ww, [0, 1]);
  part.tri(a, b, c); part.tri(a, c, d);
}
function leafCard(part, at, shape, size, rgb, surf, R, w) {
  // leaf plane: hangs outward and down a little, random roll; double-sided material renders the back
  const axis = V.norm([R.range(-1, 1), R.range(-0.6, 0.4), R.range(-1, 1)]); // along the blade
  const across = V.norm(V.cross(axis, [0, 1, 0.01])); const nrm = V.norm(V.cross(across, axis));
  const nUp = nrm[1] < 0 ? V.mul(nrm, -1) : nrm; const col = surf(rgb, nUp);
  const ww = { a: [...w.pivot, w.ph], b: [...at, R.next()], c: [3, 0, w.zw, 0], branch: w.id };
  const c0 = part.v(V.add(at, V.mul(axis, size * 0.5)), nUp, col, ww); const s0 = part.count;
  for (const [x, y] of shape) part.v(V.add(V.add(at, V.mul(across, x * size)), V.mul(axis, y * size)), nUp, mix(col, [col[0] * 0.8, col[1] * 0.85, col[2] * 0.8], y), ww);
  const n = shape.length; for (let k = 0; k < n; k++) part.tri(c0, s0 + k, s0 + (k + 1) % n);
}
function needleTuft(part, at, dir, size, rgb, surf, R, w) {
  // pine fascicle brush: 3 crossed tapered blades radiating from the twig point (loblolly: needles in 3s)
  const ww = { a: [...w.pivot, w.ph], b: [...at, R.next()], c: [3, 0.2, w.zw, 0], branch: w.id };
  for (let k = 0; k < 3; k++) {
    const d = V.norm(V.add(V.mul(dir, 0.6), [R.range(-0.8, 0.8), R.range(0, 0.9), R.range(-0.8, 0.8)]));
    const side = V.mul(V.norm(V.cross(d, [0.3, 1, 0.2])), size * 0.07); const tip = V.add(at, V.mul(d, size));
    const nrm = V.norm(V.cross(side, d)); const col = surf(jitterCol(rgb, R, 0.2), nrm[1] < 0 ? V.mul(nrm, -1) : nrm);
    const a = part.v(V.sub(at, side), nrm, col, ww), b = part.v(V.add(at, side), nrm, col, ww), c = part.v(tip, nrm, mix(col, [0.6, 0.65, 0.4], 0.2), ww);
    const m = part.v(V.add(V.lerp(at, tip, 0.5), V.mul(side, 1.6)), nrm, col, ww), m2 = part.v(V.sub(V.lerp(at, tip, 0.5), V.mul(side, 1.6)), nrm, col, ww);
    part.tri(a, b, m); part.tri(a, m, c); part.tri(a, c, m2); part.tri(b, m, a);
  }
}
function flowerShape(part, look, at, rgb, surf, R, w) {
  const ww = { a: [...w.pivot, w.ph], b: [...at, R.next()], c: [3, 0.1, w.zw, look.flower === 'cup6' ? 0.6 : 0.2], branch: w.id };
  const s = look.flower_size * R.bell(0.8, 1.2); const nrm = V.norm([R.range(-0.4, 0.4), 1, R.range(-0.4, 0.4)]);
  const u = V.norm(V.cross(nrm, [1, 0, 0.2])), v = V.cross(nrm, u); const col = surf(jitterCol(rgb, R, 0.1), nrm);
  const petals = { bract4: 4, cup6: 6, tuft: 5 }[look.flower];
  if (petals) {
    const centre = part.v(at, nrm, look.flower === 'bract4' ? [0.55, 0.6, 0.3] : mix(col, [0.9, 0.8, 0.5], 0.5), ww);
    for (let k = 0; k < petals; k++) {
      const a = k / petals * Math.PI * 2 + R.range(-0.1, 0.1); const d = V.add(V.mul(u, Math.cos(a)), V.mul(v, Math.sin(a)));
      const lift = look.flower === 'cup6' ? 0.55 : 0.1; const tip = V.add(at, V.add(V.mul(d, s), V.mul(nrm, s * lift)));
      const sd = V.mul(V.add(V.mul(u, -Math.sin(a)), V.mul(v, Math.cos(a))), s * (look.flower === 'bract4' ? 0.42 : 0.3));
      const mid = V.add(at, V.add(V.mul(d, s * 0.55), V.mul(nrm, s * lift * 0.5)));
      const i1 = part.v(V.add(mid, sd), nrm, col, ww), i2 = part.v(tip, nrm, col, ww), i3 = part.v(V.sub(mid, sd), nrm, col, ww);
      part.tri(centre, i1, i2); part.tri(centre, i2, i3);
    }
    return;
  }
  // panicle (crapemyrtle): cone of small florets
  const n = 14; const axis = V.norm([R.range(-0.2, 0.2), 1, R.range(-0.2, 0.2)]);
  for (let k = 0; k < n; k++) {
    const f = k / n; const r = s * 0.35 * (1 - f); const a = k * 2.4;
    const p = V.add(at, V.add(V.mul(axis, s * f), [Math.cos(a) * r, 0, Math.sin(a) * r])); const q = s * 0.09;
    const i0 = part.v(V.add(p, [q, 0, 0]), nrm, jitterCol(col, R, 0.15), ww), i1 = part.v(V.add(p, [0, q, q]), nrm, col, ww), i2 = part.v(V.add(p, [-q, 0, -q * 0.5]), nrm, col, ww), i3 = part.v(V.add(p, [0, -q * 0.6, q * 0.3]), nrm, col, ww);
    part.tri(i0, i1, i2); part.tri(i0, i2, i3);
  }
}

function grassClump(sp, P, S, C, look, R, k) {
  const { leaf, flower, surf, leafColour, flowerRgb, flowerPoints, leafPoints, lod } = k;
  const H = P.height_m, W = P.canopy_width_m; const blades = Math.round(P.branch_count * 9 * P.leaf_density * (lod ? 0.35 : 1) * (C.leaf_mul > 0 ? Math.max(0.3, C.leaf_mul) : 0.6));
  const hedgeCut = P.pruning === 'recently_pruned' || C.thin > 0; // cut back in late winter
  for (let b = 0; b < blades; b++) {
    const a = R.range(0, 6.283), r = Math.sqrt(R.next()) * W * 0.12; const base = [Math.cos(a) * r, 0, Math.sin(a) * r];
    const out = R.range(0.05, 0.75) * (P.branch_angle_deg / 40); const len = H * (hedgeCut ? 0.25 : 0.65) * R.bell(0.6, 1.15) * Math.max(0.3, S.leaf_amount);
    const dir = V.norm([Math.cos(a) * out, 1, Math.sin(a) * out]); const side = V.norm(V.cross(dir, [Math.cos(a + 1.57), 0, Math.sin(a + 1.57)]));
    const segs = lod ? 2 : 4; const wdt = 0.006 * P.leaf_size; const ww = { a: [...base, R.next()], b: [0, 0, 0, -1], c: [1, 0.12, 0, 0], branch: b + 1 };
    const col = leafColour(); let prev = null;
    for (let s = 0; s <= segs; s++) {
      const f = s / segs; const p = V.add(base, V.add(V.mul(dir, len * f), [Math.cos(a) * f * f * len * 0.35 * out, -f * f * len * 0.12 * out, Math.sin(a) * f * f * len * 0.35 * out]));
      const half = V.mul(side, wdt * (1 - f * 0.92)); const nrm = V.norm(V.cross(side, dir)); const c = surf(mix([col[0] * 0.75, col[1] * 0.8, col[2] * 0.7], col, f), nrm);
      const i0 = leaf.v(V.sub(p, half), nrm, c, ww), i1 = leaf.v(V.add(p, half), nrm, c, ww);
      if (prev) { leaf.tri(prev[0], i0, prev[1]); leaf.tri(prev[1], i0, i1); } prev = [i0, i1];
    }
    if (b % 25 === 0) leafPoints.push(V.add(base, V.mul(dir, len)));
  }
  if (S.flowering && C.flower_mul > 0) { // plumes: airy panicles above the foliage
    const n = Math.round(P.branch_count * 2.2 * P.flower_density * C.flower_mul * (lod ? 0.4 : 1));
    for (let q = 0; q < n; q++) {
      const a = R.range(0, 6.283), r = Math.sqrt(R.next()) * W * 0.1; const base = [Math.cos(a) * r, 0, Math.sin(a) * r];
      const tip = [base[0] * 3.2, H * R.bell(0.85, 1.25), base[2] * 3.2]; const ww = { a: [...base, R.next()], b: [0, 0, 0, -1], c: [1, 0.08, 0, 0.3], branch: 1000 + q };
      for (let s = 0; s < 18; s++) {
        const f = 0.45 + 0.55 * R.next(); const p = V.add(V.lerp(base, tip, f), [R.range(-1, 1) * W * 0.09, R.range(-0.05, 0.05), R.range(-1, 1) * W * 0.09]);
        const d = 0.025; const c = surf(jitterCol(flowerRgb, R, 0.25), [0, 1, 0]);
        const i0 = flower.v(p, [0, 1, 0], c, ww), i1 = flower.v(V.add(p, [d, d * 1.5, 0]), [0, 1, 0], c, ww), i2 = flower.v(V.add(p, [-d * 0.5, d * 1.2, d]), [0, 1, 0], c, ww);
        flower.tri(i0, i1, i2);
      }
      flowerPoints.push(tip);
    }
  }
  const parts = [leaf, flower].filter(p => p.count).map(p => p.out());
  return { parts, skeleton: [], leafPoints, flowerPoints, stats: { triangles: parts.reduce((s, p) => s + p.indices.length / 3, 0), vertices: parts.reduce((s, p) => s + p.positions.length / 3, 0), limbs: 0, stubs: [] } };
}

// fallen tree: rigid rotation about a hinge at the root (wind off), pivots move with it
function fallOver(part, azDeg) {
  const az = azDeg * Math.PI / 180; const axis = [Math.sin(az), 0, -Math.cos(az)]; const ang = Math.PI / 2 * 0.97;
  const rot = v => rotate(v, [0, 0, 0], axis, ang);
  for (let i = 0; i < part.positions.length; i += 3) {
    const p = rot([part.positions[i], part.positions[i + 1], part.positions[i + 2]]); p[1] += 0.25; part.positions.set(p, i);
    const n = rotate([part.normals[i], part.normals[i + 1], part.normals[i + 2]], [0, 0, 0], axis, ang); part.normals.set(n, i);
  }
  for (let i = 0; i < part.windC.length; i += 4) part.windC[i + 1] = 1; // fallen: rigid, no sway
}
export function rotate(v, pivot, axis, ang) {
  const c = Math.cos(ang), s = Math.sin(ang); const p = V.sub(v, pivot); const k = axis;
  const kxp = V.cross(k, p); const kdp = V.dot(k, p);
  return V.add(pivot, V.add(V.add(V.mul(p, c), V.mul(kxp, s)), V.mul(k, kdp * (1 - c))));
}
