/* Turn any animal into a character (Edgar 2026-11-30: "we also need to be able to turn any animal into a character").
   Works on any animal that Rig it rigged (bones hips, chest, neck, head, legs, optional jaw and tail). Nothing in the
   animal's file changes: its mouth, face, skin and moves stay exactly as they are, so it is still the plain animal
   everywhere else. The character is a layer on top, saved with the model's look (appearance store, field "character"):
     { stance: 'four'|'up', head: 1..1.4, layers: { hat, eyes, neck, back }, colors: { hat: '#rrggbb', ... } }
   - Stand up: the body pitches up on the back legs, the back legs stay under it, the front legs hang like arms and the
     head turns back to look forward. Applied after the clip each frame, so Idle, Walk, Run, Eat and Roar still play.
   - Talk and Wave: Talk opens and closes the animal's own jaw (the jaw angle is learned from its Roar/Eat clip), Wave
     lifts a front paw.
   - Dress-up: hats, glasses, bow tie, scarf and backpack are measured on the animal's own head, eyes, neck and chest
     and ride on those bones, so they fit a bear, a deer or a dinosaur and move with every clip.
   The layer/colour shape matches the people closet outfit (mf-layers.js), so the Dress Room can list animal characters. */
import * as THREE from 'three';
import { cleanCharacter, isPlainCharacter } from '/mf-look.mjs?v=20261130';
export { cleanCharacter };

export const CHAR_LAYERS = [
  ['hat', 'Hat', [['none', 'None'], ['tophat', 'Top hat'], ['cap', 'Cap'], ['cowboy', 'Cowboy hat'], ['party', 'Party hat'], ['crown', 'Crown']]],
  ['eyes', 'Glasses', [['none', 'None'], ['glasses', 'Round glasses'], ['shades', 'Sunglasses']]],
  ['neck', 'Neck', [['none', 'None'], ['bowtie', 'Bow tie'], ['scarf', 'Scarf']]],
  ['back', 'Back', [['none', 'None'], ['backpack', 'Backpack']]],
];
const SWATCH = ['#1d1d1f', '#b3262e', '#23407a', '#2f6b3a', '#e0b030', '#f2f2ee', '#6a3f8c', '#e46aa8'];
const DEF_COLOR = { hat: '#1d1d1f', eyes: '#1d1d1f', neck: '#b3262e', back: '#23407a' };

const isDefault = isPlainCharacter;

/* ---------- reading the rig ---------- */
const V = () => new THREE.Vector3(), Q = () => new THREE.Quaternion();
export function characterRig(root) {
  if (!root) return null;
  let rig = null, meshes = []; root.traverse(o => { if (o.userData?.rig) rig = rig || o.userData.rig; if (o.isSkinnedMesh) meshes.push(o); });
  if (!meshes.length) return null;
  const bones = {}; for (const b of meshes[0].skeleton.bones) bones[b.name] = b;
  if (!bones.hips || !bones.head || !bones.neck) return null;
  const type = rig?.type || (bones.legFL ? 'quadruped' : 'animal');
  if (type === 'humanoid' || bones['upperarm.L']) return null;   // people have the Dress Room
  return { type, bones, meshes, body: meshes.slice().sort((a, b) => b.geometry.attributes.position.count - a.geometry.attributes.position.count)[0] };
}
export const canBeCharacter = root => !!characterRig(root);

/* rest pose (bind pose) of every bone, as local position/rotation/scale, taken from the skin itself so it is right
   even after a clip has moved the bones */
function restPose(info) {
  const mesh = info.body, sk = mesh.skeleton; mesh.updateMatrixWorld(true);
  const W = new THREE.Matrix4().multiplyMatrices(mesh.matrixWorld, mesh.bindMatrixInverse);
  const worldRest = new Map(); sk.bones.forEach((b, i) => worldRest.set(b, W.clone().multiply(new THREE.Matrix4().copy(sk.boneInverses[i]).invert())));
  const rest = new Map();
  for (const b of sk.bones) {
    const pw = worldRest.get(b.parent) || (b.parent.updateWorldMatrix(true, false), b.parent.matrixWorld);
    const m = new THREE.Matrix4().copy(pw).invert().multiply(worldRest.get(b)); const p = V(), q = Q(), s = V(); m.decompose(p, q, s);
    rest.set(b, { p, q, s });
  }
  return { rest, worldRest };
}

