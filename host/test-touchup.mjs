// Touch up (Fix skin, Smooth, Fill hole) and Say (ElevenLabs voice): store, browser tools on a test mesh, the voice
// endpoint against a fake ElevenLabs, and the Cohen asset touch-ups (hands, eye sockets, neck). Edgar 2026-11-30.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile, mkdtemp } from 'node:fs/promises';
import { readFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

process.env.MF_TOUCHUP_DIR = await mkdtemp(join(tmpdir(), 'mf-tu-'));
process.env.MF_SAY_DIR = await mkdtemp(join(tmpdir(), 'mf-say-'));
const { handleTouchup, cleanEdits } = await import('./touchup.mjs');
const { handleSay, MAX_CHARS } = await import('./say.mjs');
const ROOT = new URL('./public/', import.meta.url).pathname.replace(/\/$/, '');
const LIB = JSON.parse(await readFile(join(ROOT, 'models/library.json'), 'utf8')).models;
const COHEN = LIB.find(m => m.id === 'cohen_talk_v1');

function call(handler, method, path, body, extra = {}) {
  const url = new URL('http://x' + path); let code = 0, out = null, headers = {};
  const req = (async function* () { if (body) yield Buffer.from(JSON.stringify(body)); })(); req.method = method; req.headers = { 'content-type': 'application/json' };
  const json = (r, c, o) => { code = c; out = o; }, send = (r, c, b, h) => { code = c; out = b; headers = h; };
  return handler(req, {}, url, { json, send, root: ROOT, ...extra }).then(() => ({ code, out, headers }));
}

test('touch-up store: new versions, original kept, restore, bad edits refused', async () => {
  const T = (m, p, b) => call(handleTouchup, m, p, b), q = '?source=library&modelId=cohen_talk_v1';
  let r = await T('GET', '/api/touchup' + q); assert.equal(r.code, 200); assert.equal(r.out.current, 0); assert.equal(r.out.edits, null);
  const edits = { pieces: [{ key: 'hands__base#14076', count: 14076, ci: [1, 2], c: [0.1, 0.05, 0.04, 0.1, 0.05, 0.04], mi: [3], m: [0, 0.001, 0], fill: [4, 5, 6] }] };
  r = await T('POST', '/api/touchup', { source: 'library', modelId: 'cohen_talk_v1', sourceSha256: 'old', edits }); assert.equal(r.code, 409);
  r = await T('POST', '/api/touchup', { source: 'library', modelId: 'cohen_talk_v1', sourceSha256: COHEN.sha256, edits: { pieces: [] } }); assert.equal(r.code, 400);
  r = await T('POST', '/api/touchup', { source: 'library', modelId: 'cohen_talk_v1', sourceSha256: COHEN.sha256, edits, note: 'Hands' }); assert.equal(r.code, 201); assert.equal(r.out.current, 1);
  r = await T('POST', '/api/touchup', { source: 'library', modelId: 'cohen_talk_v1', sourceSha256: COHEN.sha256, edits }); assert.equal(r.out.current, 2);
  r = await T('GET', '/api/touchup' + q); assert.equal(r.out.versions.length, 2); assert.deepEqual(r.out.edits.pieces[0].fill, [4, 5, 6]); assert.equal(r.out.versions[0].note, 'Hands');
  r = await T('POST', '/api/touchup/restore', { source: 'library', modelId: 'cohen_talk_v1', version: 0 }); assert.equal(r.out.current, 0); assert.equal(r.out.edits, null);
  r = await T('GET', '/api/touchup' + q); assert.equal(r.out.versions.length, 2, 'earlier versions are kept');
  assert.throws(() => cleanEdits({ pieces: [{ key: 'x', count: 3, mi: [0], m: [0.5, 0, 0] }] }), /5 cm/);
  assert.throws(() => cleanEdits({ pieces: [{ key: 'x', count: 3, ci: [7], c: [0, 0, 0] }] }));
  assert.throws(() => cleanEdits({ pieces: [{ key: 'x', count: 3, fill: [0, 1] }] }));
  r = await T('GET', '/api/touchup?source=library&modelId=nope'); assert.equal(r.code, 404);
});

test('touch-up tools on a test mesh: pick and fix skin, smooth, fill a hole, save and put back', async () => {
  const THREE = await import('./public/vendor/three/build/three.module.js');
  globalThis.window ??= { addEventListener() { } };
  const el = { hidden: true, innerHTML: '', querySelector: () => ({ value: '' }), querySelectorAll: () => [] };
  const canvas = { addEventListener() { }, getBoundingClientRect: () => ({ left: 0, top: 0, width: 100, height: 100 }), style: {}, setPointerCapture() { } };
  const { createTouchup } = await import('./public/mf-touchup.js');
  const make = () => {   // a 1 m plane, 20 x 20 cells, with a 2 x 2 hole in the middle and a bump
    const g = new THREE.PlaneGeometry(1, 1, 20, 20), ix = g.index.array, keep = [];
    for (let f = 0; f < ix.length; f += 6) { const c = f / 6, x = c % 20, y = c / 20 | 0; if (!(x >= 9 && x <= 10 && y >= 9 && y <= 10)) keep.push(...ix.slice(f, f + 6)); }
    g.setIndex(keep); const p = g.attributes.position; for (let i = 0; i < p.count; i++) if (Math.hypot(p.getX(i) - 0.25, p.getY(i) - 0.25) < 0.03) p.setZ(i, 0.04);
    const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: new THREE.Color(0.8, 0.2, 0.2), side: THREE.DoubleSide })); m.name = 'skin'; const root = new THREE.Group(); root.add(m); root.updateMatrixWorld(true); return { root, m };
  };
  const cam = new THREE.PerspectiveCamera(40, 1, 0.01, 10); cam.position.set(0, 0, 2); cam.lookAt(0, 0, 0); cam.updateMatrixWorld(true);
  const at = (x, y) => { const v = new THREE.Vector3(x, y, 0).project(cam); return { clientX: (v.x + 1) * 50, clientY: (1 - v.y) * 50 }; };
  const A = make(), tu = createTouchup({ THREE, el, camera: cam, canvas, controls: { enabled: true } });
  await tu.attach(A.root, null); tu.setSize(10);
  const tri0 = A.m.geometry.index.count;
  tu.setTool('fill'); tu._act(at(0.07, 0.01), true); assert.equal(A.m.geometry.index.count, tri0 + 2 * 3 * 6, 'the 8-point hole is closed with 6 triangles, both sides');
  tu.setTool('fill'); tu.setTool('pick'); tu._act(at(-0.3, -0.3), true); assert.ok(Math.abs(tu.picked.r - 0.8) < 1e-6); assert.equal(tu.tool, 'paint');
  tu.pickColour(new THREE.Color(0.4, 0.3, 0.2)); tu._act(at(-0.3, 0.3), true); tu._act(at(-0.3, 0.3), false);
  const col = A.m.geometry.attributes.color; assert.ok(col, 'the piece got point colours'); assert.ok(A.m.material.vertexColors);
  let n = 0; for (let i = 0; i < col.count; i++) if (col.getX(i) < 0.9 && col.getY(i) > 1.1) n++; assert.ok(n > 0, 'some points moved toward the picked colour');
  tu.setTool('smooth'); const z0 = Math.max(...Array.from({ length: A.m.geometry.attributes.position.count }, (_, i) => A.m.geometry.attributes.position.getZ(i)));
  for (let k = 0; k < 4; k++) tu._act(at(0.25, 0.25), k === 0);
  const z1 = Math.max(...Array.from({ length: A.m.geometry.attributes.position.count }, (_, i) => A.m.geometry.attributes.position.getZ(i))); assert.ok(z1 < z0 * 0.9, `the bump is lower (${z0} -> ${z1})`);
  const e = cleanEdits(tu.edits()); assert.equal(e.pieces.length, 1); assert.ok(e.pieces[0].ci.length && e.pieces[0].mi.length && e.pieces[0].fill.length === 36);
  const B = make(), tu2 = createTouchup({ THREE, el, camera: cam, canvas, controls: {} }); await tu2.attach(B.root, null); tu2.apply(e);
  assert.equal(B.m.geometry.index.count, A.m.geometry.index.count, 'a saved fill goes back on');
  const pa = A.m.geometry.attributes.position.array, pb = B.m.geometry.attributes.position.array; let d = 0; for (let i = 0; i < pa.length; i++) d = Math.max(d, Math.abs(pa[i] - pb[i])); assert.ok(d < 1e-4);
});

