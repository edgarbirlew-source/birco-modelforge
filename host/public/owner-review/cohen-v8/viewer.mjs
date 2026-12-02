// Cohen v8 private review viewer: loads the exported GLB itself (not a render), with hair toggle,
// matched views, rig test poses, the spoken-line clip and a 10 s frame-rate measurement.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const BASE = '/owner-review/cohen-v8/';
const FILES = { master: 'cohen_v8_head_rigged.glb', mobile: 'cohen_v8_head_rigged_mobile.glb' };
const $ = id => document.getElementById(id);
const canvas = $('view'), loading = $('loading');

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
const scene = new THREE.Scene();
scene.background = new THREE.Color('#e2e3e2');
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.add(new THREE.HemisphereLight(0xf3f6ff, 0xbda88e, 0.9));
const key = new THREE.DirectionalLight(0xfff1df, 1.8); key.position.set(0.6, 0.8, 1); scene.add(key);
const fill = new THREE.DirectionalLight(0xe6eeff, 0.5); fill.position.set(-1, 0.2, 0.4); scene.add(fill);

const camera = new THREE.PerspectiveCamera(24, 1, 0.01, 20);
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.minDistance = 0.12; controls.maxDistance = 3;

const loader = new GLTFLoader();
let root = null, face = null, hair = null, mixer = null, action = null, clip = null, current = 'master';
let hairOn = true, poseTimer = null, info = {};
const clock = new THREE.Clock();

function resize() {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  if (canvas.width !== Math.round(w * renderer.getPixelRatio()) || canvas.height !== Math.round(h * renderer.getPixelRatio())) {
    renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix();
  }
}

