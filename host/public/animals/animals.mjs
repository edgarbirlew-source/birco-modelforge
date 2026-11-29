// Animal library page (MASTER ANIMAL ASSET LIBRARY work order, lane 4, 2026-11-29).
// Mobile first: the 3D view sits at the top, the tools are tabs under it (one open at a time) and the list is below,
// so nothing long stands between picking an animal and seeing it. On a wide screen the list is on the left and
// the viewer stays in view on the right. Only thumbnails load for the list; a model file loads when it is picked.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { buildCatalog, filterAnimals, partOf, PARTS, FACE_CLIP, RIGS, fixNote, versionOf } from './animals-core.mjs?v=20261129b';
window.__mfStep = 'imports loaded';
if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});

const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const getJSON = async (u, optional) => { const r = await fetch(u, { cache: 'no-cache' }); if (r.status === 401) { location.href = '/login'; throw new Error('sign in'); } if (!r.ok) { if (optional) return null; throw new Error(u + ' could not be loaded (' + r.status + ')'); } return r.json(); };
const store = { get(k, d) { try { const v = localStorage.getItem('mf.animals.' + k); return v == null ? d : v; } catch { return d; } }, set(k, v) { try { localStorage.setItem('mf.animals.' + k, v); } catch {} } };

// ---------- viewer ----------
const view = $('view');
const R = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); // preserveDrawingBuffer: the fix request takes a picture of the view
R.setPixelRatio(Math.min(devicePixelRatio, 2)); view.prepend(R.domElement);
R.toneMapping = THREE.ACESFilmicToneMapping; R.outputColorSpace = THREE.SRGBColorSpace;
const scene = new THREE.Scene();
const env = new THREE.PMREMGenerator(R).fromScene(new RoomEnvironment(), 0.04).texture; scene.environment = env;
const hemi = new THREE.HemisphereLight(0xffffff, 0x8a8478, 1.1); scene.add(hemi);
const sun = new THREE.DirectionalLight(0xffffff, 1.8); sun.position.set(4, 8, 5); scene.add(sun);
const rim = new THREE.DirectionalLight(0xffffff, 1.2); rim.position.set(-4, 6, -6); scene.add(rim);
const cam = new THREE.PerspectiveCamera(35, 4 / 3, 0.01, 500);
const fill = new THREE.DirectionalLight(0xffffff, 1.1); fill.position.set(0.3, 0.4, 1); cam.add(fill); scene.add(cam);
const ctl = new OrbitControls(cam, R.domElement); ctl.enableDamping = true; ctl.autoRotate = store.get('spin', '1') === '1'; ctl.autoRotateSpeed = 1.2; ctl.enablePan = true; ctl.screenSpacePanning = true;
const grid = new THREE.GridHelper(10, 20, 0x888888, 0xbbbbbb); grid.material.opacity = .35; grid.material.transparent = true; scene.add(grid);
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const clock = new THREE.Clock();
window.__mfView = { camera: cam, controls: ctl, baseAspect: 4 / 3, reset: () => cur && frame(cur.holder) }; // phone controls (mf-mobile.js)
function size() { const w = view.clientWidth, h = view.clientHeight; R.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); }
new ResizeObserver(size).observe(view); size();

let bgChoice = store.get('bg', 'auto');
function applyBg() { scene.background = new THREE.Color(bgChoice === 'auto' ? (css('--view') || '#e3eaf3') : bgChoice); }
applyBg(); matchMedia('(prefers-color-scheme: dark)').addEventListener('change', applyBg);

const LIGHTS = { // [hemi sky, hemi ground, hemi I, sun colour, sun I, sun pos, rim I, fill I, env I]
  studio: [0xffffff, 0x8a8478, 1.1, 0xffffff, 1.8, [4, 8, 5], 1.2, 1.1, 1],
  day: [0xbcd9ff, 0x7a6a50, 1.0, 0xfff1dc, 3.0, [6, 10, 3], .6, .5, .8],
  overcast: [0xe6ebf0, 0x8a8d90, 1.8, 0xffffff, .5, [0, 10, 0], .4, .6, 1.1],
  sunset: [0xffb27a, 0x3a2a40, .8, 0xff8a3d, 2.6, [8, 2, 2], .9, .35, .55],
  night: [0x34507a, 0x0a0d14, .45, 0x9db8ff, .7, [-3, 8, -4], 1.1, .15, .25],
};
let lightChoice = store.get('light', 'studio'), expo = +store.get('expo', '1');
function applyLight() {
  const L = LIGHTS[lightChoice] || LIGHTS.studio;
  hemi.color.set(L[0]); hemi.groundColor.set(L[1]); hemi.intensity = L[2]; sun.color.set(L[3]); sun.intensity = L[4]; sun.position.set(...L[5]);
  rim.intensity = L[6]; fill.intensity = L[7]; envI = L[8]; R.toneMappingExposure = expo;
  if (cur) cur.scene.traverse(o => { if (o.isMesh) for (const m of [].concat(o.material)) if (m && 'envMapIntensity' in m) m.envMapIntensity = 1.6 * envI; });
}
let envI = 1;

function boxOf(obj) { obj.updateMatrixWorld(true); obj.traverse(o => { if (o.isSkinnedMesh) o.skeleton.update(); }); return new THREE.Box3().setFromObject(obj); }
function frame(obj) {
  cam.up.set(0, 1, 0); // free turn may have tipped the camera
  const b = boxOf(obj), s = b.getSize(new THREE.Vector3()), c = b.getCenter(new THREE.Vector3());
  const d = Math.max(s.x, s.y, s.z) * 1.7 * Math.max(1, (4 / 3) / cam.aspect);
  ctl.target.copy(c); cam.position.set(c.x + d * .75, c.y + d * .35, c.z + d * .9); cam.near = d / 300; cam.far = d * 40; cam.updateProjectionMatrix();
  grid.position.y = b.min.y; grid.scale.setScalar(Math.max(0.2, d / 6));
}

