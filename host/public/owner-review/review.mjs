import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const byId = id => document.getElementById(id);
const models = byId('models');
const lod = byId('lod');
const angle = byId('angle');
const loading = byId('loading');
const canvases = Object.fromEntries(['old-full', 'new-full', 'old-detail', 'new-detail'].map(id => [id, byId(id)]));
let manifest, active, renderers, generation = 0, loaded = {}, frame;
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const views = ['full', 'detail'];
const versions = ['old', 'new'];

function setupRenderer() {
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  const room = new RoomEnvironment();
  const pmrem = new THREE.PMREMGenerator(renderer);
  const studioEnvironment = pmrem.fromScene(room, 0.05).texture;
  room.rotation.y = 1.24;
  const sideEnvironment = pmrem.fromScene(room, 0.11).texture;
  room.dispose();
  pmrem.dispose();
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#e2e3e2');
  scene.environment = studioEnvironment;
  const ambient = new THREE.HemisphereLight(0xf3f6ff, 0xbda88e, 1.15);
  const key = new THREE.DirectionalLight(0xfff1df, 2.35);
  const fill = new THREE.DirectionalLight(0xe6eeff, 0.65);
  scene.add(ambient, key, fill);
  return { renderer, scene, ambient, key, fill, studioEnvironment, sideEnvironment };
}

function dispose(model) {
  const geometries = new Set();
  const materials = new Set();
  const textures = new Set();
  model.traverse(object => {
    if (!object.isMesh) return;
    geometries.add(object.geometry);
    for (const material of [object.material].flat()) {
      materials.add(material);
      for (const value of Object.values(material)) {
        if (value?.isTexture) textures.add(value);
      }
    }
  });
  for (const item of [...geometries, ...materials, ...textures]) item.dispose();
}

function blank(canvas) {
  canvas.setAttribute('data-empty', '');
  delete canvas.dataset.rendered;
  canvas.getContext('2d').clearRect(0, 0, canvas.width, canvas.height);
}

function render() {
  if (!frame || !renderers) return;
  const { renderer, scene, ambient, key, fill, studioEnvironment, sideEnvironment } = renderers;
  const { center, size, radius } = frame;
  const orbit = THREE.MathUtils.degToRad(Number(angle.value));
  const axis = new THREE.Vector3(0, 1, 0);
  const detail = active.detail ?? {};
  const focus = new THREE.Vector3(...(detail.focus ?? [0, 0.14, 0.14])).multiply(size).add(center);
  for (const view of views) {
    const close = view === 'detail';
    const direction = new THREE.Vector3(...(close ? detail.angle ?? [1, 0.66, 1.1] : [1.15, 0.83, 1.4]));
    direction.normalize().applyAxisAngle(axis, orbit);
    const target = close ? focus : center;
    scene.environment = close ? sideEnvironment : studioEnvironment;
    ambient.intensity = close ? 0.67 : 1.1;
    key.position.set(...(close ? [-3, 1.7, 0.9] : [2.7, 4.2, 3.3]));
    key.intensity = close ? 2.6 : 2.15;
    fill.position.set(...(close ? [1, 1.9, -2] : [-2, 1.6, 1]));
    fill.intensity = close ? 0.26 : 0.58;
    for (const version of versions) {
      const model = loaded[version];
      if (!model) continue;
      const canvas = canvases[version + '-' + view];
      const width = Math.round(Math.min(1100, Math.max(300, canvas.clientWidth * Math.min(2, devicePixelRatio))));
      const height = Math.round(width * 0.75);
      const aspect = width / height;
      const span = radius * (close ? detail.scale ?? 0.45 : 1.08);
      const camera = new THREE.OrthographicCamera(-span * aspect, span * aspect, span, -span, radius * 0.03, radius * 12);
      camera.position.copy(direction).multiplyScalar(radius * 4).add(target);
      camera.lookAt(target);
      renderer.setSize(width, height, false);
      scene.add(model);
      renderer.render(scene, camera);
      canvas.width = width;
      canvas.height = height;
      canvas.getContext('2d').drawImage(renderer.domElement, 0, 0);
      canvas.removeAttribute('data-empty');
      canvas.dataset.rendered = 'true';
      scene.remove(model);
    }
  }
}

function updateBadge(node, status) {
  node.textContent = status;
  node.classList.toggle('ready', status === 'Ready');
  node.hidden = false;
}

function downloadLink(file, version, title) {
  const link = document.createElement('a');
  link.href = file.path;
  link.textContent = title;
  link.download = active.id + '-' + version + '-' + lod.value + '.glb';
  return link;
}

