/* Face controls for rigged faces (ARKit-named morph targets + eye.L / eye.R nodes).
   Shows a slider per control under the 3D view; moving a slider stops the playing clip so the pose holds. */
import * as THREE from 'three';
import { applyFaceMorph, bindFaceMorphs, restoreFaceMorphs } from '../mf-face-bindings.mjs';

const GROUPS = [
  ['Eyes', [['lookSide', 'Look left / right', -30, 30], ['lookUp', 'Look up / down', -20, 20]]],
  ['Lids', [['eyeBlinkLeft', 'Blink left'], ['eyeBlinkRight', 'Blink right'], ['eyeWideLeft', 'Wide left'], ['eyeWideRight', 'Wide right'], ['eyeSquintLeft', 'Squint left'], ['eyeSquintRight', 'Squint right']]],
  ['Brows', [['browInnerUp', 'Inner up'], ['browOuterUpLeft', 'Outer up left'], ['browOuterUpRight', 'Outer up right'], ['browDownLeft', 'Down left'], ['browDownRight', 'Down right']]],
  ['Jaw', [['jawOpen', 'Open'], ['jawLeft', 'Left'], ['jawRight', 'Right']]],
  ['Lips', [['mouthSmileLeft', 'Smile left'], ['mouthSmileRight', 'Smile right'], ['mouthFrownLeft', 'Frown left'], ['mouthFrownRight', 'Frown right'],
    ['mouthStretchLeft', 'Stretch left'], ['mouthStretchRight', 'Stretch right'], ['mouthFunnel', 'Funnel (oh)'], ['mouthPucker', 'Pucker (oo)'], ['mouthClose', 'Close'],
    ['mouthUpperUpLeft', 'Upper lip up left'], ['mouthUpperUpRight', 'Upper lip up right'], ['mouthLowerDownLeft', 'Lower lip down left'], ['mouthLowerDownRight', 'Lower lip down right'],
    ['mouthLeft', 'Mouth left'], ['mouthRight', 'Mouth right']]],
];

export function faceRigInfo(root) { let rig = null; root?.traverse(o => { if (!rig && o.userData?.faceRig) rig = o.userData.faceRig; }); return rig; }
/* three.js strips dots from node names when it loads a glTF (eye.L becomes eyeL), so match both spellings */
export function findEyes(root, rig = faceRigInfo(root)) {
  const want = {}; for (const n of rig?.eyes || ['eye.L', 'eye.R']) { want[n] = n; want[THREE.PropertyBinding.sanitizeNodeName(n)] = n; }
  const eyes = {}; root?.traverse(o => { if (want[o.name] && !eyes[want[o.name]]) eyes[want[o.name]] = o; }); return eyes;
}

