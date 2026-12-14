/* Hero body v2: thick sculpted clothing on lifeucate-rig-v1, with the fabric detail painted into the atlas (paint.mjs): open zip hoodie over a cream tee with a ribbed hem, hood bunched at the neck,
   kangaroo pocket, sleeves with elbow creases and rolled cream cuffs, baggy jeans with stacked creases and a rolled blue cuff, chunky sneakers with laces and a toe bumper.
   Same rig, one atlas, one material. Tile coordinates follow paint.mjs (a around the part from the front, b down the image). */
import * as THREE from 'three';
import { Mesh, V, grid, tube, tubeZ, ball, capped, pipe, clamp, sm, lerp } from './mesh.mjs';
import { ARM, LEG } from './rig.mjs';
import { htUV } from './paint.mjs';
import { wTorso, wLeg, limbM } from './body.mjs';
const sideV = (v, s) => V(v.x * s, v.y, v.z);
const prof = (keys, y) => { if (y <= keys[0][0]) return keys[0].slice(1); for (let i = 1; i < keys.length; i++) if (y <= keys[i][0]) { const t = (y - keys[i - 1][0]) / (keys[i][0] - keys[i - 1][0]), a = keys[i - 1], b = keys[i]; return [lerp(a[1], b[1], t), lerp(a[2], b[2], t)]; } return keys[keys.length - 1].slice(1); };
/* hoodie silhouette: y, half width, half depth. Boxy and oversized with a flared ribbed hem. */
const HOOD_TORSO = [[0.62, 0.208, 0.138], [0.655, 0.218, 0.146], [0.688, 0.212, 0.144], [0.70, 0.2, 0.138], [0.78, 0.2, 0.134], [0.86, 0.206, 0.13], [0.92, 0.212, 0.126], [0.96, 0.196, 0.116], [0.99, 0.132, 0.092], [1.015, 0.08, 0.07]];
const shadeUp = (a) => (p, n) => clamp(a + (1 - a) * clamp(n.y * 0.5 + 0.5), 0.6, 1);
export function buildHeroBody(spec, o) {
  o = o || {}; const sk = 'skin' + spec.skin, b = spec.build || 1, M = new Mesh(), LD = !!o.lod, N = o.sides || (LD ? 12 : 20), dec = (a) => (LD ? a.filter((_, k) => k % 2 === 0 || k === a.length - 1) : a);
  /* ---- torso (painted hoodie + tee) ---- */
  const ys = dec([0.62, 0.636, 0.655, 0.675, 0.69, 0.70, 0.74, 0.78, 0.82, 0.86, 0.9, 0.94, 0.97, 0.995, 1.015]);
  const rings = ys.map((y) => { const [rx, rz] = prof(HOOD_TORSO, y); return { y, rx: rx * (0.88 + 0.12 * b), rz: rz * (0.94 + 0.06 * b) }; });
  const bT = (y) => clamp((1.0 - y) / 0.38, -0.03, 1);
  tube(M, rings, N, { uvAt: (i, j) => htUV('torso', i / N, bT(ys[j])), shade: shadeUp(0.86), w: wTorso });
  /* neck */
  tube(M, [{ y: 0.99, rx: 0.058, rz: 0.054 }, { y: 1.03, rx: 0.052, rz: 0.05 }, { y: 1.1, rx: 0.05, rz: 0.048 }], 10, { cell: () => sk, shade: shadeUp(0.8), w: wTorso });
  /* hood: a bunched ring around the neck, thickest at the back, with an inner shadow */
  const hoodN = LD ? 12 : 22, hoodM = LD ? 4 : 7;
  grid(M, hoodN, hoodM, (i, j) => { const a = (i / hoodN) * Math.PI * 2, c = Math.cos(a), s = Math.sin(a), back = Math.max(0, -c), rr = (0.034 + 0.03 * back * back) * (1 + 0.1 * Math.sin(a * 5)); const t = (j / hoodM) * Math.PI * 2, cx = 0.122 * s, cz = 0.098 * c, cy = 1.0 + 0.045 * back * back - 0.02 * Math.max(0, c);
    const nx = s * 0.8, nz = c * 0.6, nl = Math.hypot(nx, nz); return V(cx + (nx / nl) * Math.cos(t) * rr, cy + Math.sin(t) * rr, cz + (nz / nl) * Math.cos(t) * rr); },
  { cell: () => 'green_light', shade: (p, n) => clamp(0.9 + 0.1 * n.y - 0.4 * Math.max(0, -(n.x * -p.x + n.z * -p.z) / 0.1) * 0.0 - 0.25 * Math.max(0, (p.x * n.x + p.z * n.z) < 0 ? 1 : 0), 0.5, 1), w: wTorso });
  /* drawstrings and zip pull */
  for (const s of [1, -1]) pipe(M, [V(s * 0.05, 1.0, 0.098), V(s * 0.056, 0.95, 0.118), V(s * 0.06, 0.9, 0.126), V(s * 0.06, 0.85, 0.128), V(s * 0.058, 0.82, 0.128)], 0.0085, 5, { cell: () => 'cream', shade: () => 1, w: wTorso });
  for (const s of [1, -1]) ball(M, V(s * 0.058, 0.806, 0.128), [0.0095, 0.014, 0.0095], 6, 3, { cell: () => 'cream', shade: () => 0.9, w: wTorso });
  /* kangaroo pocket: a raised pad with a lip */
  for (const [sy, ry] of [[0.745, 0.058]]) ball(M, V(0, sy, 0.139), [0.118, ry, 0.03], 14, 6, { uvAt: undefined, cell: () => 'green', shade: (p, n) => clamp(0.8 + 0.2 * (n.y * 0.5 + 0.5) + 0.08 * n.z, 0.6, 1.05), w: wTorso });
  /* ---- legs (painted jeans with stacked creases and a rolled cuff) ---- */
  const LX = 0.098, LN = LD ? 8 : 14, ly = dec([0.7, 0.66, 0.6, 0.52, 0.44, 0.37, 0.31, 0.27, 0.235, 0.205, 0.18, 0.172, 0.15, 0.125, 0.112, 0.1, 0.092]);
  const lr = (y) => { const t = clamp((0.7 - y) / 0.6); let r = 0.1 - 0.011 * t + (y < 0.4 ? 0.0032 * Math.sin(y * 62) * clamp((0.4 - y) / 0.2) * clamp((y - 0.17) / 0.06) : 0); if (y < 0.178) { const k = clamp((0.178 - y) / 0.008) * clamp((y - 0.092) / 0.012); r = 0.098 + 0.014 * k - 0.006 * clamp((0.105 - y) / 0.013); } return r * (0.92 + 0.08 * b); };
  const bL = (y) => clamp((0.69 - y) / 0.598);
  for (const s of [1, -1]) tube(M, ly.map((y) => ({ y, rx: lr(y), rz: lr(y) * 1.02, cx: s * LX, cz: 0.004 * clamp((0.37 - y) / 0.3) })), LN, { uvAt: (i, j) => htUV('jeans', s > 0 ? i / LN : 1 - i / LN, bL(ly[j])), shade: shadeUp(0.84), w: wLeg(s) });
  /* ---- arms: baggy sleeves with a ribbed cuff and a rolled cream tee cuff ---- */
  const fullLen = ARM.upLen + ARM.foLen, aTotal = fullLen + 0.026, SN = LD ? 6 : 10;
  for (const s of [1, -1]) {
    const S = s > 0 ? 'l' : 'r', sh0 = V(ARM.shoulder[0] * s, ARM.shoulder[1], 0), upD = sideV(ARM.up, s), foD = sideV(ARM.fo, s), el = sh0.clone().addScaledVector(upD, ARM.upLen);
    const rUp = (d) => { const t = d / ARM.upLen; return (0.084 + 0.0 * t) * (0.92 + 0.08 * b) * (1 + 0.04 * Math.exp(-Math.pow((t - 0.95) / 0.1, 2))); };
    const U = []; const nU = LD ? 3 : 7; for (let k = 0; k <= nU; k++) { const d = ARM.upLen * (1 - k / nU); U.push({ y: -d, rx: rUp(d) * 1.02, rz: rUp(d) }); }
    const wU = (p) => { const sa = p.clone().sub(sh0).dot(upD), t = sm(ARM.upLen - 0.07, ARM.upLen + 0.02, sa); return t < 0.01 ? [['shoulder_' + S, 1]] : [['shoulder_' + S, 1 - t * 0.55], ['elbow_' + S, t * 0.55]]; };
    const mU = limbM(sh0, upD), Uc = capped(U, 1, 3), aUp = (r) => -r.y;
    tube(M, Uc, SN, { m: mU, uvAt: (i, j) => htUV('sleeve', s > 0 ? i / SN : 1 - i / SN, clamp(aUp(Uc[j]) / aTotal, 0, 1)), shade: shadeUp(0.84), w: wU });
    /* forearm: stacked bunching near the wrist, ribbed cuff step, cream cuff step */
    const k0 = 0.92 + 0.08 * b, rF = (d0) => { const d = d0 * 0.185 / ARM.foLen; let r = (0.086 - 0.012 * d / ARM.foLen) * k0; if (d > 0.04 && d < 0.148) r += 0.0016 * Math.sin(d * 105 + 0.6) * clamp((d - 0.04) / 0.03) * clamp((0.148 - d) / 0.02); if (d >= 0.15) r = 0.07 * k0; if (d >= 0.184) r = 0.0745 * k0; if (d > 0.208) r -= 0.004 * clamp((d - 0.208) / 0.003); return r; };
    const dF = dec([0, 0.04, 0.08, 0.11, 0.13, 0.146, 0.149, 0.152, 0.17, 0.182, 0.185, 0.19, 0.2, 0.208, 0.211]).map((d) => d * ARM.foLen / 0.185), F = dF.map((d) => ({ y: -d, rx: rF(d), rz: rF(d) * 0.98 }));
    const wF = (p) => { const sa = p.clone().sub(el).dot(foD), tE = sm(0.07, 0.0, sa), tH = sm(ARM.foLen - 0.01, ARM.foLen + 0.02, sa), eb = 'elbow_' + S, sb = 'shoulder_' + S, hb = 'hand_' + S; const wa = tE * 0.5, we = (1 - tE) * (1 - tH) + tE * 0.5, wh = tH; return [[sb, wa], [eb, we], [hb, wh]].filter((x) => x[1] > 0.001); };
    ball(M, el, [0.084 * k0, 0.082 * k0, 0.084 * k0], 10, 6, { cell: () => 'green', shade: shadeUp(0.84), w: () => [['elbow_' + S, 1]] });                         /* elbow joint cover (hides the polygon seam when the arm bends) */
    const mF = limbM(el, foD), Fc = capped(F, 2, 1);
    tube(M, Fc, SN, { m: mF, uvAt: (i, j) => htUV('sleeve', s > 0 ? i / SN : 1 - i / SN, clamp((ARM.upLen - Fc[j].y) / aTotal, 0, 1)), shade: shadeUp(0.84), w: wF });
  }
  return M;
}
/* chunky sneaker, +Z toe, origin on the floor under the ankle (same frame as extremities.buildShoe). Returns a Mesh with swatch cells. */
export function buildChunkyShoe(cols, lod) {
  const M = new Mesh(), up = cols.upper, so = cols.sole || 'sole', ac = cols.accent || 'white', sH = 0.036;
  const Z = [-0.078, -0.066, -0.04, 0.0, 0.05, 0.1, 0.15, 0.19, 0.222, 0.238], RX = [0, 0.04, 0.052, 0.056, 0.058, 0.06, 0.058, 0.05, 0.036, 0], TOP = [0.07, 0.112, 0.118, 0.108, 0.094, 0.085, 0.078, 0.07, 0.06, 0.05];
  tubeZ(M, Z.map((z, k) => { const end = k === 0 || k === Z.length - 1, top = TOP[k], bot = sH - 0.006; return { z, rx: RX[k], ry: end ? 0 : (top - bot) / 2, cy: (top + bot) / 2 }; }), lod ? 8 : 14, { cell: (j) => (j >= (lod ? 4 : 7) ? ac : up), shade: (p, n) => 0.78 + 0.22 * clamp(n.y * 0.5 + 0.5) });
  /* white toe bumper */
  ball(M, V(0, 0.056, 0.188), [0.056, 0.036, 0.05], 12, 5, { cell: () => 'white', shade: (p, n) => 0.84 + 0.16 * clamp(n.y * 0.5 + 0.5) });
  /* chunky sole with a mid-sole step */
  tubeZ(M, Z.map((z, k) => { const end = k === 0 || k === Z.length - 1; return { z: z + (k === 0 ? -0.01 : k === Z.length - 1 ? 0.012 : 0), rx: end ? 0 : RX[k] + 0.008, ry: end ? 0 : sH / 2, cy: sH / 2 }; }), lod ? 8 : 14, { cell: () => so, shade: (p, n) => 0.84 + 0.16 * clamp(p.y / sH) });
  ball(M, V(0, 0.118, -0.034), [0.036, 0.014, 0.036], 10, 4, { cell: () => 'green_dark', shade: () => 0.9 });                 /* padded collar */
  ball(M, V(0, 0.108, 0.036), [0.026, 0.014, 0.05], 8, 4, { cell: () => 'green_light', shade: () => 1 });                  /* tongue */
  for (const z of [0.022, 0.054, 0.086]) ball(M, V(0, 0.1 - (z - 0.022) * 0.3, z), [0.032, 0.006, 0.0072], 7, 3, { cell: () => 'white', shade: () => 1 });   /* laces */
  for (const sx of [1, -1]) ball(M, V(sx * 0.058, 0.07, 0.0), [0.008, 0.02, 0.07], 6, 3, { cell: () => 'white', shade: () => 1 });                              /* side flash */
  return M;
}