function showMetadata() {
  const currentLod = active.levels.find(level => level.id === lod.value);
  for (const caption of document.querySelectorAll('[data-version]')) {
    caption.textContent = caption.dataset.version === 'old' ? `Original · ${active.originalVersion}`
      : currentLod.new ? `Revision · ${active.revisionVersion}` : 'Revision in progress';
  }
  const links = [downloadLink(currentLod.old, active.originalVersion, 'Download original GLB')];
  if (currentLod.new) links.push(downloadLink(currentLod.new, active.revisionVersion, 'Download revised GLB'));
  byId('downloads').replaceChildren(...links);
  return currentLod;
}

async function loadSelection() {
  const request = ++generation;
  const level = showMetadata();
  for (const model of Object.values(loaded)) dispose(model);
  loaded = {};
  frame = undefined;
  byId('dimensions').textContent = '';
  Object.values(canvases).forEach(blank);
  loading.textContent = 'Loading exported GLBs…';
  try {
    renderers ??= setupRenderer();
  } catch {
    loading.textContent = 'WebGL is unavailable. The exported GLBs can still be downloaded below.';
    return;
  }
  const results = await Promise.allSettled(versions.map(async version => {
    if (!level[version]) return null;
    const result = await loader.loadAsync(level[version].path);
    return result.scene;
  }));
  if (request !== generation) {
    for (const result of results) if (result.status === 'fulfilled' && result.value) dispose(result.value);
    return;
  }
  results.forEach((result, index) => {
    if (result.status === 'fulfilled' && result.value) loaded[versions[index]] = result.value;
  });
  const basis = loaded.old ?? loaded.new;
  if (basis) {
    basis.updateMatrixWorld(true);
    const bounds = new THREE.Box3().setFromObject(basis, true);
    const size = bounds.getSize(new THREE.Vector3());
    frame = { center: bounds.getCenter(new THREE.Vector3()), size, radius: Math.max(size.length() / 2, 1e-5) };
    const measured = size.toArray().map(value => (value * 1000).toFixed(1)).join(' × ');
    byId('dimensions').textContent = `Export bounds (width × height × depth) · ${measured} mm`;
    render();
  }
  loading.textContent = results.some(result => result.status === 'rejected') ? 'An exported GLB could not be loaded.' : '';
}

function select(asset, updateUrl = true) {
  active = asset;
  byId('model-title').textContent = asset.title;
  byId('details').textContent = asset.revisionVersion ? 'Original and revision use the same framing and lights.' : 'Original export available for inspection.';
  byId('revision-note').textContent = asset.note;
  updateBadge(byId('status'), asset.status);
  for (const button of models.querySelectorAll('button')) {
    button.setAttribute('aria-current', String(button.dataset.id === asset.id));
  }
  byId('sources').replaceChildren(...asset.references.map(source => {
    const item = document.createElement('li');
    const link = document.createElement('a');
    link.href = source.url;
    link.textContent = source.title;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    item.append(link);
    return item;
  }));
  lod.replaceChildren(...asset.levels.map((level, index) => new Option(`LOD ${index}${index === 0 ? ' · full detail' : ''}`, level.id)));
  if (updateUrl) history.replaceState(null, '', '?model=' + encodeURIComponent(asset.id));
  angle.value = 0;
  byId('controls').hidden = false;
  loadSelection();
}

lod.addEventListener('change', loadSelection);
let drawScheduled = false;
function scheduleRender() {
  if (drawScheduled) return;
  drawScheduled = true;
  requestAnimationFrame(() => {
    drawScheduled = false;
    render();
  });
}
angle.addEventListener('input', scheduleRender);
byId('reset').addEventListener('click', () => { angle.value = 0; scheduleRender(); });
window.addEventListener('resize', scheduleRender);

try {
  const response = await fetch('./batch-01.json');
  if (!response.ok) throw new Error('Batch unavailable');
  manifest = await response.json();
  const revised = manifest.models.filter(asset => asset.levels.every(level => level.new)).length;
  const ready = manifest.models.filter(asset => asset.status === 'Ready').length;
  byId('summary').textContent = `${manifest.models.length} staged · ${revised} revised · ${ready} Ready`;
  for (const asset of manifest.models) {
    const item = document.createElement('li');
    const button = document.createElement('button');
    const badge = document.createElement('span');
    badge.className = 'badge';
    updateBadge(badge, asset.status);
    button.dataset.id = asset.id;
    button.append(asset.title, badge);
    button.addEventListener('click', () => select(asset));
    item.append(button);
    models.append(item);
  }
  const requested = new URLSearchParams(location.search).get('model');
  select(manifest.models.find(asset => asset.id === requested) ?? manifest.models[0], false);
} catch {
  byId('summary').textContent = 'Batch 01 could not be loaded. Refresh to retry.';
}
