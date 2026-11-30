// Cohen full-body preview: v7 face with ears12 on the layered body. 20 MB, so it loads only when
// the section is on screen on a wide screen, or on a tap (always a tap on phones).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const $ = id => document.getElementById(id);
const canvas = $('body3d'), status = $('bodyStatus');
const FILE = '/owner-review/cohen-ears9/cohen_v7_ears12_full_body_preview_r2.glb';
// Body stands on y=0, about 1.5 m tall, facing +z.
const VIEWS = {
  full: [[0, 0.82, 4.4], [0, 0.75, 0]],
  head: [[0, 1.36, 1.05], [0, 1.33, 0]],
  back: [[0, 0.82, -4.4], [0, 0.75, 0]],
};
let renderer, camera, controls, scene, started = false;

function setView(v) {
  document.querySelectorAll('#bodyViews button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.bview === v)));
  if (!camera) return;
  const [p, t] = VIEWS[v]; camera.position.set(...p); controls.target.set(...t); controls.update();
}

function start() {
  if (started) return; started = true;
  $('bodyLoad').hidden = true; status.textContent = 'Loading the full body (20.6 MB)…';
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 1.5));
  renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.toneMapping = THREE.ACESFilmicToneMapping;
  scene = new THREE.Scene(); scene.background = new THREE.Color('#e2e3e2');
  scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
  scene.add(new THREE.HemisphereLight(0xf3f6ff, 0xbda88e, 0.9));
  const key = new THREE.DirectionalLight(0xfff1df, 1.8); key.position.set(0.6, 0.8, 1); scene.add(key);
  const fill = new THREE.DirectionalLight(0xe6eeff, 0.5); fill.position.set(-1, 0.2, 0.4); scene.add(fill);
  camera = new THREE.PerspectiveCamera(24, 3 / 4, 0.01, 50);
  controls = new OrbitControls(camera, canvas); controls.enableDamping = true;
  controls.minDistance = 0.25; controls.maxDistance = 8;
  setView(document.querySelector('#bodyViews button[aria-pressed="true"]')?.dataset.bview || 'full');
  new GLTFLoader().loadAsync(FILE).then(g => {
    g.scene.traverse(o => {
      if (!o.isMesh) return;
      if (!o.geometry.attributes.normal) o.geometry.computeVertexNormals();
      // photo paint already holds the light: show it as painted (no second tone map), like the sheets
      if (o.material.userData?.mf_as_painted) { o.material.toneMapped = false; o.material.needsUpdate = true; }
    });
    scene.add(g.scene); status.textContent = '';
  }, e => { status.textContent = 'Could not load the full body.'; console.error(e); });
  renderer.setAnimationLoop(() => {
    const w = canvas.clientWidth, h = canvas.clientHeight, pr = renderer.getPixelRatio();
    if (canvas.width !== Math.round(w * pr) || canvas.height !== Math.round(h * pr)) { renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); }
    controls.update(); renderer.render(scene, camera);
  });
}

document.querySelectorAll('#bodyViews button').forEach(b => b.onclick = () => { start(); setView(b.dataset.bview); });
$('bodyLoad').onclick = start;
// The section is at the top of the page, so on phones (which also carry three heads below) wait for a tap.
if ('IntersectionObserver' in window && matchMedia('(min-width: 900px)').matches) {
  const io = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { io.disconnect(); start(); } }, { rootMargin: '0px 0px -25% 0px' });
  io.observe(canvas);
}