/* points of every skinned mesh that mostly follow one bone, in that bone's own space at rest */
function bonePoints(info, boneName, minW = 0.5, meshFilter = null) {
  const out = [];
  for (const mesh of info.meshes) {
    if (meshFilter && !meshFilter(mesh)) continue;
    const sk = mesh.skeleton, bi = sk.bones.findIndex(b => b.name === boneName); if (bi < 0) continue;
    const g = mesh.geometry, pos = g.attributes.position, ji = g.attributes.skinIndex, wi = g.attributes.skinWeight; if (!ji || !wi) continue;
    const M = new THREE.Matrix4().multiplyMatrices(sk.boneInverses[bi], mesh.bindMatrix), v = V();
    const step = Math.max(1, Math.floor(pos.count / 60000));
    for (let i = 0; i < pos.count; i += step) {
      let w = 0; for (let k = 0; k < 4; k++) if (ji.getComponent(i, k) === bi) w += wi.getComponent(i, k);
      if (w >= minW) out.push(v.fromBufferAttribute(pos, i).applyMatrix4(M).clone());
    }
  }
  return out;
}
/* world up, the animal's forward and its side, written in a bone's own space at rest */
function boneFrame(info, pose, boneName) {
  const b = info.bones[boneName], wr = pose.worldRest.get(b), inv = new THREE.Matrix4().copy(wr).invert();
  const rot = new THREE.Matrix3().setFromMatrix4(inv);
  const hips = V().setFromMatrixPosition(pose.worldRest.get(info.bones.hips)), head = V().setFromMatrixPosition(pose.worldRest.get(info.bones.head));
  const fwdW = head.sub(hips); fwdW.y = 0; if (fwdW.lengthSq() < 1e-8) fwdW.set(0, 0, 1); fwdW.normalize();
  const up = V().set(0, 1, 0).applyMatrix3(rot).normalize();
  const fwd = fwdW.applyMatrix3(rot); fwd.addScaledVector(up, -fwd.dot(up)).normalize();
  const side = V().crossVectors(up, fwd).normalize();
  return { up, fwd, side };
}
const pct = (arr, p) => { if (!arr.length) return 0; const a = Float64Array.from(arr).sort(); return a[Math.min(a.length - 1, Math.max(0, Math.round(p * (a.length - 1))))]; };
const mean = arr => arr.reduce((s, x) => s + x, 0) / Math.max(1, arr.length);

