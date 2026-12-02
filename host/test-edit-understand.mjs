// Offline test of everyday words in Edit with instructions (node test-edit-understand.mjs): the "add detail" edit,
// Claude rewriting a request into commands (fake API on localhost; the key never leaves the process), the fallback to the
// word reader, and a rebuild of a photo-built model going back to the GPU queue. No network, no GPU.
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync, readdirSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import assert from 'node:assert/strict';
import http from 'node:http';
const gen = mkdtempSync(join(tmpdir(), 'mf-eu-')); process.env.MF_GEN_DIR = gen;
const { readGLB, writeGLB, OPS, checks } = await import('./edit-engine.mjs');
const { runEdit, plan } = await import('./edit-plan.mjs');
const { understandEdit } = await import('./edit-understand.mjs');
const { rebuildFrom } = await import('./builds.mjs');

// a two-part model: a coloured, textured box ("cactus__lod0__plant") and its game version ("cactus__lod1__plant")
function box(cx) {
  const P = [], C = [], U = [], I = [];
  const f = (o, a, b) => { const n = P.length / 3; for (const [s, t] of [[0, 0], [1, 0], [1, 1], [0, 1]]) { P.push(cx + o[0] + a[0] * s + b[0] * t, o[1] + a[1] * s + b[1] * t, o[2] + a[2] * s + b[2] * t); C.push(0.3, 0.6, 0.2); U.push(s, t); } I.push(n, n + 1, n + 2, n, n + 2, n + 3); };
  f([0, 0, 1], [1, 0, 0], [0, 1, 0]); f([1, 0, 0], [-1, 0, 0], [0, 1, 0]); f([0, 0, 0], [0, 0, 1], [0, 1, 0]); f([1, 0, 1], [0, 0, -1], [0, 1, 0]); f([0, 1, 1], [1, 0, 0], [0, 0, -1]); f([0, 0, 0], [1, 0, 0], [0, 0, 1]);
  return { P, C, U, I };
}
function glbOf(meshes) {
  const json = { asset: { version: '2.0' }, scene: 0, scenes: [{ nodes: meshes.map((_, i) => i) }], nodes: [], meshes: [], accessors: [], bufferViews: [], buffers: [] }, bins = []; let off = 0;
  const add = (arr, T, type, comp, target) => { const b = Buffer.from(new T(arr).buffer); json.bufferViews.push({ buffer: 0, byteOffset: off, byteLength: b.length, target }); bins.push(b); off += b.length;
    const n = { VEC3: 3, VEC2: 2, SCALAR: 1 }[type], acc = { bufferView: json.bufferViews.length - 1, componentType: comp, count: arr.length / n, type };
    if (type === 'VEC3' && comp === 5126 && target === 34962) { acc.min = [0, 1, 2].map(c => Math.min(...arr.filter((_, i) => i % 3 === c))); acc.max = [0, 1, 2].map(c => Math.max(...arr.filter((_, i) => i % 3 === c))); }
    json.accessors.push(acc); return json.accessors.length - 1; };
  meshes.forEach(([name, m], i) => { json.nodes.push({ name, mesh: i }); json.meshes.push({ name, primitives: [{ attributes: { POSITION: add(m.P, Float32Array, 'VEC3', 5126, 34962), COLOR_0: add(m.C, Float32Array, 'VEC3', 5126, 34962), TEXCOORD_0: add(m.U, Float32Array, 'VEC2', 5126, 34962) }, indices: add(m.I, Uint32Array, 'SCALAR', 5125, 34963) }] }); });
  const bin = Buffer.concat(bins); json.buffers[0] = { byteLength: bin.length };
  let js = Buffer.from(JSON.stringify(json)); js = Buffer.concat([js, Buffer.alloc((4 - js.length % 4) % 4, 0x20)]);
  const h = Buffer.alloc(20); h.write('glTF'); h.writeUInt32LE(2, 4); h.writeUInt32LE(28 + js.length + bin.length, 8); h.writeUInt32LE(js.length, 12); h.write('JSON', 16);
  const bh = Buffer.alloc(8); bh.writeUInt32LE(bin.length); bh.write('BIN\0', 4);
  return Buffer.concat([h, js, bh, bin]);
}
const SRC = glbOf([['cactus__lod0__plant', box(0)], ['cactus__lod1__plant', box(3)]]);

