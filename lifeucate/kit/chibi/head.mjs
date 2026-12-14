/* Chibi head in the head-centre frame (origin at the middle of the head, +Z forward, +Y up). Big, rounded, wide cheeks, soft chin, no neck seam.
   Face is geometry on the one atlas: two painted eye discs, brows, nose, mouth (smile or grin), cheek blush and ears. */
import * as THREE from 'three';
import { Mesh, V, grid, tube, ball, strip, disc, clamp, sm, lerp } from './mesh.mjs';
import { tileUV } from './atlas.mjs';
import { htUV, almond } from './paint.mjs';
export const AX = 0.218, AY = 0.205, AZ = 0.208;
/* surface point for azimuth th (0 = forward) and elevation ph (radians) */
export function HP(th, ph, push = 0) {
  const dx = Math.sin(th) * Math.cos(ph), dy = Math.sin(ph), dz = Math.cos(th) * Math.cos(ph), down = Math.max(0, -dy), jaw = Math.pow(down, 1.5), cheek = 0.05 * Math.exp(-Math.pow((ph + 0.28) / 0.38, 2));
  const p = V(dx * (1 - 0.17 * jaw) * AX * (1 + cheek), dy * AY * (dy < 0 ? 0.97 : 1), dz * (1 - 0.06 * jaw) * AZ), n = V(p.x / (AX * AX), p.y / (AY * AY), p.z / (AZ * AZ)).normalize(); return p.addScaledVector(n, push);
}
export const headNormal = (p) => V(p.x / (AX * AX), p.y / (AY * AY), p.z / (AZ * AZ)).normalize();
/* point on the face from tangent-plane offsets x (right) and y (up) in metres */
export function onFace(x, y, push = 0, th0 = 0) {
  const ph = Math.asin(clamp(y / AY, -0.999, 0.999)), ext = AX * Math.cos(ph) * (1 + 0.05 * Math.exp(-Math.pow((ph + 0.28) / 0.38, 2))); const th = Math.asin(clamp(x / ext, -0.999, 0.999)) + th0; return HP(th, ph, push);
}
export function headShade(p, n) { const up = n.y * 0.5 + 0.5; const under = sm(-0.05, -0.19, p.y) * 0.16; return clamp(0.9 + 0.1 * up - under, 0.6, 1); }
export function buildHead(spec, bone) {
  const M = new Mesh(), sk = 'skin' + spec.skin, w = (p) => [[bone, 1]], ws = bone ? w : undefined;
  const rings = []; const NV = 14; for (let j = 0; j <= NV; j++) { const ph = -Math.PI / 2 + (j / NV) * Math.PI; const q = HP(0, ph), r = HP(Math.PI / 2, ph); rings.push({ y: q.y, rx: Math.abs(r.x), rz: Math.abs(q.z), ph }); }
  // head shell: tube with the exact HP shape (cheek/jaw shaping) per ring
  grid(M, 22, NV, (i, j) => { const th = (i / 22) * Math.PI * 2, ph = -Math.PI / 2 + (j / NV) * Math.PI; return HP(th, ph); }, { cell: () => sk, shade: headShade, w: ws });
  // ears
  if (spec.hero) for (const s of [1, -1]) { ball(M, V(s * (AX + 0.002), -0.004, -0.012), [0.022, 0.05, 0.036], 10, 6, { cell: () => sk, shade: (p, n) => 0.84 + 0.14 * (n.y * 0.5 + 0.5), w: ws }); ball(M, V(s * (AX + 0.019), -0.006, -0.004), [0.005, 0.03, 0.02], 8, 4, { cell: () => 'blush' + spec.skin, shade: () => 0.9, w: ws }); }
  else for (const s of [1, -1]) ball(M, V(s * (AX - 0.004), -0.012, -0.005), [0.017, 0.036, 0.03], 8, 5, { cell: () => sk, shade: (p, n) => 0.82 + 0.12 * (n.y * 0.5 + 0.5), w: ws });
  // nose
  if (spec.hero) { ball(M, HP(0, -0.3, 0.008), [0.026, 0.022, 0.026], 10, 5, { cell: () => sk, shade: (p, n) => 0.9 + 0.1 * n.y, w: ws }); for (const s of [1, -1]) ball(M, HP(s * 0.1, -0.3, 0.003), [0.012, 0.014, 0.014], 6, 3, { cell: () => sk, shade: (p, n) => 0.88 + 0.1 * n.y, w: ws }); }
  else ball(M, HP(0, -0.30, 0.004), [0.021, 0.019, 0.02], 8, 4, { cell: () => sk, shade: (p, n) => 0.92 + 0.08 * n.y, w: ws });
  // eyes: painted discs on the head surface, 48 triangles each
  const eyeTile = 'eye_' + (spec.eyes || 'brown'), ew = 0.047, eh = 0.056, ex = 0.077, ey = -0.012;
  if (spec.hero) heroEyes(M, spec, ws); else
  for (const s of [1, -1]) disc(M, ew, eh, 16, 2, (x, y) => onFace(s * ex + x, ey + y, 0.0035), { tile: (a, b) => tileUV(eyeTile, s > 0 ? a : 1 - a, b), shade: () => 1, w: ws });
  // brows (hair colour), cheeks (blush)
  const browCell = spec.browCell || spec.hair?.color || 'hair_darkbrown';
  for (const s of [1, -1]) { const pts = [], N = 5; for (let k = 0; k <= N; k++) { const t = k / N, x = s * (ex - 0.035 + 0.07 * t), y = (spec.hero ? 0.07 : 0.064) + (spec.hero ? 0.012 : 0.008) * Math.sin(t * Math.PI) - (spec.brow || 0) * 0.012 * (s > 0 ? t : t) * 0 + (spec.browTilt || 0) * 0.014 * (t - 0.5) * s * -1; pts.push(onFace(x, y, 0.003)); } strip(M, pts, spec.hero ? (t) => 0.0135 * (1 - 0.55 * Math.pow(Math.abs(t - 0.4) / 0.6, 1.5)) + 0.002 : (t) => 0.0075 * (1 - 0.35 * Math.abs(t - 0.45)) + 0.002, () => V(0, 1, 0), { name: browCell, shade: () => 1, w: ws, out: (p) => headNormal(p) }); }
  for (const s of [1, -1]) disc(M, 0.026, 0.017, 8, 1, (x, y) => onFace(s * 0.128 + x, -0.07 + y, 0.002), { name: 'blush' + spec.skin, shade: () => 1, w: ws });
  // mouth
  const lip = 'lip' + spec.skin; const my = -0.108;
  if ((spec.mouth || 'smile') === 'grin') {
    const N = 8; const pts = [], pts2 = []; for (let k = 0; k <= N; k++) { const t = k / N, x = (t - 0.5) * 0.1; pts.push(onFace(x, my + 0.014 * Math.pow(2 * t - 1, 2), 0.003)); pts2.push(onFace(x * 0.86, my + 0.014 * Math.pow(2 * t - 1, 2) - 0.042 * Math.sqrt(1 - Math.pow(2 * t - 1, 2)) - 0.0, 0.003)); }
    grid(M, N, 1, (i, j) => (j ? pts2[i] : pts[i]), { closeU: false, cell: () => 'mouth', shade: () => 1, w: ws, out: (p) => headNormal(p) });
    const tp = []; for (let k = 0; k <= 4; k++) { const t = k / 4, x = (t - 0.5) * 0.05; tp.push(onFace(x, my - 0.022 - 0.006 * Math.pow(2 * t - 1, 2), 0.0034)); } strip(M, tp, () => 0.0075, () => V(0, 1, 0), { name: 'tongue', shade: () => 1, w: ws, out: (p) => headNormal(p) });
    const teeth = []; for (let k = 0; k <= 4; k++) { const t = k / 4, x = (t - 0.5) * 0.085; teeth.push(onFace(x, my - 0.0045 + 0.013 * Math.pow(2 * t - 1, 2), 0.0036)); } strip(M, teeth, () => 0.0042, () => V(0, 1, 0), { name: 'teeth', shade: () => 1, w: ws, out: (p) => headNormal(p) });
  } else {
    const pts = []; const N = 6; for (let k = 0; k <= N; k++) { const t = k / N, x = (t - 0.5) * 0.074 + (spec.smirk || 0) * 0.01 * (t - 0.5), y = my + 0.017 * Math.pow(2 * t - 1, 2) + (spec.smirk || 0) * 0.006 * (t - 0.5); pts.push(onFace(x, y, 0.0028)); }
    strip(M, pts, (t) => 0.0042 * (1 - Math.pow(2 * t - 1, 4)) + 0.0012, () => V(0, 1, 0), { name: 'mouth', shade: () => 1, w: ws, out: (p) => headNormal(p) });
  }
  return M;
}