/* ---------- the accessories, made to measure ---------- */
function mat(color, opts = {}) { return new THREE.MeshStandardMaterial({ color, roughness: opts.rough ?? 0.55, metalness: opts.metal ?? 0, transparent: !!opts.alpha, opacity: opts.alpha ?? 1 }); }
/* every accessory is drawn in a little frame: x = the animal's side, y = up, z = forward; one unit = the head's width */
const MAKERS = {
  tophat(c) { const g = new THREE.Group(), m = mat(c, { rough: 0.4 });
    const brim = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.5, 0.03, 40), m); brim.position.y = 0.015;
    const crown = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.32, 0.55, 40), m); crown.position.y = 0.3;
    const band = new THREE.Mesh(new THREE.CylinderGeometry(0.325, 0.325, 0.08, 40), mat('#b3262e')); band.position.y = 0.08;
    g.add(brim, crown, band); return g; },
  cap(c) { const g = new THREE.Group(), m = mat(c);
    const dome = new THREE.Mesh(new THREE.SphereGeometry(0.38, 32, 16, 0, Math.PI * 2, 0, Math.PI / 2), m); dome.scale.y = 0.62;
    const visor = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.3, 0.025, 32, 1, false, -Math.PI / 2, Math.PI), m); visor.position.set(0, 0.01, 0.3); visor.scale.set(1, 1, 0.9);
    const button = new THREE.Mesh(new THREE.SphereGeometry(0.035, 12, 8), m); button.position.y = 0.235;
    g.add(dome, visor, button); return g; },
  cowboy(c) { const g = new THREE.Group(), m = mat(c, { rough: 0.8 });
    const prof = []; for (let i = 0; i <= 12; i++) { const r = 0.25 + 0.35 * i / 12; prof.push(new THREE.Vector2(r, 0.02 + 0.12 * Math.pow(i / 12, 3))); }
    const brim = new THREE.Mesh(new THREE.LatheGeometry(prof, 40), m); brim.material.side = THREE.DoubleSide; brim.scale.set(1, 1, 0.82);
    const crown = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.29, 0.36, 32), m); crown.position.y = 0.2;
    const dent = new THREE.Mesh(new THREE.SphereGeometry(0.22, 24, 10, 0, Math.PI * 2, 0, Math.PI / 2), m); dent.position.y = 0.37; dent.scale.set(1, 0.3, 0.75);
    const band = new THREE.Mesh(new THREE.CylinderGeometry(0.29, 0.29, 0.05, 32), mat('#5c3a22')); band.position.y = 0.06;
    g.add(brim, crown, dent, band); return g; },
  party(c) { const g = new THREE.Group();
    const cone = new THREE.Mesh(new THREE.ConeGeometry(0.24, 0.62, 32, 1, true), mat(c)); cone.material.side = THREE.DoubleSide; cone.position.y = 0.31;
    const pom = new THREE.Mesh(new THREE.SphereGeometry(0.07, 16, 10), mat('#f2f2ee', { rough: 0.9 })); pom.position.y = 0.64;
    for (let i = 0; i < 3; i++) { const ring = new THREE.Mesh(new THREE.TorusGeometry(0.2 - i * 0.065, 0.015, 8, 32), mat('#e0b030')); ring.rotation.x = Math.PI / 2; ring.position.y = 0.1 + i * 0.165; g.add(ring); }
    g.add(cone, pom); return g; },
  crown(c) { const g = new THREE.Group(), m = mat(c === '#1d1d1f' ? '#e0b030' : c, { rough: 0.25, metal: 0.9 });
    const band = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.28, 0.12, 40, 1, true), m); band.material.side = THREE.DoubleSide; band.position.y = 0.06;
    for (let i = 0; i < 8; i++) { const a = i / 8 * Math.PI * 2, s = new THREE.Mesh(new THREE.ConeGeometry(0.05, 0.16, 4), m); s.position.set(Math.sin(a) * 0.29, 0.2, Math.cos(a) * 0.29); g.add(s);
      const jewel = new THREE.Mesh(new THREE.SphereGeometry(0.025, 10, 8), mat(i % 2 ? '#b3262e' : '#23407a', { rough: 0.1 })); jewel.position.set(Math.sin(a) * 0.305, 0.06, Math.cos(a) * 0.305); g.add(jewel); }
    g.add(band); return g; },
  // glasses: built from the eye spacing (fit.gap = distance between eye centres, fit.r = lens radius), one unit = 1 m
  glasses(c, fit, dark = false) { const g = new THREE.Group(), m = mat(c, { rough: 0.3, metal: 0.4 }), r = fit.r, t = r * 0.13;
    for (const sx of [-1, 1]) { const ring = new THREE.Mesh(new THREE.TorusGeometry(r, t, 10, 36), m); ring.position.set(sx * fit.gap / 2, 0, 0); ring.rotation.y = sx * fit.toe; g.add(ring);
      const lens = new THREE.Mesh(new THREE.CircleGeometry(r, 36), dark ? mat('#111418', { rough: 0.05, alpha: 0.82 }) : mat('#cfe6ff', { rough: 0.05, alpha: 0.18 })); lens.material.side = THREE.DoubleSide; lens.position.copy(ring.position); lens.rotation.copy(ring.rotation); g.add(lens);
      const arm = new THREE.Mesh(new THREE.BoxGeometry(t * 1.4, t * 1.4, fit.arm), m); arm.position.set(sx * (fit.gap / 2 + r * Math.cos(fit.toe)), 0, -fit.arm / 2 - r * Math.sin(fit.toe)); g.add(arm); }
    const span = Math.max(0.001, fit.gap - 2 * r);
    const bridge = new THREE.Mesh(new THREE.TorusGeometry(span / 2, t * 0.9, 8, 16, Math.PI), m); bridge.position.y = r * 0.25; g.add(bridge);
    return g; },
  shades(c, fit) { return MAKERS.glasses(c, fit, true); },
  // neck pieces: frame x = side, y = toward the head along the neck, z = out from the throat; unit = metres
  bowtie(c, fit) { const g = new THREE.Group(), m = mat(c, { rough: 0.45 }), s = fit.size;
    for (const sx of [-1, 1]) { const wing = new THREE.Mesh(new THREE.ConeGeometry(s * 0.42, s, 4), m); wing.rotation.z = sx * Math.PI / 2; wing.position.x = sx * s * 0.5; wing.scale.set(1, 1, 0.35); g.add(wing); }
    const knot = new THREE.Mesh(new THREE.SphereGeometry(s * 0.2, 12, 8), m); knot.scale.z = 0.6; g.add(knot); return g; },
  scarf(c, fit) { const g = new THREE.Group(), m = mat(c, { rough: 0.9 });
    const ring = new THREE.Mesh(new THREE.TorusGeometry(fit.r * 0.78, fit.r * 0.15, 12, 40), m); ring.rotation.x = Math.PI / 2; g.add(ring);
    const tail = new THREE.Mesh(new THREE.BoxGeometry(fit.r * 0.38, fit.r * 0.09, fit.r * 1.2), m); tail.position.set(fit.r * 0.2, -fit.r * 0.05, fit.r * 0.6 + fit.r * 0.85); tail.rotation.x = 0.2;
    const stripe = new THREE.Mesh(new THREE.BoxGeometry(fit.r * 0.39, fit.r * 0.1, fit.r * 0.1), mat('#f2f2ee', { rough: 0.9 })); stripe.position.set(fit.r * 0.2, -fit.r * 0.05 - Math.sin(0.2) * fit.r * 0.45, fit.r * 1.85); stripe.rotation.x = 0.2;
    g.add(tail, stripe); return g; },
  backpack(c) { const g = new THREE.Group(), m = mat(c, { rough: 0.8 });
    const bag = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.34, 0.5), m); bag.position.y = 0.17;
    const lid = new THREE.Mesh(new THREE.CylinderGeometry(0.17, 0.17, 0.64, 20, 1, false, 0, Math.PI), m); lid.rotation.z = Math.PI / 2; lid.position.set(0, 0.34, 0); lid.scale.set(1, 1, 1.45);
    const pocket = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.18, 0.06), mat('#1d1d1f', { rough: 0.8 })); pocket.position.set(0, 0.15, -0.27);
    g.add(bag, lid, pocket); return g; },
};

