/* ModelForge creature paint (Edgar 2026-11-29: "My daughter wants to be able to change the colors of the dinosaurs ...
   pink with a purple chest ... they fade into each other and we need to be able to paint the different parts").

   Shared core, no dependencies (Workbench, Models page, the game and node tests all use it):
   - paintField(): every point of a rigged creature's skin gets a share of each body region (back, belly and chest,
     head, crest/frill/horns, legs, feet, tail, wings), from the skeleton's own skin weights, so regions follow the
     animal and fade into each other along the body instead of cutting at a line.
   - paintColors(): a paint ({regions: {back: '#ff6fb5', ...}, fade, pattern}) -> one RGBA per point (linear RGB, A = how
     much paint covers the original skin). Regions left out keep the realistic original colour, so "no paint" is the
     original look exactly.
   - The material keeps the skin texture's light and dark detail (scales, wrinkles, shading) under the new colour: see
     PAINT_GLSL. Geometry is never changed; eyes, mouth, teeth and throat are separate meshes and are never painted.

   A paint is saved as part of a model's look (appearance store, field "paint"; cleanPaint in mf-look.mjs). */

export const PAINT_FORMAT = 'modelforge-paint/1';

/* Regions in the order a child sees them. emoji is decoration only. */
export const PAINT_REGIONS = [
  { id: 'back', label: 'Back', emoji: '⬆️' },
  { id: 'belly', label: 'Belly & chest', emoji: '⬇️' },
  { id: 'head', label: 'Head', emoji: '🙂' },
  { id: 'crest', label: 'Crest, frill & horns', emoji: '👑' },
  { id: 'legs', label: 'Legs', emoji: '🦵' },
  { id: 'feet', label: 'Feet & claws', emoji: '🐾' },
  { id: 'tail', label: 'Tail', emoji: '〰️' },
  { id: 'wings', label: 'Wings', emoji: '🪽' },
];
export const REGION_IDS = PAINT_REGIONS.map(r => r.id);
const RI = Object.fromEntries(REGION_IDS.map((r, i) => [r, i])), NR = REGION_IDS.length;

/* Big friendly palette (sRGB). */
export const PALETTE = ['#ff6fb5', '#ff2d8a', '#c13cff', '#7b3dff', '#3d5bff', '#1fa2ff', '#18d1c4', '#2fd16b',
  '#9be22d', '#ffe23d', '#ffad1f', '#ff6a1f', '#e8262e', '#8b4a2b', '#ffffff', '#c9ccd6', '#6b6f7a', '#1c1c24'];

/* Ready-made looks. null / missing region = the realistic original skin there. */
export const PRESETS = [
  { id: 'real', label: 'Real colours', paint: { regions: {} } },
  { id: 'pink', label: 'Pink & purple', paint: { regions: { back: '#ff6fb5', head: '#ff6fb5', tail: '#ff6fb5', legs: '#ff6fb5', wings: '#ff6fb5', belly: '#8e44ff', crest: '#8e44ff', feet: '#8e44ff' }, fade: 0.6 } },
  { id: 'ocean', label: 'Ocean', paint: { regions: { back: '#1f5fd1', head: '#1f8fe0', tail: '#163f9e', legs: '#1f5fd1', wings: '#1f8fe0', belly: '#9fe9ff', crest: '#18d1c4', feet: '#163f9e' }, fade: 0.6 } },
  { id: 'lava', label: 'Lava', paint: { regions: { back: '#d4241c', head: '#e8401f', tail: '#7a1210', legs: '#b81d18', wings: '#e8401f', belly: '#ffb000', crest: '#ff6a00', feet: '#3a0d0d' }, fade: 0.5 } },
  { id: 'mint', label: 'Mint candy', paint: { regions: { back: '#3ecf9a', head: '#3ecf9a', tail: '#3ecf9a', legs: '#3ecf9a', wings: '#3ecf9a', belly: '#fff3b0', crest: '#ff8fc7', feet: '#ff8fc7' }, fade: 0.6 } },
  { id: 'rainbow', label: 'Rainbow', paint: { regions: { head: '#e8262e', crest: '#ffad1f', back: '#ffe23d', belly: '#2fd16b', legs: '#1fa2ff', feet: '#7b3dff', tail: '#c13cff', wings: '#1fa2ff' }, fade: 0.85 } },
  { id: 'tiger', label: 'Tiger', paint: { regions: { back: '#ff8a1f', head: '#ff8a1f', tail: '#ff8a1f', legs: '#ff8a1f', wings: '#ff8a1f', belly: '#fff6e8', crest: '#1c1c24', feet: '#1c1c24' }, fade: 0.4, pattern: { type: 'stripes', color: '#1c1c24', size: 0.5 } } },
  { id: 'night', label: 'Starry night', paint: { regions: { back: '#2b2d6e', head: '#3a2f86', tail: '#1b1c4a', legs: '#2b2d6e', wings: '#3a2f86', belly: '#c9b8ff', crest: '#c13cff', feet: '#1b1c4a' }, fade: 0.6, pattern: { type: 'spots', color: '#ffe23d', size: 0.3 } } },
];