// ---------- loaded model state ----------
const cache = new Map(); // url -> gltf (last 3 kept; the rest freed so a phone does not run out of memory)
let cur = null;          // { animal, ver, url, scene, holder, anim, bytes, sha }
let mixer = null, action = null, playing = true, loopOn = store.get('loop', '1') === '1', speed = +store.get('speed', '1');
let skelHelper = null, wireOn = false, mode = 'normal', style = 'real';
let jaw = null;          // { bone, rest, axis, max, value }
let morphs = [];         // [{ mesh, index, name }]
let faceSel = '';
function disposeGltf(g) { g.scene.traverse(o => { if (o.isMesh) { o.geometry?.dispose(); for (const m of [].concat(o.material)) { if (!m) continue; for (const k in m) if (m[k]?.isTexture) m[k].dispose(); m.dispose(); } } }); }
async function loadGltf(url) {
  if (cache.has(url)) { const g = cache.get(url); cache.delete(url); cache.set(url, g); return g; }
  const r = await fetch(url, { cache: 'no-cache' }); if (!r.ok) throw new Error('could not load the model (' + r.status + ')');
  const buf = await r.arrayBuffer();
  let sha = null; try { const h = await crypto.subtle.digest('SHA-256', buf); sha = [...new Uint8Array(h)].map(b => b.toString(16).padStart(2, '0')).join(''); } catch {}
  const g = await loader.parseAsync(buf, url.replace(/[^/]*$/, ''));
  g.bytes = buf.byteLength; g.sha = sha;
  g.scene.traverse(o => { if (o.isMesh && o.geometry && !o.geometry.attributes.normal) o.geometry.computeVertexNormals();
    if (o.isMesh) { o.userData.mat0 = o.material; for (const m of [].concat(o.material)) if (m && 'envMapIntensity' in m) m.envMapIntensity = 1.6 * envI; } });
  const b = boxOf(g.scene), c = b.getCenter(new THREE.Vector3()); g.scene.position.set(-c.x, -b.min.y, -c.z);
  g.holder = new THREE.Group(); g.holder.add(g.scene);
  cache.set(url, g);
  while (cache.size > 3) { const [k, old] = cache.entries().next().value; if (cur?.url === k) { cache.delete(k); cache.set(k, old); continue; } cache.delete(k); disposeGltf(old); }
  return g;
}

async function showVersion(animal, ver, why = '') {
  sel = animal; markSel(); window.__mfAnimSw?.refresh();
  $('aname').textContent = animal.name;
  const st = animal.status;
  $('aline').innerHTML = `${esc(animal.species || '')}${animal.species ? ' · ' : ''}${esc(groupLabel(animal.group))} · ${esc(RIGS[animal.rig] || animal.rig || '')} · <span class="${st.cls}">${esc(st.label)}</span>` +
    (ver && animal.model && ver.id !== animal.model.id ? ` · <b class="warn">Older version: ${esc(ver.id)}</b> <button type="button" id="backcur">Back to current</button>` : '');
  const back = $('backcur'); if (back) back.onclick = () => showVersion(animal, animal.model);
  const u = new URL(location.href); u.searchParams.set('a', animal.id); if (ver && animal.model && ver.id !== animal.model.id) u.searchParams.set('v', ver.id); else u.searchParams.delete('v'); history.replaceState(null, '', u);
  window.mfSetAssetNavigation?.(ver && ver.where === 'library' ? ver.id : '');
  renderVersions(animal, ver); renderParts(); setPick('');
  if (!ver) {
    if (cur) scene.remove(cur.holder); cur = null; mixer = null; action = null; clearSkel();
    $('badge').textContent = animal.name + ': no 3D model yet'; $('loading').hidden = false;
    $('loading').innerHTML = `<div><b>${esc(animal.name)}</b> is on the list but not built yet.<br><span class="note">${esc(animal.registryStatus === 'building' ? 'It is being built now.' : 'It will show here once it is built and checked.')}</span></div>`;
    renderClips(); renderFaces(); renderTex(); renderStats(); renderExport(); renderFixes(); return;
  }
  const url = style === 'toon' && animal.stylized && ver.id === animal.model?.id ? animal.stylized.glb : ver.glb;
  $('badge').textContent = animal.name + (ver.id !== animal.model?.id ? ' · ' + ver.id : '');
  $('loading').hidden = false; $('loading').textContent = 'Loading ' + animal.name + '…';
  try {
    const g = await loadGltf(url); if (sel !== animal) return;
    if (cur) scene.remove(cur.holder); clearSkel();
    cur = { animal, ver, url, scene: g.scene, holder: g.holder, anim: g.animations || [], bytes: g.bytes, sha: g.sha, gltf: g };
    scene.add(g.holder);
    mixer = cur.anim.length ? new THREE.AnimationMixer(g.scene) : null; action = null;
    setupJaw(); setupMorphs();
    applyMode(); applyWire(); if (store.get('skel', '0') === '1') toggleSkel(true);
    renderClips(); renderFaces(); renderTex(); renderStats(); renderExport(); renderFixes(); applyLight();
    const first = cur.anim.find(a => /^idle$/i.test(a.name)) || cur.anim[0]; if (first) playClip(first.name); else restPose();
    frame(g.holder); $('loading').hidden = true;
  } catch (e) { $('loading').textContent = 'Could not show it: ' + e.message; }
}

