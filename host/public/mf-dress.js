/* ModelForge dress room (Edgar 2026-11-29: "a dress room for all characters and people").
   Any model with a humanoid skeleton (hips, head, both upper arms and both thighs) can wear the shared closet: hair, hats,
   tops, bottoms and shoes made on Cohen's rig, plus glasses and sunglasses. A closet piece is fitted to the other body
   in the browser, never saved into the model:
     - every bone of the piece is matched by name to the wearer's bone (fingers fall back to the hand, a missing chest to
       the spine; "mixamorig:LeftArm"-style names are understood too),
     - each vertex keeps where it sat along its bone and how far out it sat from Cohen's own body (measured on Cohen and
       stored in the closet file as "ref"), measured across and front-to-back, so the piece follows a taller, wider,
       rounder or A-posed body instead of being pasted on at Cohen's size,
     - the fitted piece is skinned to the wearer's own bones, so it moves with every clip.
   One-piece models (one mesh for skin and clothes, e.g. cohen_full13_talk) are split in the browser into hair, top,
   bottoms and shoes where it can be told apart: by the bone each part follows and by whether its colour is skin
   (skin tone is read off the hands). The split pieces can be recoloured; fitted pieces are worn over them. */
import * as THREE from 'three';

export const CAN = ['hips', 'spine', 'chest', 'neck', 'head', 'upperarm.L', 'forearm.L', 'hand.L', 'upperarm.R', 'forearm.R', 'hand.R',
  'thigh.L', 'shin.L', 'foot.L', 'thigh.R', 'shin.R', 'foot.R'];
const PAR = { spine: 'hips', chest: 'spine', neck: 'chest', head: 'neck' };
const KID = { hips: ['spine', 'chest'], spine: ['chest', 'neck', 'head'], chest: ['neck', 'head'], neck: ['head'] };
for (const s of ['L', 'R']) {
  Object.assign(PAR, { ['upperarm.' + s]: 'chest', ['forearm.' + s]: 'upperarm.' + s, ['hand.' + s]: 'forearm.' + s, ['thigh.' + s]: 'hips', ['shin.' + s]: 'thigh.' + s, ['foot.' + s]: 'shin.' + s });
  Object.assign(KID, { ['upperarm.' + s]: ['forearm.' + s, 'hand.' + s], ['forearm.' + s]: ['hand.' + s], ['thigh.' + s]: ['shin.' + s, 'foot.' + s], ['shin.' + s]: ['foot.' + s] });
}
const REQ = ['hips', 'head', 'upperarm.L', 'upperarm.R', 'thigh.L', 'thigh.R'];

/* our own names, Mixamo, Blender rigify-ish and "Left Arm" style names -> one canonical name (or null) */
export function canonName(n) {
  if (!n) return null; if (CAN.includes(n)) return n;
  let k = String(n).replace(/^.*[:|]/, '').replace(/^(mixamorig|def|org|bip0?1|cc_base|armature)[_ .-]?/i, '').toLowerCase().replace(/[\s_-]+/g, '');
  let side = null; const m = k.match(/^(left|right|l|r)(?=[a-z])/) || null;
  if (/(\.|_)?(l|left)$/.test(k) && !/^(left|right)/.test(k)) { side = 'L'; k = k.replace(/\.?(l|left)$/, ''); }
  else if (/(\.|_)?(r|right)$/.test(k) && !/^(left|right)/.test(k)) { side = 'R'; k = k.replace(/\.?(r|right)$/, ''); }
  else if (m) { side = /^l/.test(m[1]) ? 'L' : 'R'; k = k.slice(m[1].length); }
  k = k.replace(/\./g, '');
  const T = { hips: 'hips', pelvis: 'hips', spine: 'spine', spine1: 'chest', spine2: 'chest', chest: 'chest', upperchest: 'chest', neck: 'neck', head: 'head' };
  if (!side) return T[k] || null;
  const S = { arm: 'upperarm', upperarm: 'upperarm', forearm: 'forearm', lowerarm: 'forearm', hand: 'hand', upleg: 'thigh', thigh: 'thigh', upperleg: 'thigh', leg: 'shin', shin: 'shin', calf: 'shin', lowerleg: 'shin', foot: 'foot' };
  return S[k] ? S[k] + '.' + side : null;
}
/* nearest canonical bone at or above a bone (fingers -> hand, a tail -> hips) */
function canonUp(b) { for (let o = b; o && o.isBone; o = o.parent) { const c = canonName(o.name); if (c) return c; } return null; }

