// Per-part looks: shared look model, GLB bake (geometry untouched), area split, store API (versions, restore, options).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile, mkdtemp } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import sharp from 'sharp';
import { readGLB, sha, writeGLB } from './edit-engine.mjs';
import { resolveLook, gltfWithLook, packTris, unpackTris, cleanLookDoc, cleanOutfit, finishOf, alikeKey, niceName, hexToLinear, linearToHex } from './public/mf-look.mjs';
import { PRESETS, DAY_SKY, OUTDOOR, STUDIO, ENV_MAP_INTENSITY, TONE_MAPPING, HDR_CAP, HDR_MAX_WIDTH } from './public/mf-lights.mjs';

process.env.MF_APPEARANCE_DIR = await mkdtemp(join(tmpdir(), 'mf-look-'));
const { bakeLook, handleAppearance, carryLook } = await import('./appearance.mjs');
const ROOT = new URL('./public/', import.meta.url).pathname.replace(/\/$/, '');
const HOTROD = await readFile(join(ROOT, 'models/data/ccc_hotrod_v4.glb'));
const ELIJAH = await readFile(join(ROOT, 'models/data/elijah_v2.glb'));
const nodeIx = (json, name) => json.nodes.findIndex(n => n.name === name);
const geom = doc => doc.parts.map(p => p.name + ':' + p.prims.map(q => sha(Buffer.from(q.orig.buffer)) + '/' + sha(Buffer.from(q.idx.buffer)).slice(0, 8)).join(','));

test('look model: finishes, colours, names, packing', () => {
  assert.equal(linearToHex(hexToLinear('#3a7bd5')), '#3a7bd5');
  const base = { color: [0.5, 0.1, 0.1], opacity: 1, metal: 0, rough: 0.5, hasMap: true, clearcoat: 0 };
  const chrome = resolveLook(base, { finish: 'chrome' });
  assert.equal(chrome.metal, 1); assert.ok(chrome.rough < 0.1); assert.equal(chrome.keepMap, false);
  const wrap = resolveLook(base, { finish: 'wrap', color: '#c8102e' });
  assert.equal(wrap.metal, 0.65); assert.equal(wrap.rough, 0.05); assert.equal(wrap.clearcoat, 1); assert.equal(wrap.clearcoatRoughness, 0.02);
  assert.equal(wrap.keepMap, false); assert.ok(wrap.color[0] > wrap.color[2], 'a chrome wrap keeps the chosen colour');
  assert.equal(finishOf('give it a chrome wrap'), 'wrap');
  const baked = gltfWithLook({ name: 'paint_body', pbrMetallicRoughness: { baseColorFactor: [0.62, 0.02, 0.015, 1], metallicFactor: 0.35, roughnessFactor: 0.14 } }, { finish: 'wrap' });
  assert.equal(baked.pbrMetallicRoughness.metallicFactor, 0.65);
  assert.equal(baked.pbrMetallicRoughness.roughnessFactor, 0.05);
  assert.equal(baked.extensions.KHR_materials_clearcoat.clearcoatFactor, 1);
  assert.equal(baked.extensions.KHR_materials_clearcoat.clearcoatRoughnessFactor, 0.02);
  assert.ok(Math.abs(baked.pbrMetallicRoughness.baseColorFactor[0] - 0.62) < 1e-4, 'the wrap keeps the paint colour');
  assert.equal(TONE_MAPPING, 'ACESFilmic'); assert.equal(ENV_MAP_INTENSITY, 1); assert.equal(HDR_CAP, 80); assert.equal(HDR_MAX_WIDTH, 1024);
  assert.deepEqual(PRESETS.map(p => p.id), ['studio', 'forest', 'bridge', 'sky', 'sunset', 'overcast']);
  assert.equal(STUDIO.exposure, 1); assert.equal(STUDIO.environment, 'RoomEnvironment'); assert.equal(STUDIO.pmremSigma, 0.04);
  assert.equal(OUTDOOR.hdriExposure, 0.85); assert.equal(OUTDOOR.hdriSunIntensity, 2); assert.equal(OUTDOOR.skyExposure, 0.5); assert.equal(OUTDOOR.skySunIntensity, 2.4);
  assert.equal(DAY_SKY.phiDeg, 40); assert.equal(DAY_SKY.thetaDeg, 140); assert.equal(DAY_SKY.turbidity, 4); assert.equal(DAY_SKY.rayleigh, 1.4);
  const forest = PRESETS.find(p => p.id === 'forest'), bridge = PRESETS.find(p => p.id === 'bridge');
  assert.equal(forest.file, 'forest_slope_1k'); assert.equal(bridge.file, 'san_giuseppe_bridge_2k');
  assert.equal(forest.exposure, 0.85); assert.equal(forest.sunIntensity, 2); assert.equal(PRESETS.find(p => p.id === 'sky').exposure, 0.5);
  const glass = resolveLook(base, { opacity: 0.3 }); assert.ok(glass.transparent); assert.equal(glass.keepMap, true);
  assert.ok(resolveLook(base, { tint: 1 }).color[0] < 0.05);
  assert.equal(finishOf('make the mirror chrome instead of painted'), 'chrome');
  assert.equal(finishOf('fur'), 'fur'); assert.equal(finishOf('a skin finish'), 'skin');
  const fur = resolveLook(base, { finish: 'fur' }); assert.equal(fur.metal, 0); assert.ok(fur.rough >= 0.75);
  const skin = resolveLook(base, { finish: 'skin' }); assert.equal(skin.metal, 0); assert.ok(skin.rough > 0.3 && skin.rough < 0.6); assert.ok(skin.clearcoat > 0);
  assert.equal(alikeKey('wheel_front_l'), alikeKey('wheel_rear_r'));
  assert.equal(niceName('wheel_front_l'), 'Wheel front left');
  const t = [5, 1, 900, 70000, 2, 3]; assert.deepEqual(unpackTris(packTris(t)), [...new Set(t)].sort((a, b) => a - b));
  assert.throws(() => cleanLookDoc({ parts: { 'n1.p0': { color: 'red' } } }));
  const m = gltfWithLook({ name: 'paint', pbrMetallicRoughness: { baseColorFactor: [1, 0, 0, 1] } }, { opacity: 0.4 });
  assert.equal(m.alphaMode, 'BLEND'); assert.equal(m.pbrMetallicRoughness.baseColorFactor[3], 0.4);
});