// 1. the detail edit: 4x triangles, every attribute at the new count, corners where they were, model still readable
{
  const doc = await readGLB(SRC), ctx = { doc, protect: new Set() }, p0 = doc.parts[0];
  const corners = Array.from(p0.prims[0].pos);
  const msg = OPS.detail(ctx, { parts: [p0] });
  assert.match(msg, /12 → 48 triangles/);
  assert.deepEqual(Array.from(p0.prims[0].pos.slice(0, corners.length)), corners, 'original points stay put');
  assert.ok(checks(doc).every(c => c.pass !== false), JSON.stringify(checks(doc)));
  const out = await readGLB(writeGLB(doc)), j = out.json, prim = j.meshes[0].primitives[0], n = j.accessors[prim.attributes.POSITION].count;
  assert.equal(j.accessors[prim.indices].count, 48 * 3);
  for (const a of ['COLOR_0', 'TEXCOORD_0']) assert.equal(j.accessors[prim.attributes[a]].count, n, a + ' count');
  assert.equal(out.parts[1].prims[0].idx.length, 36, 'the game version is untouched');
  // a box has only sharp edges: new points sit on the flat faces, so the outline is unchanged
  const b = out.parts[0].prims[0].pos; assert.ok(b.every((v, i) => v >= -1e-6 && v <= 1 + 1e-6));
  assert.throws(() => OPS.detail({ doc, protect: new Set() }, { parts: [doc.parts[1]], maxTris: 50 }), /more than the 50/);
  console.log('ok detail edit: finer mesh, colours and texture carried, sharp edges kept, size cap');
}

// 2. the word reader: "more detail" on the whole model goes to the detail versions only
{
  const doc = await readGLB(SRC);
  for (const t of ['The cacti need more detail', 'it looks low-poly', 'add a lot more detail']) {
    const { steps, skipped } = plan(t, doc); assert.equal(skipped.length, 0, t); assert.deepEqual(steps.map(s => s.op), ['detail'], t);
  }
  const r = await runEdit(SRC, 'The cacti need more detail');
  assert.ok(r.changed); assert.deepEqual(r.changedParts, ['cactus__lod0__plant']); assert.match(r.done[0].result, /12 → 48/);
  console.log('ok "the cacti need more detail" adds detail to the detail versions, game versions stay light');
}

// 3. Claude rewriting the words (stubbed): used when it does more than the word reader, rebuild noted
{
  let asked = null;
  const stub = (out) => async a => { asked = a; return out; };
  let r = await runEdit(SRC, 'it looks like a toy', { understand: stub({ by: 'Claude', understood: 'Make the cactus look real', commands: ['add more detail to cactus__lod0__plant', 'make cactus__lod0__plant matte'], rebuild: null }) });
  assert.ok(asked && asked.doc.parts.length === 2, 'Claude gets the part list'); assert.ok(r.changed); assert.equal(r.interpreted.used, true); assert.ok(r.done.some(d => d.step.startsWith('Add detail')));
  r = await runEdit(SRC, 'give the cacti spines and flowers', { understand: stub({ by: 'Claude', understood: 'Add spines and flowers', commands: ['add more detail to cactus__lod0__plant'], rebuild: 'Add spine clusters along each rib and a few flowers on top.' }) });
  const nd = r.notDone.find(d => d.rebuild); assert.ok(nd && nd.builder); assert.match(nd.reason, /spine clusters/); assert.equal(nd.text, 'give the cacti spines and flowers');
  // the word reader already did everything: Claude is not asked
  asked = null; await runEdit(SRC, 'remove cactus__lod1__plant', { understand: stub(null) }); assert.equal(asked, null);
  // Claude unavailable: the word reader's answer stands
  r = await runEdit(SRC, 'it looks like a toy', { understand: async () => null }); assert.equal(r.changed, false); assert.ok(!r.interpreted);
  console.log('ok Claude rewrites everyday words into commands, notes rebuilds, and is only asked when needed');
}

