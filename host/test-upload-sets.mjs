// Upload sets (Edgar 2026-12-13): files sent together show as one named set, newest first; older files are grouped
// by Capture session or by the same note sent within minutes; the owner can rename a set.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { groupUploads, cleanSetName } from './upload-sets.mjs';

const it = (name, uploaded, extra = {}) => ({ name, original: name.split('_').slice(1).join('_'), note: '', type: /png|jpg/.test(name) ? 'image/png' : '', size: 10, uploaded, ...extra });

test('grouping: explicit sets, captures, same note within minutes, newest first', () => {
  const items = [
    it('a_old1.png', '2026-12-01T10:00:00Z', { note: 'girl sheets' }), it('a_old2.png', '2026-12-01T10:01:00Z', { note: 'girl sheets' }),
    it('a_old3.png', '2026-12-01T11:00:00Z', { note: 'girl sheets' }),   // an hour later: a new set
    it('c_1.jpg', '2026-12-02T10:00:00Z', { capture: { session: 'cap-1' } }), it('c_2.jpg', '2026-12-02T10:00:05Z', { capture: { session: 'cap-1' } }),
    it('x_car.glb', '2026-12-02T10:00:03Z'),   // between capture frames, not part of it
    it('n_22623.png', '2026-12-13T23:10:00Z', { set: 's-new' }), it('n_22624.png', '2026-12-13T23:10:02Z', { set: 's-new' }),
  ];
  const sets = groupUploads(items, { 's-new': 'Curly-haired girl <b>sheets</b>' });
  assert.equal(sets.length, 5);
  assert.equal(sets[0].id, 's-new'); assert.equal(sets[0].count, 2); assert.equal(sets[0].name, 'Curly-haired girl b sheets /b'); assert.equal(sets[0].named, true);
  assert.equal(sets[0].counts.photo, 2); assert.equal(sets[0].items[0].name, 'n_22624.png');
  const cap = sets.find(s => s.from === 'capture'); assert.equal(cap.count, 2); assert.match(cap.name, /Capture, 2 photos/);
  const girl = sets.filter(s => s.note === 'girl sheets'); assert.deepEqual(girl.map(s => s.count), [1, 2]); assert.equal(girl[1].name, 'girl sheets');
  assert.equal(sets.find(s => s.items[0].name === 'x_car.glb').counts.model, 1);
  assert.equal(cleanSetName('  a\u0000b  '), 'a b'); assert.equal(cleanSetName('x'.repeat(200)).length, 80);
});