/* almond eyes painted in a tile (outer corner +X in tile space, shared by both eyes), plus lid crease and lash flick strips */
function heroEyes(M, spec, ws) {
  const col = spec.eyes || 'brown', hw = 0.05, hh = 0.066, ex = 0.077, ey = -0.008, N = 26, R = 3;
  for (const s of [1, -1]) {
    const at = (X, Y, push) => onFace(s * (ex + X * hw), ey + Y * hh, push);
    grid(M, N, R, (i, j) => { const ang = (i / N) * Math.PI * 2, X = Math.cos(ang), e = almond(X), Y = Math.sin(ang) >= 0 ? e.yu : e.yl, r = j / R; return at(X * r, Y * r, 0.0035); },
      { uvAt: (i, j) => { const ang = (i / N) * Math.PI * 2, X = Math.cos(ang), e = almond(X), Y = Math.sin(ang) >= 0 ? e.yu : e.yl, r = j / R; return htUV('eyea_' + col, 0.5 + 0.5 * X * r, 0.5 - (Y * r) / 1.4); }, shade: () => 1, w: ws, out: (p) => headNormal(p) });
    const crease = [], flick = []; for (let k = 0; k <= 8; k++) { const t = k / 8, X = -0.95 + 1.9 * t, e = almond(X); crease.push(at(X, e.yu + 0.15 + 0.05 * Math.sin(t * Math.PI), 0.0032)); }
    strip(M, crease, (t) => 0.0032 * Math.sin(Math.PI * t) + 0.0006, () => V(0, 1, 0), { name: 'hair_darkbrown', shade: () => 0.95, w: ws, out: (p) => headNormal(p) });
    for (let k = 0; k <= 6; k++) { const t = k / 6; flick.push(at(0.88 + 0.32 * t, almond(0.88).yu + 0.02 + 0.22 * t * t + 0.1 * t, 0.0034)); }
    strip(M, flick, (t) => 0.0068 * (1 - t) + 0.0004, () => V(0, 1, 0), { name: 'black', shade: () => 1, w: ws, out: (p) => headNormal(p) });
  }
}