/* ---------- colour ---------- */
const toLin = c => c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
export const hexLin = h => { const m = /^#?([0-9a-f]{6})$/i.exec(String(h || '')); if (!m) return null; return [0, 2, 4].map(i => toLin(parseInt(m[1].slice(i, i + 2), 16) / 255)); };
const HEX = /^#[0-9a-f]{6}$/i;
const clamp01 = v => v < 0 ? 0 : v > 1 ? 1 : v;
const smooth = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };

/* A paint as a person typed or picked it -> the clean stored form (throws on damage). Used by the server too. */
export function cleanPaint(p) {
  if (!p || typeof p !== 'object') return null;
  const regions = {};
  for (const [k, v] of Object.entries(p.regions || {})) { if (v == null) continue; if (!RI.hasOwnProperty(k)) throw new Error('Unknown body part to paint.'); if (!HEX.test(String(v))) throw new Error('A colour must look like #1a2b3c.'); regions[k] = String(v).toLowerCase(); }
  const out = { format: PAINT_FORMAT, regions, fade: Math.round(clamp01(+p.fade >= 0 ? +p.fade : 0.6) * 100) / 100, detail: Math.round(clamp01(+p.detail >= 0 ? +p.detail : 0.75) * 100) / 100 };
  const pt = p.pattern;
  if (pt && pt.type && pt.type !== 'none') {
    if (!['spots', 'stripes'].includes(pt.type)) throw new Error('Unknown pattern.');
    if (!HEX.test(String(pt.color))) throw new Error('A colour must look like #1a2b3c.');
    out.pattern = { type: pt.type, color: String(pt.color).toLowerCase(), size: Math.round(Math.min(1, Math.max(0.1, +pt.size || 0.4)) * 100) / 100 };
  }
  if (p.name) out.name = String(p.name).slice(0, 40);
  return out;
}
export const isEmptyPaint = p => !p || (!Object.keys(p.regions || {}).length && !p.pattern);

/* ---------- small vector helpers ---------- */
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const len = a => Math.hypot(a[0], a[1], a[2]);
const nrm = a => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];

/* Which region a bone's points belong to. 'body' bones are split into back and belly by where the point sits around
   the bone line. Names: Rig it (hips, chest, neck, head, jaw, tail1.., legFL, legFL_knee, legFL_ankle, wingL1..) and the
   older creature kit (body, neck, head, jaw, tail1-3, legFL..). */
export function boneRegion(name) {
  const n = String(name || '').toLowerCase();
  if (/^wing/.test(n)) return 'wings';
  if (/^tail/.test(n)) return 'tail';
  if (/^(head|jaw|skull|snout)/.test(n)) return 'head';
  if (/^leg.*(ankle|foot|toe|paw)/.test(n) || /(foot|paw|toe|hoof)/.test(n)) return 'feet';
  if (/^(leg|arm|thigh|shin|knee)/.test(n)) return 'legs';
  if (/^(hips|chest|neck|body|spine|pelvis|torso|root)/.test(n)) return 'body';
  return 'body';
}

