// Engine-side checks for an animal export folder (after export_pack.py):
//   1. Khronos glTF-Validator on every .glb/.gltf (the reference validator that Godot, Unity glTFast, Unreal's glTF
//      importer and Babylon all follow): errors block, warnings are listed.
//   2. three.js r160 (the Workbench and car-game renderer) in headless Chromium: GLTFLoader loads each file, we count
//      skinned meshes, bones, clips (name + length), morph targets and textures, play every clip in an AnimationMixer,
//      measure the posed skin's bounds (finite, not collapsed, not exploded), and render a WebGL frame per file.
//   node tools/animal_export/engine_check.mjs <export dir> [--shots]
// Needs: npm i gltf-validator playwright (in NODE_PATH or a parent node_modules). Writes <export dir>/engine.json.
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const HERE = path.dirname(fileURLToPath(import.meta.url));
const VENDOR = path.resolve(HERE, '../../host/public/vendor/three');
const dir = path.resolve(process.argv[2] || '.');
const shots = process.argv.includes('--shots');
const man = JSON.parse(fs.readFileSync(path.join(dir, 'manifest.json'), 'utf8'));
const files = Object.keys(man.files).filter(f => /\.(glb|gltf)$/i.test(f));

function need(name) {
  const tries = [name, path.join(process.env.MFA_NODE || '', 'node_modules', name)];
  for (const t of tries) { try { return require(t); } catch {} }
  throw new Error(`missing node package ${name} (npm i ${name}, or set MFA_NODE to a folder with node_modules)`);
}

// ---------- 1. Khronos validator
const validator = need('gltf-validator');
const valid = {};
for (const rel of files) {
  const p = path.join(dir, rel);
  const data = new Uint8Array(fs.readFileSync(p));
  const rep = await validator.validateBytes(data, {
    uri: path.basename(p), maxIssues: 200,
    externalResourceFunction: uri => new Promise((res, rej) => {
      try { res(new Uint8Array(fs.readFileSync(path.join(path.dirname(p), decodeURIComponent(uri))))); } catch (e) { rej(e.message); }
    }),
  });
  const msgs = rep.issues.messages || [];
  valid[rel] = {
    errors: rep.issues.numErrors, warnings: rep.issues.numWarnings, infos: rep.issues.numInfos,
    codes: [...new Set(msgs.filter(m => m.severity <= 1).map(m => `${m.severity === 0 ? 'E' : 'W'} ${m.code}`))].slice(0, 12),
    generator: rep.info && rep.info.generator, animations: rep.info && rep.info.animationCount, skins: rep.info && rep.info.skinCount,
    morphs: rep.info && rep.info.hasMorphTargets, maxInfluences: rep.info && rep.info.maxInfluences,
  };
  console.log(`[validator] ${rel}: ${rep.issues.numErrors} errors, ${rep.issues.numWarnings} warnings`);
}

// ---------- 2. three.js in Chromium
const MIME = { '.js': 'text/javascript', '.glb': 'model/gltf-binary', '.gltf': 'model/gltf+json', '.bin': 'application/octet-stream',
  '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.html': 'text/html' };