test('say: ElevenLabs behind the server, short lines, cached, key never in the reply', async () => {
  const S = (b, f) => call(handleSay, b ? 'POST' : 'GET', b ? '/api/say' : '/api/say/status', b, f ? { fetchImpl: f } : {});
  delete process.env.ELEVENLABS_API_KEY; delete process.env.MF_VOICE_ENGINE_URL;
  let r = await S(null); assert.equal(r.out.ready, false);
  r = await S({ text: 'Hi' }); assert.equal(r.code, 503); assert.match(r.out.error, /ELEVENLABS_API_KEY/);
  process.env.ELEVENLABS_API_KEY = 'test-key-not-real';
  r = await S(null); assert.equal(r.out.ready, true); assert.equal(r.out.voice, 'Liam'); assert.ok(!JSON.stringify(r.out).includes('test-key'));
  r = await S({ text: 'x'.repeat(MAX_CHARS + 1) }); assert.equal(r.code, 400);
  r = await S({ text: '   ' }); assert.equal(r.code, 400);
  let calls = 0, seen = null;
  const fake = async (u, o) => { calls++; seen = { u, o }; return new Response(Buffer.from('ID3fakeaudio'), { status: 200, headers: { 'Content-Type': 'audio/mpeg' } }); };
  r = await S({ text: "Hi, I'm Cohen." }, fake); assert.equal(r.code, 200); assert.equal(r.headers['Content-Type'], 'audio/mpeg'); assert.equal(calls, 1);
  assert.match(seen.u, /text-to-speech\/TX3LPaxmHKxFdv7VOQHJ/); assert.equal(seen.o.headers['xi-api-key'], 'test-key-not-real'); assert.equal(JSON.parse(seen.o.body).model_id, 'eleven_flash_v2_5');
  r = await S({ text: "Hi,  I'm Cohen. " }, fake); assert.equal(r.code, 200); assert.equal(calls, 1, 'the same line is served from the cache'); assert.equal(r.headers['X-MF-Cached'], '1');
  r = await S({ text: 'Another line' }, async () => new Response(JSON.stringify({ detail: { status: 'invalid_api_key' } }), { status: 401 }));
  assert.equal(r.code, 502); assert.match(r.out.error, /did not accept the API key/); assert.ok(!JSON.stringify(r.out).includes('test-key'));
  delete process.env.ELEVENLABS_API_KEY;
});