test('server: X-Set groups an upload batch, sets can be renamed, sets.json is never listed as an upload', async () => {
  const up = mkdtempSync(join(tmpdir(), 'mf-sets-')), port = 19700 + Math.floor(Math.random() * 90), base = `http://127.0.0.1:${port}`;
  const srv = spawn(process.execPath, ['server.mjs'], { env: { ...process.env, PORT: String(port), MF_PASSWORD: 'test-pass', MF_UPLOAD_DIR: up, ANTHROPIC_API_KEY: '', OPENAI_API_KEY: '', GEMINI_API_KEY: '' }, stdio: 'ignore' });
  try {
    await new Promise(r => setTimeout(r, 700));
    const login = await fetch(base + '/login', { method: 'POST', body: 'password=test-pass', headers: { 'content-type': 'application/x-www-form-urlencoded' }, redirect: 'manual' });
    const cookie = login.headers.get('set-cookie').split(';')[0], h = { cookie, 'X-MF': '1' };
    for (const n of ['22623.txt', '22624.txt']) assert.equal((await fetch(base + '/api/uploads', { method: 'POST', headers: { ...h, 'X-Filename': n, 'X-Set': 's-test-1', 'X-Note': 'girl sheets' }, body: 'x' })).status, 200);
    await fetch(base + '/api/uploads', { method: 'POST', headers: { ...h, 'X-Filename': 'other.txt', 'X-Set': '../bad' }, body: 'y' });
    let d = await (await fetch(base + '/api/uploads/sets', { headers: { cookie } })).json();
    const s = d.sets.find(x => x.id === 's-test-1'); assert.equal(s.count, 2); assert.equal(s.name, 'girl sheets');
    assert.equal(d.sets.length, 2, 'a bad set id is dropped; that file is its own set');
    assert.equal((await fetch(base + '/api/uploads/set-name', { method: 'POST', headers: { ...h, 'Content-Type': 'application/json' }, body: JSON.stringify({ id: 's-test-1', name: 'Curly girl character sheets' }) })).status, 200);
    assert.equal((await fetch(base + '/api/uploads/set-name', { method: 'POST', headers: { cookie, 'Content-Type': 'application/json' }, body: JSON.stringify({ id: 's-test-1', name: 'x' }) })).status, 403, 'needs the X-MF header');
    assert.equal((await fetch(base + '/api/uploads/set-name', { method: 'POST', headers: { ...h, 'Content-Type': 'application/json' }, body: JSON.stringify({ id: '../x', name: 'x' }) })).status, 400);
    d = await (await fetch(base + '/api/uploads/sets', { headers: { cookie } })).json();
    assert.equal(d.sets.find(x => x.id === 's-test-1').name, 'Curly girl character sheets');
    const flat = await (await fetch(base + '/api/uploads', { headers: { cookie } })).json();
    assert.equal(flat.length, 3); assert.ok(!flat.some(x => x.name === 'sets.json')); assert.equal(flat.filter(x => x.set === 's-test-1').length, 2);
    assert.equal((await fetch(base + '/api/uploads/sets')).status, 401, 'signed out');
  } finally { srv.kill(); }
});

test('server: builds can be moved to the front and back, newest pin first', async () => {
  const up = mkdtempSync(join(tmpdir(), 'mf-pins-')), port = 19600 + Math.floor(Math.random() * 90), base = `http://127.0.0.1:${port}`;
  const srv = spawn(process.execPath, ['server.mjs'], { env: { ...process.env, PORT: String(port), MF_PASSWORD: 'test-pass', MF_UPLOAD_DIR: up }, stdio: 'ignore' });
  try {
    await new Promise(r => setTimeout(r, 700));
    const login = await fetch(base + '/login', { method: 'POST', body: 'password=test-pass', headers: { 'content-type': 'application/x-www-form-urlencoded' }, redirect: 'manual' });
    const cookie = login.headers.get('set-cookie').split(';')[0], h = { cookie, 'X-MF': '1', 'Content-Type': 'application/json' };
    const pin = (id, on) => fetch(base + '/api/uploads/pins', { method: 'POST', headers: h, body: JSON.stringify({ id, pin: on }) });
    await pin('20261213T184400Z-aaaaaa', true); await pin('20261213T150500Z-bbbbbb', true);
    assert.deepEqual((await (await fetch(base + '/api/uploads/pins', { headers: { cookie } })).json()).pins, ['20261213T150500Z-bbbbbb', '20261213T184400Z-aaaaaa']);
    await pin('20261213T184400Z-aaaaaa', true);   // pinning again moves it back to the very front
    assert.equal((await (await fetch(base + '/api/uploads/pins', { headers: { cookie } })).json()).pins[0], '20261213T184400Z-aaaaaa');
    assert.deepEqual((await (await pin('20261213T150500Z-bbbbbb', false)).json()).pins, ['20261213T184400Z-aaaaaa']);
    assert.equal((await pin('../x', true)).status, 400);
    assert.equal((await fetch(base + '/api/uploads/pins', { method: 'POST', headers: { cookie, 'Content-Type': 'application/json' }, body: '{"id":"abcdef"}' })).status, 403);
    assert.deepEqual(await (await fetch(base + '/api/uploads', { headers: { cookie } })).json(), [], 'build-pins.json is not an upload');
  } finally { srv.kill(); }
});