// 4. the real call, against a fake API: structured output, part list in the prompt, key only in the auth header
{
  const seen = [];
  const fake = http.createServer(async (req, res) => { let b = ''; for await (const c of req) b += c; seen.push({ h: req.headers, body: JSON.parse(b) });
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ id: 'msg_1', type: 'message', role: 'assistant', model: 'claude-opus-5-5', stop_reason: 'end_turn', usage: { input_tokens: 1, output_tokens: 1 },
      content: [{ type: 'text', text: JSON.stringify({ understood: 'More detail on every cactus', commands: ['add more detail to cactus__lod0__plant'], rebuild_needed: false, rebuild_brief: '' }) }] })); });
  await new Promise(r => fake.listen(0, '127.0.0.1', r));
  process.env.ANTHROPIC_API_KEY = 'test-key'; process.env.ANTHROPIC_BASE_URL = `http://127.0.0.1:${fake.address().port}`;
  const doc = await readGLB(SRC), logs = [], log = console.log; console.log = (...a) => { logs.push(a.join(' ')); };
  let u; try { u = await understandEdit({ text: 'The cacti need more detail', doc, title: 'Scenery kit: cacti' }); } finally { console.log = log; }
  assert.equal(u.by, 'Claude'); assert.deepEqual(u.commands, ['add more detail to cactus__lod0__plant']); assert.equal(u.rebuild, null);
  const call = seen[0].body; assert.equal(call.model, 'claude-opus-5-5'); assert.equal(call.output_config.format.type, 'json_schema');
  assert.match(call.messages[0].content, /cactus__lod0__plant: 1\.00 x 1\.00 x 1\.00 m, 12 triangles/); assert.ok(!JSON.stringify(call).includes('test-key'));
  assert.ok(seen[0].h['x-api-key'] === 'test-key' || String(seen[0].h.authorization).endsWith('test-key'));
  fake.close(); process.env.ANTHROPIC_BASE_URL = 'http://127.0.0.1:9';
  const logs2 = []; console.log = (...a) => { logs2.push(a.join(' ')); };
  try { assert.equal(await understandEdit({ text: 'x', doc }), null); } finally { console.log = log; }
  assert.ok(logs2.every(l => !l.includes('test-key')), 'the key is never logged');
  delete process.env.ANTHROPIC_API_KEY; delete process.env.ANTHROPIC_BASE_URL;
  assert.equal(await understandEdit({ text: 'x', doc }), null, 'no key: no call');
  console.log('ok Claude call: part list in, commands out, key never logged; falls back without a key');
}