export function skinnedMeshes(root) { const out = []; root?.traverse(o => { if (o.isSkinnedMesh && o.skeleton) out.push(o); }); return out; }
export function isHumanoid(root) {
  const have = new Set(); for (const m of skinnedMeshes(root)) for (const b of m.skeleton.bones) { const c = canonName(b.name); if (c) have.add(c); }
  return REQ.every(n => have.has(n));
}

const V = () => new THREE.Vector3();
/* the wearer's (or Cohen's) skeleton at rest, in the space the model was loaded in */
function restBones(meshes) {
  const R = {}, B = {};
  for (const m of meshes) m.skeleton.bones.forEach((b, j) => {
    const c = canonName(b.name); if (!c || R[c]) return;
    R[c] = m.skeleton.boneInverses[j].clone().invert(); B[c] = b;   /* bone world at rest (glTF inverse bind matrices) */
  });
  return { R, B, head: Object.fromEntries(Object.entries(R).map(([k, M]) => [k, V().setFromMatrixPosition(M)])) };
}
function resolve(have, c) { for (let k = c; k; k = PAR[k]) if (have[k]) return k; return null; }
function kidOf(have, c) { for (const k of KID[c] || []) if (have[k]) return k; return null; }
/* rest-pose points of a body, grouped by the canonical bone each vertex mostly follows */
function bodyPoints(meshes, have) {
  const pts = {}, p = V();
  for (const m of meshes) {
    const g = m.geometry, P = g.attributes.position, I = g.attributes.skinIndex, W = g.attributes.skinWeight; if (!P || !I || !W) continue;
    /* tails, trunks, ears and wings are not counted (a tail would make the hips look huge) */
    const names = m.skeleton.bones.map(b => resolve(have, canonName(b.name) || (/thumb|index|middle|ring|pinky|finger|toe|palm/i.test(b.name) ? canonUp(b) : null)));
    const step = Math.max(1, Math.floor(P.count / 60000));
    for (let i = 0; i < P.count; i += step) {
      let bj = 0, bw = -1; for (let k = 0; k < 4; k++) { const w = W.getComponent(i, k); if (w > bw) { bw = w; bj = I.getComponent(i, k); } }
      const n = names[bj]; if (!n) continue;
      p.fromBufferAttribute(P, i).applyMatrix4(m.bindMatrix); (pts[n] = pts[n] || []).push(p.x, p.y, p.z);
    }
  }
  return pts;
}
/* A body is measured per bone as a radius map: for a limb or the torso, how far the surface is from the bone at each point
   along it and each angle round it (12 x 16 cells); for the head, hands and feet, how far it is from their centre in each
   direction (16 x 9 cells). A closet piece keeps its gap over Cohen's own map, laid over the wearer's map. */