test('hot rod: see-through glass, red wheels, chrome mirror; geometry unchanged', async () => {
  const before = await readGLB(HOTROD);
  const body = nodeIx(before.json, 'body_shell'), mirror = nodeIx(before.json, 'mirror'), wheels = before.json.nodes.map((n, i) => /^wheel_/.test(n.name || '') && n.mesh != null ? i : -1).filter(i => i >= 0);
  assert.equal(wheels.length, 4);
  const look = cleanLookDoc({ parts: { [`n${body}.p1`]: { opacity: 0.3 }, [`n${mirror}.p0`]: { finish: 'chrome' }, [`n${wheels[0]}.p0`]: { color: '#c0392b' } } });
  const { bytes, notes } = await bakeLook(HOTROD, look);
  assert.deepEqual(notes, []);
  const after = await readGLB(bytes), mats = after.json.materials;
  assert.deepEqual(geom(after), geom(before), 'positions and indices keep their values');
  const matOf = (doc, node, k) => doc.json.materials[doc.json.meshes[doc.json.nodes[node].mesh].primitives[k].material];
  assert.equal(matOf(after, body, 1).alphaMode, 'BLEND'); assert.equal(matOf(after, body, 1).pbrMetallicRoughness.baseColorFactor[3], 0.3);
  assert.equal(matOf(after, body, 0).name, matOf(before, body, 0).name, 'the body paint is left alone');
  assert.equal(matOf(after, mirror, 0).pbrMetallicRoughness.metallicFactor, 1);
  const red = matOf(after, wheels[0], 0).pbrMetallicRoughness.baseColorFactor; assert.ok(red[0] > 0.4 && red[1] < 0.1);
  for (const w of wheels.slice(1)) assert.equal(matOf(after, w, 0).name, matOf(before, w, 0).name, 'only the picked wheel changes');
  assert.ok(mats.length > before.json.materials.length);
});