const PAGE = `<!doctype html><html><body style="margin:0;background:#888">
<script type="importmap">{"imports":{"three":"/vendor/three/build/three.module.js","three/addons/":"/vendor/three/addons/"}}</script>
<script type="module">
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(480, 360); document.body.appendChild(renderer.domElement);
window.check = async (url, view, isRef) => {
  const gltf = await new GLTFLoader().loadAsync(url);
  const root = gltf.scene; const out = { skinned: 0, meshes: 0, bones: new Set(), morphs: {}, textures: 0, clips: {}, tris: 0, materials: new Set() };
  root.updateMatrixWorld(true);
  root.traverse(o => {
    if (o.isBone) out.bones.add(o.name);
    if (o.isMesh) {
      out.meshes++; if (o.isSkinnedMesh) out.skinned++;
      const g = o.geometry; out.tris += (g.index ? g.index.count : g.attributes.position.count) / 3;
      if (o.morphTargetDictionary) out.morphs[o.name] = Object.keys(o.morphTargetDictionary);
      for (const m of [].concat(o.material)) { out.materials.add(m.name); for (const k of ['map','normalMap','roughnessMap','metalnessMap','aoMap','emissiveMap']) if (m[k]) out.textures++; }
    }
  });
  const box = () => { const b = new THREE.Box3(); root.updateMatrixWorld(true);
    root.traverse(o => { if (o.isSkinnedMesh) { o.skeleton.update(); const g = o.geometry, v = new THREE.Vector3();
      const n = g.attributes.position.count, step = Math.max(1, Math.floor(n / 4000));
      for (let i = 0; i < n; i += step) { v.fromBufferAttribute(g.attributes.position, i); o.applyBoneTransform(i, v); v.applyMatrix4(o.matrixWorld); b.expandByPoint(v); } }
      else if (o.isMesh) b.expandByObject(o); }); return b; };
  const rest = box(); out.rest = [rest.min.toArray(), rest.max.toArray()];
  const mixer = new THREE.AnimationMixer(root);
  for (const clip of gltf.animations) {
    mixer.stopAllAction(); const a = mixer.clipAction(clip); a.play(); const sizes = [];
    for (let k = 0; k <= 8; k++) { mixer.setTime(clip.duration * k / 8); const b = box(); const s = b.getSize(new THREE.Vector3()); sizes.push([s.x, s.y, s.z]); }
    const finite = sizes.flat().every(Number.isFinite);
    out.clips[clip.name] = { seconds: +clip.duration.toFixed(3), tracks: clip.tracks.length, finite, maxSize: Math.max(...sizes.flat()), minSize: Math.min(...sizes.map(s => Math.max(...s))) };
  }
  mixer.stopAllAction();
  const showClip = gltf.animations.find(c => c.name === 'Idle') || gltf.animations[0];
  if (showClip) { mixer.clipAction(showClip).play(); mixer.setTime(showClip.duration * 0.3); }
  const scene = new THREE.Scene(); scene.background = new THREE.Color(0x9aa3ad);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x445544, 2.2)); const sun = new THREE.DirectionalLight(0xffffff, 2); sun.position.set(3, 5, 4); scene.add(sun);
  scene.add(root); const c = new THREE.Vector3(...view.c); const r = view.r;
  const cam = new THREE.PerspectiveCamera(35, 480 / 360, 0.01, 1000); cam.position.set(c.x + r * 1.1, c.y + r * 0.45, c.z + r * 1.3); cam.lookAt(c);
  renderer.render(scene, cam);
  const px = new Uint8Array(4 * 480 * 360); const gl = renderer.getContext(); gl.readPixels(0, 0, 480, 360, gl.RGBA, gl.UNSIGNED_BYTE, px);
  let fg = 0; for (let i = 0; i < px.length; i += 4) if (Math.abs(px[i] - 0x9a) + Math.abs(px[i + 1] - 0xa3) + Math.abs(px[i + 2] - 0xad) > 30) fg++;
  out.coverage = +(fg / (480 * 360)).toFixed(4);
  // same camera, same pose: pixels that differ strongly from the master's render (speckles, missing parts, wrong paint)
  if (isRef) window._ref = px;
  else if (window._ref) { let d = 0, n = 0; const R = window._ref;
    for (let i = 0; i < px.length; i += 4) { const bgR = Math.abs(R[i] - 0x9a) + Math.abs(R[i + 1] - 0xa3) + Math.abs(R[i + 2] - 0xad) > 30;
      if (!bgR) continue; n++; if (Math.abs(px[i] - R[i]) + Math.abs(px[i + 1] - R[i + 1]) + Math.abs(px[i + 2] - R[i + 2]) > 120) d++; }
    out.diffFromMaster = +(d / Math.max(1, n)).toFixed(4); }
  scene.remove(root);
  return { ...out, bones: [...out.bones], materials: [...out.materials], tris: Math.round(out.tris), shot: renderer.domElement.toDataURL('image/jpeg', 0.85) };
};
window.ready = true;
</script></body></html>`;