/* ---------- the character itself ---------- */
export class AnimalCharacter {
  constructor(root) {
    this.info = characterRig(root); this.root = root; if (!this.info) return;
    this.pose = restPose(this.info);
    this.state = cleanCharacter({});
    this.up = 0; this.talk = 0; this.wave = 0; this.talking = false; this.waving = false; this.t = 0;
    this.items = {}; this.fits = {};
    const B = this.info.bones;
    // how far to pitch the body up: from the hips-to-chest line to almost upright
    const hw = V().setFromMatrixPosition(this.pose.worldRest.get(B.hips)), cw = V().setFromMatrixPosition(this.pose.worldRest.get(B.chest || B.neck));
    const d = cw.clone().sub(hw), pitch = Math.atan2(d.y, Math.hypot(d.x, d.z));
    this.standAngle = Math.max(0, THREE.MathUtils.degToRad(78) - pitch);
    const fw = d.clone(); fw.y = 0; if (fw.lengthSq() < 1e-8) fw.set(0, 0, 1); fw.normalize();
    this.sideW = V().crossVectors(fw, V().set(0, 1, 0)).normalize();   // forward x up: turning about it lifts the front
    this.fwdW = fw;
    this.legs = Object.keys(B).filter(n => /^leg[A-Z]*$/.test(n));
    this.front = this.legs.filter(n => B[n].parent === B.chest || /^legF/.test(n));
    this.back = this.legs.filter(n => !this.front.includes(n));
    this.ankles = this.back.map(n => B[n + '_ankle']).filter(Boolean);
    this.canStand = this.info.type === 'quadruped' && this.back.length >= 2 && this.front.length >= 2;
    this.restAnkleY = null;
    // the jaw: open angle from the animal's own Roar/Eat/Browse clip, or a small default turn
    this.jawOpen = null;
    if (B.jaw) { this.jawOpen = this.pose.rest.get(B.jaw).q.clone().multiply(new THREE.Quaternion().setFromAxisAngle(V().set(1, 0, 0), 0.35)); this.jawLearned = false; }
  }
  learnJaw(clips) {
    const B = this.info?.bones; if (!B?.jaw) return;
    const r = this.pose.rest.get(B.jaw).q; let best = null, ang = 0;
    for (const c of clips || []) for (const tr of c.tracks) {
      if (!/(^|[./])jaw\.quaternion$/.test(tr.name) && tr.name !== B.jaw.uuid + '.quaternion') continue;
      for (let i = 0; i < tr.values.length; i += 4) { const q = new THREE.Quaternion().fromArray(tr.values, i), a = r.angleTo(q); if (a > ang) { ang = a; best = q; } }
    }
    if (best && ang > 0.05) { this.jawOpen = best; this.jawLearned = true; }
  }
  active() { return this.info && (this.up > 1e-3 || this.state.stance === 'up' || this.talking || this.waving || this.talk > 1e-3 || this.wave > 1e-3 || this.state.head !== 1); }
  /* before the clip runs: put every bone back to rest, so the stand-up turn is never added twice */
  before() { if (!this.active()) return; for (const [b, r] of this.pose.rest) { b.position.copy(r.p); b.quaternion.copy(r.q); b.scale.copy(r.s); } }
  turnWorld(bone, qWorld) {   // turn a bone by a world-space rotation about its own pivot
    bone.parent.updateWorldMatrix(true, false); const P = bone.parent.getWorldQuaternion(Q());
    const local = P.clone().invert().multiply(qWorld).multiply(P); bone.quaternion.premultiply(local); bone.updateMatrixWorld(true);
  }
  /* after the clip: stand up, talk, wave, head size */
  after(dt) {
    if (!this.info) return; dt = Math.min(dt || 0, 0.1); this.t += dt;
    const ease = k => 1 - Math.exp(-dt * k);
    this.up += ((this.state.stance === 'up' && this.canStand ? 1 : 0) - this.up) * ease(3);
    this.talk += ((this.talking ? 1 : 0) - this.talk) * ease(8);
    this.wave += ((this.waving ? 1 : 0) - this.wave) * ease(4);
    if (!this.active()) return;
    const B = this.info.bones, I = Q(), up = this.up;
    if (this.restAnkleY == null) { this.root.updateMatrixWorld(true); this.restAnkleY = this.ankles.map(a => V().setFromMatrixPosition(this.pose.worldRest.get(a)).y); }
    if (up > 1e-3) {
      const R = new THREE.Quaternion().setFromAxisAngle(this.sideW, this.standAngle * up), Ri = R.clone().invert();
      this.turnWorld(B.hips, R);
      for (const n of this.back) this.turnWorld(B[n], Ri);                                   // back legs stay under the body
      for (const n of this.front) this.turnWorld(B[n], I.clone().slerp(Ri, 0.78));          // front legs hang like arms
      for (const n of ['tail1']) if (B[n]) this.turnWorld(B[n], I.clone().slerp(Ri, 0.55));   // tail stays out behind
      this.turnWorld(B.neck, I.clone().slerp(Ri, 0.55)); this.turnWorld(B.head, I.clone().slerp(Ri, 0.45));   // look forward
      // a little sway so a standing animal looks alive
      this.turnWorld(B.chest || B.neck, new THREE.Quaternion().setFromAxisAngle(this.fwdW, 0.04 * up * Math.sin(this.t * 1.3)));
    }
    if (this.wave > 1e-3) {
      const paw = this.front.find(n => /R$/.test(n)) || this.front[0];
      if (paw) {
        this.turnWorld(B[paw], new THREE.Quaternion().setFromAxisAngle(this.sideW, (up > 0.5 ? 2.4 : 1.2) * this.wave));
        const knee = B[paw + '_knee']; if (knee) this.turnWorld(knee, new THREE.Quaternion().setFromAxisAngle(this.fwdW, 0.45 * this.wave * Math.sin(this.t * 9)));
      }
    }
    if (B.jaw && this.talk > 1e-3 && this.jawOpen) {
      const s = Math.max(0, Math.sin(this.t * 13) * 0.55 + Math.sin(this.t * 5.3) * 0.45);   // syllables
      B.jaw.quaternion.copy(B.jaw.quaternion.clone().slerp(this.jawOpen, Math.min(1, 0.75 * s * this.talk)));
      this.turnWorld(B.head, new THREE.Quaternion().setFromAxisAngle(this.sideW, 0.05 * this.talk * Math.sin(this.t * 4.1)));
    }
    if (this.state.head !== 1) B.head.scale.multiplyScalar(this.state.head);
    // keep the back feet on the ground
    if (up > 1e-3 && this.ankles.length) {
      this.root.updateMatrixWorld(true);
      const dy = Math.min(...this.ankles.map((a, i) => V().setFromMatrixPosition(a.matrixWorld).y - this.restAnkleY[i]));
      if (Math.abs(dy) > 1e-5) { const p = B.hips.parent; p.updateWorldMatrix(true, false); const s = V().setFromMatrixScale(p.matrixWorld).y || 1;
        const off = V().set(0, -dy / s, 0).applyQuaternion(p.getWorldQuaternion(Q()).invert()); B.hips.position.add(off); }
    }
    this.root.updateMatrixWorld(true);
  }