test('elijah (one rigged piece): an area gets its own look; hiding drops it', async () => {
  const doc = await readGLB(ELIJAH), pt = doc.parts[0], key = `n${pt.node}.p0`, nt = pt.prims[0].idx.length / 3;
  const tris = Array.from({ length: 500 }, (_, i) => i * 3);
  const look = cleanLookDoc({ regions: [{ part: key, tris: packTris(tris), label: 'Glasses', look: { finish: 'film' } }] });
  const out = await readGLB((await bakeLook(ELIJAH, look, { baseSha256: sha(ELIJAH) })).bytes);
  const prims = out.json.meshes[out.json.nodes[pt.node].mesh].primitives;
  assert.equal(prims.length, 2);
  const counts = out.parts[0].prims.map(q => q.idx.length / 3).sort((a, b) => a - b);
  assert.deepEqual(counts, [500, nt - 500]);
  assert.ok(prims[1].attributes.JOINTS_0 != null, 'the area keeps its skin weights');
  assert.equal(out.json.materials[prims[1].material].alphaMode, 'BLEND');
  const hid = await readGLB((await bakeLook(ELIJAH, cleanLookDoc({ regions: [{ part: key, tris: packTris(tris), label: 'Glasses', look: { hidden: true } }] }))).bytes);
  assert.equal(hid.parts[0].prims[0].idx.length / 3, nt - 500);
  const other = await bakeLook(ELIJAH, look, { baseSha256: 'f'.repeat(64) });
  assert.match(other.notes[0], /another version/);
});

function call(method, path, body) {
  const url = new URL('http://x' + path); let code = 0, out = null, headers = {};
  const req = (async function* () { if (body) yield Buffer.from(JSON.stringify(body)); })(); req.method = method; req.headers = { 'content-type': 'application/json' };
  const res = {};
  const json = (r, c, o) => { code = c; out = o; }, send = (r, c, b, h) => { code = c; out = b; headers = h; };
  return handleAppearance(req, res, url, { json, send, root: ROOT }).then(() => ({ code, out, headers }));
}
test('store: save, list, restore, options, baked download', async () => {
  const sha256 = sha(HOTROD), before = await readGLB(HOTROD), mirror = nodeIx(before.json, 'mirror');
  let r = await call('GET', '/api/appearance?source=library&modelId=ccc_hotrod'); assert.equal(r.code, 200); assert.equal(r.out.current, 0); assert.equal(r.out.look, null);
  r = await call('POST', '/api/appearance', { source: 'library', modelId: 'ccc_hotrod', sourceSha256: 'bad', look: { parts: {} } }); assert.equal(r.code, 409);
  r = await call('POST', '/api/appearance', { source: 'library', modelId: 'ccc_hotrod', sourceSha256: sha256, look: { parts: {} } }); assert.equal(r.code, 400);
  r = await call('POST', '/api/appearance', { source: 'library', modelId: 'ccc_hotrod', sourceSha256: sha256, note: 'Chrome mirror', look: { parts: { [`n${mirror}.p0`]: { finish: 'chrome' } } } });
  assert.equal(r.code, 201); assert.equal(r.out.current, 1);
  r = await call('POST', '/api/appearance', { source: 'library', modelId: 'ccc_hotrod', sourceSha256: sha256, look: { parts: { [`n${mirror}.p0`]: { color: '#ff0000' } } } }); assert.equal(r.out.current, 2);
  r = await call('GET', '/api/appearance?source=library&modelId=ccc_hotrod'); assert.equal(r.out.versions.length, 2); assert.equal(r.out.look.parts[`n${mirror}.p0`].color, '#ff0000');
  r = await call('POST', '/api/appearance/restore', { source: 'library', modelId: 'ccc_hotrod', version: 1 }); assert.equal(r.out.look.parts[`n${mirror}.p0`].finish, 'chrome');
  r = await call('POST', '/api/appearance/restore', { source: 'library', modelId: 'ccc_hotrod', version: 0 }); assert.equal(r.out.look, null);
  r = await call('GET', '/api/appearance/options?source=library&modelId=ccc_hotrod'); assert.equal(r.out.options.length, 3); assert.equal(r.out.options[1].name, 'Chrome mirror'); assert.equal(r.out.options[1].parts.mirror.metallicFactor, 1);
  r = await call('GET', '/api/appearance/glb?source=library&modelId=ccc_hotrod&version=1'); assert.equal(r.code, 200);
  const baked = await readGLB(r.out); assert.deepEqual(geom(baked), geom(before));
  r = await call('GET', '/api/appearance/glb?source=library&modelId=ccc_hotrod&version=9'); assert.equal(r.code, 404);
});