// 5. a rebuild of a photo-built model goes back to the GPU queue with the same photos
{
  const old = '20261128T000000Z-abcdef', d = join(gen, old); mkdirSync(d, { recursive: true });
  writeFileSync(join(d, 'job.json'), JSON.stringify({ id: old, route: 'gpu', name: 'Buffalo', kind: 'creature', status: 'succeeded', size: { length_m: 3 } }));
  writeFileSync(join(d, 'input_0.jpg'), Buffer.from([0xff, 0xd8, 0xff])); writeFileSync(join(d, 'input_1.png'), Buffer.from([0x89, 0x50]));
  const log = console.log; console.log = () => {};
  let j; try { j = await rebuildFrom(old, { instruction: 'the horns need more detail', brief: 'Sharper horns.' }); } finally { console.log = log; }
  assert.equal(j.status, 'queued'); assert.equal(j.name, 'Buffalo (rebuilt)');
  const saved = JSON.parse(readFileSync(join(gen, j.id, 'job.json'), 'utf8'));
  assert.equal(saved.rebuild_of, old); assert.equal(saved.faces, 300000); assert.equal(saved.route, 'gpu'); assert.deepEqual(readdirSync(join(gen, j.id)).filter(n => n.startsWith('input_')).sort(), ['input_0.jpg', 'input_1.png']);
  assert.equal(await rebuildFrom('nope', {}), null);
  console.log('ok rebuild of a photo-built model queued with its photos');
}
// 6. stray pieces on a one-piece model (the buffalo's strand by the horn): found, the chosen one removed, never the whole model
{
  const { strayCandidates } = await import('./edit-engine.mjs');
  const slab = (o, sz) => { const m = box(0); for (let i = 0; i < m.P.length; i += 3) for (let c = 0; c < 3; c++) m.P[i + c] = o[c] + m.P[i + c] * sz[c]; return m; };
  const join_ = (...ms) => { const out = { P: [], C: [], U: [], I: [] }; for (const m of ms) { const n = out.P.length / 3; out.P.push(...m.P); out.C.push(...m.C); out.U.push(...m.U); out.I.push(...m.I.map(i => i + n)); } return out; };
  const body = slab([0, 0, 0], [1, 1, 1]), fin = slab([0.3, 1.1, 0.4], [0.3, 0.3, 0.004]), crumb = slab([-0.4, 0.2, 0.2], [0.04, 0.04, 0.04]);
  const ONE = glbOf([['scan_mesh.ply', join_(body, fin, crumb)]]), PLAIN = glbOf([['scan_mesh.ply', body]]);
  const doc = await readGLB(ONE), c = strayCandidates(doc);
  assert.deepEqual(c.map(x => x.kind).sort(), ['loose piece', 'thin sheet']);
  const sheet = c.find(x => x.kind === 'thin sheet'); assert.ok(Math.abs(sheet.center[1] - 1.25) < 0.05, 'the sheet is found where it is'); assert.match(sheet.label, /^piece \d: thin sheet, about \d+ cm²/);
  // by number
  let r = await runEdit(ONE, `remove piece ${sheet.id}`);
  assert.ok(r.changed, JSON.stringify(r.notDone)); assert.match(r.done[0].result, /thin sheet/); assert.ok(r.checks.every(k => k.pass !== false), JSON.stringify(r.checks));
  let out = await readGLB(r.bytes); assert.ok(out.parts[0].prims[0].idx.length / 3 < 36, 'the sheet went'); assert.ok(out.parts[0].prims[0].idx.length / 3 >= 24, 'the body stayed');
  // circled on a snapshot: the piece nearest the circled point
  r = await runEdit(ONE, 'remove this', { focus: { hits: [{ name: 'scan_mesh.ply', node: 0, local: [-0.38, 0.22, 0.22] }] } });
  assert.ok(r.changed); assert.match(r.done[0].result, /loose piece/);
  // pictures only: the vision model sees the pictures and the list, and names the piece
  let asked = null;
  r = await runEdit(ONE, 'remove this', { pictures: [{ mime: 'image/jpeg', data: 'AAAA' }], understand: async a => { asked = a; return { by: 'Claude', understood: 'Take off the thin flap on top', commands: [`remove piece ${sheet.id}`], rebuild: null }; } });
  assert.equal(asked.pictures.length, 1); assert.equal(asked.pieces.length, 2); assert.ok(r.interpreted.used); assert.match(r.done[0].result, /thin sheet/);
  // two pieces and no way to tell: nothing removed, the list is shown
  r = await runEdit(ONE, 'remove this', { understand: async () => null });
  assert.equal(r.changed, false); assert.match(r.notDone[0].reason, /found 2 stray pieces.*piece 1/);
  // the guard: the only part of a model is never deleted, and "remove this" on a clean model removes nothing
  r = await runEdit(PLAIN, 'remove scan_mesh.ply'); assert.equal(r.changed, false); assert.match(r.notDone[0].reason, /delete the whole model/);
  r = await runEdit(PLAIN, 'remove the stray bit'); assert.equal(r.changed, false); assert.match(r.notDone[0].reason, /no stray pieces/);
  // the share guard: a "piece" may not take more than 15% of the part
  const { plan: plan_ } = await import('./edit-plan.mjs'); assert.equal(plan_('remove this', doc).steps[0].op, 'pieces');
  console.log('ok stray pieces: found, removed by number, by circled point or by the picture reader; whole model never deleted');
}