  /* ---------- fitting ---------- */
  fitHead() {
    if (this.fits.head) return this.fits.head;
    const F = boneFrame(this.info, this.pose, 'head'), P = bonePoints(this.info, 'head', 0.5, m => !/eye|teeth|tongue|throat|mouth/i.test(m.name + m.parent?.name));
    const s = P.map(p => p.dot(F.side)), u = P.map(p => p.dot(F.up)), f = P.map(p => p.dot(F.fwd));
    const uLo = pct(u, 0.02), uHi = pct(u, 0.98), upper = P.filter((p, i) => u[i] > uLo + 0.45 * (uHi - uLo));
    const sMid = (pct(s, 0.05) + pct(s, 0.95)) / 2, us = upper.map(p => p.dot(F.side));
    const width = Math.max(0.02, pct(us, 0.92) - pct(us, 0.08));
    // the crown of the skull: the centre strip between the ears, not the ear tips
    const strip = P.filter((p, i) => Math.abs(s[i] - sMid) < 0.14 * width);
    const su = strip.map(p => p.dot(F.up)), top = pct(su, 0.9), crownPts = strip.filter((p, i) => su[i] > top - 0.08 * width);
    const fc = mean(crownPts.map(p => p.dot(F.fwd)));
    const anchor = V().addScaledVector(F.side, sMid).addScaledVector(F.up, top - 0.06 * width).addScaledVector(F.fwd, fc);
    return (this.fits.head = { F, width, anchor, s, f, P, sMid });
  }
  fitEyes() {
    if (this.fits.eyes) return this.fits.eyes;
    const H = this.fitHead(), F = H.F;
    let E = bonePoints(this.info, 'head', 0.3, m => /eye/i.test(m.name + ' ' + (m.parent?.name || '')));
    let L = E.filter(p => p.dot(F.side) - H.sMid > 0), Rr = E.filter(p => p.dot(F.side) - H.sMid <= 0), r;
    let cL, cR;
    if (L.length > 8 && Rr.length > 8) {
      const c = A => A.reduce((a, p) => a.add(p), V()).multiplyScalar(1 / A.length); cL = c(L); cR = c(Rr);
      r = Math.max(...[L, Rr].map(A => { const cc = c(A); return pct(A.map(p => p.distanceTo(cc)), 0.95); }));
    } else {   // no separate eyes: two thirds up the face, a quarter of the head width apart
      const fr = pct(H.f, 0.85), y = H.anchor.dot(F.up) - 0.35 * H.width;
      cL = V().addScaledVector(F.side, H.sMid + 0.22 * H.width).addScaledVector(F.up, y).addScaledVector(F.fwd, fr);
      cR = V().addScaledVector(F.side, H.sMid - 0.22 * H.width).addScaledVector(F.up, y).addScaledVector(F.fwd, fr); r = 0.06 * H.width;
    }
    const mid = cL.clone().add(cR).multiplyScalar(0.5), gap = cL.distanceTo(cR);
    // eyes on the sides of a long face (bear, deer): the lenses sit in front of each eye and angle inward a little
    const frontOfEyes = Math.max(cL.dot(F.fwd), cR.dot(F.fwd)) + r * 1.3;
    const anchor = mid.clone().addScaledVector(F.fwd, frontOfEyes - mid.dot(F.fwd)).addScaledVector(F.up, r * 0.2);
    const lens = Math.min(Math.max(r * 1.7, gap * 0.26), gap * 0.48);
    return (this.fits.eyes = { F, anchor, gap: Math.max(gap, lens * 2.3), r: lens, toe: 0.12, arm: Math.max(0.3 * H.width, frontOfEyes - pct(H.f, 0.3)) });
  }
  fitNeck() {
    if (this.fits.neck) return this.fits.neck;
    const B = this.info.bones, F = boneFrame(this.info, this.pose, 'neck');
    const axis = this.pose.rest.get(B.head).p.clone(); const len = axis.length() || 0.1; axis.normalize();
    const P = bonePoints(this.info, 'neck', 0.45, m => !/eye|teeth|tongue|mouth/i.test(m.name));
    const mid = P.filter(p => { const t = p.dot(axis) / len; return t > 0.25 && t < 0.75; });
    const use = mid.length > 30 ? mid : P;
    const c = use.reduce((a, p) => a.add(p), V()).multiplyScalar(1 / Math.max(1, use.length));
    c.addScaledVector(axis, (0.5 * len) - c.dot(axis));   // ring sits half way along the neck
    const radial = use.map(p => { const d = p.clone().sub(c); d.addScaledVector(axis, -d.dot(axis)); return d; });
    const r = Math.max(0.02, pct(radial.map(d => d.length()), 0.8));
    // the throat: the side of the neck that faces down at rest
    const yS = V().copy(F.up).addScaledVector(axis, -F.up.dot(axis)); if (yS.lengthSq() < 1e-6) yS.copy(F.fwd); yS.normalize();
    const down = yS.clone().negate(), throatR = pct(radial.filter(d => d.length() > 1e-6 && d.clone().normalize().dot(down) > 0.85).map(d => d.length()), 0.85) || r;
    return (this.fits.neck = { F, axis, len, c, r, yS, throat: c.clone().addScaledVector(down, throatR * 1.02).addScaledVector(axis, 0.18 * len), size: Math.max(0.03, 0.28 * this.fitHead().width) });
  }
  fitBack() {
    if (this.fits.back) return this.fits.back;
    // the whole skin, seen from the chest bone, cut to a slice across the shoulders (skin weights alone can miss the back)
    const bn = this.info.bones.chest ? 'chest' : 'hips', F = boneFrame(this.info, this.pose, bn), B = this.info.bones, wr = this.pose.worldRest;
    const bodyLen = V().setFromMatrixPosition(wr.get(B.hips)).distanceTo(V().setFromMatrixPosition(wr.get(B.head))) || 1;
    const P = bonePoints(this.info, bn, 0, m => m === this.info.body).filter(p => Math.abs(p.dot(F.fwd)) < 0.12 * bodyLen);
    const s = P.map(p => p.dot(F.side)), width = Math.max(0.05, pct(s, 0.92) - pct(s, 0.08)), sMid = (pct(s, 0.08) + pct(s, 0.92)) / 2;
    const strip = P.filter((p, i) => Math.abs(s[i] - sMid) < 0.12 * width), su = strip.map(p => p.dot(F.up)), top = pct(su, 0.9);
    const cr = strip.filter((p, i) => su[i] > top - 0.06 * width), fc = mean(cr.map(p => p.dot(F.fwd)));
    return (this.fits.back = { bone: bn, F, width, anchor: V().addScaledVector(F.side, sMid).addScaledVector(F.up, top - 0.05 * width).addScaledVector(F.fwd, fc) });
  }
  /* put an accessory on its bone, in a frame of three axes (x, y, z) written in the bone's space */
  mount(layer, obj, boneName, x, y, z, at, scale = 1) {
    const holder = new THREE.Group(); holder.name = 'character.' + layer; holder.userData.mfCharacter = layer;
    const m = new THREE.Matrix4().makeBasis(x, y, z).scale(V().setScalar(scale)); m.setPosition(at);
    holder.matrixAutoUpdate = false; holder.matrix.copy(m); holder.add(obj);
    holder.traverse(o => { if (o.isMesh) { o.castShadow = true; o.userData.mfCharacterPiece = true; o.raycast = () => {}; } });   // taps go to the animal, not the hat
    this.info.bones[boneName].add(holder); holder.updateMatrixWorld(true); return holder;
  }
  dress(layer, id, color) {
    if (!this.info) return;
    if (this.items[layer]) { this.items[layer].removeFromParent(); this.items[layer].traverse(o => { o.geometry?.dispose?.(); o.material?.dispose?.(); }); delete this.items[layer]; }
    if (!id || id === 'none' || !MAKERS[id]) { delete this.state.layers[layer]; return; }
    this.state.layers[layer] = id; if (color) this.state.colors[layer] = color;
    const c = this.state.colors[layer] || DEF_COLOR[layer];
    if (layer === 'hat') { const H = this.fitHead(); this.items.hat = this.mount('hat', MAKERS[id](c), 'head', H.F.side, H.F.up, H.F.fwd, H.anchor, H.width * (id === 'crown' ? 0.9 : id === 'party' ? 0.8 : 1.05)); }
    else if (layer === 'eyes') { const E = this.fitEyes(); this.items.eyes = this.mount('eyes', MAKERS[id](c, E), 'head', E.F.side, E.F.up, E.F.fwd, E.anchor, 1); }
    else if (layer === 'neck') { const N = this.fitNeck();
      const z = N.yS.clone().negate(), y = N.axis.clone(), x = V().crossVectors(y, z).normalize();   // y along the neck, z out of the throat
      this.items.neck = id === 'scarf' ? this.mount('neck', MAKERS.scarf(c, N), 'neck', x, y, z, N.c.clone().addScaledVector(N.yS, 0.38 * N.r), 1) : this.mount('neck', MAKERS.bowtie(c, N), 'neck', V().crossVectors(N.F.up, N.F.fwd).normalize(), N.F.up, N.F.fwd, N.throat, 1); }
    else if (layer === 'back') { const K = this.fitBack(); this.items.back = this.mount('back', MAKERS[id](c), K.bone, K.F.side, K.F.up, K.F.fwd, K.anchor, K.width * 0.6); }
  }
  recolor(layer, color) { this.state.colors[layer] = color; const id = this.state.layers[layer]; if (id) this.dress(layer, id, color); }
  apply(c) {
    const s = cleanCharacter(c || {}); this.state.stance = s.stance; this.state.head = s.head; this.state.colors = { ...s.colors };
    for (const [layer] of CHAR_LAYERS) this.dress(layer, s.layers[layer] || 'none');
  }
  setStance(v) { this.state.stance = v === 'up' && this.canStand ? 'up' : 'four'; }
  dispose() { for (const k of Object.keys(this.items)) this.dress(k, 'none'); if (this.info) for (const [b, r] of this.pose.rest) { b.position.copy(r.p); b.quaternion.copy(r.q); b.scale.copy(r.s); } this.info = null; }
}