test('typed instructions share the finishes: "make the grille chrome" chromes only the grille', async () => {
  const { runEdit } = await import('./edit-plan.mjs');
  const r = await runEdit(HOTROD, 'make the grille chrome instead of painted');
  assert.ok(r.changed); const d = await readGLB(r.bytes), mat = name => { const p = d.parts.find(x => x.name === name); return d.json.materials[p.prims[0].material]; };
  assert.equal(mat('grille_shell').pbrMetallicRoughness.metallicFactor, 1);
  assert.equal(mat('body_shell').name, 'paint_body'); assert.notEqual(mat('body_shell').pbrMetallicRoughness.metallicFactor, 1);
  const same = await runEdit(HOTROD, 'make the mirror chrome'); assert.equal(same.changed, false); assert.match(same.notDone[0].reason, /already chrome/);
});

test('a saved look follows a rebuilt model by node name (monster v7 -> v8: a new tailgate part moved every later node)', async () => {
  const v7 = await readFile(join(ROOT, 'models/data/ccc_monster_v7.glb')), v8 = await readFile(join(ROOT, 'models/data/ccc_monster_v8.glb'));
  const [a, b] = [(await readGLB(v7)).json, (await readGLB(v8)).json];
  const keys = ['mirror_l', 'wheel_front_l', 'wheel_rear_r'].map(n => 'n' + nodeIx(a, n) + '.p0');
  assert.notEqual(nodeIx(a, 'wheel_front_l'), nodeIx(b, 'wheel_front_l'));
  const look = { parts: Object.fromEntries(keys.map(k => [k, { color: '#ff8800' }])), regions: [{ part: keys[0], tris: 'AA==' }], names: {} };
  const same = await carryLook(ROOT, look, sha(v8), v8); assert.equal(same.carried, false);
  const r = await carryLook(ROOT, look, sha(v7), v8); assert.ok(r.carried); assert.equal(r.look.regions.length, 0);
  const moved = Object.keys(r.look.parts).map(k => b.nodes[+/^n(\d+)/.exec(k)[1]].name);
  assert.deepEqual(moved, ['mirror_l', 'wheel_front_l', 'wheel_rear_r']);
});

test('layered people: the outfit (layer choices + colours) saves, survives a part-look save and is checked', async () => {
  assert.equal(cleanOutfit(null), null);
  assert.deepEqual(cleanOutfit({ layers: { hair: 'buzz' }, colors: { top: '#23407A' } }), { layers: { hair: 'buzz' }, colors: { top: '#23407a' } });
  assert.throws(() => cleanOutfit({ layers: { hair: '../x' } }));
  assert.throws(() => cleanOutfit({ colors: { top: 'red' } }));
  const GLB = await readFile(join(ROOT, 'models/data/cohen_layers_v1.glb')), sha256 = sha(GLB), id = 'cohen_layers_v1';
  let r = await call('POST', '/api/appearance', { source: 'library', modelId: id, sourceSha256: sha256, look: { parts: {}, outfit: { layers: { top: 'tshirt', hair: 'beanie' }, colors: { hair: '#aa2222' } } } });
  assert.equal(r.code, 201);
  r = await call('GET', `/api/appearance?source=library&modelId=${id}`); assert.equal(r.out.look.outfit.layers.top, 'tshirt'); assert.equal(r.out.look.outfit.colors.hair, '#aa2222');
  const j = (await readGLB(GLB)).json, body = nodeIx(j, 'body__base');
  r = await call('POST', '/api/appearance', { source: 'library', modelId: id, sourceSha256: sha256, look: { parts: { [`n${body}.p0`]: { color: '#c08a70' } } } });
  assert.equal(r.code, 201);
  r = await call('GET', `/api/appearance?source=library&modelId=${id}`); assert.equal(r.out.look.outfit.layers.hair, 'beanie', 'a part-look save keeps the outfit');
  // the base GLB holds the body and hands; hair, tops, bottoms and shoes are separate closet items
  const layers = new Set(j.nodes.map(n => n.extras?.mf_layer).filter(Boolean));
  const closet = JSON.parse(await readFile(join(ROOT, 'models/closet/cohen_layers_v1.closet.json'), 'utf8'));
  for (const it of closet.items) layers.add(it.layer);
  for (const L of ['body', 'hands', 'hair', 'top', 'bottoms', 'shoes']) assert.ok(layers.has(L), L);
  for (const L of ['hair', 'top', 'bottoms', 'shoes']) assert.equal(closet.items.filter(it => it.layer === L && it.default).length, 1, `one default ${L}`);
});