// 7. picture reader fallbacks: Gemini when Claude is not set, OpenAI when Gemini fails; each key only in its own header
{
  const seen = [];
  const srv = http.createServer(async (req, res) => { let b = ''; for await (const c of req) b += c; seen.push({ url: req.url, h: req.headers, body: JSON.parse(b) });
    if (req.url.includes(':generateContent')) {
      if (srv.geminiDown) { res.writeHead(500); return res.end('{}'); }
      res.writeHead(200, { 'Content-Type': 'application/json' }); return res.end(JSON.stringify({ candidates: [{ content: { parts: [{ text: JSON.stringify({ understood: 'Remove the flap', commands: ['remove piece 1'], rebuild_needed: false, rebuild_brief: '' }) }] } }] })); }
    res.writeHead(200, { 'Content-Type': 'application/json' }); res.end(JSON.stringify({ choices: [{ message: { content: JSON.stringify({ understood: 'Remove the flap', commands: ['remove piece 2'], rebuild_needed: false, rebuild_brief: '' }) } }] })); });
  await new Promise(r => srv.listen(0, '127.0.0.1', r)); const base = `http://127.0.0.1:${srv.address().port}`;
  Object.assign(process.env, { GEMINI_API_KEY: 'gem-key', OPENAI_API_KEY: 'oai-key', MF_GEMINI_BASE_URL: base, MF_OPENAI_BASE_URL: base }); delete process.env.ANTHROPIC_API_KEY;
  const doc = await readGLB(SRC), pics = [{ mime: 'image/png', data: 'iVBORw0KGgo=' }], logs = [], log = console.log; console.log = (...a) => logs.push(a.join(' '));
  let u, u2; try {
    u = await understandEdit({ text: 'remove this', doc, pictures: pics, pieces: ['piece 1: thin sheet, about 40 cm²'] });
    srv.geminiDown = true; u2 = await understandEdit({ text: 'remove this', doc, pictures: pics, pieces: ['piece 1: thin sheet', 'piece 2: loose piece'] });
  } finally { console.log = log; }
  assert.equal(u.by, 'Gemini'); assert.deepEqual(u.commands, ['remove piece 1']); assert.equal(u2.by, 'OpenAI'); assert.deepEqual(u2.commands, ['remove piece 2']);
  const g = seen[0], o = seen.at(-1);
  assert.equal(g.h['x-goog-api-key'], 'gem-key'); assert.equal(g.body.contents[0].parts[0].inline_data.data, pics[0].data); assert.match(g.body.contents[0].parts.at(-1).text, /piece 1: thin sheet/);
  assert.equal(o.h.authorization, 'Bearer oai-key'); assert.equal(o.body.messages[1].content[0].image_url.url, 'data:image/png;base64,' + pics[0].data);
  for (const q of seen) { const b = JSON.stringify(q.body); assert.ok(!b.includes('gem-key') && !b.includes('oai-key'), 'keys only in headers'); }
  assert.ok(logs.every(l => !l.includes('gem-key') && !l.includes('oai-key')), 'keys never logged');
  srv.close(); for (const k of ['GEMINI_API_KEY', 'OPENAI_API_KEY', 'MF_GEMINI_BASE_URL', 'MF_OPENAI_BASE_URL']) delete process.env[k];
  assert.equal(await understandEdit({ text: 'x', doc }), null, 'no keys: no call');
  console.log('ok picture reader: Claude, then Gemini, then OpenAI; pictures sent, keys only in headers and never logged');
}

// 8. the owner picks the reader (voice commands, 2026-11-29): only that one is asked, it is asked even when the word
// reader could do it, and when it cannot answer nothing changes and the reason is shown
{
  const seen = [];
  const srv = http.createServer(async (req, res) => { let b = ''; for await (const c of req) b += c; seen.push(req.url);
    if (req.url.includes(':generateContent')) { res.writeHead(200, { 'Content-Type': 'application/json' }); return res.end(JSON.stringify({ candidates: [{ content: { parts: [{ text: JSON.stringify({ understood: 'Paint the cactus red', commands: ['paint cactus__lod0__plant red'], rebuild_needed: false, rebuild_brief: '' }) }] } }] })); }
    res.writeHead(500); res.end('{}'); });
  await new Promise(r => srv.listen(0, '127.0.0.1', r)); const base = `http://127.0.0.1:${srv.address().port}`;
  Object.assign(process.env, { ANTHROPIC_API_KEY: 'a-key', ANTHROPIC_BASE_URL: base, GEMINI_API_KEY: 'gem-key', MF_GEMINI_BASE_URL: base, MF_OPENAI_BASE_URL: base }); delete process.env.OPENAI_API_KEY;
  const { readersAvailable } = await import('./edit-understand.mjs');
  assert.deepEqual(readersAvailable(), { claude: true, gemini: true, openai: false });
  const doc = await readGLB(SRC), log = console.log; console.log = () => {};
  let u, none, down;
  try {
    u = await understandEdit({ text: 'make it red', doc, ai: 'gemini' });
    none = await understandEdit({ text: 'make it red', doc, ai: 'openai' });
    down = await understandEdit({ text: 'make it red', doc, ai: 'claude' });
  } finally { console.log = log; }
  assert.equal(u.by, 'Gemini'); assert.ok(seen.every(x => x.includes(':generateContent')), 'Claude was not asked when Gemini was picked');
  assert.equal(none.by, 'OpenAI'); assert.match(none.error, /not connected/);
  assert.equal(down.by, 'Claude'); assert.match(down.error, /did not answer/);
  // runEdit: picked reader asked although the word reader could do "add more detail" alone; its commands win on a tie
  let asked = 0;
  let r = await runEdit(SRC, 'add more detail', { ask: true, understand: async () => { asked++; return { by: 'Gemini', understood: 'More detail on the cactus', commands: ['add more detail to cactus__lod0__plant'], rebuild: null }; } });
  assert.equal(asked, 1); assert.ok(r.changed); assert.equal(r.interpreted.by, 'Gemini'); assert.equal(r.interpreted.used, true);
  r = await runEdit(SRC, 'add more detail', { ask: true, understand: async () => ({ by: 'OpenAI', error: 'OpenAI did not answer (429).', commands: [], understood: '', rebuild: null }) });
  assert.equal(r.changed, false); assert.match(r.notDone[0].reason, /OpenAI did not answer/); assert.equal(r.interpreted.error, 'OpenAI did not answer (429).');
  srv.close(); for (const k of ['ANTHROPIC_API_KEY', 'ANTHROPIC_BASE_URL', 'GEMINI_API_KEY', 'MF_GEMINI_BASE_URL', 'MF_OPENAI_BASE_URL']) delete process.env[k];
  console.log('ok picked reader: only that one asked, always asked, a failed reader changes nothing and says why');
}