/* The region share of every point.
   input: { pos: Float32Array (xyz, bind pose, mesh space), nrm?: Float32Array, joints: Uint16Array|Float32Array (4 per
            point), weights: Float32Array (4 per point), bones: [{name, pos:[x,y,z], parent: index|-1}] }
   output: { n, w: Float32Array(n * NR) shares (sum 1 per point), present: region ids with real coverage, size }
   No skeleton (joints missing): regions by position along the body (head front 18%, tail back 25%, legs below the belly). */
export function paintField({ pos, nrm: nor = null, joints = null, weights = null, bones = [] }) {
  const n = pos.length / 3, w = new Float32Array(n * NR);
  let mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) { const v = pos[i * 3 + k]; if (v < mn[k]) mn[k] = v; if (v > mx[k]) mx[k] = v; }
  const size = Math.max(mx[0] - mn[0], mx[1] - mn[1], mx[2] - mn[2]) || 1;
  const P = i => [pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2]];
  const byName = Object.fromEntries(bones.map((b, i) => [String(b.name).toLowerCase(), i]));
  const find = (...names) => { for (const x of names) if (byName[x] != null) return byName[x]; return -1; };
  const iHead = find('head'), iHips = find('hips', 'body', 'pelvis', 'root'), iNeck = find('neck');
  const skinned = !!(joints && weights && bones.length && iHead >= 0);

  // forward = from the hips (or body centre) to the head, on the ground plane
  let fwd = [0, 0, 1];
  if (skinned) { const a = iHips >= 0 ? bones[iHips].pos : [(mn[0] + mx[0]) / 2, 0, (mn[2] + mx[2]) / 2]; const f = sub(bones[iHead].pos, a); f[1] = 0; if (len(f) > 1e-6) fwd = nrm(f); }
  else { fwd = (mx[2] - mn[2]) >= (mx[0] - mn[0]) ? [0, 0, 1] : [1, 0, 0]; }
  const up = [0, 1, 0], side = nrm(cross(up, fwd));

  const regionOfBone = bones.map(b => boneRegion(b.name));
  // body bone segments: a bone to its body/head child (hips -> chest -> neck -> head)
  const segs = bones.map((b, i) => {
    if (regionOfBone[i] !== 'body') return null;
    const kids = bones.map((c, j) => [c, j]).filter(([c]) => c.parent === i);
    const next = kids.find(([c, j]) => regionOfBone[j] === 'body' || regionOfBone[j] === 'head') || kids.find(([c, j]) => regionOfBone[j] === 'tail');
    const a = b.pos, e = next ? next[0].pos : [a[0] + fwd[0] * size * .1, a[1], a[2] + fwd[2] * size * .1];
    const s = nrm(sub(e, a)), down0 = [0, -1, 0];
    // "down" across the bone: -Y with the bone direction taken out; a nearly upright bone (a long neck) uses its front side
    let down = sub(down0, [s[0] * dot(down0, s), s[1] * dot(down0, s), s[2] * dot(down0, s)]);
    if (len(down) < 0.25) { const fw = sub(fwd, [s[0] * dot(fwd, s), s[1] * dot(fwd, s), s[2] * dot(fwd, s)]); down = len(fw) > 1e-6 ? fw : down0; }
    return { a, e, s, l: len(sub(e, a)), down: nrm(down) };
  });

  // head centre and size, for crest / frill / horn detection
  let hc = null, hr = 0;
  const shareOf = new Float32Array(NR);
  /* The middle of the body's cross-section along each body bone (bones run along the spine, above the real middle):
     points are binned by how far along their bone they sit, and each bin's centroid is the centre a point is measured from. */
  const NB = 24, cen = new Map();
  const binOf = (j, p) => { const sg = segs[j]; const t = Math.max(0, Math.min(sg.l, dot(sub(p, sg.a), sg.s))); return Math.min(NB - 1, Math.floor(t / (sg.l || 1) * NB)); };
  if (skinned) {
    for (let i = 0; i < n; i++) for (let k = 0; k < 4; k++) { const wt = weights[i * 4 + k], j = joints[i * 4 + k]; if (wt < 0.5 || !segs[j]) continue; const key = j * NB + binOf(j, P(i)); let c = cen.get(key); if (!c) cen.set(key, c = [0, 0, 0, 0]); c[0] += pos[i * 3]; c[1] += pos[i * 3 + 1]; c[2] += pos[i * 3 + 2]; c[3]++; }
    for (const c of cen.values()) { c[0] /= c[3]; c[1] /= c[3]; c[2] /= c[3]; }
  }
  const boneShare = i => { shareOf.fill(0); let body = 0, bodyDown = 0;
    for (let k = 0; k < 4; k++) { const wt = weights[i * 4 + k]; if (wt <= 0) continue; const j = joints[i * 4 + k], r = regionOfBone[j]; if (r == null) continue;
      if (r === 'body') { const sg = segs[j]; body += wt; if (sg) { const p = P(i), bi = binOf(j, p); let c = cen.get(j * NB + bi);
          if (!c || c[3] < 8) { const t = Math.max(0, Math.min(sg.l, dot(sub(p, sg.a), sg.s))); c = [sg.a[0] + sg.s[0] * t, sg.a[1] + sg.s[1] * t, sg.a[2] + sg.s[2] * t]; }
          const o = sub(p, c); const along = dot(o, sg.s); const oo = [o[0] - sg.s[0] * along, o[1] - sg.s[1] * along, o[2] - sg.s[2] * along], ol = len(oo) || 1; bodyDown += wt * dot(oo, sg.down) / ol; } }
      else shareOf[RI[r]] += wt; }
    return { body, cos: body > 0 ? bodyDown / body : 0 }; };

  if (skinned) {
    let sx = 0, sy = 0, sz = 0, sw = 0;
    for (let i = 0; i < n; i++) { let hw = 0; for (let k = 0; k < 4; k++) if (regionOfBone[joints[i * 4 + k]] === 'head') hw += weights[i * 4 + k]; if (hw > 0.6) { sx += pos[i * 3]; sy += pos[i * 3 + 1]; sz += pos[i * 3 + 2]; sw++; } }
    if (sw > 50) { hc = [sx / sw, sy / sw, sz / sw]; const ds = []; for (let i = 0; i < n; i += 3) { let hw = 0; for (let k = 0; k < 4; k++) if (regionOfBone[joints[i * 4 + k]] === 'head') hw += weights[i * 4 + k]; if (hw > 0.6) ds.push(len(sub(P(i), hc))); } ds.sort((a, b) => a - b); hr = ds[Math.floor(ds.length * 0.5)] || 0; }
  }

  for (let i = 0; i < n; i++) {
    const o = i * NR, p = P(i);
    if (skinned) {
      const { body, cos } = boneShare(i);
      // belly: the lower side of the body line, softened; the normal adds a little so flanks fade rather than step
      const ny = nor ? nor[i * 3 + 1] : 0;
      const b = smooth(0.15, 0.7, cos - 0.2 * ny);
      w[o + RI.belly] = body * b; w[o + RI.back] = body * (1 - b);
      for (let r = 0; r < NR; r++) if (r !== RI.belly && r !== RI.back) w[o + r] = shareOf[r];
      // crest, frill and horns: head points that stand well out from the head's middle, up, back or to the sides (not
      // the snout, jaw or beak, which point forward and down)
      // points right around the head (cheeks, the base of a frill) follow the head even when the skin weights give them
      // to the neck, so "Head" paints the whole head
      if (hc && hr > 0) { const near = 1 - smooth(1.4 * hr, 2.2 * hr, len(sub(p, hc))); if (near > 0) { const nb = (w[o + RI.back] + w[o + RI.belly]) * near; const keep = 1 - near; w[o + RI.back] *= keep; w[o + RI.belly] *= keep; w[o + RI.head] += nb; } }
      const hw = w[o + RI.head];
      if (hc && hr > 0 && hw > 0) {
        const d = sub(p, hc), dl = len(d);
        if (dl > hr * 1.15) {
          const dn = [d[0] / dl, d[1] / dl, d[2] / dl], f = dot(dn, fwd), u = dn[1], sd = Math.abs(dot(dn, side));
          const outward = smooth(1.15, 1.75, dl / hr);
          const dir = Math.max(smooth(0.2, 0.55, u) * (1 - smooth(0.55, 0.9, f)), smooth(0.15, 0.5, -f) * smooth(-0.35, 0.05, u), smooth(0.6, 0.85, sd) * smooth(-0.2, 0.15, u));
          const c = hw * outward * dir; w[o + RI.crest] = c; w[o + RI.head] = hw - c;
        }
      }
    } else {
      const along = (dot(p, fwd) - Math.min(dot(mn, fwd), dot(mx, fwd))) / (Math.abs(dot(sub(mx, mn), fwd)) || 1);
      const hgt = (p[1] - mn[1]) / ((mx[1] - mn[1]) || 1);
      const head = smooth(0.78, 0.86, along), tail = smooth(0.3, 0.22, along), legs = smooth(0.42, 0.3, hgt) * (1 - head) * (1 - tail);
      const feet = legs * smooth(0.12, 0.05, hgt), bodyW = Math.max(0, 1 - head - tail - legs);
      const ny = nor ? nor[i * 3 + 1] : 0, bel = smooth(0.2, -0.4, ny);
      w[o + RI.head] = head; w[o + RI.tail] = tail; w[o + RI.legs] = legs - feet; w[o + RI.feet] = feet; w[o + RI.belly] = bodyW * bel; w[o + RI.back] = bodyW * (1 - bel);
    }
    let s = 0; for (let r = 0; r < NR; r++) s += w[o + r]; if (s > 0) for (let r = 0; r < NR; r++) w[o + r] /= s; else w[o + RI.back] = 1;
  }
  const tot = new Float64Array(NR); for (let i = 0; i < n; i++) for (let r = 0; r < NR; r++) tot[r] += w[i * NR + r];
  const present = REGION_IDS.filter((r, k) => tot[k] / n > (r === 'crest' ? 0.004 : 0.01));
  return { n, w, present, size, pos, fwd, coverage: Object.fromEntries(REGION_IDS.map((r, k) => [r, Math.round(tot[k] / n * 1000) / 10])) };
}

