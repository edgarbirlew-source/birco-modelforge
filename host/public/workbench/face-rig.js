/* Face controls for rigged faces (ARKit-named morph targets + eye.L / eye.R nodes).
   Shows a slider per control under the 3D view; moving a slider stops the playing clip so the pose holds. */
import * as THREE from 'three';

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
  const morphs = []; const rig = faceRigInfo(root); const eyes = findEyes(root, rig);
  root.traverse(o => { if (o.morphTargetDictionary) morphs.push(o); });
  const eyeCount = Object.keys(eyes).length;
  const bindings = new Map();
  for (const [, controls] of GROUPS) for (const [name] of controls) {
    if (name === 'lookSide' || name === 'lookUp') continue;
    const bound = morphs.flatMap(m => {
      const i = m.morphTargetDictionary[name];
      const positions = m.geometry?.morphAttributes?.position;
      return Number.isInteger(i) && i >= 0 && i < (m.morphTargetInfluences?.length ?? 0) &&
        positions?.[i]?.count > 0 ? [[m, i]] : [];
    });
    if (bound.length) bindings.set(name, bound);
  }
  const up = new THREE.Vector3(...(rig?.up || [0, 1, 0])).normalize(), right = new THREE.Vector3(...(rig?.right || [1, 0, 0])).normalize();
  const rest = {}; for (const k in eyes) rest[k] = eyes[k].userData?.rest ? new THREE.Quaternion(...eyes[k].userData.rest) : eyes[k].quaternion.clone();
  const gaze = { lookSide: 0, lookUp: 0 }; const inputs = {};
  const setMorph = (name, v) => { for (const [mesh, index] of bindings.get(name) ?? []) mesh.morphTargetInfluences[index] = v; };
  const setEyes = () => {
    const q = new THREE.Quaternion().setFromAxisAngle(up, THREE.MathUtils.degToRad(gaze.lookSide))
      .multiply(new THREE.Quaternion().setFromAxisAngle(right, -THREE.MathUtils.degToRad(gaze.lookUp)));
    for (const k in eyes) eyes[k].quaternion.copy(q.clone().multiply(rest[k]));
  };
  const head = document.createElement('div'); head.className = 'row'; head.style.justifyContent = 'space-between';
  head.innerHTML = '<strong>Face controls</strong>';
  const reset = document.createElement('button'); reset.type = 'button'; reset.textContent = 'Reset face';
  const faceView = document.createElement('button'); faceView.type = 'button'; faceView.textContent = 'Face close-up';
  const btns = document.createElement('span'); btns.append(faceView, reset); head.append(btns); box.append(head);
  const note = document.createElement('p'); note.className = 'note';
  const count = bindings.size + (eyeCount ? 2 : 0), total = GROUPS.reduce((n, [, controls]) => n + controls.length, 0);
  note.textContent = count === 0
    ? 'This version has no compatible face controls. The body skeleton does not add eyelid, brow, eye or mouth movement.'
    : count + ' of ' + total + ' controls are connected.' + (eyeCount === 1 ? ' Only one eye is connected.' : '') + ' Moving a connected slider pauses the clip. Left and right refer to the character.';
  box.append(note);
  const grid = document.createElement('div'); grid.className = 'face-grid'; box.append(grid);
  for (const [title, ctrls] of GROUPS) {
    const fs = document.createElement('fieldset'); const lg = document.createElement('legend'); lg.textContent = title; fs.append(lg);
    for (const [key, label, min = 0, max = 1] of ctrls) {
      const isEye = key in gaze;
      const l = document.createElement('label'); const r = document.createElement('input');
      r.type = 'range'; r.min = min; r.max = max; r.step = isEye ? 1 : 0.01; r.value = 0; r.setAttribute('aria-label', label);
      r.disabled = isEye ? eyeCount === 0 : !bindings.has(key);
      if (r.disabled) l.title = isEye ? 'No compatible eye node on this version.' : 'No compatible shape for this control on this version.';
      r.oninput = () => { if (r.disabled) return; stopAnims?.(); const v = +r.value; if (isEye) { gaze[key] = v; setEyes(); } else setMorph(key, v); };
      l.append(document.createTextNode(label), r); fs.append(l); inputs[key] = r;
    }
    grid.append(fs);
  }
  reset.disabled = count === 0;
  reset.onclick = () => { if (reset.disabled) return; stopAnims?.(); for (const k in inputs) inputs[k].value = 0; gaze.lookSide = gaze.lookUp = 0; setEyes(); for (const key of bindings.keys()) setMorph(key, 0); };
  faceView.onclick = () => onFace?.(eyes);
  box.hidden = false;
  return { reset: () => reset.onclick() };
}