// ---------- moves ----------
function renderClips() {
  const el = $('clips');
  if (!cur) { el.innerHTML = '<span class="note">No moves: nothing is built yet.</span>'; return; }
  if (!cur.anim.length) { el.innerHTML = '<span class="note">This model has no moves yet (not rigged).</span>'; return; }
  el.innerHTML = cur.anim.map(a => `<button type="button" data-clip="${esc(a.name)}">${esc(a.name)}</button>`).join('') + '<button type="button" data-clip="">Stand still</button>';
  markClip();
}
$('clips').onclick = e => { const b = e.target.closest('button'); if (!b || b.dataset.clip === undefined) return; if (b.dataset.clip) playClip(b.dataset.clip); else restPose(); };
function playClip(name) {
  if (!mixer) return; const clip = cur.anim.find(a => a.name === name); if (!clip) return;
  if (action) action.stop();
  action = mixer.clipAction(clip); action.reset(); applyLoop(); action.setEffectiveTimeScale(speed); action.paused = !playing; action.play();
  $('time').max = clip.duration.toFixed(3); markClip(); markFaceClip();
}
function restPose() { if (mixer) mixer.stopAllAction(); action = null; cur?.scene.traverse(o => { if (o.isSkinnedMesh) o.skeleton.pose(); }); markClip(); markFaceClip(); }
function applyLoop() { if (!action) return; action.setLoop(loopOn ? THREE.LoopRepeat : THREE.LoopOnce, Infinity); action.clampWhenFinished = !loopOn; }
function markClip() { const n = action?.getClip().name ?? ''; document.querySelectorAll('#clips button').forEach(b => b.classList.toggle('on', b.dataset.clip === n)); }
$('playb').onclick = () => { playing = !playing; if (action) { action.paused = !playing; if (playing && !action.isRunning()) { action.reset(); action.play(); } } $('playb').textContent = playing ? 'Pause' : 'Play'; };
document.querySelectorAll('[data-loop]').forEach(b => b.onclick = () => { loopOn = b.dataset.loop === '1'; store.set('loop', loopOn ? '1' : '0'); document.querySelectorAll('[data-loop]').forEach(x => x.classList.toggle('on', x === b)); if (action) { applyLoop(); if (loopOn && !action.isRunning()) { action.reset(); action.play(); } } });
const spd = $('spd'); spd.value = speed; $('spdv').textContent = speed.toFixed(2).replace(/0$/, '') + '×';
spd.oninput = () => { speed = +spd.value; store.set('speed', String(speed)); $('spdv').textContent = speed.toFixed(2).replace(/0$/, '') + '×'; if (action) action.setEffectiveTimeScale(speed); };
$('time').oninput = () => { if (!action) return; playing = false; action.paused = true; $('playb').textContent = 'Play'; action.time = +$('time').value; mixer.update(0); };

// ---------- faces: morph targets (expressions lane), face moves (clips) and the jaw ----------
function setupJaw() {
  jaw = null; let bone = null; cur.scene.traverse(o => { if (o.isBone && /^jaw$/i.test(o.name) && !bone) bone = o; }); if (!bone) return;
  const rest = bone.quaternion.clone();
  // learn which way the jaw opens from a clip that moves it (Roar opens widest): rest -> widest key
  let best = null, ang = 0;
  for (const clip of cur.anim) for (const t of clip.tracks) {
    if (!/(^|\/|\.)jaw\.quaternion$/i.test(t.name) && t.name !== bone.name + '.quaternion') continue;
    const v = t.values; for (let i = 0; i < v.length; i += 4) { const q = new THREE.Quaternion(v[i], v[i + 1], v[i + 2], v[i + 3]); const d = rest.clone().invert().multiply(q); const a = 2 * Math.acos(Math.min(1, Math.abs(d.w))); if (a > ang) { ang = a; best = d; } }
  }
  if (!best || ang < 0.02) return;
  const s = Math.sqrt(1 - best.w * best.w) || 1, axis = new THREE.Vector3(best.x / s, best.y / s, best.z / s).multiplyScalar(Math.sign(best.w) || 1).normalize();
  jaw = { bone, rest, axis, max: ang * 1.1, value: 0 };
}
function setupMorphs() {
  morphs = []; const seen = new Set();
  cur.scene.traverse(o => { if (o.isMesh && o.morphTargetDictionary) for (const [name, index] of Object.entries(o.morphTargetDictionary)) { morphs.push({ mesh: o, index, name }); seen.add(name); } });
  morphs.names = [...seen]; faceSel = '';
}
const nice = s => String(s).replace(/^(expr|exp|face|bs|shape)[_\-.]?/i, '').replace(/[_\-.]+/g, ' ').replace(/^\w/, c => c.toUpperCase());
function setMorph(name, w) { for (const m of morphs) if (m.name === name) m.mesh.morphTargetInfluences[m.index] = w; }
function renderFaces() {
  const box = $('faces');
  if (!cur) { box.innerHTML = '<span class="note">Nothing built yet.</span>'; return; }
  const faceClips = cur.anim.filter(a => FACE_CLIP.test(a.name));
  const names = morphs.names || [];
  let h = '';
  if (names.length) {
    h += `<b>Expressions</b> <span class="note">(${names.length})</span><div class="chips" id="exprs" style="margin-top:4px">${names.map(n => `<button type="button" data-ex="${esc(n)}">${esc(nice(n))}</button>`).join('')}<button type="button" data-ex="">Neutral</button></div>
      <label class="note" style="display:block;margin-top:6px">Strength <b id="exv">100%</b><input type="range" id="exs" min="0" max="1" step="0.01" value="1"></label>`;
  } else h += '<p class="note" style="margin:0 0 6px">No expression shapes on this model yet (the facial expression work adds them: happy, angry, snarl, blink and the rest). Until then you can open the mouth and play the face moves it has.</p>';
  if (jaw) h += `<label class="note" style="display:block;margin-top:6px">Mouth open <b id="jawv">0%</b><input type="range" id="jaws" min="0" max="1" step="0.01" value="0"></label>`;
  else if (!names.length) h += '<p class="note" style="margin:0">This model has no jaw bone.</p>';
  if (faceClips.length) h += `<b style="display:block;margin-top:8px">Face moves</b><div class="chips" id="fclips" style="margin-top:4px">${faceClips.map(a => `<button type="button" data-clip="${esc(a.name)}">${esc(a.name)}</button>`).join('')}</div>`;
  box.innerHTML = h;
  const ex = $('exprs'), exs = $('exs');
  if (ex) {
    const apply = () => { for (const n of names) setMorph(n, n === faceSel ? +exs.value : 0); $('exv').textContent = Math.round(exs.value * 100) + '%'; ex.querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.ex === faceSel)); };
    ex.onclick = e => { const b = e.target.closest('button'); if (!b) return; faceSel = b.dataset.ex; apply(); }; exs.oninput = apply; apply();
  }
  const js = $('jaws'); if (js) js.oninput = () => { jaw.value = +js.value; $('jawv').textContent = Math.round(js.value * 100) + '%'; };
  const fc = $('fclips'); if (fc) fc.onclick = e => { const b = e.target.closest('button'); if (b?.dataset.clip) playClip(b.dataset.clip); };
  markFaceClip();
}
function markFaceClip() { const n = action?.getClip().name ?? ''; document.querySelectorAll('#fclips button').forEach(b => b.classList.toggle('on', b.dataset.clip === n)); }
const _q = new THREE.Quaternion();
function applyJaw() { if (!jaw || !cur) return; if (!action) jaw.bone.quaternion.copy(jaw.rest); if (jaw.value > 0) jaw.bone.quaternion.multiply(_q.setFromAxisAngle(jaw.axis, jaw.value * jaw.max)); }