const NT = 12, NA = 16, T0 = -0.3, T1 = 1.3, NAZ = 16, NEL = 9;
const pct = (a, q) => { a.sort((x, y) => x - y); return a[Math.min(a.length - 1, Math.floor(a.length * q))]; };
function basisFor(d) { const ref = Math.abs(d.x) > 0.85 ? new THREE.Vector3(0, 0, 1) : new THREE.Vector3(1, 0, 0); const e1 = ref.sub(d.clone().multiplyScalar(ref.dot(d))).normalize(); return [e1, d.clone().cross(e1).normalize()]; }
/* fill empty cells from their neighbours, then soften once; wrap round the angle */
function finish(bins, nu, nv, wrapV) {
  const val = bins.map(b => b.length ? pct(b, 0.85) : NaN);
  for (let it = 0; it < nu + nv && val.some(v => isNaN(v)); it++) {
    const nx = val.slice();
    for (let u = 0; u < nu; u++) for (let v = 0; v < nv; v++) { const k = u * nv + v; if (!isNaN(val[k])) continue; let s = 0, n = 0;
      for (const [du, dv] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { let uu = u + du, vv = v + dv; if (uu < 0 || uu >= nu) continue; if (wrapV) vv = (vv + nv) % nv; else if (vv < 0 || vv >= nv) continue; const w = val[uu * nv + vv]; if (!isNaN(w)) { s += w; n++; } }
      if (n) nx[k] = s / n; }
    val.splice(0, val.length, ...nx);
  }
  if (val.some(v => isNaN(v))) return null;
  const out = val.slice();
  for (let u = 0; u < nu; u++) for (let v = 0; v < nv; v++) { let s = 0, n = 0;
    for (let du = -1; du <= 1; du++) for (let dv = -1; dv <= 1; dv++) { let uu = u + du, vv = v + dv; if (uu < 0 || uu >= nu) continue; if (wrapV) vv = (vv + nv) % nv; else if (vv < 0 || vv >= nv) continue; const w = du || dv ? 1 : 2; s += val[uu * nv + vv] * w; n += w; }
    out[u * nv + v] = +(s / n).toFixed(4); }
  return out;
}
/* bilinear read of a map at fractional cell (fu, fv) */
function readMap(m, nu, nv, fu, fv, wrapV) {
  fu = Math.max(0, Math.min(nu - 1, fu)); const u0 = Math.floor(fu), u1 = Math.min(nu - 1, u0 + 1), a = fu - u0;
  let v0, v1, b; if (wrapV) { fv = ((fv % nv) + nv) % nv; v0 = Math.floor(fv); v1 = (v0 + 1) % nv; b = fv - v0; } else { fv = Math.max(0, Math.min(nv - 1, fv)); v0 = Math.floor(fv); v1 = Math.min(nv - 1, v0 + 1); b = fv - v0; }
  return (m[u0 * nv + v0] * (1 - b) + m[u0 * nv + v1] * b) * (1 - a) + (m[u1 * nv + v0] * (1 - b) + m[u1 * nv + v1] * b) * a;
}
/* where point r (relative to the bone) falls in a limb map: [fu, fv, radius] */
function segCell(r, F) { const al = r.dot(F.d) / F.L, x = r.dot(F.e1), y = r.dot(F.e2); return [(al - T0) / (T1 - T0) * NT - 0.5, (Math.atan2(y, x) / (2 * Math.PI) + 1) % 1 * NA - 0.5, Math.hypot(x, y), al]; }
function leafCell(r, F) { const x = r.dot(F.e1), y = r.dot(F.d), z = r.dot(F.e2), L = Math.hypot(x, y, z) || 1e-9; return [(Math.asin(Math.max(-1, Math.min(1, y / L))) / Math.PI + 0.5) * NEL - 0.5, (Math.atan2(z, x) / (2 * Math.PI) + 1) % 1 * NAZ - 0.5, L]; }
const vec = a => new THREE.Vector3(a[0], a[1], a[2]);
/* one bone's frame and radius map. src (Cohen's) fixes the axes so both bodies are measured the same way round */
function measure(name, rb, pts, src, q) {
  const h = rb.head[name], kid = kidOf(rb.head, name), a = pts[name] || [], F = {};
  const seg = src ? !!src.L : !!kid;
  if (seg && kid) { const e = rb.head[kid]; F.L = e.distanceTo(h); F.d = e.clone().sub(h).normalize(); F.h = h.clone(); }
  else if (seg) { F.L = src.L * 1; F.d = vec(src.d).applyQuaternion(q); F.h = h.clone(); }
  else { const c = V(); let n = 0; for (let i = 0; i < a.length; i += 3) { c.x += a[i]; c.y += a[i + 1]; c.z += a[i + 2]; n++; } F.h = n > 20 ? c.multiplyScalar(1 / n) : h.clone(); F.L = 0; F.d = src ? vec(src.d).applyQuaternion(q) : new THREE.Vector3(0, 1, 0); }
  if (src) {   /* Cohen's axes turned onto this bone, kept square to it and the same way round */
    const d = F.d, e1 = vec(src.e1).applyQuaternion(q), e2 = vec(src.e2).applyQuaternion(q);
    F.e1 = e1.addScaledVector(d, -e1.dot(d)).normalize(); F.e2 = e2.addScaledVector(d, -e2.dot(d)).addScaledVector(F.e1, -e2.dot(F.e1)).normalize();
  }
  else if (seg) [F.e1, F.e2] = basisFor(F.d); else { F.e1 = new THREE.Vector3(1, 0, 0); F.e2 = new THREE.Vector3(0, 0, 1); }
  const nu = seg ? NT : NEL, nv = seg ? NA : NAZ, bins = Array.from({ length: nu * nv }, () => []), r = V();
  for (let i = 0; i < a.length; i += 3) { r.set(a[i] - F.h.x, a[i + 1] - F.h.y, a[i + 2] - F.h.z); const [fu, fv, rad] = seg ? segCell(r, F) : leafCell(r, F);
    const u = Math.round(fu), v = Math.round(fv) % nv; if (u >= 0 && u < nu) bins[u * nv + v].push(rad); }
  const map = a.length > 60 ? finish(bins, nu, nv, true) : null;
  return { h: F.h.toArray(), L: F.L, d: F.d.toArray(), e1: F.e1.toArray(), e2: F.e2.toArray(), map };
}
function heightOf(rb) { const f = ['foot.L', 'foot.R'].map(k => rb.head[k]).filter(Boolean); const y0 = f.length ? Math.min(...f.map(v => v.y)) : rb.head.hips.y * 0; return Math.max(1e-6, rb.head.head.y - y0); }

/* Cohen's measurements, stored in the shared closet file (made by tools/dress_ref.html in a browser) */
export function measureBody(root) {
  const ms = skinnedMeshes(root), rb = restBones(ms), pts = bodyPoints(ms, rb.head), bones = {};
  for (const n of CAN) if (rb.head[n]) bones[n] = measure(n, rb, pts, null, null);
  return { height: heightOf(rb), bones };
}

/* Fitting context for one wearer */
export class Fitter {
  constructor(root, ref, { margin = 0.006 } = {}) {
    this.root = root; this.ref = ref;
    this.ms = skinnedMeshes(root).filter(m => !m.userData.mfDressPiece && !m.userData.mfSplitFrom); this.host = this.ms[0];
    this.rb = restBones(this.ms); this.pts = bodyPoints(this.ms, this.rb.head);
    this.s = heightOf(this.rb) / (ref.height || 1); this.margin = margin * this.s; this.cache = {};
    this.hostBind = this.host.bindMatrix.clone(); this.hostBindInv = this.hostBind.clone().invert();
  }
  /* rotation taking Cohen's bone direction to the wearer's (head, hands and feet use their parent's) */
  rot(t, a) {
    const dir = n => { const kid = kidOf(this.rb.head, n); return kid ? this.rb.head[kid].clone().sub(this.rb.head[n]).normalize() : null; };
    const S = this.ref.bones[a], q = new THREE.Quaternion();
    if (S?.L && dir(t)) return q.setFromUnitVectors(vec(S.d), dir(t));
    const p = PAR[a], pt = PAR[t] && resolve(this.rb.head, PAR[t]); const sp = p && this.ref.bones[p]?.L ? vec(this.ref.bones[p].d) : null, dp = pt ? dir(pt) : null;
    return sp && dp ? q.setFromUnitVectors(sp, dp) : q;
  }
  /* the wearer's frame and map for bone t, measured the way Cohen's bone a was */
  tgt(t, a) {
    const k = t + '|' + a; if (this.cache[k]) return this.cache[k];
    const S = this.ref.bones[a], q = this.rot(t, a);
    const T = S ? measure(t, this.rb, this.pts, S, q) : null;
    if (T && !T.map && S?.map) T.map = S.map.map(v => v * this.s);   /* no surface on this bone: Cohen's, scaled */
    const F = T && { h: vec(T.h), L: T.L, d: vec(T.d), e1: vec(T.e1), e2: vec(T.e2), map: T.map, q };
    return this.cache[k] = F;
  }
  src(a) { const S = this.ref.bones[a]; if (!S) return null; return S.F || (S.F = { h: vec(S.h), L: S.L, d: vec(S.d), e1: vec(S.e1), e2: vec(S.e2), map: S.map }); }
  /* Cohen-space point p following Cohen's bone a -> wearer-space point following the wearer's bone t */
  place(p, a, t, out) {
    const S = this.src(a), T = this.tgt(t, a);
    if (!S || !T || !S.map || !T.map) { const H = this.ref.bones.hips; return out.copy(p).sub(vec(H.h)).multiplyScalar(this.s).add(this.rb.head.hips); }
    const r = p.clone().sub(S.h);
    if (S.L) {
      const [fu, fv, rad, al] = segCell(r, S), x = r.dot(S.e1), y = r.dot(S.e2), ang = Math.atan2(y, x);
      const gap = rad - readMap(S.map, NT, NA, fu, fv, true), R = Math.max(0, readMap(T.map, NT, NA, fu, fv, true) + gap * this.s + this.margin);
      return out.copy(T.h).addScaledVector(T.d, al * T.L).addScaledVector(T.e1, Math.cos(ang) * R).addScaledVector(T.e2, Math.sin(ang) * R);
    }
    const [fu, fv, rad] = leafCell(r, S), gap = rad - readMap(S.map, NEL, NAZ, fu, fv, true);
    const R = Math.max(0, readMap(T.map, NEL, NAZ, fu, fv, true) + gap * this.s + this.margin * 0.5), dir = r.normalize();
    const x = dir.dot(S.e1), y = dir.dot(S.d), z = dir.dot(S.e2);
    return out.copy(T.h).addScaledVector(T.e1, x * R).addScaledVector(T.d, y * R).addScaledVector(T.e2, z * R);
  }
  /* refit one skinned mesh of a closet piece onto the wearer; returns false if it cannot be */
  fit(m, layer = '') {
    const g = m.geometry.clone(), P = g.attributes.position, N = g.attributes.normal, I = g.attributes.skinIndex, W = g.attributes.skinWeight;
    if (!P || !I || !W) return false;
    /* only hair and hats follow the head and neck: a collar following a short neck would be laid over a big face (a stood-up bear's) */
    const have = this.rb.head, srcNames = m.skeleton.bones.map(b => { const c = canonUp(b); return (c === 'head' || c === 'neck') && layer && layer !== 'hair' ? 'chest' : c; });
    const tgtNames = srcNames.map(a => a && resolve(have, a)), list = [], slot = {};
    for (const t of tgtNames) if (t && !(t in slot)) { slot[t] = list.length; list.push(t); }
    if (!list.length) return false;
    const bind = m.bindMatrix, nb = new THREE.Matrix3().getNormalMatrix(bind), nh = new THREE.Matrix3().getNormalMatrix(this.hostBindInv);
    const p = V(), acc = V(), tmp = V(), n = V(), nacc = V();
    for (let i = 0; i < P.count; i++) {
      p.fromBufferAttribute(P, i).applyMatrix4(bind); acc.set(0, 0, 0); nacc.set(0, 0, 0); let ws = 0;
      if (N) n.fromBufferAttribute(N, i).applyMatrix3(nb).normalize();
      const ni = [0, 0, 0, 0], nw = [0, 0, 0, 0];
      for (let k = 0; k < 4; k++) {
        const w = W.getComponent(i, k); if (w <= 0) continue; const j = I.getComponent(i, k), a = srcNames[j], t = tgtNames[j];
        if (!a || !t) continue;
        this.place(p, a, t, tmp); acc.addScaledVector(tmp, w); if (N) nacc.addScaledVector(n.clone().applyQuaternion(this.tgt(t, a)?.q || new THREE.Quaternion()), w); ws += w;
        ni[k] = slot[t]; nw[k] = w;
      }
      if (ws <= 0) { this.place(p, 'hips', resolve(have, 'hips'), acc); ws = 1; ni[0] = slot[resolve(have, 'hips')] ?? 0; nw[0] = 1; if (N) nacc.copy(n); }
      acc.multiplyScalar(1 / ws).applyMatrix4(this.hostBindInv); P.setXYZ(i, acc.x, acc.y, acc.z);
      if (N) { nacc.applyMatrix3(nh).normalize(); N.setXYZ(i, nacc.x, nacc.y, nacc.z); }
      for (let k = 0; k < 4; k++) { I.setComponent(i, k, ni[k]); W.setComponent(i, k, nw[k] / ws); }
    }
    g.deleteAttribute('tangent'); P.needsUpdate = true; g.computeBoundingBox(); g.computeBoundingSphere();
    const bones = list.map(t => this.rb.B[t]), inv = list.map(t => this.rb.R[t].clone().invert());
    m.geometry = g; m.bind(new THREE.Skeleton(bones, inv), this.hostBind); m.bindMode = this.host.bindMode; m.frustumCulled = false;
    m.userData.mfDressPiece = true; return true;
  }
  /* rest positions of the eye nodes (eye.L / eye.R, children of the head bone, as the face rig uses them), or null */
  eyes(head) {
    const rig = (() => { let f = null; this.root?.traverse(o => { if (!f && o.userData?.faceRig) f = o.userData.faceRig; }); return f; })();
    const names = rig?.eyes || ['eye.L', 'eye.R'], want = n => [n, n.replace(/\./g, '')];
    const find = n => { let hit = null; const w = want(n); this.root?.traverse(o => { if (!hit && w.includes(o.name)) hit = o; }); return hit; };
    const [a, b] = names.map(find), hb = this.rb.B[head], R = this.rb.R[head];
    if (!a || !b || !hb || !R || a.parent !== hb || b.parent !== hb) return null;
    const l = a.position.clone().applyMatrix4(R), r = b.position.clone().applyMatrix4(R);
    const s = new THREE.Vector3().setFromMatrixScale(R).x || 1;
    return { l, r, radius: rig?.eyeRadius ? rig.eyeRadius * s : 0 };
  }
  /* glasses and sunglasses: made here, sized to the wearer's head and following the head bone */
  accessory(kind) {
    const head = resolve(this.rb.head, 'head'), T = this.tgt(head, 'head'); if (!T) throw new Error('no head');
    const c = T.h, R = d => readMap(T.map, NEL, NAZ, (Math.asin(d.dot(T.d)) / Math.PI + 0.5) * NEL - 0.5, (Math.atan2(d.dot(T.e2), d.dot(T.e1)) / (2 * Math.PI) + 1) % 1 * NAZ - 0.5, true);
    /* the face is where Cohen's face is (his head frame turned onto this head): front = e2 */
    const fwd = T.e2.clone(), up = T.d.clone(), side = T.e1.clone(), eyeDir = fwd.clone().addScaledVector(up, 0.12).normalize();
    const r = R(fwd), front = R(eyeDir), sideR = R(side);
    let O = c.clone().addScaledVector(eyeDir, front + 0.03 * r);
    /* built facing +z at the origin, then set on the face */
    let ear = null, temple = sideR * 1.02, lr = 0.27 * sideR, gap = 0.64 * sideR, tube = 0.045 * sideR, back = front + 0.03 * r; const parts = [];
    /* a face with eye nodes (eye.L / eye.R): the glasses sit on the eyes, not where the head's bulk (big hair) puts them */
    const E = this.eyes(head);
    if (E) {
      const mid = E.l.clone().add(E.r).multiplyScalar(0.5), d = E.l.distanceTo(E.r), er = E.radius || 0.3 * d;
      lr = Math.min(0.47 * d, 1.3 * er); gap = d; tube = 0.11 * lr;
      O = mid.clone().addScaledVector(fwd, er * 0.55 + tube);
      back = Math.max(0.2 * sideR, O.clone().sub(c).dot(fwd), 0.95 * d); temple = Math.max(gap / 2 + lr + tube, 0.92 * d);
      /* the ear: on the side of the head at eye height, a little behind the head's centre; the arm ends just inside the surface there */
      const eyeUp = mid.clone().sub(c).dot(up), ez = O.clone().sub(c).dot(fwd) + 0.08 * sideR;
      ear = { x: Math.max(gap / 2 + lr + tube, 0.97 * R(side.clone().addScaledVector(up, eyeUp / sideR).normalize())), y: -0.1 * lr, z: ez };
    }
    const rod = (p, q, rad) => { const v = q.clone().sub(p), g = new THREE.CylinderGeometry(rad, rad, Math.max(1e-4, v.length()), 6);
      g.applyMatrix4(new THREE.Matrix4().makeRotationFromQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), v.clone().normalize())));
      g.translate((p.x + q.x) / 2, (p.y + q.y) / 2, (p.z + q.z) / 2); return g; };
    for (const sx of [-1, 1]) {
      const ring = new THREE.TorusGeometry(lr, tube, 8, 28); ring.translate(sx * gap / 2, 0, 0); parts.push([ring, 0]);
      if (kind === 'sunglasses') { const lens = new THREE.CircleGeometry(lr * 0.97, 28); lens.translate(sx * gap / 2, 0, -0.004 * r); parts.push([lens, 1]); }
      if (ear) {   /* eye-node faces: each arm runs from the rim back to the ear, then hooks down behind it */
        const a = new THREE.Vector3(sx * (gap / 2 + lr), 0, -tube), e = new THREE.Vector3(sx * ear.x, ear.y, -ear.z), h = e.clone().add(new THREE.Vector3(0, -0.9 * lr, -0.5 * lr));
        parts.push([rod(a, e, tube * 0.8), 0], [rod(e, h, tube * 0.8), 0]);
        continue;
      }
      const arm = new THREE.CylinderGeometry(tube * 0.8, tube * 0.8, back, 6); arm.rotateX(Math.PI / 2);
      arm.translate(sx * Math.max(gap / 2 + lr, temple), 0, -back / 2); parts.push([arm, 0]);
      const hinge = new THREE.CylinderGeometry(tube * 0.8, tube * 0.8, Math.max(0.001, Math.abs(Math.max(gap / 2 + lr, temple) - (gap / 2 + lr)) + tube), 6); hinge.rotateZ(Math.PI / 2);
      hinge.translate(sx * ((gap / 2 + lr) + Math.max(gap / 2 + lr, temple)) / 2, 0, 0); parts.push([hinge, 0]);
    }
    const bridge = new THREE.CylinderGeometry(tube * 0.8, tube * 0.8, gap - 2 * lr + tube * 2, 6); bridge.rotateZ(Math.PI / 2); bridge.translate(0, 0.08 * lr, 0); parts.push([bridge, 0]);
    const zf = fwd.clone().addScaledVector(up, -fwd.dot(up)).normalize(), xf = up.clone().cross(zf).normalize(), yf = zf.clone().cross(xf).normalize();
    const place = new THREE.Matrix4().makeBasis(xf, yf, zf).setPosition(O);
    for (const [g] of parts) g.applyMatrix4(place);
    const frame = new THREE.MeshStandardMaterial({ color: kind === 'sunglasses' ? 0x141414 : 0x2a2a2e, roughness: 0.35, metalness: 0.2, name: 'frame' });
    const lensM = new THREE.MeshStandardMaterial({ color: 0x0c0f14, roughness: 0.1, metalness: 0.4, transparent: true, opacity: 0.88, side: THREE.DoubleSide, name: 'lens' });
    const grp = new THREE.Group(); grp.userData = { mf_layer: 'acc', mf_option: kind, mf_label: kind === 'sunglasses' ? 'Sunglasses' : 'Glasses' };
    const bones = [this.rb.B[head]], inv = [this.rb.R[head].clone().invert()];
    for (const [geo0, mi] of parts) {
      const geo = geo0.toNonIndexed(); geo.applyMatrix4(this.hostBindInv); const n = geo.attributes.position.count;
      geo.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(new Uint16Array(n * 4), 4));
      const w = new Float32Array(n * 4); for (let i = 0; i < n; i++) w[i * 4] = 1; geo.setAttribute('skinWeight', new THREE.Float32BufferAttribute(w, 4));
      const m = new THREE.SkinnedMesh(geo, mi ? lensM : frame); m.bind(new THREE.Skeleton(bones, inv), this.hostBind); m.bindMode = this.host.bindMode; m.frustumCulled = false; m.userData.mfDressPiece = true;
      grp.add(m);
    }
    return grp;
  }
}

