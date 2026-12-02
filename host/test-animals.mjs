// Animal library page (host/public/animals): the list joins every library creature to an animal, versions group by
// animal, search and filters work, a tapped point names a body part, and the fix note keeps the rest unchanged.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import { buildCatalog, filterAnimals, partOf, fixNote, modelKey, qcOf, isKit } from './public/animals/animals-core.mjs';
const J = f => JSON.parse(readFileSync(f, 'utf8'));
const library = J('public/models/library.json'), archive = J('public/models/archive.json');
const lists = [['roster', { roster: J('public/animals/roster.json') }]];
if (existsSync('public/animals/registry.json')) lists.push(['registry', { registry: J('public/animals/registry.json') }]);

for (const [name, list] of lists) test(`every library creature shows on the animal page (${name})`, () => {
  const cat = buildCatalog({ ...list, library, archive });
  const shown = new Set(cat.animals.flatMap(a => a.versions.map(v => v.id)));
  for (const m of library.models.filter(m => m.category === 'creatures' && !isKit(m))) assert.ok(shown.has(m.id), m.id + ' is on the animal page');
  for (const id of shown) assert.ok(!/^cr_/.test(id), id + ': rejected kit-built animals never show (Edgar 2026-11-29)');
  for (const a of cat.animals) if (a.model) assert.equal(a.model.where, 'library', a.name + ' current model is a library model');
  assert.ok(cat.animals.length >= 150, 'at least 150 animals listed');
});
test('versions group by animal, newest library model first', () => {
  const cat = buildCatalog({ roster: J('public/animals/roster.json'), library, archive });
  const trex = cat.animals.find(a => a.id === 'tyrannosaurus_rex');
  assert.ok(trex.model && /^cr2_trex_v\d+$/.test(trex.model.id));
  assert.ok(!trex.versions.some(v => v.id === 'cr_trex_v1'), 'rejected kit T-rex never shows, not even as an older version');
  const bear = cat.animals.find(a => a.id === 'black_bear'); assert.ok(bear.versions.some(v => v.id === 'cr2_black_bear_v3'));
  const cat2 = buildCatalog({ roster: J('public/animals/roster.json'), library, archive, removed: new Set(['cr2_black_bear_v3', bear.model.id]) });
  const bear2 = cat2.animals.find(a => a.id === 'black_bear'); assert.ok(!bear2.versions.some(v => v.id === 'cr2_black_bear_v3' || v.id === bear.model.id), 'deleted models never show');
  assert.equal(cat.animals.find(a => a.id === 'polar_bear').model, null, 'kit-only polar bear shows as not built');
  assert.equal(modelKey('cr2_black_bear_v4'), 'blackbear'); assert.equal(modelKey('elk_v3'), 'elk');
});
test('search and filters', () => {
  const cat = buildCatalog({ roster: J('public/animals/roster.json'), library, archive });
  assert.deepEqual(filterAnimals(cat.animals, { q: 'ursus maritimus' }).map(a => a.id), ['polar_bear']);
  assert.ok(filterAnimals(cat.animals, { group: 'birds' }).every(a => a.group === 'birds'));
  assert.ok(filterAnimals(cat.animals, { status: 'built' }).every(a => a.model));
  assert.ok(filterAnimals(cat.animals, { rig: 'snake' }).some(a => a.id === 'cobra'));
});
test('tapped point names the body part', () => {
  assert.equal(partOf('eyes_rigged', 'head'), 'Eyes'); assert.equal(partOf('body_rigged', 'jaw'), 'Mouth and jaw');
  assert.equal(partOf('body_rigged', 'legFL_ankle'), 'Front feet'); assert.equal(partOf('body_rigged', 'legRR_knee'), 'Back legs');
  assert.equal(partOf('body_rigged', 'tail2'), 'Tail'); assert.equal(partOf('teeth_rigged', 'jaw'), 'Teeth');
});
test('fix note asks for a targeted fix only', () => {
  const n = fixNote({ animal: 'Gray wolf', model: 'cr2_gray_wolf_v1', part: 'Ears', note: 'too round', only: true, clip: 'Idle' });
  assert.match(n, /Change only the ears/); assert.match(n, /do not rebuild the animal/); assert.match(n, /move Idle/);
  assert.doesNotMatch(fixNote({ animal: 'x', part: 'Ears', note: 'y', only: false }), /Change only/);
  assert.equal(qcOf([['a', true], ['b', null]]).label, '1 waiting');
});
test('page wiring: data-feature keys, problem-report endpoint, reached from Models (no Animals tab)', () => {
  const html = readFileSync('public/animals/index.html', 'utf8'), js = readFileSync('public/animals/animals.mjs', 'utf8');
  for (const k of ['search', 'category_filter', 'species_filter', 'thumbnails', 'preview3d', 'rotate360', 'zoom_pan', 'wireframe', 'skeleton', 'texture_preview', 'animation_select', 'expression_select', 'anim_speed', 'anim_loop', 'lighting_bg', 'style_select', 'poly_count', 'texture_res', 'rig_status', 'anim_count', 'qc_status', 'export', 'version_history', 'correction'])
    assert.ok(html.includes(`data-feature="${k}"`), 'feature marked: ' + k);
  assert.ok(js.includes("fetch('/api/issues'") && js.includes("'X-MF': '1'"), 'fix requests go to the problem reports');
  assert.ok(!/stopPropagation/.test(js), 'never stops pointer events on the canvas (OrbitControls needs pointerup)');
  // Edgar 2026-11-29: the Animals tab repeated Models; the Animal library opens from Models and the switcher instead
  assert.ok(!readFileSync('public/mf-shell.js', 'utf8').includes("href: '/animals/'"), 'no separate Animals tab in the shell');
  assert.ok(readFileSync('public/models/index.html', 'utf8').includes('id="animal-lib" href="/animals/"'), 'Models links the Animal library');
  assert.ok(html.includes('/mf-switcher.js') && js.includes('window.mfSwitcher('), 'Previous / Next and search over the viewer');
});
test('options float on the 3D view (Edgar 2026-11-30): Workbench menu and Animal library tabs open over the viewer', () => {
  const dock = readFileSync('public/mf-dock.js', 'utf8'), wb = readFileSync('public/workbench/index.html', 'utf8'), an = readFileSync('public/animals/index.html', 'utf8');
  assert.ok(dock.includes('window.mfDock') && dock.includes('mfd-fly') && dock.includes('position:sticky'), 'dock: buttons on the view, tray over it, view pinned');
  for (const k of ['paint', 'closet', 'moves', 'face', 'look', 'view', 'model', 'fix', 'parts']) assert.ok(wb.includes(`key:'${k}'`), 'Workbench dock item ' + k);
  assert.ok(wb.includes("disabled:false,title:$('wbcloset').title") && wb.includes("disabled:false,title:'Face: talk, smile, blink'"), 'Closet and Face stay enabled on every model');
  assert.ok(wb.includes("['fur','Fur']") && wb.includes("['skin','Skin']"), 'Paint includes fur and skin finishes');
  assert.ok(!wb.includes('Animals keep their real skin finish'), 'animal finishes are not greyed out');
  assert.ok(wb.includes('postRig') && wb.includes('currentSha256') && wb.includes('ensurePaintableBase'), 'Rig it retries a stale version; untextured models get a paintable base');
  assert.ok(wb.includes('materialAlreadyPainted') && wb.includes('isMeshBasicMaterial') && wb.includes('vertexColors') && wb.includes('attributes?.color'), 'paintable base skips unlit, textured and vertex-coloured meshes');
  assert.ok(!wb.includes('function grainMap'), 'does not stamp a grain map over existing materials');
  assert.ok(wb.includes('/mf-dock.js') && wb.includes('pin:true'), 'Workbench loads the dock and pins the view');
  for (const k of ['moves', 'faces', 'look', 'tex', 'stats', 'export', 'vers', 'fix']) assert.ok(an.includes(`it('${k}'`), 'Animal library dock item ' + k);
  assert.ok(an.includes('/mf-dock.js') && an.includes('tabs.hidden=true'), 'Animal library tabs move onto the view');
});
test('private uploads open as real models: Rig it, edits and looks find the uploaded file (Edgar 2026-11-30)', async () => {
  const { mkdtempSync, writeFileSync, copyFileSync } = await import('node:fs'); const { tmpdir } = await import('node:os'); const { join } = await import('node:path');
  const t = mkdtempSync(join(tmpdir(), 'mfup-')); process.env.MF_UPLOAD_DIR = t; process.env.MF_CORRECTIONS_DIR ||= join(t, 'corr');
  const name = '2026-11-30T04-00-00-000Z_cohen_full13_talk.glb'; copyFileSync('public/models/data/cohen_avatar_v3.glb', join(t, name));
  writeFileSync(join(t, name + '.meta.json'), JSON.stringify({ original: 'cohen_full13_talk.glb' }));
  const { findModel } = await import('./corrections.mjs');
  const m = await findModel('public', 'upload', name);
  assert.equal(m.info.source, 'upload'); assert.equal(m.info.title, 'cohen_full13_talk'); assert.equal(m.info.version, 0);
  assert.equal(await findModel('public', 'upload', '../server.mjs'), null, 'only stored upload names');
  const wb = readFileSync('public/workbench/index.html', 'utf8'), up = readFileSync('public/uploads/index.html', 'utf8');
  assert.ok(wb.includes("source:'upload'") && wb.includes('id="wbmove"') && wb.includes('id="wbsave"') && wb.includes("'/api/categories/move'"), 'Workbench: uploads are assets; Move to… and Add to library');
  assert.ok(up.includes('&add=1') && up.includes('Add to library'), 'Uploads: Add to library');
});
test('dress room (Edgar 2026-11-30): any person-shaped rig can wear the shared closet, one-piece models split into layers', () => {
  const c = JSON.parse(readFileSync('public/models/closet/shared.closet.json', 'utf8'));
  assert.ok(c.items.length >= 10, 'shared closet pieces');
  for (const L of ['hair', 'top', 'bottoms', 'shoes']) assert.ok(c.items.some(i => i.layer === L), 'shared closet has ' + L);
  for (const i of c.items) assert.ok(existsSync('public/models/closet/' + i.file), 'closet piece file ' + i.file);
  for (const b of ['hips', 'spine', 'chest', 'head', 'upperarm.L', 'forearm.R', 'thigh.L', 'shin.R', 'foot.L']) assert.ok(c.ref.bones[b]?.map?.length > 100, "Cohen's measured body: " + b);
  const d = readFileSync('public/mf-dress.js', 'utf8'), l = readFileSync('public/mf-layers.js', 'utf8'), wb = readFileSync('public/workbench/index.html', 'utf8');
  assert.ok(d.includes('export class Fitter') && d.includes('export function splitLayers') && d.includes('accessory(kind)'), 'fitter, splitter and glasses');
  assert.ok(l.includes("['acc', 'Accessories']") && l.includes("id: 'bald'") && l.includes('!!opt.keep'), 'accessories layer, bald where there is a scalp, split parts stay on');
  assert.ok(wb.includes("sharedUrl:'/models/closet/shared.closet.json'"), 'Workbench opens the dress room');
  const dock = readFileSync('public/mf-dock.js', 'utf8');
  assert.ok(dock.includes('.mfd-fly{left:62px;right:62px'), 'phone tray sits between the button columns');
});
test('layers everywhere (Edgar 2026-11-30): Cohen upload opens layered Cohen, rigged builds open rigged, paint one piece, bodysuits split by bones', () => {
  const wb = readFileSync('public/workbench/index.html', 'utf8'), l = readFileSync('public/mf-layers.js', 'utf8'), d = readFileSync('public/mf-dress.js', 'utf8');
  const lib = JSON.parse(readFileSync('public/models/library.json', 'utf8')), ct = lib.models.find(m => m.id === 'cohen_talk_v1');
  assert.ok(ct && ct.same_as?.names?.includes('cohen_full13') && ct.same_as.sha256?.length, 'talking Cohen names the upload it replaces');
  assert.ok(ct.rig.clips.includes('flip') && ct.rig.clips.includes('jump'), 'talking Cohen flips and jumps');
  assert.ok(wb.includes('function twinBanner') && wb.includes("'Open fixed '"), 'Open fixed Cohen on the upload');
  assert.ok(wb.includes('j.rigged?.model') && wb.includes('&&!j.rigged?.model)PREFER_PARTS'), 'rigged builds open their rigged copy');
  assert.ok(wb.includes('function wbpLayers') && wb.includes('wbp-layer'), 'Paint one piece');
  assert.ok(l.includes('ownHair(hex)') && l.includes('baldCap(skin)'), 'his own hair takes a colour, bald cap');
  assert.ok(d.includes('let bare = true'), 'bodysuits and mannequins split by bones');
});

