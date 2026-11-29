/* Face controls for rigged faces (ARKit-named morph targets + eye.L / eye.R nodes).
   Shows a slider per control under the 3D view; moving a slider stops the playing clip so the pose holds. */
import * as THREE from 'three';

const GROUPS = [
  ['Eyes', [['lookSide', 'Look left / right', -30, 30], ['lookUp', 'Look up / down', -20, 20]]],
  ['Eye look', [['eyesLookLeft', 'Look left'], ['eyesLookRight', 'Look right'], ['eyesLookUp', 'Look up'], ['eyesLookDown', 'Look down']]],
  ['Lids', [['eyeBlinkLeft', 'Blink left'], ['eyeBlinkRight', 'Blink right'], ['eyeWideLeft', 'Wide left'], ['eyeWideRight', 'Wide right'], ['eyeSquintLeft', 'Squint left'], ['eyeSquintRight', 'Squint right'],
    ['eyeDroopLeft', 'Droop left'], ['eyeDroopRight', 'Droop right']]],
  ['Brows', [['browInnerUp', 'Inner up'], ['browOuterUpLeft', 'Outer up left'], ['browOuterUpRight', 'Outer up right'], ['browDownLeft', 'Down left'], ['browDownRight', 'Down right']]],
  ['Ears', [['earsBackLeft', 'Back left'], ['earsBackRight', 'Back right'], ['earsForwardLeft', 'Forward left'], ['earsForwardRight', 'Forward right'], ['earsDroopLeft', 'Droop left'], ['earsDroopRight', 'Droop right']]],
  ['Nose', [['noseSneerLeft', 'Sneer left'], ['noseSneerRight', 'Sneer right'], ['nostrilFlare', 'Nostrils flare']]],
  ['Jaw', [['jawOpen', 'Open'], ['jawLeft', 'Left'], ['jawRight', 'Right'], ['tongueOut', 'Tongue out'], ['throatSwallow', 'Swallow'], ['cheekPuff', 'Cheeks puff']]],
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

export function attachFaceRig(box, root, { stopAnims, onFace, clips = [] } = {}) {
  box.textContent = ''; box.hidden = true;
  if (!root) return null;
  const morphs = []; const rig = faceRigInfo(root); const eyes = findEyes(root, rig);
  root.traverse(o => { if (o.morphTargetDictionary && 'jawOpen' in o.morphTargetDictionary) morphs.push(o); });
  if (!morphs.length) return null;
  const up = new THREE.Vector3(...(rig?.up || [0, 1, 0])).normalize(), right = new THREE.Vector3(...(rig?.right || [1, 0, 0])).normalize();
  const rest = {}; for (const k in eyes) rest[k] = eyes[k].userData?.rest ? new THREE.Quaternion(...eyes[k].userData.rest) : eyes[k].quaternion.clone();
  const gaze = { lookSide: 0, lookUp: 0 }; const inputs = {};
  const setMorph = (name, v) => { for (const m of morphs) { const i = m.morphTargetDictionary[name]; if (i != null) m.morphTargetInfluences[i] = v; } };
  const setEyes = () => {
    const q = new THREE.Quaternion().setFromAxisAngle(up, THREE.MathUtils.degToRad(gaze.lookSide))
      .multiply(new THREE.Quaternion().setFromAxisAngle(right, -THREE.MathUtils.degToRad(gaze.lookUp)));
    for (const k in eyes) eyes[k].quaternion.copy(q.clone().multiply(rest[k]));
  };
  const hasEyes = Object.keys(eyes).length > 0;
  let faceMixer = null, faceRaf = 0; const fclock = new THREE.Clock();
  const stopFace = () => { if (faceMixer) { faceMixer.stopAllAction(); faceMixer = null; } cancelAnimationFrame(faceRaf); };
  const head = document.createElement('div'); head.className = 'row'; head.style.justifyContent = 'space-between';
  head.innerHTML = '<strong>Face controls</strong>';
  const reset = document.createElement('button'); reset.type = 'button'; reset.textContent = 'Reset face';
  const faceView = document.createElement('button'); faceView.type = 'button'; faceView.textContent = 'Face close-up';
  const btns = document.createElement('span'); btns.append(faceView, reset); head.append(btns); box.append(head);
  const note = document.createElement('p'); note.className = 'note'; note.textContent = lib ? 'Tap an expression, or move a slider (it pauses the clip so the pose holds). Left and right are the animal\'s own left and right.' : 'Moving a slider pauses the clip so the pose holds. Left and right are his left and right.'; box.append(note);
  const lib = rig?.expressions;
  let style = 'realistic';
  const syncSliders = () => { for (const k in inputs) if (!(k in gaze)) { const m = morphs.find(m => k in m.morphTargetDictionary); if (m) inputs[k].value = m.morphTargetInfluences[m.morphTargetDictionary[k]]; } };
  const pose = w => { stopAnims?.(); stopFace(); for (const m of morphs) m.morphTargetInfluences.fill(0); for (const k in w) setMorph(k, w[k]); syncSliders(); };
  if (lib) {   /* animal expression library (recon/creatures_v2/expressions.py): realistic and cartoon faces, talking mouth shapes, moving faces */
    const ex = document.createElement('div'); ex.className = 'face-ex'; box.append(ex);
    const row = (title) => { const d = document.createElement('div'); d.className = 'face-row'; const t = document.createElement('strong'); t.textContent = title; d.append(t); ex.append(d); return d; };
    const btn = (parent, label, fn) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = label; b.onclick = () => { for (const o of ex.querySelectorAll('button.on')) o.classList.remove('on'); b.classList.add('on'); fn(); }; parent.append(b); return b; };
    const sty = row('Style');
    for (const k of ['realistic', 'cartoon']) { const b = document.createElement('button'); b.type = 'button'; b.textContent = k === 'realistic' ? 'Realistic' : 'Cartoon'; b.className = 'face-style' + (k === style ? ' on' : ''); b.onclick = () => { style = k; for (const o of sty.querySelectorAll('.face-style')) o.classList.toggle('on', o === b); }; sty.append(b); }
    const exr = row('Expressions');
    for (const name of Object.keys(lib.realistic || {})) btn(exr, name, () => pose(lib[style]?.[name] || {}));
    if (rig.visemes) { const vr = row('Talking mouth shapes'); for (const v of Object.keys(rig.visemes.realistic || {})) btn(vr, v, () => pose(rig.visemes[style]?.[v] || {})); }
    const moving = clips.filter(c => /^(Face|Cartoon) /.test(c.name) && !Object.keys(lib.realistic).some(n => c.name === 'Face ' + n || c.name === 'Cartoon ' + n));
    if (moving.length) {
      const mr = row('Moving faces');
      for (const c of moving) btn(mr, c.name.replace(/^Face /, ''), () => {
        stopAnims?.(); stopFace(); for (const m of morphs) m.morphTargetInfluences.fill(0);
        faceMixer = new THREE.AnimationMixer(root); faceMixer.clipAction(c).play(); fclock.getDelta();
        const tick = () => { faceMixer?.update(fclock.getDelta()); faceRaf = requestAnimationFrame(tick); }; tick();
      });
    }
  }
  const grid = document.createElement('div'); grid.className = 'face-grid'; box.append(grid);
  for (const [title, ctrls] of GROUPS) {
    const fs = document.createElement('fieldset'); const lg = document.createElement('legend'); lg.textContent = title; fs.append(lg);
    for (const [key, label, min = 0, max = 1] of ctrls) {
      const isEye = key in gaze; if (isEye ? !hasEyes : !morphs.some(m => key in m.morphTargetDictionary)) continue;
      const l = document.createElement('label'); const r = document.createElement('input');
      r.type = 'range'; r.min = min; r.max = max; r.step = isEye ? 1 : 0.01; r.value = 0; r.setAttribute('aria-label', label);
      r.oninput = () => { stopAnims?.(); stopFace(); const v = +r.value; if (isEye) { gaze[key] = v; setEyes(); } else setMorph(key, v); };
      l.append(document.createTextNode(label), r); fs.append(l); inputs[key] = r;
    }
    if (fs.children.length > 1) grid.append(fs);
  }
  reset.onclick = () => { stopAnims?.(); stopFace(); for (const k in inputs) inputs[k].value = 0; gaze.lookSide = gaze.lookUp = 0; setEyes(); for (const m of morphs) m.morphTargetInfluences.fill(0); };
  faceView.onclick = () => onFace?.(eyes);
  box.hidden = false;
  return { reset: () => reset.onclick() };
}