test('touch-up never locks the camera: taps on the model only while a tool is on and the panel is open (Edgar 2026-11-30)', async () => {
  const THREE = await import('./public/vendor/three/build/three.module.js');
  globalThis.window ??= { addEventListener() { } };
  const L = {}; const canvas = { addEventListener(k, f, o) { (L[k] ??= []).push([f, o]); }, getBoundingClientRect: () => ({ left: 0, top: 0, width: 100, height: 100 }), style: { touchAction: 'none' }, setPointerCapture() { } };
  let open = true; const el = { innerHTML: '', querySelector: () => ({ value: '' }), querySelectorAll: () => [], get hidden() { return !open; }, set hidden(v) { }, get offsetParent() { return open ? {} : null; }, getClientRects: () => (open ? [1] : []) };
  const controls = { enabled: true };
  const { createTouchup } = await import('./public/mf-touchup.js');
  const tu = createTouchup({ THREE, el, camera: new THREE.PerspectiveCamera(), canvas, controls });
  await tu.attach(new THREE.Group(), null);
  const down = (id = 1) => { let used = false; const ev = { pointerId: id, clientX: 50, clientY: 50, preventDefault() { used = true; }, stopImmediatePropagation() { used = true; } }; for (const [f, o] of L.pointerdown) if (o?.capture) f(ev); return used; };
  assert.equal(down(), false, 'no tool: the finger turns the camera');
  tu.setTool('smooth'); assert.equal(controls.enabled, true, 'the camera is never switched off'); assert.equal(controls.enableRotate, false, 'only its one-finger turn pauses while a tool is on'); assert.equal(controls.mfToolBusy, true);
  assert.equal(down(), true, 'tool on and panel open: the tap goes to the tool');
  assert.equal(down(2), false, 'a second finger goes to the camera (turn, zoom, move)'); assert.equal(tu.tool, 'smooth', 'and the tool stays on for the next one-finger stroke');
  open = false; assert.equal(down(), false, 'panel closed: the finger turns the camera again'); assert.equal(tu.tool, null, 'and the tool let go'); assert.equal(controls.enableRotate, true, 'one finger turns again');
  open = true; tu.setTool('paint'); assert.equal(down(), true); tu.setTool('paint'); assert.equal(down(), false, 'tapping the tool again lets go');
  assert.equal(canvas.style.touchAction, 'none', 'the viewer keeps its touch setting (no page scroll or zoom instead of the model)');
  assert.equal(controls.enabled, true); assert.equal(controls.enableRotate, true); assert.equal(controls.mfToolBusy, false);
  const c2 = { enabled: true, enableRotate: false }, tu2 = createTouchup({ THREE, el, camera: new THREE.PerspectiveCamera(), canvas, controls: c2 }); await tu2.attach(new THREE.Group(), null);
  tu2.setTool('fill'); tu2.setTool('fill'); assert.equal(c2.enableRotate, false, 'a phone view (trackball, orbit turn off) keeps its setting');
  const mob = readFileSync('public/mf-mobile.js', 'utf8'); assert.ok(mob.includes('ctl.mfToolBusy'), 'the phone one-finger turn also pauses only for a tool');
});