// ---------- look: display mode, wireframe, skeleton, lighting, background, realistic vs stylized ----------
const toonRamp = (() => { const d = new Uint8Array([70, 70, 70, 255, 160, 160, 160, 255, 255, 255, 255, 255]); const t = new THREE.DataTexture(d, 3, 1); t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t; })();
const matCache = new WeakMap();
function altMat(m0, kind) {
  let per = matCache.get(m0); if (!per) matCache.set(m0, per = {});
  if (per[kind]) return per[kind];
  const base = { side: m0.side, transparent: m0.transparent, opacity: m0.opacity, alphaTest: m0.alphaTest };
  let m;
  if (kind === 'clay') m = new THREE.MeshStandardMaterial({ ...base, color: 0xb9b4ac, roughness: .8, metalness: 0 });
  else if (kind === 'texture') m = new THREE.MeshBasicMaterial({ ...base, map: m0.map || null, color: m0.map ? 0xffffff : (m0.color || 0xffffff) });
  else if (kind === 'toon') m = new THREE.MeshToonMaterial({ ...base, map: m0.map || null, color: m0.color || 0xffffff, gradientMap: toonRamp });
  m.name = (m0.name || '') + ' (' + kind + ')';
  return per[kind] = m;
}
function applyMode() {
  if (!cur) return;
  const kind = mode !== 'normal' ? mode : style === 'toon' && !(cur.animal.stylized && cur.url === cur.animal.stylized.glb) ? 'toon' : null;
  cur.scene.traverse(o => { if (!o.isMesh) return; const m0 = o.userData.mat0; o.material = !kind ? m0 : Array.isArray(m0) ? m0.map(m => altMat(m, kind, o.isSkinnedMesh)) : altMat(m0, kind, o.isSkinnedMesh); });
  applyWire();
  $('stylenote').textContent = style === 'toon' ? (cur.animal.stylized ? 'Stylized: the stylized model built for this animal.' : 'Stylized preview: cartoon shading on the realistic model. A separate stylized model is not built for this animal yet.') : '';
}
function applyWire() { cur?.scene.traverse(o => { if (o.isMesh) for (const m of [].concat(o.material)) if (m) m.wireframe = wireOn; }); $('wire').classList.toggle('on', wireOn); }
function clearSkel() { if (skelHelper) { scene.remove(skelHelper); skelHelper.dispose?.(); skelHelper = null; } }
function toggleSkel(on) {
  clearSkel(); if (on && cur) { skelHelper = new THREE.SkeletonHelper(cur.scene); skelHelper.material.depthTest = false; skelHelper.material.linewidth = 2; skelHelper.renderOrder = 999; scene.add(skelHelper); }
  $('skel').classList.toggle('on', !!skelHelper); store.set('skel', on ? '1' : '0');
}
$('modes').onclick = e => { const b = e.target.closest('button'); if (!b) return; mode = b.dataset.mode; $('modes').querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b)); applyMode(); };
$('wire').onclick = () => { wireOn = !wireOn; applyWire(); };
$('skel').onclick = () => toggleSkel(!skelHelper);
$('gridb').onclick = () => { grid.visible = !grid.visible; $('gridb').classList.toggle('on', grid.visible); };
$('lights').onclick = e => { const b = e.target.closest('button'); if (!b) return; lightChoice = b.dataset.l; store.set('light', lightChoice); markOn('lights', 'l', lightChoice); applyLight(); };
$('expo').value = expo; $('expo').oninput = () => { expo = +$('expo').value; store.set('expo', String(expo)); applyLight(); };
$('bgs').onclick = e => { const b = e.target.closest('button'); if (!b) return; bgChoice = b.dataset.bg; store.set('bg', bgChoice); markOn('bgs', 'bg', bgChoice); applyBg(); };
function markOn(box, key, v) { $(box).querySelectorAll('button').forEach(x => x.classList.toggle('on', x.dataset[key] === v)); }
markOn('lights', 'l', lightChoice); markOn('bgs', 'bg', bgChoice); applyLight();
document.querySelectorAll('[data-style]').forEach(b => b.onclick = () => {
  style = b.dataset.style; document.querySelectorAll('[data-style]').forEach(x => x.classList.toggle('on', x === b));
  if (cur && cur.animal.stylized && cur.ver.id === cur.animal.model?.id) showVersion(cur.animal, cur.ver); else applyMode();
});
$('resetv').onclick = () => cur && frame(cur.holder);
$('spin').classList.toggle('on', ctl.autoRotate);
$('spin').onclick = () => { ctl.autoRotate = !ctl.autoRotate; store.set('spin', ctl.autoRotate ? '1' : '0'); $('spin').classList.toggle('on', ctl.autoRotate); };