/* Soften the region shares through space: shares are spread into a coarse 3-D grid, blurred, and read back, so a fade
   follows the body's surface without seams at texture edges. radius in model units. Cached per radius on the field. */
export function fadedShares(field, radius) {
  if (!(radius > 0)) return field.w;
  field._fade = field._fade || new Map(); const key = Math.round(radius / field.size * 1000);
  if (field._fade.has(key)) return field._fade.get(key);
  const { n, w, pos } = field;
  let mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity];
  for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) { const v = pos[i * 3 + k]; if (v < mn[k]) mn[k] = v; if (v > mx[k]) mx[k] = v; }
  const cell = Math.max(radius / 2.5, field.size / 110), D = [0, 1, 2].map(k => Math.max(2, Math.ceil((mx[k] - mn[k]) / cell) + 2));
  const NC = D[0] * D[1] * D[2], C = NR + 1, g = new Float32Array(NC * C);
  const at = (x, y, z) => (z * D[1] + y) * D[0] + x;
  for (let i = 0; i < n; i++) {
    const x = Math.round((pos[i * 3] - mn[0]) / cell), y = Math.round((pos[i * 3 + 1] - mn[1]) / cell), z = Math.round((pos[i * 3 + 2] - mn[2]) / cell);
    const c = at(x, y, z) * C; for (let r = 0; r < NR; r++) g[c + r] += w[i * NR + r]; g[c + NR] += 1;
  }
  // box blur along each axis, twice (close to a gaussian)
  const rad = Math.max(1, Math.round(radius / cell)), tmp = new Float32Array(g.length);
  const pass = (src, dst, axis) => {
    const [dx, dy, dz] = axis === 0 ? [1, 0, 0] : axis === 1 ? [0, 1, 0] : [0, 0, 1], L = D[axis];
    const acc = new Float32Array(C);
    for (let z = 0; z < (axis === 2 ? 1 : D[2]); z++) for (let y = 0; y < (axis === 1 ? 1 : D[1]); y++) for (let x = 0; x < (axis === 0 ? 1 : D[0]); x++) {
      acc.fill(0);
      const idx = t => at(x + dx * t, y + dy * t, z + dz * t) * C;
      for (let t = 0; t <= Math.min(rad, L - 1); t++) { const c = idx(t); for (let r = 0; r < C; r++) acc[r] += src[c + r]; }
      for (let t = 0; t < L; t++) {
        const o = idx(t); for (let r = 0; r < C; r++) dst[o + r] = acc[r];
        const add = t + rad + 1, rem = t - rad;
        if (add < L) { const c = idx(add); for (let r = 0; r < C; r++) acc[r] += src[c + r]; }
        if (rem >= 0) { const c = idx(rem); for (let r = 0; r < C; r++) acc[r] -= src[c + r]; }
      }
    }
  };
  for (let it = 0; it < 2; it++) { pass(g, tmp, 0); pass(tmp, g, 1); pass(g, tmp, 2); g.set(tmp); }
  // read back (trilinear), shares normalised by the point count in the same blur
  const out = new Float32Array(n * NR), s = new Float32Array(C);
  for (let i = 0; i < n; i++) {
    const fx = (pos[i * 3] - mn[0]) / cell, fy = (pos[i * 3 + 1] - mn[1]) / cell, fz = (pos[i * 3 + 2] - mn[2]) / cell;
    const x0 = Math.min(D[0] - 2, Math.floor(fx)), y0 = Math.min(D[1] - 2, Math.floor(fy)), z0 = Math.min(D[2] - 2, Math.floor(fz)), tx = fx - x0, ty = fy - y0, tz = fz - z0;
    s.fill(0);
    for (let c = 0; c < 8; c++) { const ax = c & 1, ay = c >> 1 & 1, az = c >> 2 & 1, k = (ax ? tx : 1 - tx) * (ay ? ty : 1 - ty) * (az ? tz : 1 - tz); if (!k) continue; const o = at(x0 + ax, y0 + ay, z0 + az) * C; for (let r = 0; r < C; r++) s[r] += k * g[o + r]; }
    const o = i * NR;
    if (s[NR] > 1e-6) { let t = 0; for (let r = 0; r < NR; r++) { out[o + r] = s[r] / s[NR]; t += out[o + r]; } for (let r = 0; r < NR; r++) out[o + r] /= t || 1; }
    else for (let r = 0; r < NR; r++) out[o + r] = w[o + r];
  }
  field._fade.set(key, out); return out;
}