// 9. more detail on a rigged animal (2026-11-29): bone weights and face shapes carried to every new point
{
  const m = box(0), n = m.P.length / 3;
  const J = new Uint16Array(n * 4), W = new Float32Array(n * 4), T = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { const up = m.P[i * 3 + 1] > 0.5; J[i * 4] = up ? 1 : 0; W[i * 4] = 1; T[i * 3 + 1] = up ? 0.2 : 0; }
  const doc0 = await readGLB(glbOf([['body', m]])), j = doc0.json, bins = [];
  const add = (buf, comp, type, count, target) => { j.bufferViews.push({ buffer: 0, byteLength: buf.length, target }); doc0.views.push(Buffer.from(buf.buffer)); j.accessors.push({ bufferView: j.bufferViews.length - 1, componentType: comp, count, type }); return j.accessors.length - 1; };
  const prim = j.meshes[0].primitives[0];
  prim.attributes.JOINTS_0 = add(J, 5123, 'VEC4', n, 34962); prim.attributes.WEIGHTS_0 = add(W, 5126, 'VEC4', n, 34962);
  const ta = add(T, 5126, 'VEC3', n, 34962); j.accessors[ta].min = [0, 0, 0]; j.accessors[ta].max = [0, 0.2, 0]; prim.targets = [{ POSITION: ta }]; j.meshes[0].weights = [0];
  j.nodes.push({ name: 'root' }, { name: 'top' }); j.nodes[1].children = [2]; j.scenes[0].nodes.push(1); j.skins = [{ joints: [1, 2] }]; j.nodes[0].skin = 0;
  const { writeGLB: w } = await import('./edit-engine.mjs'); const RIG = w(doc0);
  const r = await runEdit(RIG, 'add more detail');
  assert.ok(r.changed, JSON.stringify(r.notDone)); assert.match(r.done[0].result, /12 → 48/);
  const out = await readGLB(r.bytes), oj = out.json, op = oj.meshes[0].primitives[0], cnt = oj.accessors[op.attributes.POSITION].count;
  assert.equal(oj.accessors[op.attributes.JOINTS_0].count, cnt); assert.equal(oj.accessors[op.attributes.JOINTS_0].componentType, 5123);
  assert.equal(op.targets.length, 1); assert.equal(oj.accessors[op.targets[0].POSITION].count, cnt);
  // every point's weights add up to one, and points between top and bottom share both bones
  const wb = out.views[oj.accessors[op.attributes.WEIGHTS_0].bufferView], wts = new Float32Array(wb.buffer.slice(wb.byteOffset, wb.byteOffset + wb.length));
  for (let i = 0; i < cnt; i++) assert.ok(Math.abs(wts[i * 4] + wts[i * 4 + 1] + wts[i * 4 + 2] + wts[i * 4 + 3] - 1) < 1e-4, 'weights sum to 1');
  assert.ok(Array.from({ length: cnt }, (_, i) => wts[i * 4]).some(v => Math.abs(v - 0.5) < 1e-4), 'a point between the bones is shared half and half');
  // other edits on a rigged part are still refused
  const r2 = await runEdit(RIG, 'make body 10% wider'); assert.equal(r2.changed, false); assert.match(r2.notDone[0].reason, /rigged/);
  console.log('ok more detail on a rigged model: bone weights and face shapes carried, other reshapes still refused');
}