// ---------- textures ----------
function textures() {
  const out = new Map(); if (!cur) return [];
  cur.scene.traverse(o => { if (!o.isMesh) return; for (const m of [].concat(o.userData.mat0 || o.material)) { if (!m) continue;
    for (const [k, label] of [['map', 'Colour'], ['normalMap', 'Normal'], ['roughnessMap', 'Roughness'], ['metalnessMap', 'Metal'], ['aoMap', 'Ambient occlusion'], ['emissiveMap', 'Glow'], ['alphaMap', 'Opacity'], ['displacementMap', 'Height'], ['specularIntensityMap', 'Specular'], ['transmissionMap', 'See-through'], ['thicknessMap', 'Thickness']]) {
      const t = m[k]; if (!t?.image) continue; const e = out.get(t.uuid) || { t, uses: new Set(), on: new Set() }; e.uses.add(label); e.on.add(o.name || m.name || 'mesh'); out.set(t.uuid, e); } } });
  return [...out.values()];
}
function renderTex() {
  const box = $('texs'); const list = textures();
  if (!cur) { box.innerHTML = '<span class="note">Nothing built yet.</span>'; return; }
  if (!list.length) { box.innerHTML = '<span class="note">This model has no texture pictures (colours only).</span>'; return; }
  box.innerHTML = '';
  for (const [i, e] of list.entries()) {
    const im = e.t.image, f = document.createElement('figure'), c = document.createElement('canvas'); c.width = c.height = 224;
    try { c.getContext('2d').drawImage(im, 0, 0, 224, 224); } catch {}
    f.append(c); const cap = document.createElement('figcaption'); cap.textContent = `${[...e.uses].join(', ')} · ${im.width}×${im.height}`; f.append(cap);
    f.title = 'Used on ' + [...e.on].join(', '); f.onclick = () => bigTex(e); box.append(f);
  }
}
function bigTex(e) {
  const im = e.t.image, c = document.createElement('canvas'), s = Math.min(1, 1600 / Math.max(im.width, im.height)); c.width = Math.round(im.width * s); c.height = Math.round(im.height * s);
  try { c.getContext('2d').drawImage(im, 0, 0, c.width, c.height); } catch {}
  $('dlgin').innerHTML = `<h3 style="margin-top:0">${esc([...e.uses].join(', '))} texture · ${im.width}×${im.height}</h3><p class="note">Used on: ${esc([...e.on].join(', '))}</p>`; $('dlgin').append(c); $('dlg').showModal();
}
$('dlgx').onclick = () => $('dlg').close();

// ---------- stats ----------
function renderStats() {
  const box = $('stats'), a = sel;
  if (!a) return;
  if (!cur) { box.innerHTML = `<dt>Animal</dt><dd>${esc(a.name)}</dd><dt>3D model</dt><dd>Not built yet</dd><dt>Body type</dt><dd>${esc(RIGS[a.rig] || a.rig || '')}</dd>`; return; }
  let tris = 0, verts = 0, meshes = 0; const bones = new Set(), mats = new Set();
  cur.scene.traverse(o => { if (!o.isMesh) return; meshes++; const g = o.geometry; verts += g.attributes.position.count; tris += (g.index ? g.index.count : g.attributes.position.count) / 3; for (const m of [].concat(o.userData.mat0)) if (m) mats.add(m.uuid); if (o.isSkinnedMesh) o.skeleton.bones.forEach(b => bones.add(b.uuid)); });
  const tx = textures(), big = tx.reduce((m, e) => Math.max(m, e.t.image.width, e.t.image.height), 0);
  const b = boxOf(cur.scene).getSize(new THREE.Vector3());
  const rig = cur.gltf.parser?.json?.scenes?.[0]?.extras?.rig || cur.scene.userData?.rig || null;
  const qc = cur.ver.checks || [];
  const fail = qc.filter(c => c[1] === false).length, wait = qc.filter(c => c[1] == null).length;
  const exprN = (morphs.names || []).length, faceN = cur.anim.filter(x => FACE_CLIP.test(x.name)).length;
  const rows = [
    ['Model', `${esc(cur.ver.title || cur.ver.id)} <span class="note">(${esc(cur.ver.id)}${cur.ver.date ? ', ' + esc(cur.ver.date) : ''})</span>`],
    ['Triangles', Math.round(tris).toLocaleString() + (tris > 200000 ? ' <span class="bad">over the 200,000 limit</span>' : '')],
    ['Points', verts.toLocaleString()],
    ['Parts', `${meshes} mesh${meshes === 1 ? '' : 'es'}, ${mats.size} material${mats.size === 1 ? '' : 's'}`],
    ['Textures', tx.length ? `${tx.length}, largest ${big}×${big}` : 'none'],
    ['File size', (cur.bytes / 1048576).toFixed(1) + ' MB'],
    ['Size', `${b.z.toFixed(2)} m long, ${b.x.toFixed(2)} m wide, ${b.y.toFixed(2)} m tall <span class="note">(as stored; longest side ${Math.max(b.x, b.z).toFixed(2)} m)</span>`],
    ['Rig', bones.size ? `${esc(rig?.type || rig?.kind || RIGS[cur.animal.rig] || 'yes')}, ${bones.size} bones${jaw ? ', opening jaw' : ''}` : '<span class="warn">not rigged</span>'],
    ['Moves', cur.anim.length ? `${cur.anim.length}: ${esc(cur.anim.map(x => x.name).join(', '))}` : 'none'],
    ['Expressions', exprN ? `${exprN} shapes` : `none yet${faceN ? ` (${faceN} face move${faceN === 1 ? '' : 's'})` : ''}`],
    ['Checks', qc.length ? `<span class="${fail ? 'bad' : wait ? 'warn' : 'ok'}">${qc.length - fail - wait} pass, ${fail} failed, ${wait} waiting</span>` : 'none recorded'],
    ['Status', `<span class="${cur.animal.status.cls}">${esc(cur.animal.status.label)}</span>${cur.animal.stage ? ' · stage ' + esc(cur.animal.stage) : ''}${cur.animal.asset_id ? ' · ' + esc(cur.animal.asset_id) : ''}`],
  ];
  const FEAT = { Triangles: 'poly_count', Textures: 'texture_res', Rig: 'rig_status', Moves: 'anim_count', Checks: 'qc_status' };
  box.innerHTML = rows.map(([k, v]) => `<dt>${k}</dt><dd${FEAT[k] ? ` data-feature="${FEAT[k]}"` : ''}>${v}</dd>`).join('') +
    (qc.length ? `<dt>Check list</dt><dd><details><summary class="note">Show ${qc.length} checks</summary><ul class="flat">${qc.map(([n, ok]) => `<li><span class="${ok === true ? 'ok' : ok === false ? 'bad' : 'warn'}">${ok === true ? '✓' : ok === false ? '✕' : '…'}</span> ${esc(n)}</li>`).join('')}</ul></details></dd>` : '') +
    (cur.ver.summary ? `<dt>Notes</dt><dd><details><summary class="note">Show notes</summary><p style="margin:4px 0">${esc(cur.ver.summary)}</p>${cur.ver.source ? `<p class="note" style="margin:0">${esc(cur.ver.source)}</p>` : ''}</details></dd>` : '');
}