/* ---------- the Workbench panel ---------- */
export class CharacterPanel {
  constructor(el, { button, status, save, stopAnims } = {}) { this.el = el; this.btn = button; this.status = status || (() => {}); this.save = save; this.stopAnims = stopAnims; this.ch = null; this.open = false; }
  detach() { this.ch?.dispose(); this.ch = null; this.open = false; if (this.el) { this.el.hidden = true; this.el.textContent = ''; } if (this.btn) { this.btn.disabled = true; this.btn.classList.remove('on'); this.btn.onclick = null; } }
  attach(root, { clips = [], asset = null, saved = null, title = '' } = {}) {
    this.detach(); if (!canBeCharacter(root)) return false;
    this.ch = new AnimalCharacter(root); if (!this.ch.info) { this.ch = null; return false; }
    this.ch.learnJaw(clips); this.asset = asset; this.title = String(title || 'this animal').replace(/\s*\([^)]*\)/g, '').trim() || 'this animal';
    if (saved && !isDefault(saved)) { this.ch.apply(saved); this.status('Character look loaded: ' + describeCharacter(saved) + '.'); }
    if (this.btn) { this.btn.disabled = false; this.btn.onclick = () => this.toggle(); }
    this.render(); this.el.hidden = !this.open; return true;
  }
  toggle() { this.open = !this.open; this.el.hidden = !this.open; this.btn?.classList.toggle('on', this.open); }
  before() { this.ch?.before(); }
  after(dt) { this.ch?.after(dt); }
  render() {
    const ch = this.ch, el = this.el; el.textContent = ''; if (!ch) return;
    const h = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
    const row = (label) => { const r = h('div', 'outfit-row'); r.appendChild(h('div', 'outfit-label', label)); const o = h('div', 'outfit-opts'); r.appendChild(o); el.appendChild(r); return o; };
    const btn = (box, txt, on, fn, title) => { const b = h('button', on ? 'on' : '', txt); b.type = 'button'; if (title) b.title = title; b.onclick = fn; box.appendChild(b); return b; };
    el.appendChild(h('div', 'outfit-head', '🧸 Make ' + this.title + ' a character'));
    el.appendChild(h('div', 'status', 'The animal itself is not changed: its mouth, face, skin and moves stay as they are. The character is a look on top, saved with this model.'));
    const st = row('Stance');
    btn(st, 'On four legs', ch.state.stance !== 'up', () => { ch.setStance('four'); this.render(); });
    const upB = btn(st, 'Stand up', ch.state.stance === 'up', () => { ch.setStance('up'); this.render(); }, 'Stands on its back legs; the moves above still play');
    if (!ch.canStand) { upB.disabled = true; upB.title = 'Already stands on two legs or has no front legs'; }
    const mv = row('Moves');
    btn(mv, ch.talking ? 'Stop talking' : 'Talk', ch.talking, () => { ch.talking = !ch.talking; this.render(); }, ch.info.bones.jaw ? 'Opens and shuts its own mouth like talking' : 'This animal has no jaw bone yet').disabled = !ch.info.bones.jaw;
    btn(mv, ch.waving ? 'Stop waving' : 'Wave', ch.waving, () => { ch.waving = !ch.waving; this.render(); }).disabled = !ch.front.length;
    mv.appendChild(h('span', 'status', 'Walk, Run, Eat and Roar above still work.'));
    const hs = row('Head size'); const sl = h('input'); sl.type = 'range'; sl.min = '1'; sl.max = '1.4'; sl.step = '0.05'; sl.value = String(ch.state.head); sl.setAttribute('aria-label', 'Head size');
    const hv = h('span', 'status', Math.round(ch.state.head * 100) + '%'); sl.oninput = () => { ch.state.head = Number(sl.value); hv.textContent = Math.round(ch.state.head * 100) + '%'; }; hs.append(sl, hv);
    for (const [layer, label, opts] of CHAR_LAYERS) {
      const o = row(label), cur = ch.state.layers[layer] || 'none';
      for (const [id, txt] of opts) btn(o, txt, id === cur, () => { ch.dress(layer, id); this.render(); });
      if (cur !== 'none') { const sw = h('div', 'outfit-sw'); o.parentNode.appendChild(sw);
        for (const c of SWATCH) { const b = h('button', 'sw' + ((ch.state.colors[layer] || DEF_COLOR[layer]) === c ? ' on' : '')); b.type = 'button'; b.style.background = c; b.title = c; b.setAttribute('aria-label', label + ' colour ' + c); b.onclick = () => { ch.recolor(layer, c); this.render(); }; sw.appendChild(b); }
        const pick = h('input'); pick.type = 'color'; pick.value = ch.state.colors[layer] || DEF_COLOR[layer]; pick.setAttribute('aria-label', label + ' colour'); pick.onchange = () => { ch.recolor(layer, pick.value.toLowerCase()); this.render(); }; sw.appendChild(pick); }
    }
    const act = h('div', 'outfit-act'); el.appendChild(act);
    const sv = btn(act, 'Save on this model', false, async () => {
      if (!this.save || !this.asset) { this.status('This model is not a saved library model, so the character can be tried but not saved.'); return; }
      sv.disabled = true; try { await this.save(this.value()); this.status('Character saved: ' + describeCharacter(this.value()) + '. The animal file is unchanged.'); } catch (e) { this.status('Not saved: ' + e.message); } sv.disabled = false; });
    btn(act, 'Back to the plain animal', false, () => { ch.talking = ch.waving = false; ch.apply({}); this.render(); this.status('Plain animal again (press Save to keep it that way).'); });
  }
  value() { const s = this.ch?.state; return s ? cleanCharacter({ stance: s.stance, head: s.head, layers: s.layers, colors: s.colors }) : null; }
}
export function describeCharacter(c) {
  const s = cleanCharacter(c); if (!s) return 'plain animal';
  const names = Object.fromEntries(CHAR_LAYERS.flatMap(([, , o]) => o));
  const bits = [s.stance === 'up' ? 'standing up' : 'on four legs', ...Object.values(s.layers).map(id => names[id] || id)];
  if (s.head !== 1) bits.push('head ' + Math.round(s.head * 100) + '%');
  return bits.join(', ');
}