test('moves play smoother and the body breathes (mf-motion.js, in the Workbench)', async () => {
  const { smoothClips } = await import('./public/mf-motion.js');
  class Track { constructor(name, times, values) { Object.assign(this, { name, times, values }); } clone() { return new this.constructor(this.name, Float32Array.from(this.times), Float32Array.from(this.values)); } getInterpolation() { return 2301; } }
  class Q extends Track { getValueSize() { return 4; } }
  class V3 extends Track { getValueSize() { return 3; } }
  const T = { QuaternionKeyframeTrack: Q, VectorKeyframeTrack: V3, InterpolateDiscrete: 2300, AnimationClip: class { constructor(name, duration, tracks) { Object.assign(this, { name, duration, tracks }); } } };
  const h = Math.sin(0.4), c = Math.cos(0.4), q = new Q('arm.quaternion', [0, 1 / 24, 2 / 24, 3 / 24, 4 / 24], [0, 0, 0, 1, h, 0, 0, c, 0, 0, 0, 1, -h, 0, 0, c, 0, 0, 0, 1]);
  const [out] = smoothClips(T, [new T.AnimationClip('walk', 4 / 24, [q, new V3('hips.position', [0, 1], [0, 1, 0, 0, 1, 0])])]);
  const s = out.tracks[0];
  assert.equal(s.times.length, 11, 're-sampled at 60 fps');
  for (let i = 0; i < s.times.length; i++) assert.ok(Math.abs(Math.hypot(...s.values.slice(i * 4, i * 4 + 4)) - 1) < 1e-5, 'unit turns');
  assert.ok(Math.abs(s.values[0]) < 1e-6 && out.userData.loop, 'loop seam kept');
  assert.equal(out.tracks[1].times.length, 2, 'two-key tracks untouched');
  const wb = readFileSync('public/workbench/index.html', 'utf8');
  assert.ok(wb.includes("from '/mf-motion.js") && wb.includes('clips=smoothClips(THREE,clips)') && wb.includes('_life.pre();mixer.update(dt);'), 'Workbench smooths every model\'s moves and adds breathing');
  assert.ok(wb.includes('fadeIn(.4)'), 'moves blend over 0.4 s');
});

test('photo-painted characters get a soft key light and a contact shadow (mf-real.js), photo colours kept', () => {
  const r = readFileSync('public/mf-real.js', 'utf8'), wb = readFileSync('public/workbench/index.html', 'utf8');
  assert.ok(r.includes('m.isMeshBasicMaterial') && r.includes("replace('#include <opaque_fragment>'"), 'unlit photo materials stay unlit, only shaded on top');
  assert.ok(!r.includes('new THREE.MeshStandardMaterial'), 'no switch to lit materials (#596 washed Cohen out)');
  assert.ok(wb.includes("from '/mf-real.js") && wb.includes('relight(THREE,root)') && wb.includes('contactShadow(THREE,root,scene)') && wb.includes('_real.shadow.update()'), 'Workbench uses it for rigged bodies');
});