// ---------- export ----------
function renderExport() {
  const box = $('exports'), a = sel;
  if (!cur) { box.innerHTML = '<span class="note">Nothing to export: this animal is not built yet.</span>'; return; }
  const v = cur.ver, ex = Array.isArray(a.exports) ? a.exports : [];
  box.innerHTML = `<div class="row" style="margin-top:0">
      <a href="${esc(cur.url)}" download="${esc(v.id)}.glb"><button type="button" class="primary">Download GLB</button></a>
      <button type="button" id="snap">Save a picture (PNG)</button>
      ${v.where === 'library' ? `<a href="/workbench/?model=lib:${encodeURIComponent(v.id)}"><button type="button">Open in Workbench</button></a><a href="/models/?m=${encodeURIComponent(v.id)}"><button type="button">Open on Models</button></a>` : ''}</div>
    <p class="note" style="margin:8px 0 0">GLB keeps the mesh, textures, skeleton, moves${(morphs.names || []).length ? ', expressions' : ''} and the mouth in one file, ready for Blender, Unity, Unreal, Godot or the game.</p>
    ${ex.length ? `<h3>Other formats</h3><ul class="flat">${ex.map(x => `<li>${x.url ? `<a href="${esc(x.url)}" download>${esc(x.label || x.format || x.url)}</a>` : esc(x.label || x.format)} <span class="note">${esc([x.format, x.size, x.note].filter(Boolean).join(' · '))}</span></li>`).join('')}</ul>` : '<p class="note" style="margin:6px 0 0">FBX, USD and game-size copies show here once the export work makes them for this animal.</p>'}`;
  $('snap').onclick = () => { R.render(scene, cam); const link = document.createElement('a'); link.download = `${v.id}_${new Date().toISOString().slice(0, 19).replace(/[-:T]/g, '')}.png`; link.href = R.domElement.toDataURL('image/png'); link.click(); };
}

// ---------- versions ----------
function renderVersions(a, showing) {
  const box = $('vers');
  if (!a.versions.length) { box.innerHTML = '<li class="note">No versions yet.</li>'; return; }
  box.innerHTML = a.versions.map(v => `<li><div class="row" style="margin:0;justify-content:space-between"><span><b>${esc(v.id)}</b> <span class="note">${esc(v.date || '')}</span>
      ${v.id === a.model?.id ? '<span class="tag ok">Current</span>' : v.where === 'archive' ? '<span class="tag warn">Archived</span>' : '<span class="tag warn">Other</span>'}${showing && v.id === showing.id ? ' <span class="tag">Showing</span>' : ''}</span>
      ${v.glb ? `<button type="button" data-ver="${esc(v.id)}"${showing && v.id === showing.id ? ' disabled' : ''}>Look at it</button>` : ''}</div>
      <span class="note">${esc(v.why || v.title || '')}</span></li>`).join('') +
    '<li class="note">Older versions are kept for rollback and are view-only here. Nothing is ever erased.</li>';
  box.onclick = e => { const id = e.target.closest('[data-ver]')?.dataset.ver; const v = a.versions.find(x => x.id === id); if (v) showVersion(a, v); };
}

