// Smoke test: node test.mjs (starts the server on a spare port and checks auth + files).
import { spawn } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
const tmp = mkdtempSync(join(tmpdir(), 'mf-up-'));
const port = 18080 + Math.floor(Math.random() * 1000), base = `http://127.0.0.1:${port}`;
const srv = spawn(process.execPath, ['server.mjs'], { env: { ...process.env, PORT: String(port), MF_PASSWORD: 'test-pass', MF_INBOX_KEY: 'inbox-key', MF_UPLOAD_DIR: tmp }, stdio: 'inherit' });
await new Promise(r => setTimeout(r, 600));
const ok = (c, m) => { if (!c) { console.error('FAIL', m); srv.kill(); process.exit(1); } console.log('ok', m); };
try {
  let r = await fetch(base + '/', { redirect: 'manual' }); ok(r.status === 303 && r.headers.get('location') === '/login', 'home redirects to login');
  r = await fetch(base + '/workbench/data/candidate_c9.glb', { redirect: 'manual' }); ok(r.status === 303, 'models need sign-in');
  r = await fetch(base + '/manifest.webmanifest'); ok(r.ok && (await r.json()).short_name === 'ModelForge', 'manifest is public');
  r = await fetch(base + '/icons/icon-192.png'); ok(r.ok, 'icon is public');
  r = await fetch(base + '/login', { method: 'POST', body: 'password=nope', headers: { 'content-type': 'application/x-www-form-urlencoded' }, redirect: 'manual' }); ok(r.status === 401, 'wrong password refused');
  r = await fetch(base + '/login', { method: 'POST', body: 'password=test-pass', headers: { 'content-type': 'application/x-www-form-urlencoded' }, redirect: 'manual' }); ok(r.status === 303, 'right password accepted');
  const cookie = r.headers.get('set-cookie').split(';')[0];
  r = await fetch(base + '/', { headers: { cookie }, redirect: 'manual' }); ok(r.status === 302 && r.headers.get('location') === '/workbench/', 'home opens the workbench');
  for (const u of ['/workbench/data/candidate_c9.glb', '/generator/m/f350_g3_2024.glb']) { r = await fetch(base + u, { headers: { cookie } }); ok(r.ok && r.headers.get('content-type') === 'model/gltf-binary', 'model served after sign-in: ' + u); }
  r = await fetch(base + '/../server.mjs', { headers: { cookie } }); ok(r.status === 404 || r.status === 303 || r.ok === false || !(await r.text()).includes('createHmac'), 'no path traversal');
  r = await fetch(base + '/%2e%2e/server.mjs', { headers: { cookie } }); ok(!(await r.text()).includes('createHmac'), 'no encoded path traversal');
  r = await fetch(base + '/', { headers: { cookie: 'mf_session=9999999999.forged' } , redirect: 'manual'}); ok(r.status === 303, 'forged cookie refused');
  // uploads
  const H = { cookie, 'X-MF': '1' };
  r = await fetch(base + '/api/uploads', { method: 'POST', body: 'x', headers: { 'X-MF': '1', 'X-Filename': 'a.jpg' } }); ok(r.status === 401, 'upload needs sign-in');
  r = await fetch(base + '/api/uploads', { method: 'POST', body: 'x', headers: { cookie, 'X-Filename': 'a.jpg' } }); ok(r.status === 403, 'upload needs the app header');
  const png = Buffer.from('89504e470d0a1a0a', 'hex');
  r = await fetch(base + '/api/uploads', { method: 'POST', body: png, headers: { ...H, 'Content-Type': 'image/png', 'X-Filename': encodeURIComponent('front photo ü.png'), 'X-Note': encodeURIComponent('front of truck') } });
  const up = await r.json(); ok(r.ok && up.name.endsWith('_front_photo_u.png'), 'upload stored: ' + up.name);
  r = await fetch(base + '/api/uploads', { method: 'POST', body: '<script>alert(1)</script>', headers: { ...H, 'Content-Type': 'text/html', 'X-Filename': '../../evil.html' } });
  const ev = await r.json(); ok(r.ok && !ev.name.includes('/') && !ev.name.includes('..'), 'unsafe filename cleaned: ' + ev.name);
  r = await fetch(base + '/api/uploads/file?name=' + ev.name, { headers: { cookie } }); ok(r.headers.get('content-type') === 'application/octet-stream', 'uploaded HTML is never served as a page');
  r = await fetch(base + '/api/uploads', { headers: { cookie } }); let list = await r.json(); ok(list.length === 2 && list.some(x => x.note === 'front of truck' && x.original === 'front photo ü.png'), 'list shows uploads with notes');
  r = await fetch(base + '/api/uploads/file?name=' + up.name, { headers: { cookie } }); ok(r.ok && Buffer.from(await r.arrayBuffer()).equals(png) && r.headers.get('content-type') === 'image/png', 'upload reads back byte for byte');
  r = await fetch(base + '/api/uploads/file?name=..%2Fserver.mjs', { headers: { cookie } }); ok(r.status === 404, 'no traversal in upload names');
  r = await fetch(base + '/api/inbox?key=wrong'); ok(r.status === 403, 'inbox refuses a wrong key');
  r = await fetch(base + '/api/inbox?key=inbox-key'); ok(r.ok && (await r.json()).length === 2, 'inbox lists uploads with the key');
  r = await fetch(base + '/api/inbox/file?key=inbox-key&name=' + up.name); ok(r.ok && Buffer.from(await r.arrayBuffer()).equals(png), 'inbox downloads with the key');
  r = await fetch(base + '/api/uploads/delete?name=' + ev.name, { method: 'POST', headers: H }); list = await (await fetch(base + '/api/uploads', { headers: { cookie } })).json(); ok(r.ok && list.length === 1, 'delete removes the file');
  r = await fetch(base + '/uploads/', { headers: { cookie } }); ok(r.ok && (await r.text()).includes('Choose photos or files'), 'uploads page served');
} finally { srv.kill(); rmSync(tmp, { recursive: true, force: true }); }