test('Cohen touch-ups in the asset: hands match his face, eye sockets closed, smooth neck, under the full-detail limit', async () => {
  const b = await readFile(join(ROOT, 'models', COHEN.glb)), J = JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString('utf8'));
  const node = n => J.nodes.find(x => x.name === n), used = new Set(); const walk = i => { used.add(i); for (const c of J.nodes[i].children || []) walk(c); }; for (const r of J.scenes[0].nodes) walk(r);
  const hands = J.meshes[node('hands__base').mesh].primitives[0]; assert.ok(J.materials[hands.material].extensions?.KHR_materials_unlit, 'hands are shaded like his face');
  const head = J.meshes[node('head__v7_ears13_talk').mesh]; assert.equal(head.primitives.length, 2); assert.equal(head.primitives[1].targets.length, head.primitives[0].targets.length, 'the sockets follow blink and talk');
  for (const n of ['top__neckskin', 'body__base__neck', 'body__base_1__neck']) assert.ok(!used.has(J.nodes.indexOf(node(n))), n + ' is out of the scene');
  assert.ok(used.has(J.nodes.indexOf(node('body__neck_smooth'))));
  let tris = 0; for (const i of used) { const m = J.nodes[i].mesh; if (m != null) for (const p of J.meshes[m].primitives) tris += J.accessors[p.indices].count / 3; }
  assert.ok(tris < 500000, `${tris} triangles`);
  assert.match(COHEN.summary, /Touch-ups/);
  // Edgar 2026-11-30 9:37: smooth leg skin, and the under-body thighs in the same skin (no pale patches below the shorts)
  const legs = J.meshes[node('body__base').mesh].primitives[0], lm = J.materials[legs.material];
  assert.equal(lm.name, 'leg_skin_smooth'); assert.ok(lm.doubleSided && lm.extensions?.KHR_materials_unlit && legs.attributes.COLOR_0 != null && legs.attributes.TEXCOORD_0 == null, 'legs: smooth point colour, seen from both sides');
  assert.equal(J.meshes[node('body__base_1').mesh].primitives.at(-1).material, legs.material, 'under-body thighs wear the leg skin');
  assert.match(COHEN.summary, /right shoulder/);
});

test('Smooth evens out blotchy skin colour, not only lumps (Edgar 2026-11-30: the skin on his legs)', async () => {
  const THREE = await import('./public/vendor/three/build/three.module.js');
  globalThis.window ??= { addEventListener() { } };
  const el = { hidden: true, innerHTML: '', querySelector: () => ({ value: '' }), querySelectorAll: () => [] };
  const canvas = { addEventListener() { }, getBoundingClientRect: () => ({ left: 0, top: 0, width: 100, height: 100 }), style: {}, setPointerCapture() { } };
  const { createTouchup } = await import('./public/mf-touchup.js');
  const g = new THREE.PlaneGeometry(1, 1, 20, 20), n = g.attributes.position.count, c = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { const v = (i * 7919) % 13 < 4 ? 0.4 : 1; c.set([v, v, v], i * 3); }   // blotches
  g.setAttribute('color', new THREE.BufferAttribute(c, 3));
  const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true })); const root = new THREE.Group(); root.add(m); root.updateMatrixWorld(true);
  const cam = new THREE.PerspectiveCamera(40, 1, 0.01, 10); cam.position.set(0, 0, 2); cam.lookAt(0, 0, 0); cam.updateMatrixWorld(true);
  const tu = createTouchup({ THREE, el, camera: cam, canvas, controls: { enabled: true } }); await tu.attach(root, null); tu.setSize(30);
  const spread = () => { const a = m.geometry.attributes.color.array; let lo = 9, hi = 0; for (let i = 0; i < n; i++) { const x = m.geometry.attributes.position.getX(i), y = m.geometry.attributes.position.getY(i); if (Math.hypot(x, y) < 0.08) { lo = Math.min(lo, a[i * 3]); hi = Math.max(hi, a[i * 3]); } } return hi - lo; };
  const s0 = spread(); tu.setTool('smooth'); for (let k = 0; k < 4; k++) tu._act({ clientX: 50, clientY: 50 }, k === 0);
  const s1 = spread(); assert.ok(s1 < s0 * 0.6, `colour spread under the brush ${s0.toFixed(2)} -> ${s1.toFixed(2)}`);
  assert.ok(tu.edits().pieces[0].ci?.length, 'the evened colour is saved with the version');
});
