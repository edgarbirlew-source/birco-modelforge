// Phone scan import: the scan record the /scan/ page sends with its GLB is checked and kept; the original file is linked.
// (The browser half, reading GLB/OBJ/PLY/USDZ and standing them up, is tests/scan/scan_import.test.mjs.)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { cleanScanRecord, scanSummary } from './scans.mjs';

test('scan record: kept fields are checked, junk is dropped', () => {
  const r = cleanScanRecord(JSON.stringify({ format: 'usdz', source_app: 'Polycam\u0000', units: 'parsecs', up: 'w', turn_deg: 45, dims_m: { x: 1.8, y: 1.4, z: 4.5 }, triangles: 300000,
    licence: 'stolen', original_uploads: ['2026-12-06T19-00-00-000Z_car.usdz', '../etc/passwd'], original_sha256: 'nothex', people: 1, evil: '<script>' }));
  assert.equal(r.kind, 'scan'); assert.equal(r.authority, 'shape-and-size');
  assert.equal(r.source_app, 'Polycam'); assert.equal(r.units, 'm'); assert.equal(r.up, 'y'); assert.equal(r.turn_deg, 0);
  assert.deepEqual(r.dims_m, { x: 1.8, y: 1.4, z: 4.5 }); assert.equal(r.licence, 'own');
  assert.deepEqual(r.original_uploads, ['2026-12-06T19-00-00-000Z_car.usdz']); assert.equal(r.original_sha256, null);
  assert.equal(r.people, true); assert.equal('evil' in r, false);
  assert.match(scanSummary(r), /4\.5 m long, 1\.8 m wide, 1\.4 m tall \(from the scan\)/);
  assert.equal(cleanScanRecord('{"format":"exe"}'), null); assert.equal(cleanScanRecord('not json'), null); assert.equal(cleanScanRecord(''), null);
});

test('upload with a scan record keeps it, with the GLB hash, and links the original', async () => {
  const up = mkdtempSync(join(tmpdir(), 'mf-scan-')), port = 19900 + Math.floor(Math.random() * 90), base = `http://127.0.0.1:${port}`;
  const srv = spawn(process.execPath, ['server.mjs'], { env: { ...process.env, PORT: String(port), MF_PASSWORD: 'test-pass', MF_UPLOAD_DIR: up }, stdio: 'ignore' });
  try {
    await new Promise(r => setTimeout(r, 700));
    const login = await fetch(base + '/login', { method: 'POST', body: 'password=test-pass', headers: { 'content-type': 'application/x-www-form-urlencoded' }, redirect: 'manual' });
    const cookie = login.headers.get('set-cookie').split(';')[0], h = { cookie, 'X-MF': '1' };
    let r = await fetch(base + '/api/uploads', { method: 'POST', headers: { ...h, 'X-Filename': 'car.usdz', 'X-Scan-Source': 'my_truck_scan.glb' }, body: 'USDZ' });
    const orig = (await r.json()).name;
    const rec = { format: 'usdz', source_app: 'Polycam', dims_m: { x: 2, y: 1.9, z: 6.2 }, triangles: 1000, original_uploads: [orig] };
    r = await fetch(base + '/api/uploads', { method: 'POST', headers: { ...h, 'X-Filename': 'my_truck_scan.glb', 'Content-Type': 'model/gltf-binary', 'X-Scan': encodeURIComponent(JSON.stringify(rec)) }, body: 'glTF' });
    const d = await r.json(); assert.equal(d.scan.source_app, 'Polycam');
    r = await fetch(base + '/api/uploads', { method: 'POST', headers: { ...h, 'X-Filename': 'photo.jpg', 'X-Scan': encodeURIComponent(JSON.stringify(rec)) }, body: 'jpg' });   // a scan record only rides on a GLB
    const jpg = (await r.json()).name;
    const list = await (await fetch(base + '/api/uploads', { headers: { cookie } })).json();
    const glb = list.find(u => u.name === d.name), o = list.find(u => u.name === orig), j = list.find(u => u.name === jpg);
    assert.equal(glb.scan.original_uploads[0], orig); assert.match(glb.note, /Phone scan \(USDZ, Polycam\): 6\.2 m long/);
    assert.match(glb.sha256, /^[0-9a-f]{64}$/);
    assert.equal(o.scan_source_for, 'my_truck_scan.glb'); assert.equal(j.scan, undefined);
  } finally { srv.kill(); }
});