// 10. team (one makes it, two check it): the checkers get the words and what was done, text only, and can disagree
{
  const srv = http.createServer(async (req, res) => { let b = ''; for await (const c of req) b += c; const body = JSON.parse(b);
    res.writeHead(200, { 'Content-Type': 'application/json' });
    if (req.url.includes(':generateContent')) { assert.ok(!body.contents[0].parts.some(p => p.inline_data), 'checks send no pictures'); assert.match(body.contents[0].parts[0].text, /Claude did:\n- Change paint: body/); return res.end(JSON.stringify({ candidates: [{ content: { parts: [{ text: JSON.stringify({ agrees: true, note: 'Right part.', commands: ['ignored'] }) }] } }] })); }
    res.end(JSON.stringify({ choices: [{ message: { content: JSON.stringify({ agrees: false, note: 'Too dark.', commands: ['paint body #7a4a24'] }) } }] })); });
  await new Promise(r => srv.listen(0, '127.0.0.1', r)); const base = `http://127.0.0.1:${srv.address().port}`;
  Object.assign(process.env, { GEMINI_API_KEY: 'g', OPENAI_API_KEY: 'o', MF_GEMINI_BASE_URL: base, MF_OPENAI_BASE_URL: base }); delete process.env.ANTHROPIC_API_KEY;
  const { checkEdit, teamOf } = await import('./edit-understand.mjs');
  assert.deepEqual(teamOf(), { maker: 'gemini', checkers: ['openai'] }, 'without Claude, Gemini makes it and OpenAI checks');
  process.env.ANTHROPIC_API_KEY = 'a'; assert.deepEqual(teamOf(), { maker: 'claude', checkers: ['gemini', 'openai'] }); delete process.env.ANTHROPIC_API_KEY;
  const doc = await readGLB(SRC), done = [{ step: 'Change paint', target: 'body', result: 'tinted' }];
  const g = await checkEdit({ text: 'make it brown', doc, by: 'Claude', done, ai: 'gemini' }), o = await checkEdit({ text: 'make it brown', doc, by: 'Claude', done, ai: 'openai' });
  assert.deepEqual(g, { by: 'Gemini', agrees: true, note: 'Right part.', commands: [] }); assert.deepEqual(o, { by: 'OpenAI', agrees: false, note: 'Too dark.', commands: ['paint body #7a4a24'] });
  assert.equal(await checkEdit({ text: 'x', doc, by: 'Claude', done, ai: 'claude' }), null, 'no key: no check');
  srv.close(); for (const k of ['GEMINI_API_KEY', 'OPENAI_API_KEY', 'MF_GEMINI_BASE_URL', 'MF_OPENAI_BASE_URL']) delete process.env[k];
  console.log('ok team: one reader makes it, the others check what was done and can disagree with their own commands');
}
// a layered model with a part kept in a separate file (Cohen): a plain, marked refusal that the server sends to the builder
{
  const raw = SRC, n = raw.readUInt32LE(12), j = JSON.parse(raw.toString('utf8', 20, 20 + n));
  j.buffers.push({ uri: '../other.glb', byteLength: 8 }); j.bufferViews.push({ buffer: 1, byteOffset: 0, byteLength: 8 });
  let js = Buffer.from(JSON.stringify(j)); js = Buffer.concat([js, Buffer.alloc((4 - js.length % 4) % 4, 0x20)]);
  const rest = raw.subarray(20 + n), h = Buffer.alloc(20); h.write('glTF'); h.writeUInt32LE(2, 4); h.writeUInt32LE(20 + js.length + rest.length, 8); h.writeUInt32LE(js.length, 12); h.write('JSON', 16);
  await assert.rejects(readGLB(Buffer.concat([h, js, rest])), e => e.layered === true && /layered model/.test(e.message));
  console.log('ok layered model: Fix it says why and marks it for the builder');
}
// 2026-12-01 (Edgar: "Make the change" on Cohen v2 did nothing): with a resolver the editor reads the separate file,
// edits the parts, and the written copy still points at that file for everything it did not change
{
  const raw = SRC, n = raw.readUInt32LE(12), j = JSON.parse(raw.toString('utf8', 20, 20 + n));
  const binLen = raw.readUInt32LE(20 + n), bin = raw.subarray(20 + n + 8, 20 + n + 8 + binLen);
  j.buffers = [{ byteLength: 0 }, { uri: '../../owner-review/head.glb', byteLength: bin.length, extras: { note: 'test' } }]; j.bufferViews.forEach(v => { v.buffer = 1; });
  let js = Buffer.from(JSON.stringify(j)); js = Buffer.concat([js, Buffer.alloc((4 - js.length % 4) % 4, 0x20)]);
  const h = Buffer.alloc(20); h.write('glTF'); h.writeUInt32LE(2, 4); h.writeUInt32LE(20 + js.length, 8); h.writeUInt32LE(js.length, 12); h.write('JSON', 16);
  const layered = Buffer.concat([h, js]), asked = [];
  const external = uri => { asked.push(uri); return uri === '../../owner-review/head.glb' ? Buffer.from(bin) : null; };
  await assert.rejects(readGLB(layered), e => e.layered === true);
  const doc = await readGLB(layered, { external }); assert.equal(doc.parts.length, 2);
  const r = await runEdit(layered, 'add more detail to cactus__lod0__plant', { seamRepair: async () => { throw new Error('no'); }, external });
  assert.equal(r.changed, true, JSON.stringify(r.notDone));
  const back = await readGLB(r.bytes, { external }), bj = back.json;
  assert.equal(bj.buffers[1]?.uri, '../../owner-review/head.glb', 'still points at the separate file');
  assert.equal(bj.buffers[1].extras?.note, 'test');
  assert.ok(bj.bufferViews.filter(v => v.buffer === 1).length >= 4, 'unchanged parts are not copied into the edited file');
  const lod1 = p => p.parts.find(x => x.name === 'cactus__lod1__plant').prims[0].pos;
  const flat = await runEdit(SRC, 'add more detail to cactus__lod0__plant', { seamRepair: async () => { throw new Error('no'); } }), flatDoc = await readGLB(flat.bytes);
  assert.deepEqual([...lod1(back)], [...lod1(flatDoc)], 'the layered model gets exactly the same edit as the one-file model');
  assert.deepEqual(back.parts.map(p => p.prims[0].pos.length), flatDoc.parts.map(p => p.prims[0].pos.length));
  // the server's resolver: only files inside the app's public folder, the same file from the model address and the preview address
  const { externalFor, voteOf } = await import('./corrections.mjs');
  const pub = mkdtempSync(join(tmpdir(), 'mf-pub-')); mkdirSync(join(pub, 'owner-review')); writeFileSync(join(pub, 'owner-review/head.glb'), bin);
  const ext = externalFor(pub, '/models/data/x.glb');
  assert.ok(Buffer.isBuffer(await ext('../../owner-review/head.glb', {})));
  assert.equal(await ext('../../../etc/passwd', {}), null);
  assert.equal(await ext('/owner-review/head.glb', {}), null);
  assert.equal(await ext('https://example.com/a.glb', {}), null);
  assert.equal(await ext('../../owner-review/head.glb', { extras: { sha256: '0'.repeat(64) } }), null, 'a changed head file is refused');
  assert.equal(externalFor(pub, null), null);
  // the vote: the maker counts as ready when it understood; two of three needed
  const v2 = voteOf({ interpreted: { by: 'Claude', understood: 'smooth the neck', used: true }, reviews: [{ by: 'Gemini', agrees: true }, { by: 'OpenAI', agrees: false, note: 'no' }] }, 3);
  assert.deepEqual([v2.ready, v2.of, v2.passed], [2, 3, true]);
  const v1 = voteOf({ interpreted: { by: 'Claude', understood: 'x', used: true }, reviews: [{ by: 'Gemini', agrees: false }, { by: 'OpenAI', error: true }] }, 3);
  assert.deepEqual([v1.ready, v1.passed], [1, false]);
  assert.equal(voteOf({ interpreted: { by: 'Claude', error: 'down' }, reviews: [] }, 3).passed, false);
  assert.equal(voteOf({ interpreted: { by: 'Claude', understood: 'x', used: false }, reviews: [{ by: 'Gemini', agrees: true }] }, 3).passed, false, 'a maker whose commands did not run is not a ready vote');
  console.log('ok layered model with its separate file: edited, the file kept by reference; resolver stays inside public; 2-of-3 vote');
}
// 2026-12-01 live test: the AI's commands arrive one per line; each line must stay its own command (they were run as one)
{ const d = await readGLB(SRC), p = plan('smooth cactus__lod0__plant\nadd more detail to cactus__lod1__plant', d, null);
  assert.equal(p.steps.length, 2); assert.deepEqual(p.steps.map(s => s.op), ['smooth', 'detail']);
  console.log('ok one command per line stays one command'); }
// 2026-12-01 live test #4: "smooth body__base__neck" smoothed body__base, body__base_1 and body__neck_smooth too (shared words)
{ const d = await readGLB(SRC), p = plan('smooth cactus__lod0__plant', d, null);
  assert.deepEqual(p.steps[0].parts.map(x => x.name), ['cactus__lod0__plant'], 'an exact part name picks that part only');
  console.log('ok an exact part name picks only that part'); }
console.log('edit-understand tests passed');