const server = http.createServer((req, res) => {
  const u = decodeURIComponent(new URL(req.url, 'http://x').pathname);
  let p = null;
  if (u === '/') { res.writeHead(200, { 'content-type': 'text/html' }); return res.end(PAGE); }
  if (u.startsWith('/vendor/three/')) p = path.join(VENDOR, u.slice('/vendor/three/'.length));
  else if (u.startsWith('/x/')) p = path.join(dir, u.slice(3));
  if (!p || !p.startsWith(u.startsWith('/x/') ? dir : VENDOR) || !fs.existsSync(p)) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'content-type': MIME[path.extname(p).toLowerCase()] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const port = server.address().port;
const { chromium } = need('playwright');
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage();
const errs = [];
page.on('pageerror', e => errs.push(String(e)));
await page.goto(`http://127.0.0.1:${port}/`);
await page.waitForFunction('window.ready === true', null, { timeout: 30000 });
const three = {};
const shotDir = path.join(dir, 'engine_shots');
if (shots) fs.mkdirSync(shotDir, { recursive: true });
const master = man.master_summary;
const [bmin, bmax] = master.bbox;
const view = { c: bmin.map((v, i) => (v + bmax[i]) / 2), r: Math.hypot(...bmax.map((v, i) => v - bmin[i])) * 0.62 };
const order = [...files].sort((a, b) => (man.files[b].kind === 'master_glb') - (man.files[a].kind === 'master_glb'));
for (const rel of order) {
  try {
    const r = await page.evaluate(([u, v, ref]) => window.check(u, v, ref), [`/x/${rel.split(path.sep).join('/')}`, view, man.files[rel].kind === 'master_glb']);
    const issues = [];
    const kind = man.files[rel].kind;
    const isAnimal = !/collision/.test(kind);
    const wantClips = /collision/.test(kind) ? [] : Object.keys(master.clips);
    for (const c of wantClips) {
      const got = r.clips[c];
      if (!got) issues.push(`clip ${c} missing`);
      else {
        if (Math.abs(got.seconds - master.clips[c].seconds) > 0.05) issues.push(`clip ${c} ${master.clips[c].seconds}s -> ${got.seconds}s`);
        if (!got.finite) issues.push(`clip ${c}: NaN in posed skin`);
        if (kind !== 'anim_glb' && got.maxSize > Math.max(...master.size_m) * 1.6) issues.push(`clip ${c}: skin explodes (${got.maxSize.toFixed(2)} m)`);
        if (kind !== 'anim_glb' && got.minSize < Math.max(...master.size_m) * 0.3) issues.push(`clip ${c}: skin collapses (${got.minSize.toFixed(2)} m)`);
      }
    }
    if (isAnimal && master.bones.length) {
      const miss = master.bones.filter(b => !r.bones.includes(b));
      if (miss.length) issues.push(`bones missing ${miss.join(',')}`);
    }
    if (isAnimal && kind !== 'anim_glb') {
      if (!r.skinned) issues.push('no skinned mesh');
      const wantM = JSON.stringify(Object.values(master.morphs).flat().sort());
      const gotM = JSON.stringify(Object.values(r.morphs).flat().filter((v, i, a) => a.indexOf(v) === i).sort());
      if (Object.keys(master.morphs).length && wantM !== gotM) issues.push(`morph targets ${wantM} -> ${gotM}`);
      if (r.coverage < 0.01) issues.push(`renders empty (${r.coverage})`);
      // 2% of the animal's pixels changing hard against the master = visible speckle / holes / paint loss
      if (r.diffFromMaster !== undefined && r.diffFromMaster > 0.02) issues.push(`looks different from the master in three.js: ${(r.diffFromMaster * 100).toFixed(1)}% of pixels change hard (speckle, holes or paint loss)`);
      const tex = Object.values(master.materials).reduce((n, m) => n + Object.keys(m).length, 0);
      if (tex && !r.textures) issues.push('no textures in three.js');
    }
    const v = valid[rel];
    if (v && v.errors) issues.push(`glTF-Validator: ${v.errors} errors (${v.codes.join(', ')})`);
    if (shots) fs.writeFileSync(path.join(shotDir, rel.replace(/[\\/]/g, '__') + '.jpg'), Buffer.from(r.shot.split(',')[1], 'base64'));
    delete r.shot;
    three[rel] = { ...r, ok: !issues.length, issues };
    console.log(`[three.js] ${rel}: ${issues.length ? 'FAIL ' + issues.slice(0, 3).join('; ') : 'OK'} (${r.tris} tris, ${r.bones.length} bones, ${Object.keys(r.clips).length} clips)`);
  } catch (e) {
    three[rel] = { ok: false, issues: [`three.js load failed: ${e.message.split('\n')[0]}`] };
    console.log(`[three.js] ${rel}: FAIL ${three[rel].issues[0]}`);
  }
}
await browser.close();
server.close();
const out = { animal: man.animal, three_revision: '160', validator: valid, three, page_errors: errs,
  passed: Object.values(three).filter(r => r.ok).length, checked: files.length };
fs.writeFileSync(path.join(dir, 'engine.json'), JSON.stringify(out, null, 1));
console.log(`[engine] ${out.passed}/${out.checked} files pass three.js + validator`);
