// Cohen full body on the review page. Newest: full13 (v7 face, ears13, face rig with the spoken line, smile,
// blink and 8 picker shapes). Previous: r2 (static). Heavy files, so nothing loads until the section is on
// screen on a wide screen, or on a tap (always a tap on phones).
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const $ = id => document.getElementById(id);
const canvas = $('body3d'), status = $('bodyStatus');
const BASE = '/owner-review/cohen-ears9/';
const FILES = { full13: ['cohen_full13_talking.glb', '39.9 MB'], r2: ['cohen_v7_ears12_full_body_preview_r2.glb', '20.6 MB'] };
const SHAPES = ['jawOpen', 'smile', 'blink', 'pucker', 'funnel', 'browsUp', 'frown', 'lipsApart'];
const LABELS = { jawOpen: 'Jaw open', smile: 'Smile', blink: 'Blink', pucker: 'Pucker (OO)', funnel: 'Funnel (O)', browsUp: 'Brows up', frown: 'Frown', lipsApart: 'Lips apart' };
// Body stands on y=0, about 1.5 m tall, facing +z.
const VIEWS = {
  full: [[0, 0.82, 4.4], [0, 0.75, 0]],
  head: [[0, 1.36, 1.05], [0, 1.33, 0]],
  face: [[0, 1.37, 0.62], [0, 1.35, 0]],
  back: [[0, 0.82, -4.4], [0, 0.75, 0]],
};
let pending = null, renderer, camera, controls, scene, root = null, mixer = null, clips = [], action = null, faceMeshes = [], cur = 'full13', gen = 0;
const clock = new THREE.Clock();

function setView(v) {
  document.querySelectorAll('#bodyViews button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.bview === v)));
  if (!camera) return;
  const [p, t] = VIEWS[v]; camera.position.set(...p); controls.target.set(...t); controls.update();
}

function stop() { if (action) { action.stop(); action = null; } document.querySelectorAll('#bodyAnim button').forEach(b => b.setAttribute('aria-pressed', 'false')); }
function setShapes(vals) { for (const m of faceMeshes) { m.morphTargetInfluences.fill(0); SHAPES.forEach((k, i) => { m.morphTargetInfluences[i] = vals[k] || 0; }); } }
function readSliders() { const v = {}; document.querySelectorAll('#bodyShapes input').forEach(s => { v[s.dataset.k] = +s.value; }); return v; }
function play(name, speed, btn) {
  if (!mixer) { pending = [name, speed, btn]; return; } const c = clips.find(a => a.name === name); if (!c) return;
  stop(); document.querySelectorAll('#bodyShapes input').forEach(s => { s.value = 0; }); setShapes({});
  action = mixer.clipAction(c); action.reset(); action.timeScale = speed; action.setLoop(THREE.LoopRepeat); action.play();
  btn?.setAttribute('aria-pressed', 'true');
}

function load(which) {
  const g0 = ++gen; cur = which; stop();
  document.querySelectorAll('#bodyVer button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.ver === which)));
  $('bodyRig').hidden = true;
  if (root) { scene.remove(root); root.traverse(o => { if (o.isMesh) { o.geometry.dispose(); o.material.dispose?.(); } }); root = null; mixer = null; faceMeshes = []; }
  status.textContent = `Loading the full body (${FILES[which][1]})…`;
  new GLTFLoader().loadAsync(BASE + FILES[which][0]).then(g => {
    if (g0 !== gen) return;
    g.scene.traverse(o => {
      if (!o.isMesh) return;
      if (!o.geometry.attributes.normal) o.geometry.computeVertexNormals();
      // photo paint already holds the light: show it as painted (no second tone map), like the sheets
      if (o.material.userData?.mf_as_painted) { o.material.toneMapped = false; o.material.needsUpdate = true; }
      if (o.morphTargetInfluences && o.morphTargetInfluences.length >= SHAPES.length) faceMeshes.push(o);
    });
    root = g.scene; scene.add(root); clips = g.animations || [];
    mixer = clips.length ? new THREE.AnimationMixer(root) : null;
    $('bodyRig').hidden = !(mixer || faceMeshes.length);
    status.textContent = '';
    if (pending) { const p = pending; pending = null; play(...p); }
  }, e => { if (g0 === gen) { status.textContent = 'Could not load the full body.'; console.error(e); } });
}

let started = false;
function start() {
  if (started) return; started = true;
  $('bodyLoad').hidden = true;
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
  load(cur);
  renderer.setAnimationLoop(() => {
    const w = canvas.clientWidth, h = canvas.clientHeight, pr = renderer.getPixelRatio();
    if (canvas.width !== Math.round(w * pr) || canvas.height !== Math.round(h * pr)) { renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); }
    const dt = clock.getDelta(); if (mixer) mixer.update(dt);
    controls.update(); renderer.render(scene, camera);
  });
}

// shape picker sliders
$('bodyShapes').innerHTML = SHAPES.map(k => `<label class="shape"><span>${LABELS[k]}</span><input type="range" min="0" max="1" step="0.01" value="0" data-k="${k}" aria-label="${LABELS[k]}"></label>`).join('');
$('bodyShapes').addEventListener('input', () => { stop(); setShapes(readSliders()); });
$('shapeReset').onclick = () => { stop(); document.querySelectorAll('#bodyShapes input').forEach(s => { s.value = 0; }); setShapes({}); };
$('playLine').onclick = e => { start(); setView('face'); play('talk_spoken_line', 1, e.currentTarget); };
$('playLineSlow').onclick = e => { start(); setView('face'); play('talk_spoken_line', 0.5, e.currentTarget); };
$('playSmile').onclick = e => { start(); play('smile', 1, e.currentTarget); };
$('playBlink').onclick = e => { start(); play('blink', 1, e.currentTarget); };
$('playStop').onclick = () => { stop(); setShapes(readSliders()); };
document.querySelectorAll('#bodyVer button').forEach(b => b.onclick = () => { if (!started) { cur = b.dataset.ver; start(); } else if (b.dataset.ver !== cur) load(b.dataset.ver); });
document.querySelectorAll('#bodyViews button').forEach(b => b.onclick = () => { start(); setView(b.dataset.bview); });
$('bodyLoad').onclick = start;
// The section is at the top of the page, so on phones (which also carry three heads below) wait for a tap.
if ('IntersectionObserver' in window && matchMedia('(min-width: 900px)').matches) {
  const io = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { io.disconnect(); start(); } }, { rootMargin: '0px 0px -25% 0px' });
  io.observe(canvas);
}
