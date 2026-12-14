/* Chibi body: pelvis + torso, legs, arms and swappable outfit layers, authored in rest-pose world space (A-pose) and weighted to lifeucate-rig-v1 bones.
   Outfits are colour and shape bands on the body tubes (so no separate garment shell doubles the triangle count), plus a few small add-on pieces
   (hood, pocket, bib, apron, vest, belt, stethoscope). All colours come from the one atlas. */
import * as THREE from 'three';
import { Mesh, V, grid, tube, tubeZ, ball, capped, pipe, strip, clamp, sm, lerp } from './mesh.mjs';
import { ARM, LEG, bonePos } from './rig.mjs';
import { tileUV } from './atlas.mjs';
export const lin = (keys, y) => { if (y <= keys[0][0]) return keys[0].slice(1); for (let i = 1; i < keys.length; i++) if (y <= keys[i][0]) { const t = (y - keys[i - 1][0]) / (keys[i][0] - keys[i - 1][0]), a = keys[i - 1], b = keys[i]; return [lerp(a[1], b[1], t), lerp(a[2], b[2], t)]; } return keys[keys.length - 1].slice(1); };
/* torso half-widths (rx, rz) by height */
export const TORSO = [[0.54, 0.05, 0.03], [0.6, 0.15, 0.085], [0.66, 0.165, 0.098], [0.73, 0.15, 0.1], [0.8, 0.13, 0.098], [0.87, 0.142, 0.106], [0.93, 0.158, 0.11], [0.97, 0.166, 0.104], [1.0, 0.116, 0.078], [1.03, 0.058, 0.054], [1.09, 0.054, 0.052]];
const sh = (a = 0.8) => (p, n) => clamp(a + (1 - a) * clamp(n.y * 0.5 + 0.5), 0.55, 1);
export const wTorso = (p) => { const y = p.y; if (y < 0.7) return [['hips', 1]]; if (y < 0.78) { const t = sm(0.7, 0.78, y); return [['hips', 1 - t], ['spine', t]]; } if (y < 0.8) return [['spine', 1]]; if (y < 0.9) { const t = sm(0.8, 0.9, y); return [['spine', 1 - t], ['chest', t]]; } if (y < 1.02) return [['chest', 1]]; if (y < 1.07) { const t = sm(1.02, 1.07, y); return [['chest', 1 - t], ['neck', t]]; } return [['neck', 1]]; };
export const wLeg = (s) => (p) => { const y = p.y, S = s > 0 ? 'l' : 'r'; if (y > 0.4) return [['thigh_' + S, 1]]; if (y > 0.33) { const t = sm(0.4, 0.33, y); return [['thigh_' + S, t], ['knee_' + S, 1 - t]]; } if (y > 0.15) return [['knee_' + S, 1]]; const t = sm(0.15, 0.1, y); return [['knee_' + S, 1 - t], ['foot_' + S, t]]; };
export const limbM = (origin, dir) => new THREE.Matrix4().compose(origin, new THREE.Quaternion().setFromUnitVectors(V(0, -1, 0), dir), V(1, 1, 1));
const sideV = (v, s) => V(v.x * s, v.y, v.z);
export function buildBody(spec) {
  const { top, bottom, skin } = spec.outfit, sk = 'skin' + spec.skin, b = spec.build || 1, bl = 1 + (b - 1) * 0.55, M = new Mesh();
  const topC = top.color, topStripe = top.stripe;
  /* ---------------- torso ---------------- */
  const hemY = top.hemY === undefined ? 0.7 : top.hemY, grow = top.grow || 0, ys = [0.6, 0.64, hemY - 0.002, hemY + 0.04, 0.8, 0.87, 0.93, 0.97, 1.0, 1.03, 1.09].filter((v, i, a) => i === 0 || v > a[i - 1] + 0.001);
  const rings = ys.map((y) => { const [rx, rz] = lin(TORSO, y), g = y >= hemY - 0.004 ? 1 + grow * sm(hemY - 0.01, hemY + 0.12, y) : 1; return { y, rx: rx * b * g * 1.05, rz: rz * (1 + (b - 1) * 0.6) * g }; });
  const torsoCell = (j, i) => { const y = (ys[j] + ys[j + 1]) / 2; if (y > 1.0) return y < 1.03 && top.collar ? top.collar : sk; if (y < hemY - 0.003) return bottom.color; if (y < hemY + 0.04 && top.hem) return top.hem; if (top.tile && y > hemY && !(top.collar && y < 1.03)) return null; const ang = (i / 12) * 360; if (topStripe && topStripe.torso && y > hemY && (Math.abs(ang - 90) < 31 || Math.abs(ang - 270) < 31)) return topStripe.color; return topC; };
  const tile = top.tile ? (name) => name : null;
  const rep = top.rep || 1;
  tube(M, rings, 12, { cell: (j, i) => torsoCell(j, i), uvAt: top.tile ? (i, j) => tileUV(top.tile, (i / 12) * rep, clamp((rings[j].y - 0.6) / 0.5) * rep) : undefined, shade: (p, n) => (p.y < 0.66 ? 0.84 : sh(0.78)(p, n)), w: wTorso }); /* pelvis underside is lit like the legs, so no dark V seam from behind */
  /* ---------------- legs ---------------- */
  const wide = bottom.wide || 1, cuffY = 0.125;
  for (const s of [1, -1]) {
    const lys = [0.69, 0.645, 0.56, 0.47, 0.4, 0.34, 0.27, 0.2, 0.15, 0.125, 0.092];
    const prof = (y) => { const t = clamp((0.69 - y) / 0.6); const r = 0.094 - 0.014 * t; return r * bl * (1 + (wide - 1) * (0.4 + 0.6 * t)) * (bottom.taper ? 1 - bottom.taper * t : 1); };
    const r2 = lys.map((y) => ({ y, rx: prof(y) * (y < 0.14 ? 1 : 1) * (y > 0.65 ? 1.0 : 1), rz: prof(y) * 1.02, cx: s * LEG.x }));
    const cell = (j, i) => { const y = (lys[j] + lys[j + 1]) / 2; if (bottom.stripe && y > cuffY && (i === 2 || i === 7)) return bottom.stripe; if (y < cuffY) return bottom.sock || 'white'; if (bottom.long === false && y < bottom.hemY) return y < 0.2 ? bottom.sock || 'white' : sk; if (y < cuffY + 0.04 && bottom.cuff) return bottom.cuff; return bottom.color; };
    tube(M, r2, 10, { cell, shade: sh(0.76), w: wLeg(s) });
    void 0;
  }
  /* ---------------- arms ---------------- */
  const sleeve = top.sleeve === undefined ? 1 : top.sleeve, fullLen = ARM.upLen + ARM.foLen, sleeveEnd = sleeve * fullLen + 0.03;
  for (const s of [1, -1]) {
    const S = s > 0 ? 'l' : 'r', sh0 = V(ARM.shoulder[0] * s, ARM.shoulder[1], 0), upD = sideV(ARM.up, s), foD = sideV(ARM.fo, s), el = sh0.clone().addScaledVector(upD, ARM.upLen);
    const gr = 1 + (top.sleeveGrow || 0), r = (t) => (0.068 - 0.01 * t) * bl * gr;
    const cellAt = (sAlong, i) => { if (sAlong > sleeveEnd) return sk; if (sAlong > sleeveEnd - 0.035 && top.cuff && sleeve > 0.1) return top.cuff; if (topStripe && topStripe.arm && ((i / 8) * 360 > 250 && (i / 8) * 360 < 290 || (i / 8) * 360 > 70 && (i / 8) * 360 < 110)) return topStripe.color; return top.tile ? null : (top.sleeveColor || topC); };
    // upper arm (rings ascending from elbow to shoulder, y = -distance)
    const U = []; const nU = 5; for (let k = 0; k <= nU; k++) { const d = ARM.upLen * (1 - k / nU); U.push({ y: -d, rx: r(d / fullLen) * (1 + (k === nU ? 0.08 : 0)), rz: r(d / fullLen) }); }
    const wU = (p) => { const sa = p.clone().sub(sh0).dot(upD), t = sm(ARM.upLen - 0.07, ARM.upLen + 0.02, sa); return t < 0.01 ? [['shoulder_' + S, 1]] : [['shoulder_' + S, 1 - t * 0.55], ['elbow_' + S, t * 0.55]]; };
    const mU = limbM(sh0, upD), mUinv = mU.clone().invert();
    const armUV = (n) => (i, j) => tileUV(top.tile, (i / 8) * (top.armRep || 2), (j / n) * (top.armRep || 2));
    tube(M, capped(U, 2, 3), 8, { m: mU, uvAt: top.tile ? armUV(capped(U, 2, 3).length - 1) : undefined, cell: (j, i) => { const rr = capped(U, 2, 3), y = -((rr[j].y + rr[j + 1].y) / 2); return cellAt(-(rr[j].y + rr[j + 1].y) / 2, i); }, shade: sh(0.76), w: wU });
    // forearm
    const F = []; const nF = 4; for (let k = 0; k <= nF; k++) { const d = ARM.foLen * (1 - k / nF); F.push({ y: -d, rx: r(0.55 + 0.45 * (1 - d / ARM.foLen)) * 0.98 * (k === 0 ? 0.92 : 1), rz: r(0.55 + 0.45 * (1 - d / ARM.foLen)) * 0.98 }); }
    const mF = limbM(el, foD), wF = (p) => { const sa = p.clone().sub(el).dot(foD), tE = sm(0.07, 0.0, sa), tH = sm(ARM.foLen - 0.03, ARM.foLen + 0.01, sa), eb = 'elbow_' + S, sb = 'shoulder_' + S, hb = 'hand_' + S; const wa = tE * 0.5, we = (1 - tE) * (1 - tH) + tE * 0.5, wh = tH; return [[sb, wa], [eb, we], [hb, wh]].filter((x) => x[1] > 0.001); };
    tube(M, capped(F, 2, 2), 8, { m: mF, uvAt: top.tile ? armUV(capped(F, 2, 2).length - 1) : undefined, cell: (j, i) => { const rr = capped(F, 2, 2), sa = ARM.upLen - (rr[j].y + rr[j + 1].y) / 2; return cellAt(sa, i); }, shade: sh(0.76), w: wF });
  }
  return M;
}
/* ---- add-on pieces (world rest-pose space, weighted to torso bones) ---- */
export function torsoPoint(y, th, push, b = 1, g = 1) { const [rx, rz] = lin(TORSO, y); return V(Math.sin(th) * rx * b * g + Math.sin(th) * push, y, Math.cos(th) * rz * (1 + (b - 1) * 0.6) * g + Math.cos(th) * push); }
export function patch(M, y0, y1, th0, th1, nu, nv, push, cell, b, g, o) { o = o || {}; grid(M, nu, nv, (i, j) => torsoPoint(lerp(y0, y1, j / nv), lerp(th0, th1, i / nu), push, b, g), { closeU: false, cell: typeof cell === 'function' ? cell : () => cell, shade: o.shade || sh(0.82), w: wTorso, out: (p) => V(p.x, 0, p.z + 0.001), normal: undefined }); }
export const EXTRAS = {
  hood: (M, o) => { const path = []; for (let k = 0; k <= 12; k++) { const a = lerp(0.42, Math.PI * 2 - 0.42, k / 12), back = (1 - Math.cos(a)) / 2; path.push(V(Math.sin(a) * (0.112 + 0.03 * back), 1.0 + 0.0 + 0.045 * back - 0.02 * (1 - back), Math.cos(a) * (0.096 + 0.04 * back))); } pipe(M, path, (t) => { const back = (1 - Math.cos(0.42 + t * (Math.PI * 2 - 0.84))) / 2; return [0.026 + 0.02 * back, 0.03 + 0.03 * back]; }, 8, { cell: () => o.color, shade: sh(0.72), w: (p) => [['chest', 0.6], ['neck', 0.4]] }); },
  pocket: (M, o) => { ball(M, V(0, 0.775, 0.108 * 1.1 + 0.01), [0.094, 0.05, 0.02], 10, 5, { cell: () => o.color, shade: sh(0.8), w: wTorso }); },
  drawstrings: (M, o) => { for (const s of [1, -1]) pipe(M, [V(s * 0.034, 0.97, 0.1), V(s * 0.04, 0.93, 0.112), V(s * 0.042, 0.88, 0.118), V(s * 0.04, 0.84, 0.118)], 0.0075, 5, { cell: () => 'cream', shade: () => 1, w: wTorso }); },
  vneck: (M, o) => { grid(M, 1, 3, (i, j) => { const t = j / 3, y = lerp(1.015, 0.935, t), hw = 0.055 * (1 - t); const x = (i ? hw : -hw); return V(x, y, torsoPoint(y, 0, 0.004, 1, 1 + 0.07 * 1).z + 0.0); }, { closeU: false, cell: () => o.skin, shade: () => 0.95, w: wTorso, out: () => V(0, 0, 1), normal: () => V(0, 0.1, 1).normalize() }); },
  bib: (M, o) => { patch(M, 0.66, 0.9, -0.62, 0.62, 6, 3, 0.012, o.color, o.b, 1.04); for (const s of [1, -1]) strip(M, [V(s * 0.085, 0.9, 0.108), V(s * 0.1, 0.95, 0.088), V(s * 0.11, 0.995, 0.02), V(s * 0.12, 1.01, -0.05), V(s * 0.1, 0.95, -0.1), V(s * 0.09, 0.85, -0.113)], () => 0.016, () => V(0, 0, 1), { name: o.color, shade: () => 0.9, w: wTorso, out: (p) => V(p.x, 1, 0) }); },
  apron: (M, o) => { patch(M, 0.5, 0.86, -0.9, 0.9, 8, 4, 0.014, o.color, o.b, 1.05); patch(M, 0.86, 0.95, -0.45, 0.45, 5, 1, 0.014, o.color, o.b, 1.05); },
  vest: (M, o) => { const g = 1.05, P = 0.026, segs = [[-1.2, -0.16], [0.16, 1.2], [2.0, 4.3]]; for (const [a, c] of segs) { patch(M, 0.69, 0.99, a, c, 6, 4, P, o.color, o.b, g, { shade: sh(0.84) }); for (const y of [0.76, 0.86]) patch(M, y, y + 0.03, a, c, 6, 1, P + 0.004, 'silver', o.b, g, { shade: () => 1 }); } },
  belt: (M, o) => { tube(M, [{ y: 0.675, rx: lin(TORSO, 0.675)[0] * o.b * 1.05 + 0.006, rz: lin(TORSO, 0.675)[1] * (1 + (o.b - 1) * 0.6) * 1.05 + 0.006 }, { y: 0.715, rx: lin(TORSO, 0.715)[0] * o.b * 1.05 + 0.006, rz: lin(TORSO, 0.715)[1] * (1 + (o.b - 1) * 0.6) * 1.05 + 0.006 }], 12, { cell: () => o.color, shade: () => 0.95, w: wTorso }); for (const s of [1, -1]) ball(M, V(s * 0.125 * o.b, 0.64, 0.05), [0.03, 0.045, 0.03], 7, 4, { cell: () => 'leather', shade: sh(0.8), w: wTorso }); },
  stethoscope: (M, o) => { pipe(M, [V(-0.075, 1.0, 0.0), V(-0.06, 1.0, 0.075), V(-0.03, 0.96, 0.115), V(0, 0.9, 0.125), V(0.03, 0.96, 0.115), V(0.06, 1.0, 0.075), V(0.075, 1.0, 0.0)], 0.0085, 5, { cell: () => 'charcoal', shade: () => 0.95, w: wTorso }); ball(M, V(0.04, 0.8, 0.128), [0.021, 0.021, 0.01], 8, 3, { cell: () => 'metal', shade: () => 1, w: wTorso }); },
  buttons: (M, o) => { for (const y of [0.74, 0.8, 0.86, 0.92]) for (const s of [1, -1]) ball(M, V(s * 0.03, y, torsoPoint(y, 0, 0.0, o.b, 1 + o.grow).z + 0.003), [0.011, 0.011, 0.007], 6, 3, { cell: () => 'white', shade: () => 1, w: wTorso }); },
  collar_shirt: (M, o) => { for (const s of [1, -1]) strip(M, [V(s * 0.01, 1.03, 0.07), V(s * 0.045, 1.03, 0.065), V(s * 0.08, 1.01, 0.04)], () => 0.02, () => V(0, 1, 0), { name: o.color, shade: () => 1, w: wTorso, out: () => V(0, 0.4, 1) }); },
  varsity_trim: (M, o) => { tube(M, [{ y: 0.66, rx: lin(TORSO, 0.66)[0] * o.b * 1.16, rz: lin(TORSO, 0.66)[1] * 1.14 }, { y: 0.72, rx: lin(TORSO, 0.72)[0] * o.b * 1.14, rz: lin(TORSO, 0.72)[1] * 1.12 }], 12, { cell: () => o.color, shade: () => 0.9, w: wTorso }); },
  tool_pouch: (M, o) => { for (const s of [1, -1]) ball(M, V(s * 0.13 * o.b, 0.62, 0.0), [0.036, 0.05, 0.05], 8, 4, { cell: () => 'leather', shade: sh(0.8), w: wTorso }); },
  cargo_pocket: (M, o) => { for (const s of [1, -1]) ball(M, V(s * (LEG.x + 0.066 * (o.wide || 1) * 1.0), 0.5, 0.0), [0.018, 0.07, 0.05], 8, 4, { cell: () => o.color, shade: sh(0.8), w: (p) => [['thigh_' + (s > 0 ? 'l' : 'r'), 1]] }); },
  tunic: (M, o) => { const ys = [0.84, 0.76, 0.66, 0.56, 0.46, 0.38, 0.3], RX = [0.15, 0.162, 0.178, 0.2, 0.222, 0.238, 0.252], RZ = [0.115, 0.122, 0.136, 0.152, 0.168, 0.18, 0.19], rr = ys.map((y, k) => ({ y, rx: RX[k] * (0.85 + 0.15 * o.b), rz: RZ[k] })); tube(M, rr, 14, { cell: (j) => (j === ys.length - 2 ? o.hem : null), uvAt: (i, j) => tileUV(o.tile, (i / 14) * 1, (j / (ys.length - 1)) * 0.8), shade: sh(0.78), w: (p) => (p.y > 0.66 ? [['spine', 1]] : [['hips', 1]]) }); },
};