/* Spots and stripes: 0..1 per point, only over the back, head, tail, legs and wings (never the belly). */
function patternAt(field, i, pt) {
  const p = [field.pos[i * 3], field.pos[i * 3 + 1], field.pos[i * 3 + 2]], sz = field.size * (0.015 + 0.06 * pt.size);
  if (pt.type === 'stripes') {
    // bands across the body, wavy, thinner towards the edges
    const a = dot(p, field.fwd) / sz, wob = Math.sin(p[1] / sz * 1.3) * 0.35;
    const v = Math.sin((a + wob) * Math.PI);
    return smooth(0.45, 0.75, v);
  }
  // spots: one jittered dot per grid cell, round with a soft rim
  const q = [p[0] / sz, p[1] / sz, p[2] / sz], c = q.map(Math.floor);
  let best = 9;
  for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) for (let dz = -1; dz <= 1; dz++) {
    const X = c[0] + dx, Y = c[1] + dy, Z = c[2] + dz;
    let h = (X * 374761393 + Y * 668265263 + Z * 1274126177) | 0; h = Math.imul(h ^ (h >>> 13), 1274126177); h ^= h >>> 16;
    const r1 = ((h & 1023) / 1023), r2 = ((h >>> 10 & 1023) / 1023), r3 = ((h >>> 20 & 1023) / 1023);
    const d = Math.hypot(X + 0.2 + 0.6 * r1 - q[0], Y + 0.2 + 0.6 * r2 - q[1], Z + 0.2 + 0.6 * r3 - q[2]) / (0.22 + 0.16 * r3);
    if (d < best) best = d;
  }
  return 1 - smooth(0.8, 1.0, best);
}