test('creature paint: body-part colours save as look.paint, survive a part-look save, and the maths fades and keeps the real skin by default', async () => {
  const { cleanPaint, paintField, paintColors, fadedShares, REGION_IDS, boneRegion } = await import('./public/mf-paint.mjs');
  assert.equal(cleanPaint(null), null);
  assert.deepEqual(cleanPaint({ regions: { back: '#FF6FB5', belly: '#8e44ff', head: null }, fade: 0.6 }).regions, { back: '#ff6fb5', belly: '#8e44ff' });
  assert.throws(() => cleanPaint({ regions: { roof: '#ffffff' } }));
  assert.throws(() => cleanPaint({ regions: { back: 'pink' } }));
  assert.throws(() => cleanPaint({ regions: {}, pattern: { type: 'plaid', color: '#000000' } }));
  assert.equal(boneRegion('legFL_ankle'), 'feet'); assert.equal(boneRegion('legRR_knee'), 'legs'); assert.equal(boneRegion('wingL2'), 'wings'); assert.equal(boneRegion('jaw'), 'head'); assert.equal(boneRegion('tail2'), 'tail');
  // a little skinned "animal": a body tube along +z (hips -> chest -> neck -> head) with a tail behind
  const bones = [{ name: 'hips', pos: [0, 1, 0], parent: -1 }, { name: 'chest', pos: [0, 1, 1], parent: 0 }, { name: 'neck', pos: [0, 1.2, 1.6], parent: 1 }, { name: 'head', pos: [0, 1.4, 2], parent: 2 }, { name: 'tail1', pos: [0, 1, -0.5], parent: 0 }];
  const pos = [], joints = [], weights = [];
  for (let z = -1.5; z <= 2.2; z += 0.05) for (let a = 0; a < 24; a++) { const t = a / 24 * Math.PI * 2; pos.push(Math.cos(t) * 0.4, 1 + Math.sin(t) * 0.4, z); const b = z > 1.9 ? 3 : z < -0.4 ? 4 : z > 0.5 ? 1 : 0; joints.push(b, 0, 0, 0); weights.push(1, 0, 0, 0); }
  const f = paintField({ pos: new Float32Array(pos), joints: new Uint16Array(joints), weights: new Float32Array(weights), bones });
  for (const r of ['back', 'belly', 'head', 'tail']) assert.ok(f.present.includes(r), r);
  const NR = REGION_IDS.length, at = (z, up) => { let best = 0, bd = 9; for (let i = 0; i < f.n; i++) { const d = Math.abs(pos[i * 3 + 2] - z) + Math.abs(pos[i * 3 + 1] - (up ? 1.4 : 0.6)) + Math.abs(pos[i * 3]); if (d < bd) { bd = d; best = i; } } return best; };
  const top = at(0.2, true), under = at(0.2, false);
  assert.ok(f.w[top * NR + REGION_IDS.indexOf('back')] > 0.9 && f.w[under * NR + REGION_IDS.indexOf('belly')] > 0.9, 'back on top, belly underneath');
  const none = paintColors(f, { regions: {} }); assert.ok(none.every((v, i) => i % 4 !== 3 || v === 0), 'no paint = the real skin everywhere');
  const pp = paintColors(f, { regions: { back: '#ff6fb5', belly: '#8e44ff' }, fade: 0 });
  assert.ok(pp[top * 4] > pp[top * 4 + 2] && pp[under * 4 + 2] > pp[under * 4], 'pink back, purple belly');
  const soft = fadedShares(f, f.size * 0.08), side = at(0.2, false) ; // the flank between them gets a mix when faded
  let mixed = 0; for (let i = 0; i < f.n; i++) { const b = soft[i * NR + REGION_IDS.indexOf('back')]; if (b > 0.2 && b < 0.8) mixed++; } assert.ok(mixed > f.n * 0.05, 'fade makes a band where back and belly melt together');
  // saved on a model through the appearance store, kept by a later part-look save, listed in the game options
  const GLB = await readFile(join(ROOT, 'models/data/cohen_layers_v1.glb')), sha256 = sha(GLB), id = 'cohen_layers_v1';
  let r = await call('POST', '/api/appearance', { source: 'library', modelId: id, sourceSha256: sha256, look: { parts: {}, paint: { regions: { back: '#ff6fb5', belly: '#8e44ff' }, fade: 0.6, pattern: { type: 'spots', color: '#ffe23d', size: 0.3 } } } });
  assert.equal(r.code, 201);
  r = await call('GET', `/api/appearance?source=library&modelId=${id}`); assert.equal(r.out.look.paint.regions.belly, '#8e44ff'); assert.equal(r.out.look.paint.pattern.type, 'spots');
  const j = (await readGLB(GLB)).json, body = nodeIx(j, 'body__base');
  r = await call('POST', '/api/appearance', { source: 'library', modelId: id, sourceSha256: sha256, look: { parts: { [`n${body}.p0`]: { color: '#c08a70' } } } });
  r = await call('GET', `/api/appearance?source=library&modelId=${id}`); assert.equal(r.out.look.paint.regions.back, '#ff6fb5', 'a part-look save keeps the paint');
  r = await call('GET', `/api/appearance/options?source=library&modelId=${id}`); assert.ok(r.out.options.some(o => o.paint?.regions?.back === '#ff6fb5'), 'game options carry the paint');
});