// ---------- fix it: pick a part (tap the model or a chip), say what is wrong, send it to the builders ----------
let part = '', pickPoint = null;
const marker = new THREE.Mesh(new THREE.SphereGeometry(1, 16, 12), new THREE.MeshBasicMaterial({ color: 0xff7a2e, depthTest: false, transparent: true, opacity: .9 }));
marker.renderOrder = 1000; marker.visible = false; scene.add(marker);
function setPick(p, point = null) {
  part = p; pickPoint = point; $('pick').hidden = !p; $('pick').textContent = p ? 'Part: ' + p : '';
  marker.visible = !!point; if (point && cur) { marker.position.copy(point); const s = boxOf(cur.holder).getSize(new THREE.Vector3()); marker.scale.setScalar(Math.max(s.x, s.y, s.z) * .012); }
  $('parts').querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.part === p));
}
function renderParts() { $('parts').innerHTML = PARTS.map(p => `<button type="button" data-part="${esc(p)}">${esc(p)}</button>`).join(''); $('parts').onclick = e => { const b = e.target.closest('button'); if (b) { setPick(b.dataset.part === part ? '' : b.dataset.part); } }; }
// a tap (not a drag) on the model picks the part under the finger; pointer events are never stopped, so turning the view keeps working
const ray = new THREE.Raycaster(); let down = null;
R.domElement.addEventListener('pointerdown', e => { down = { x: e.clientX, y: e.clientY, t: performance.now() }; });
R.domElement.addEventListener('pointerup', e => {
  if (!down || !cur) return; const d = Math.hypot(e.clientX - down.x, e.clientY - down.y), dt = performance.now() - down.t; down = null;
  if (d > 6 || dt > 500) return;
  const r = R.domElement.getBoundingClientRect(); ray.setFromCamera(new THREE.Vector2((e.clientX - r.left) / r.width * 2 - 1, -(e.clientY - r.top) / r.height * 2 + 1), cam);
  const meshes = []; cur.scene.traverse(o => { if (o.isMesh && o.visible) meshes.push(o); });
  const hit = ray.intersectObjects(meshes, false)[0]; if (!hit) return;
  let bone = '';
  const o = hit.object, g = o.geometry, si = g.attributes.skinIndex, sw = g.attributes.skinWeight;
  if (o.isSkinnedMesh && si && sw && hit.face) { const acc = new Map(); for (const v of [hit.face.a, hit.face.b, hit.face.c]) for (let k = 0; k < 4; k++) { const j = si.getComponent(v, k), w = sw.getComponent(v, k); if (w > 0) acc.set(j, (acc.get(j) || 0) + w); }
    const top = [...acc.entries()].sort((x, y) => y[1] - x[1])[0]; if (top) bone = o.skeleton.bones[top[0]]?.name || ''; }
  setPick(partOf(o.name, bone), hit.point.clone());
  if (document.querySelector('[data-p="fix"]').hidden) openTab('fix');
});
function snapshot() {
  R.render(scene, cam); const src = R.domElement, s = Math.min(1, 1280 / Math.max(src.width, src.height)), c = document.createElement('canvas');
  c.width = Math.round(src.width * s); c.height = Math.round(src.height * s); c.getContext('2d').drawImage(src, 0, 0, c.width, c.height);
  let mark = null;
  if (pickPoint) { const p = pickPoint.clone().project(cam); mark = { x: (p.x + 1) / 2, y: (1 - p.y) / 2, r: .06 }; const g = c.getContext('2d'); g.strokeStyle = '#ff2d2d'; g.lineWidth = Math.max(3, c.width / 250); g.beginPath(); g.arc(mark.x * c.width, mark.y * c.height, mark.r * c.width, 0, Math.PI * 2); g.stroke(); }
  return { data: c.toDataURL('image/jpeg', .85), width: c.width, height: c.height, mark };
}
$('sendfix').onclick = async () => {
  const msg = $('fixmsg'), note = $('fixnote').value.trim();
  if (!cur) { msg.innerHTML = '<span class="bad">Pick a built animal first.</span>'; return; }
  if (!note) { msg.innerHTML = '<span class="bad">Write what is wrong first.</span>'; $('fixnote').focus(); return; }
  const btn = $('sendfix'); btn.disabled = true; msg.textContent = 'Sending…';
  try {
    const shot = snapshot(), clip = action?.getClip().name || '', expression = faceSel ? 'face ' + nice(faceSel) : jaw?.value > 0 ? `mouth ${Math.round(jaw.value * 100)}% open` : '';
    const body = { source: cur.ver.where === 'archive' ? 'archive' : 'library', modelId: cur.ver.id, title: `${cur.animal.name} (${cur.ver.id})`, sha256: cur.sha || undefined,
      page: 'Animal library', view: [clip && 'move ' + clip, expression].filter(Boolean).join(', ').slice(0, 60), part: part || '',
      note: fixNote({ animal: cur.animal.name, model: cur.ver.id, part, note, only: $('onlypart').checked, clip, expression }),
      images: [{ data: shot.data, kind: 'snapshot', name: 'view.jpg', width: shot.width, height: shot.height, view: 'animal library',
        marks: shot.mark ? [shot.mark] : [], hits: part ? [{ name: part, point: pickPoint ? pickPoint.toArray() : null }] : [],
        camera: { position: cam.position.toArray(), target: ctl.target.toArray(), fov: cam.fov } }] };
    const r = await fetch('/api/issues', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json', 'X-MF': '1' }, body: JSON.stringify(body) });
    const j = await r.json().catch(() => ({})); if (!r.ok) throw new Error(j.error || 'not sent (' + r.status + ')');
    msg.innerHTML = '<span class="ok">Sent. A builder gets it as a fix request for this part only; it shows below until it is marked fixed.</span>'; $('fixnote').value = ''; renderFixes();
  } catch (e) { msg.innerHTML = `<span class="bad">Not sent: ${esc(e.message)}. Nothing was saved, so you can try again.</span>`; }
  btn.disabled = false;
};
async function renderFixes() {
  const box = $('fixes'); if (!cur) { box.innerHTML = '<li class="note">Nothing built yet.</li>'; return; }
  const ver = cur.ver;
  try {
    const r = await fetch('/api/issues?' + new URLSearchParams({ source: ver.where === 'archive' ? 'archive' : 'library', modelId: ver.id }), { credentials: 'same-origin', cache: 'no-store' });
    const j = await r.json().catch(() => ({})); if (!r.ok) throw new Error(j.error || r.status); if (cur?.ver !== ver) return;
    const list = j.issues || [];
    box.innerHTML = list.length ? list.map(i => `<li><span class="tag ${i.state === 'open' ? 'warn' : 'ok'}">${i.state === 'open' ? 'Open' : i.state === 'fixed' ? 'Fixed' : 'Closed'}</span> <span class="note">${esc(new Date(i.created).toLocaleString())}${i.part ? ' · ' + esc(i.part) : ''}${i.github?.number ? ` · <a href="${esc(i.github.url)}" target="_blank" rel="noopener">issue #${i.github.number}</a>` : ''}</span>
        <div style="white-space:pre-wrap;font-size:14px">${esc((i.note || '').replace(/^Animal library fix request:[^\n]*\n/, ''))}</div>
        <button type="button" data-st="${esc(i.id)}" data-to="${i.state === 'open' ? 'fixed' : 'open'}">${i.state === 'open' ? 'Mark fixed' : 'Reopen'}</button></li>`).join('') : '<li class="note">None yet for this version.</li>';
    box.onclick = async e => { const b = e.target.closest('[data-st]'); if (!b) return; b.disabled = true;
      const r2 = await fetch('/api/issues/state', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json', 'X-MF': '1' }, body: JSON.stringify({ id: b.dataset.st, state: b.dataset.to }) });
      if (r2.ok) renderFixes(); else b.disabled = false; };
  } catch (e) { box.innerHTML = `<li class="note">Fix requests could not be loaded (${esc(e.message)}).</li>`; }
}

// ---------- tabs ----------
function openTab(t) { store.set('tab', t); document.querySelectorAll('#tabs button').forEach(b => b.classList.toggle('on', b.dataset.t === t)); document.querySelectorAll('.pane').forEach(p => p.hidden = p.dataset.p !== t); }
$('tabs').onclick = e => { const b = e.target.closest('button'); if (b) openTab(b.dataset.t); };
openTab(store.get('tab', 'moves'));

// ---------- render loop ----------
(function loop() {
  const dt = Math.min(clock.getDelta(), .1);
  if (mixer) mixer.update(dt);
  applyJaw();
  if (action) { const t = $('time'); if (document.activeElement !== t) t.value = action.time; $('timev').textContent = action.time.toFixed(1) + ' s'; }
  ctl.update(); R.render(scene, cam); requestAnimationFrame(loop);
})();

// ---------- list ----------
let CAT = { groups: [], animals: [] }, sel = null;
const groupLabel = id => CAT.groups.find(g => g.id === id)?.label || id || '';
function thumbHtml(a) { const t = a.model?.thumb; return t ? `<img alt="" loading="lazy" decoding="async" src="${esc(t)}">` : esc(a.name.split(/\s+/).map(w => w[0]).join('').slice(0, 2).toUpperCase()); }
const card = a => `<button type="button" class="item${a.model ? '' : ' planned'}" data-id="${esc(a.id)}"><div class="th">${thumbHtml(a)}</div><div class="tx"><b>${esc(a.name)}</b><small>${esc(a.species || RIGS[a.rig] || '')}</small><span class="tag ${a.status.cls}">${esc(a.status.label)}</span></div></button>`;
function renderList() {
  const f = { q: $('q').value, group: $('fgroup').value, status: $('fstatus').value, rig: $('frig').value }, sort = $('fsort').value;
  const list = filterAnimals(CAT.animals, f);
  const built = list.filter(a => a.model).length;
  $('count').textContent = `${list.length} animal${list.length === 1 ? '' : 's'} · ${built} built, ${list.length - built} planned` + (list.length < CAT.animals.length ? ` (of ${CAT.animals.length})` : '');
  let html = '';
  if (sort === 'group') { for (const g of CAT.groups) { const xs = list.filter(a => a.group === g.id).sort((x, y) => !!y.model - !!x.model); if (xs.length) html += `<div class="grp">${esc(g.label)} <small>${xs.filter(a => a.model).length}/${xs.length}</small></div>` + xs.map(card).join(''); } }
  else html = [...list].sort(sort === 'built' ? (x, y) => !!y.model - !!x.model || x.name.localeCompare(y.name) : (x, y) => x.name.localeCompare(y.name)).map(card).join('');
  $('list').innerHTML = html || '<span class="note">No animal matches. Clear the search or the filters.</span>';
  markSel();
  for (const k of ['fgroup', 'fstatus', 'frig', 'fsort']) store.set(k, $(k).value);
  try { sessionStorage.setItem('mf.animals.q', $('q').value); } catch {}
}
function markSel() { document.querySelectorAll('#list .item').forEach(e => e.classList.toggle('sel', e.dataset.id === sel?.id)); }
$('list').onclick = e => { const id = e.target.closest('.item')?.dataset.id; const a = CAT.animals.find(x => x.id === id); if (!a) return; showVersion(a, a.model);
  if (matchMedia('(max-width:999px)').matches) $('viewcol').scrollIntoView({ behavior: 'smooth', block: 'start' }); };
let qT = null; $('q').oninput = () => { clearTimeout(qT); qT = setTimeout(renderList, 120); };
for (const k of ['fgroup', 'fstatus', 'frig', 'fsort']) $(k).onchange = renderList;

async function start() {
  window.__mfStep = 'loading the lists';
  const [registry, library, archive] = await Promise.all([getJSON('/animals/registry.json', true), getJSON('/models/library.json'), getJSON('/models/archive.json', true)]);
  const roster = registry ? null : await getJSON('/animals/roster.json');
  const removed = await fetch('/api/removed', { credentials: 'same-origin' }).then(r => r.ok ? r.json() : null).catch(() => null);
  const gone = new Set(Object.keys(removed?.removed || removed || {}));
  CAT = buildCatalog({ registry, roster, library, archive: archive || { models: [] }, removed: gone });
  $('fgroup').innerHTML = '<option value="">All groups</option>' + CAT.groups.map(g => `<option value="${esc(g.id)}">${esc(g.label)}</option>`).join('');
  const rigs = [...new Set(CAT.animals.map(a => a.rig).filter(Boolean))];
  $('frig').innerHTML = '<option value="">All body types</option>' + rigs.map(r => `<option value="${esc(r)}">${esc(RIGS[r] || r)}</option>`).join('');
  for (const k of ['fgroup', 'fstatus', 'frig', 'fsort']) { const v = store.get(k, ''); if (v && [...$(k).options].some(o => o.value === v)) $(k).value = v; }
  $('srcnote').textContent = CAT.source === 'registry' ? 'List from the animal registry.' : 'List from the animal work order; built animals come from the ModelForge library.';
  try { $('q').value = sessionStorage.getItem('mf.animals.q') || ''; } catch {}
  renderList();
  mountSwitcher();
  const p = new URLSearchParams(location.search), want = CAT.animals.find(a => a.id === p.get('a')) || CAT.animals.find(a => a.versions.some(v => v.id === p.get('m')));
  const first = want || CAT.animals.find(a => a.model && a.status.id === 'approved') || CAT.animals.find(a => a.model);
  if (first) { const v = first.versions.find(x => x.id === (p.get('v') || p.get('m'))) || first.model; showVersion(first, v); }
  window.__mfAnimalsReady = true;
  document.querySelector('#list .item.sel')?.scrollIntoView({ block: 'nearest' }); // back from the Workbench: the list opens at the animal
}
// Previous / Next and a searchable pick list over the viewer (Edgar 2026-11-29): built animals, group by group,
// so going from the lion to the tiger is one tap. Recent is shared with the Models page and the Workbench.
function mountSwitcher() {
  if (!window.mfSwitcher || window.__mfAnimSw) return;
  const built = () => CAT.groups.flatMap(g => CAT.animals.filter(a => a.group === g.id && a.model)).concat(CAT.animals.filter(a => a.model && !CAT.groups.some(g => g.id === a.group)));
  window.__mfAnimSw = window.mfSwitcher({ mount: $('view'), key: 'animals', noun: 'animal', across: true,
    items: () => built().map(a => ({ v: 'lib:' + a.model.id, title: a.name, group: groupLabel(a.group) || 'Other', thumb: a.model.thumb || null, sub: (a.species ? a.species + ' · ' : '') + a.status.label })),
    current: () => sel?.model ? 'lib:' + sel.model.id : '',
    pick: v => { const a = CAT.animals.find(x => x.model && 'lib:' + x.model.id === v); if (a) showVersion(a, a.model); } });
}
start().catch(e => { $('count').innerHTML = `<span class="bad">Could not load the animals: ${esc(e.message)}. Reload to try again.</span>`; });