// Fixed head frame, identical for both copies, so views are at matched scale.
const HEAD = new THREE.Vector3(0, 0.0, -0.035);
const VIEWS = {
  front: [[0, 0.01, 0.95], HEAD], back: [[0, 0.03, -0.95], HEAD], top: [[0, 0.95, 0.12], HEAD],
  left: [[0.95, 0.01, -0.035], HEAD], right: [[-0.95, 0.01, -0.035], HEAD],
  q34l: [[0.67, 0.02, 0.64], HEAD], q34r: [[-0.67, 0.02, 0.64], HEAD],
  earl: [[0.42, 0.01, -0.03], [0.075, 0.0, -0.035]], earr: [[-0.42, 0.01, -0.03], [-0.075, 0.0, -0.035]],
};
function setView(v) {
  const [p, tt] = VIEWS[v], t = tt.isVector3 ? tt : new THREE.Vector3(...tt);
  camera.position.set(...p); controls.target.copy(t); controls.update();
  document.querySelectorAll('#views button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.view === v)));
}

const POSES = {
  rest: {}, blink: { eyeBlinkLeft: 1, eyeBlinkRight: 1 },
  smile: { mouthSmileLeft: 1, mouthSmileRight: 1, cheekSquint: 0.5, cornerUpA: 1, cornerUpB: 1, cornerOutA: 0.6, cornerOutB: 0.6, jawOpen: 0.15 },
  mbp: { mouthClose: 0.6, mouthPucker: 0.15 }, fv: { lipFV: 1, jawOpen: 0.12 },
  oo: { mouthFunnel: 0.8, mouthPucker: 0.7, jawOpen: 0.25 }, ee: { mouthStretchLeft: 0.8, mouthStretchRight: 0.8, jawOpen: 0.18 },
  aa: { jawOpen: 0.75, mouthLowerDownLeft: 0.4, mouthLowerDownRight: 0.4 }, turnl: {}, turnr: {},
};
function setPose(name) {
  stopClip();
  if (!face) return;
  const dict = face.morphTargetDictionary, w = face.morphTargetInfluences;
  w.fill(0); for (const [k, v] of Object.entries(POSES[name])) if (k in dict) w[dict[k]] = v;
  root.rotation.set(0, name === 'turnl' ? 0.5 : name === 'turnr' ? -0.5 : 0, 0);
  document.querySelectorAll('#poses button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.pose === name)));
}

function stopClip() { if (action) { action.stop(); action = null; } if (root) root.quaternion.identity(); }
function play(speed) {
  if (!mixer || !clip) return;
  setPose('rest'); action = mixer.clipAction(clip); action.reset(); action.timeScale = speed; action.setLoop(THREE.LoopRepeat); action.play();
  document.querySelectorAll('#poses button').forEach(b => b.setAttribute('aria-pressed', 'false'));
}

function gpuName() {
  const gl = renderer.getContext(), ext = gl.getExtension('WEBGL_debug_renderer_info');
  return ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER);
}
function showStats(extra = {}) {
  Object.assign(info, extra);
  const rows = [['Copy', info.copy], ['File size', info.size], ['Download', info.download], ['Decode to first frame', info.parse],
    ['Triangles', info.tris], ['Face shapes (morphs)', info.morphs], ['Animation', info.anim], ['Hair node', info.hairNode],
    ['Dropped features', info.dropped], ['Graphics', info.gpu], ['Viewport', info.viewport], ['Frame rate (10 s)', info.fps || 'not measured yet']];
  $('stats').tBodies[0].innerHTML = rows.map(([k, v]) => `<tr><td>${k}</td><td>${v ?? ''}</td></tr>`).join('');
}

async function load(copy) {
  const gen = ++load.gen; loading.textContent = 'Loading the ' + (copy === 'master' ? 'master' : 'phone') + ' copy…';
  stopClip();
  if (root) { scene.remove(root); root.traverse(o => { if (o.isMesh) { o.geometry.dispose(); o.material.dispose(); } }); root = face = hair = null; }
  const t0 = performance.now();
  const res = await fetch(BASE + FILES[copy], { cache: 'no-store', credentials: 'same-origin' });
  if (!res.ok) { loading.textContent = 'Could not load the model (' + res.status + ').'; return; }
  const buf = await res.arrayBuffer(); const t1 = performance.now();
  const gltf = await loader.parseAsync(buf, BASE); if (gen !== load.gen) return;
  root = gltf.scene; let tris = 0;
  root.traverse(o => {
    if (!o.isMesh) return;
    if (!o.geometry.attributes.normal) o.geometry.computeVertexNormals(); // export carries no normals: smooth them here
    o.material.flatShading = false; o.material.vertexColors = !!o.geometry.attributes.color; o.material.needsUpdate = true;
    tris += (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3;
    if (o.name === 'cohen_face') face = o; if (o.name === 'cohen_hair') hair = o;
  });
  scene.add(root); hair && (hair.visible = hairOn);
  mixer = new THREE.AnimationMixer(root); clip = gltf.animations.find(a => a.name === 'spoken_line_test') || null;
  renderer.compile(scene, camera); resize(); renderer.render(scene, camera); const t2 = performance.now();
  const morphs = face?.morphTargetInfluences?.length || 0, dropped = [];
  if (morphs !== 35) dropped.push(`morphs ${morphs}/35`); if (!clip) dropped.push('animation'); if (!hair) dropped.push('hair node');
  if (!face?.geometry.attributes.color) dropped.push('vertex colours');
  showStats({ copy: copy === 'master' ? 'Master' : 'Phone', size: (buf.byteLength / 1e6).toFixed(1) + ' MB', download: Math.round(t1 - t0) + ' ms',
    parse: Math.round(t2 - t1) + ' ms', tris: Math.round(tris).toLocaleString(), morphs: morphs + ' of 35', anim: clip ? `spoken_line_test, ${clip.duration.toFixed(1)} s` : 'missing',
    hairNode: hair ? 'yes (removable)' : 'missing', dropped: dropped.length ? dropped.join(', ') : 'none', gpu: gpuName(),
    viewport: `${canvas.clientWidth}×${canvas.clientHeight} css px at ${renderer.getPixelRatio()}x`, fps: null });
  loading.textContent = '';
  current = copy;
}
load.gen = 0;

async function measure() {
  const btn = $('measure'); btn.disabled = true; play(1);
  const frames = []; let last = performance.now(); const end = last + 10000;
  await new Promise(done => { (function tick() { const now = performance.now(); frames.push(now - last); last = now; if (now < end) requestAnimationFrame(tick); else done(); })(); });
  frames.shift(); frames.sort((a, b) => a - b);
  const fps = frames.length / (frames.reduce((a, b) => a + b, 0) / 1000), p95 = frames[Math.floor(frames.length * 0.95)] || 0;
  const text = `${fps.toFixed(1)} fps average, slowest 5% of frames ${p95.toFixed(0)} ms`;
  showStats({ fps: text }); btn.disabled = false;
  const report = { tag: 'cohen-v8-perf', copy: current, fps: +fps.toFixed(1), p95ms: +p95.toFixed(1), gpu: info.gpu, viewport: info.viewport,
    download: info.download, parse: info.parse, size: info.size, ua: navigator.userAgent.slice(0, 160) };
  try { await fetch('/api/client-log', { method: 'POST', headers: { 'x-mf': '1', 'Content-Type': 'application/json' }, body: JSON.stringify(report) }); } catch {}
}

document.querySelectorAll('#copies button').forEach(b => b.onclick = () => {
  document.querySelectorAll('#copies button').forEach(x => x.setAttribute('aria-pressed', String(x === b))); load(b.dataset.copy);
});
$('hair').onclick = () => { hairOn = !hairOn; if (hair) hair.visible = hairOn; $('hair').setAttribute('aria-pressed', String(hairOn)); $('hair').textContent = hairOn ? 'Hair on' : 'Hair off (bare scalp)'; };
document.querySelectorAll('#views button').forEach(b => b.onclick = () => setView(b.dataset.view));
document.querySelectorAll('#poses button').forEach(b => b.onclick = () => setPose(b.dataset.pose));
$('play1').onclick = () => play(1); $('play05').onclick = () => play(0.5); $('stop').onclick = () => setPose('rest');
$('measure').onclick = measure;
addEventListener('resize', resize);

setView('front');
renderer.setAnimationLoop(() => { resize(); const dt = clock.getDelta(); mixer && mixer.update(dt); controls.update(); renderer.render(scene, camera); });
load('master').catch(e => { loading.textContent = 'Could not load the model.'; console.error(e); });