/* --- split a one-piece model into layers (hair, top, bottoms, shoes) where the colours allow --- */
function sampler(mat) {
  const map = mat?.map, img = map?.image; if (!img || !img.width) return null;
  const W = 256, H = 256, c = document.createElement('canvas'); c.width = W; c.height = H;
  const g = c.getContext('2d', { willReadFrequently: true }); try { g.drawImage(img, 0, 0, W, H); } catch (e) { return null; }
  let d; try { d = g.getImageData(0, 0, W, H).data; } catch (e) { return null; }
  return (u, v, out) => { u -= Math.floor(u); v -= Math.floor(v); const x = Math.min(W - 1, Math.floor(u * W)), y = Math.min(H - 1, Math.floor((map.flipY ? 1 - v : v) * H)), k = (y * W + x) * 4; out[0] = d[k] / 255; out[1] = d[k + 1] / 255; out[2] = d[k + 2] / 255; };
}
const REGION = n => !n ? 'body' : /^(head|neck)$/.test(n) ? 'head' : /^hand/.test(n) ? 'hands' : /^(spine|chest|upperarm|forearm)/.test(n) ? 'top' : /^(hips|thigh|shin)/.test(n) ? 'bottoms' : /^foot/.test(n) ? 'shoes' : 'body';
/* returns [{layer, label, node}] layer groups added next to the original meshes, or [] if nothing could be told apart */
export function splitLayers(root) {
  const ms = skinnedMeshes(root).filter(m => !m.userData.mfDressPiece && m.geometry.attributes.skinIndex), rb = restBones(ms), have = rb.head;
  if (!ms.length || !have.head) return [];
  const per = ms.map(m => {
    const g = m.geometry, P = g.attributes.position, UV = g.attributes.uv, C = g.attributes.color, I = g.attributes.skinIndex, W = g.attributes.skinWeight;
    const mats = Array.isArray(m.material) ? m.material : [m.material], mat = m.userData.mat || mats[0];
    const smp = UV ? sampler(Array.isArray(mat) ? mat[0] : mat) : null, base = (Array.isArray(mat) ? mat[0] : mat)?.color || new THREE.Color(1, 1, 1);
    const names = m.skeleton.bones.map(b => resolve(have, canonUp(b)));
    const reg = new Array(P.count), col = new Float32Array(P.count * 3), t = [1, 1, 1], p = V();
    for (let i = 0; i < P.count; i++) {
      let bj = 0, bw = -1; for (let k = 0; k < 4; k++) { const w = W.getComponent(i, k); if (w > bw) { bw = w; bj = I.getComponent(i, k); } }
      reg[i] = REGION(names[bj]);
      t[0] = t[1] = t[2] = 1; if (smp) smp(UV.getX(i), UV.getY(i), t);
      let r = t[0] * base.r, gg = t[1] * base.g, b = t[2] * base.b; if (C) { r *= C.getX(i); gg *= C.getY(i); b *= C.getZ(i); }
      col[i * 3] = r; col[i * 3 + 1] = gg; col[i * 3 + 2] = b;
    }
    return { m, P, reg, col };
  });
  /* skin tone: the median colour of the hands (bare in nearly every model) */
  const hand = []; for (const q of per) for (let i = 0; i < q.reg.length; i += 3) if (q.reg[i] === 'hands') hand.push([q.col[i * 3], q.col[i * 3 + 1], q.col[i * 3 + 2]]);
  if (hand.length < 30) return [];
  const med = [0, 1, 2].map(k => { const a = hand.map(c => c[k]).sort((x, y) => x - y); return a[a.length >> 1]; });
  const skin = (q, i) => { const r = q.col[i * 3], g = q.col[i * 3 + 1], b = q.col[i * 3 + 2]; const L = (r + g + b) / 3, Ls = (med[0] + med[1] + med[2]) / 3;
    const ch = Math.hypot(r / Math.max(L, 1e-3) - med[0] / Math.max(Ls, 1e-3), g / Math.max(L, 1e-3) - med[1] / Math.max(Ls, 1e-3), b / Math.max(L, 1e-3) - med[2] / Math.max(Ls, 1e-3));
    return ch < 0.22 && L > Ls * 0.55 && L < Ls * 1.6; };
  /* head: hair is the non-skin part above the eyes or behind the head */
  const hp = []; for (const q of per) for (let i = 0; i < q.reg.length; i++) if (q.reg[i] === 'head') { const v = V().fromBufferAttribute(q.P, i).applyMatrix4(q.m.bindMatrix); hp.push(v); }
  const hc = V(); for (const v of hp) hc.add(v); hc.multiplyScalar(1 / Math.max(1, hp.length)); let hr = 0; for (const v of hp) hr += v.distanceTo(hc); hr /= Math.max(1, hp.length);
  let bare = true;   /* false: the body is one colour with the hands (a bodysuit or a grey mannequin), so split it by bones */
  const cls = (q, i) => {
    const r = q.reg[i]; if (r === 'hands' || r === 'body') return 'body';
    if ((bare || r === 'head') && skin(q, i)) return 'body';
    if (r === 'head') { const v = V().fromBufferAttribute(q.P, i).applyMatrix4(q.m.bindMatrix); return (v.y > hc.y + 0.28 * hr || v.z < hc.z - 0.25 * hr) ? 'hair' : 'body'; }
    return r;
  };
  { let worn = 0, all = 0; for (const q of per) for (let i = 0; i < q.reg.length; i += 7) { const r = q.reg[i]; if (r === 'top' || r === 'bottoms') { all++; if (!skin(q, i)) worn++; } }
    if (all > 50 && worn < all * 0.08) bare = false; }
  const groups = {}, out = [];
  for (const q of per) {
    const g = q.m.geometry, n = q.P.count, c = new Array(n); for (let i = 0; i < n; i++) c[i] = cls(q, i);
    const idx = g.index ? g.index.array : Array.from({ length: n }, (_, i) => i), tri = { body: [], hair: [], top: [], bottoms: [], shoes: [] };
    for (let f = 0; f < idx.length; f += 3) { const a = c[idx[f]], b = c[idx[f + 1]], d = c[idx[f + 2]]; const k = (a === b || a === d) ? a : (b === d ? b : 'body'); tri[k].push(idx[f], idx[f + 1], idx[f + 2]); }
    const total = idx.length / 3;
    for (const L of ['hair', 'top', 'bottoms', 'shoes']) {
      if (tri[L].length / 3 < Math.max(60, total * 0.01)) { tri.body.push(...tri[L]); tri[L] = []; continue; }
      const ng = new THREE.BufferGeometry(); for (const [k, v] of Object.entries(g.attributes)) ng.setAttribute(k, v);
      ng.morphAttributes = g.morphAttributes; ng.morphTargetsRelative = g.morphTargetsRelative; ng.setIndex(tri[L]); ng.boundingBox = g.boundingBox; ng.boundingSphere = g.boundingSphere;
      const sm = new THREE.SkinnedMesh(ng, q.m.material); sm.name = q.m.name + '__' + L; sm.userData.mat = q.m.userData.mat; sm.userData.mfSplitFrom = q.m.name;
      sm.morphTargetInfluences = q.m.morphTargetInfluences; sm.morphTargetDictionary = q.m.morphTargetDictionary;
      sm.position.copy(q.m.position); sm.quaternion.copy(q.m.quaternion); sm.scale.copy(q.m.scale);
      sm.bind(q.m.skeleton, q.m.bindMatrix); sm.bindMode = q.m.bindMode; sm.frustumCulled = false;
      let grp = groups[L]; if (!grp) { grp = groups[L] = new THREE.Group(); grp.name = 'mf_split_' + L; grp.userData = { mf_layer: L, mf_option: 'orig', mf_label: 'As modelled', mf_default: true, mf_keep: true }; q.m.parent.add(grp); out.push({ layer: L, node: grp }); }
      grp.add(sm);
    }
    if (tri.body.length / 3 < total) { const ng = g.clone(); ng.setIndex(tri.body); q.m.geometry = ng; }
  }
  return out;
}
