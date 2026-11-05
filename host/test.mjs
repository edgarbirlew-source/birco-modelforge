// Smoke test: node test.mjs (starts the server on a spare port and checks auth + files).
import { spawn } from 'node:child_process';
const port = 18080 + Math.floor(Math.random() * 1000), base = `http://127.0.0.1:${port}`;
const srv = spawn(process.execPath, ['server.mjs'], { env: { ...process.env, PORT: String(port), MF_PASSWORD: 'test-pass' }, stdio: 'inherit' });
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
} finally { srv.kill(); }