test('closet: emoji on every piece and ready-made emoji outfits', async () => {
  const { readFileSync } = await import('node:fs');
  const l = readFileSync('public/mf-layers.js', 'utf8'), wb = readFileSync('public/workbench/index.html', 'utf8');
  const outfits = l.match(/\{ e: '[^']+', name: '[^']+'/g) || [];
  assert.ok(outfits.length >= 8, 'at least 8 ready-made outfits');
  assert.ok(l.includes("b.textContent = emojiFor(L, o) + ' ' + o.label") && l.includes('export function emojiFor'), 'every piece button has an emoji');
  assert.ok(l.includes('outfitsFor()') && l.includes('wear(p)') && l.includes('outfit-presets'), 'outfit row only offers outfits this model has the pieces for');
  assert.ok(wb.includes('.outfit-emoji{') && wb.includes("/mf-layers.js?v=20261217b"), 'Workbench styles and loads the new closet');
});

test('wardrobe on command: a photo or words pick this model\'s pieces through the AI readers', async () => {
  const { cleanRequest, cleanAnswer, dressFrom, SCHEMA } = await import('./wardrobe.mjs');
  const options = { top: [{ id: 'photo', label: 'Grey hoodie' }, { id: 'tshirt', label: 'T-shirt' }], bottoms: [{ id: 'trousers', label: 'Long trousers' }], hair: [{ id: 'cap', label: 'Baseball cap' }] };
  assert.match(cleanRequest({ options }).error, /photo/);
  assert.match(cleanRequest({ options: {}, text: 'x' }).error, /no closet/);
  assert.match(cleanRequest({ options, picture: { mime: 'image/gif', data: 'AAAA' } }).error, /JPEG/);
  const r = cleanRequest({ options, picture: { mime: 'image/jpeg', data: 'AAAA' }, ai: 'auto' });
  assert.ok(!r.error && r.picture && r.ai === 'auto');
  const a = cleanAnswer({ understood: 'a red tee and jeans', layers: { top: 'tshirt', bottoms: 'trousers', hair: 'beanie', shoes: '' }, colors: { top: '#C03030', bottoms: 'blue', hair: '' } }, options, 'Claude');
  assert.deepEqual(a.layers, { top: 'tshirt', bottoms: 'trousers' }, 'only offered ids');
  assert.deepEqual(a.colors, { top: '#c03030' }, 'only real colours');
  const seen = [];
  const ask = { claude: async () => { seen.push('claude'); throw Object.assign(new Error('x'), { status: 529 }); }, gemini: async () => { seen.push('gemini'); throw Object.assign(new Error('x'), { status: 402 }); },
    openai: async q => { seen.push('openai'); assert.ok(q.picture); return { understood: 'tee', layers: { top: 'tshirt' }, colors: { top: '#112233' } }; } };
  const d = await dressFrom(r, ask);
  assert.deepEqual(seen, ['claude', 'gemini', 'openai']); assert.equal(d.by, 'OpenAI'); assert.equal(d.layers.top, 'tshirt');
  const one = await dressFrom({ ...r, ai: 'gemini' }, ask); assert.match(one.error, /Gemini: 402/, 'a picked reader that fails says why');
  assert.deepEqual(SCHEMA.required, ['understood', 'layers', 'colors']);
  const { readFileSync } = await import('node:fs');
  const l = readFileSync('public/mf-layers.js', 'utf8'), srv = readFileSync('server.mjs', 'utf8');
  assert.ok(l.includes("fetch('/api/wardrobe/dress'") && l.includes("'X-MF': '1'") && l.includes('photoForAI(f)') && l.includes("setAttribute('capture', 'environment')"), 'closet sends a phone photo');
  assert.ok(l.includes('saveToWardrobe') && l.includes('My wardrobe'), 'My wardrobe keeps outfits');
  assert.ok(srv.includes("handleWardrobe(req, res, url, { json })") && srv.includes("Sign in to use the wardrobe."), 'signed-in only');
});

test('hotfix: swapped tops and bottoms are paused until they truly replace the scanned clothes', async () => {
  const { readFileSync } = await import('node:fs');
  const l = readFileSync('public/mf-layers.js', 'utf8');
  assert.ok(l.includes("export const SWAP_PAUSED = new Set(['top', 'bottoms'])") && l.includes('opts.filter(o => !swapPaused(L, o))') && l.includes('if (swapPaused(L, want))'), 'not offered, and saved outfits fall back to his own piece');
  const presets = l.slice(l.indexOf('export const OUTFITS'), l.indexOf('];', l.indexOf('export const OUTFITS')));
  assert.ok(!/top: '(tshirt|longsleeve)'|bottoms: 'trousers'/.test(presets), 'no outfit swaps a paused top or bottoms');
  assert.ok(l.includes("export const SWAP_ALLOWED = new Set(['top:tank', 'bottoms:shorts'])") && presets.includes("name: 'Tank and shorts', layers: { top: 'tank', bottoms: 'shorts'"), 'the plain tank and shorts are offered (Edgar 2026-12-01)');
});

async function outfitExportFixture() {
  const image = Buffer.from([2, 15, 33, 255, 36, 51, 71, 222, 142, 125, 138, 200, 231, 222, 209, 255]);
  const png = await sharp(image, { raw: {width: 2, height: 2, channels: 4} }).png().toBuffer();
  const views = [Buffer.from(Float32Array.from([0,0,0, 1,0,0, 0,1,0]).buffer),
    Buffer.from(Float32Array.from([0,0, .2,.1, .1,.2]).buffer), png];
  const json = { asset: {version:'2.0'}, buffers:[{}], bufferViews:views.map(v => ({buffer:0,byteLength:v.length})),
    accessors:[{bufferView:0,count:3,componentType:5126,type:'VEC3'}, {bufferView:1,count:3,componentType:5126,type:'VEC2'}],
    scenes:[{nodes:[0,2,3]}], scene:0, nodes:[
      {name:'Hair', children:[1], extras:{mf_layer:'hair',mf_option:'photo',mf_default:true}}, {name:'Hair shape',mesh:0},
      {name:'Jacket',mesh:0,extras:{mf_layer:'top',mf_option:'photo',mf_default:true}},
      {name:'Other style',mesh:0,extras:{mf_layer:'hair',mf_option:'other',mf_default:false}},
    ],
    meshes:[{primitives:[{attributes:{POSITION:0,TEXCOORD_0:1},material:0}]}],
    materials:[{name:'shared atlas',alphaMode:'BLEND',pbrMetallicRoughness:{baseColorFactor:[1,1,1,0.75],baseColorTexture:{index:0},roughnessFactor:0.526}}],
    textures:[{source:0,sampler:0}], samplers:[{wrapS:33071}], images:[{bufferView:2,mimeType:'image/png'}],
  };
  return {image, bytes:writeGLB({json,views,parts:[]})};
}
const outfitMaterial = ({json}, n) => json.materials[json.meshes[json.nodes[n].mesh].primitives[0].material];
async function outfitPixels(doc, texInfo) {
  const t = doc.json.textures[texInfo.index], i = doc.json.images[t.source];
  return sharp(doc.views[i.bufferView]).ensureAlpha().raw().toBuffer();
}

test('GLB bake isolates authored hair swatch from shared meshes and keeps shading, alpha and sampler', async () => {
  const {image,bytes} = await outfitExportFixture(), before = await readGLB(bytes), original = sha(bytes);
  const {bytes: out, notes} = await bakeLook(bytes, cleanLookDoc({outfit:{layers:{hair:'photo'},colors:{hair:'#8c2f1c'}}}));
  const after = await readGLB(out), src = outfitMaterial(before,1), recolored = outfitMaterial(after,1), pbr = recolored.pbrMetallicRoughness;
  assert.deepEqual(notes, []);
  assert.deepEqual(pbr.baseColorFactor, [...hexToLinear('#8c2f1c').map(x => x / hexToLinear('#bcbcbc')[0]), .75]);
  assert.deepEqual(outfitMaterial(after,2), src);
  assert.deepEqual(outfitMaterial(after,3), src);
  assert.equal(pbr.roughnessFactor, src.pbrMetallicRoughness.roughnessFactor);
  assert.equal(recolored.alphaMode, src.alphaMode);
  assert.equal(after.json.textures[pbr.baseColorTexture.index].sampler, 0);
  const color = await outfitPixels(after, pbr.baseColorTexture);
  assert.deepEqual(await outfitPixels(after, src.pbrMetallicRoughness.baseColorTexture), image);
  assert.notEqual(pbr.baseColorTexture.index, 0);
  for (let i = 0; i < image.length; i += 4) {
    assert.equal(color[i], color[i + 1]); assert.equal(color[i + 1], color[i + 2]); assert.equal(color[i + 3], image[i + 3]);
  }
  assert.ok(color[0] < color[4] && color[4] < color[8], 'map keeps luminance differences');
  assert.deepEqual(after.json.accessors, before.json.accessors);
  assert.equal(sha(bytes), original);
});

test('bright swatches stay in valid glTF factor range; unsupported wardrobe choice never tints fallback', async () => {
  const {bytes} = await outfitExportFixture(), before = await readGLB(bytes);
  const {bytes: out, notes} = await bakeLook(bytes, cleanLookDoc({outfit:{layers:{hair:'photo',top:'remote_tank'},colors:{hair:'#ffeddd',top:'#ff0000'}}}));
  const after = await readGLB(out), pbr = outfitMaterial(after,1).pbrMetallicRoughness;
  assert.deepEqual(pbr.baseColorFactor,[1,1,1,.75]);
  const color = await outfitPixels(after,pbr.baseColorTexture);
  assert.ok(color[0] > color[1] && color[1] > color[2], 'linear gain is encoded in the image without illegal glTF factors');
  assert.deepEqual(outfitMaterial(before,2), outfitMaterial(after,2));
  assert.match(notes.join(' '), /top: selected Closet option is not embedded/);
});