/* paint -> RGBA per point (linear RGB; A = paint cover). out may be reused. */
export function paintColors(field, paint, out = null) {
  const { n } = field, rgba = out && out.length === n * 4 ? out : new Float32Array(n * 4);
  const p = paint || {}, fade = p.fade == null ? 0.6 : +p.fade;
  const W = fadedShares(field, fade * fade * field.size * 0.09);
  const cols = REGION_IDS.map(r => hexLin(p.regions?.[r]));
  const pt = p.pattern && p.pattern.type && p.pattern.type !== 'none' ? p.pattern : null, pc = pt ? hexLin(pt.color) : null;
  const mask = REGION_IDS.map(r => r === 'belly' || r === 'feet' || r === 'crest' ? 0 : 1);
  for (let i = 0; i < n; i++) {
    let r = 0, g = 0, b = 0, a = 0; const o = i * NR;
    for (let k = 0; k < NR; k++) { const c = cols[k]; if (!c) continue; const s = W[o + k]; r += c[0] * s; g += c[1] * s; b += c[2] * s; a += s; }
    if (a > 1e-4) { r /= a; g /= a; b /= a; }
    if (pt && pc) { let m = 0; for (let k = 0; k < NR; k++) m += W[o + k] * mask[k]; const v = patternAt(field, i, pt) * smooth(0.35, 0.8, m);
      if (v > 0) { if (a < 1e-4) { r = pc[0]; g = pc[1]; b = pc[2]; } else { r += (pc[0] - r) * v; g += (pc[1] - g) * v; b += (pc[2] - b) * v; } a = Math.max(a, v); } }
    rgba[i * 4] = r; rgba[i * 4 + 1] = g; rgba[i * 4 + 2] = b; rgba[i * 4 + 3] = Math.min(1, a);
  }
  return rgba;
}

/* The region a point mostly belongs to (taps on the model). */
export function regionAt(field, i) { let best = 0, bv = -1; for (let k = 0; k < NR; k++) { const v = field.w[i * NR + k]; if (v > bv) { bv = v; best = k; } } return REGION_IDS[best]; }

/* Shader pieces (three.js MeshStandardMaterial onBeforeCompile; the game can use the same lines). The texture's own
   brightness, relative to its average, shades the new colour, so scales, wrinkles and baked shadows stay. */
export const PAINT_GLSL = {
  vertexHead: 'attribute vec4 mfPaint;\nvarying vec4 vMfPaint;\n',
  vertexBody: 'vMfPaint = mfPaint;\n',
  fragmentHead: 'varying vec4 vMfPaint;\nuniform float mfMeanLum;\nuniform float mfDetail;\n',
  fragmentBody: 'if (vMfPaint.a > 0.001) { float mfL = dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722));\n' +
    '  vec3 mfT = vMfPaint.rgb * mix(1.0, clamp(mfL / mfMeanLum, 0.3, 1.7), mfDetail);\n' +
    '  diffuseColor.rgb = mix(diffuseColor.rgb, mfT, vMfPaint.a); }\n',
};
