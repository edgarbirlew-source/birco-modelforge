// Cohen ears private review: approved v7 head and the ears9 to ears12 candidates, one shared camera.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const BASE = '/owner-review/cohen-ears9/';
const $ = id => document.getElementById(id);
const camera = new THREE.PerspectiveCamera(24, 2 / 3, 0.01, 20);
const target = new THREE.Vector3();
const loader = new GLTFLoader();

function makeView(canvas, file) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 1.5)); // three canvases at once: keep phones light
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#e2e3e2');
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.add(new THREE.HemisphereLight(0xf3f6ff, 0xbda88e, 0.9));
  const key = new THREE.DirectionalLight(0xfff1df, 1.8); key.position.set(0.6, 0.8, 1); scene.add(key);
  const fill = new THREE.DirectionalLight(0xe6eeff, 0.5); fill.position.set(-1, 0.2, 0.4); scene.add(fill);
  const controls = new OrbitControls(camera, canvas);
  controls.minDistance = 0.1; controls.maxDistance = 3;
  controls.addEventListener('change', () => { target.copy(controls.target); views.forEach(v => v.controls.target.copy(target)); });
  const ready = loader.loadAsync(BASE + file).then(g => {
    g.scene.traverse(o => { if (o.isMesh) { o.material.vertexColors = !!o.geometry.attributes.color; if (o.material.userData?.mf_as_painted) o.material.toneMapped = false; o.material.needsUpdate = true; } });
    scene.add(g.scene);
  });
  return { renderer, scene, controls, canvas, ready };
}

const views = [makeView($('left'), 'cohen_v7_approved_baseline.glb'), makeView($('c11'), 'cohen_v7_ears11_candidate.glb'), makeView($('c12'), 'cohen_v7_ears12_candidate.glb')];
// older candidates load only when asked for, so phones carry three heads by default
const OLDER = [['c9', 'cohen_v7_ears9_candidate.glb'], ['c10', 'cohen_v7_ears10_candidate.glb']];
$('older').onclick = () => {
  const on = $('c9').closest('figure').hidden;
  OLDER.forEach(([id]) => { $(id).closest('figure').hidden = !on; });
  document.querySelector('.pair').classList.toggle('five', on);
  $('older').setAttribute('aria-pressed', String(on)); $('older').textContent = on ? 'Hide older ears' : 'Show older ears (9 and 10)';
  if (on) OLDER.forEach(([id, file], i) => { if (!views.some(v => v.canvas.id === id)) { const v = makeView($(id), file); views.splice(1 + i, 0, v); v.controls.target.copy(target); } });
};

// Same head frame as the v8 page. His right ear is on -x (head faces +z).
const HEAD = [0, 0.0, -0.035], EAR_R = [-0.075, 0.0, -0.035], EAR_L = [0.075, 0.0, -0.035];
const VIEWS = {
  front: { far: [[0, 0.01, 0.95], HEAD], near: [[-0.3, 0.01, 0.25], EAR_R] },
  profR: { far: [[-0.95, 0.01, -0.035], HEAD], near: [[-0.5, 0.01, -0.035], EAR_R] },
  profL: { far: [[0.95, 0.01, -0.035], HEAD], near: [[0.5, 0.01, -0.035], EAR_L] },
  q34R: { far: [[-0.67, 0.02, 0.64], HEAD], near: [[-0.3, 0.01, 0.18], EAR_R] },
  q34L: { far: [[0.67, 0.02, 0.64], HEAD], near: [[0.3, 0.01, 0.18], EAR_L] },
  low: { far: [[0, -0.42, 0.85], HEAD], near: [[-0.22, -0.25, 0.22], EAR_R] },
  back: { far: [[0, 0.03, -0.95], HEAD], near: [[-0.28, 0.01, -0.3], EAR_R] },
};
let view = 'front', close = false;
function apply() {
  const [p, t] = VIEWS[view][close ? 'near' : 'far'];
  camera.position.set(...p); target.set(...t);
  views.forEach(v => { v.controls.target.copy(target); v.controls.update(); });
  document.querySelectorAll('#views button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.view === view)));
  $('close').setAttribute('aria-pressed', String(close)); $('close').textContent = close ? 'Close-up on' : 'Close-up off';
}
document.querySelectorAll('#views button').forEach(b => b.onclick = () => { view = b.dataset.view; apply(); });
$('close').onclick = () => { close = !close; apply(); };

function frame() {
  for (const v of views) {
    if (v.canvas.closest('figure').hidden) continue;
    const w = v.canvas.clientWidth, h = v.canvas.clientHeight, pr = v.renderer.getPixelRatio();
    if (v.canvas.width !== Math.round(w * pr) || v.canvas.height !== Math.round(h * pr)) v.renderer.setSize(w, h, false);
    camera.aspect = w / h; camera.updateProjectionMatrix();
    v.renderer.render(v.scene, camera);
  }
}
apply();
views[0].renderer.setAnimationLoop(frame);
Promise.all(views.map(v => v.ready)).then(() => { $('loading').textContent = ''; }, e => { $('loading').textContent = 'Could not load the models.'; console.error(e); });