export function attachFaceRig(box, root, { stopAnims, onFace } = {}) {
  box.textContent = ''; box.hidden = true;
  if (!root) return null;
  const rig = faceRigInfo(root), eyes = findEyes(root, rig);
  const eyeCount = Object.keys(eyes).length;
  // Older authored faces have combined shapes, not separate left/right controls.
  // Keep those controls honest: a bilateral blink is labeled Blink both eyes.
  const combined = [
    ['blink', 'Blink both eyes'], ['browsUp', 'Raise both brows'],
    ['smile', 'Smile'], ['frown', 'Frown'], ['lipsApart', 'Part lips'],
    ['funnel', 'Round lips (oh)'], ['pucker', 'Pucker lips (oo)'],
  ];
  const names = GROUPS.flatMap(([, controls]) => controls.map(([key]) => key))
    .filter(key => key !== 'lookSide' && key !== 'lookUp');
  const bindings = bindFaceMorphs(root, [...names, ...combined.map(([key]) => key)]);
  const legacy = combined.filter(([key]) => bindings.has(key));
  const groups = legacy.length ? [...GROUPS, ['Combined expressions', legacy]] : GROUPS;
  const up = new THREE.Vector3(...(rig?.up || [0, 1, 0])).normalize(), right = new THREE.Vector3(...(rig?.right || [1, 0, 0])).normalize();
  /* Real eyes (tools/lifeucate/milo/eyeballs.py): eyeball nodes turn to look (rig.lookNodes, axes rig.lookAxes), and lid nodes turn
     for blink / squint (rig.nodeControls: control name -> [{node, axis, deg}]). eye.L / eye.R stay the glasses anchors. */
  const lookEyes = rig?.lookNodes ? findEyes(root, { eyes: rig.lookNodes }) : eyes;
  if (rig?.lookAxes) { up.set(...rig.lookAxes.up).normalize(); right.set(...rig.lookAxes.right).normalize(); }
  const rest = {}; for (const k in lookEyes) rest[k] = lookEyes[k].userData?.rest ? new THREE.Quaternion(...lookEyes[k].userData.rest) : lookEyes[k].quaternion.clone();
  const nodeCtl = new Map(), nodeRest = new Map(), nodeVal = {};
  for (const [name, list] of Object.entries(rig?.nodeControls || {})) {
    const found = findEyes(root, { eyes: list.map(c => c.node) });
    const items = list.filter(c => found[c.node]).map(c => ({ ...c, obj: found[c.node] }));
    if (!items.length) continue;
    nodeCtl.set(name, items);
    for (const { obj } of items) if (!nodeRest.has(obj)) nodeRest.set(obj, obj.userData?.rest ? new THREE.Quaternion(...obj.userData.rest) : obj.quaternion.clone());
  }
  const setNodes = () => {
    const turn = new Map();
    for (const [name, items] of nodeCtl) for (const { obj, axis, deg } of items) {
      const t = turn.get(obj) || { axis, deg: 0 }; t.deg += deg * (nodeVal[name] || 0); turn.set(obj, t);
    }
    for (const [obj, q0] of nodeRest) { const t = turn.get(obj);
      obj.quaternion.copy(q0); if (t) obj.quaternion.multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(...t.axis), THREE.MathUtils.degToRad(t.deg))); }
  };
  const has = key => bindings.has(key) || nodeCtl.has(key);
  // Faces with painted eyes have no eyeball to turn: they move the iris with eyeLook* shapes instead.
  const LOOK = ['eyeLookOutLeft', 'eyeLookInLeft', 'eyeLookUpLeft', 'eyeLookDownLeft', 'eyeLookOutRight', 'eyeLookInRight', 'eyeLookUpRight', 'eyeLookDownRight'];
  const look = bindFaceMorphs(root, LOOK), canLook = eyeCount > 0 || look.size > 0 || Object.keys(lookEyes).length > 0;
  const gaze = { lookSide: 0, lookUp: 0 }; const inputs = {};
  const setMorph = (name, v) => { applyFaceMorph(bindings, name, v); if (nodeCtl.has(name)) { nodeVal[name] = v; setNodes(); } };
  const setEyes = () => {
    const q = new THREE.Quaternion().setFromAxisAngle(up, THREE.MathUtils.degToRad(gaze.lookSide))
      .multiply(new THREE.Quaternion().setFromAxisAngle(right, -THREE.MathUtils.degToRad(gaze.lookUp)));
    for (const k in lookEyes) {   // lookScale: a big, flat-fronted eyeball turns less for the same iris travel
      const sc = rig?.lookScale?.[lookEyes[k].name] ?? 1;
      const qk = sc === 1 ? q : new THREE.Quaternion().setFromAxisAngle(up, THREE.MathUtils.degToRad(gaze.lookSide * sc))
        .multiply(new THREE.Quaternion().setFromAxisAngle(right, -THREE.MathUtils.degToRad(gaze.lookUp * sc)));
      lookEyes[k].quaternion.copy(qk.clone().multiply(rest[k]));
    }
    if (look.size) {   // lookSide > 0 looks toward the character's left: left eye out, right eye in
      const sd = Math.max(-1, Math.min(1, gaze.lookSide / 30)), ud = Math.max(-1, Math.min(1, gaze.lookUp / 20));
      const v = { eyeLookOutLeft: Math.max(sd, 0), eyeLookInRight: Math.max(sd, 0), eyeLookInLeft: Math.max(-sd, 0), eyeLookOutRight: Math.max(-sd, 0),
        eyeLookUpLeft: Math.max(ud, 0), eyeLookUpRight: Math.max(ud, 0), eyeLookDownLeft: Math.max(-ud, 0), eyeLookDownRight: Math.max(-ud, 0) };
      for (const k in v) applyFaceMorph(look, k, v[k]);
    }
  };
  const head = document.createElement('div'); head.className = 'row'; head.style.justifyContent = 'space-between';
  head.innerHTML = '<strong>Face controls</strong>';
  const reset = document.createElement('button'); reset.type = 'button'; reset.textContent = 'Reset face';
  const faceView = document.createElement('button'); faceView.type = 'button'; faceView.textContent = 'Face close-up';
  const btns = document.createElement('span'); btns.append(faceView, reset); head.append(btns); box.append(head);
  const note = document.createElement('p'); note.className = 'note';
  const count = new Set([...bindings.keys(), ...nodeCtl.keys()]).size + (canLook ? 2 : 0), total = groups.reduce((n, [, controls]) => n + controls.length, 0);
  note.textContent = count === 0
    ? 'This version has no compatible face controls. The body skeleton does not add eyelid, brow, eye or mouth movement.'
    : count + ' of ' + total + ' controls are connected.' + (eyeCount === 1 && !look.size ? ' Only one eye is connected.' : '') + ' Moving a connected slider pauses the clip. Left and right refer to the character.';
  box.append(note);
  const grid = document.createElement('div'); grid.className = 'face-grid'; box.append(grid);
  for (const [title, ctrls] of groups) {
    const fs = document.createElement('fieldset'); const lg = document.createElement('legend'); lg.textContent = title; fs.append(lg);
    for (const [key, label, min = 0, max = 1] of ctrls) {
      const isEye = key in gaze;
      const l = document.createElement('label'); const r = document.createElement('input');
      r.type = 'range'; r.min = min; r.max = max; r.step = isEye ? 1 : 0.01; r.value = isEye ? 0 : (bindings.get(key)?.[0]?.rest ?? 0); r.setAttribute('aria-label', label);
      r.disabled = isEye ? !canLook : !has(key);
      if (r.disabled) l.title = isEye ? 'No compatible eye node on this version.' : 'No compatible shape for this control on this version.';
      r.oninput = () => { if (r.disabled) return; stopAnims?.(); const v = +r.value; if (isEye) { gaze[key] = v; setEyes(); } else setMorph(key, v); };
      l.append(document.createTextNode(label), r); fs.append(l); inputs[key] = r;
    }
    grid.append(fs);
  }
  reset.disabled = count === 0;
  reset.onclick = () => { if (reset.disabled) return; stopAnims?.(); for (const k in inputs) inputs[k].value = bindings.get(k)?.[0]?.rest ?? 0; gaze.lookSide = gaze.lookUp = 0; setEyes(); restoreFaceMorphs(bindings); restoreFaceMorphs(look); for (const k in nodeVal) nodeVal[k] = 0; setNodes(); };
  faceView.onclick = () => onFace?.(eyes);
  box.hidden = false;
  return { reset: () => reset.onclick() };
}
