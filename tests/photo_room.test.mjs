// Photo -> room record: node tests/photo_room.test.mjs [out.json]
// For each SYNTHETIC room in fixtures/arch_photos/ground_truth.json, runs tools/arch/photo_to_room.py on its photos,
// compares W, D, H and the openings with ground truth (pass: error within 3% or 3 in, whichever is larger), converts the
// result into a room record v2 and checks that it validates and imports. Evidence: evidence/arch_photo/results.json.
// Rooms marked stress are reported the same way, against the same tolerance.
import { execFileSync } from 'node:child_process';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { join, dirname } from 'node:path';
import { VersionStore, memoryBackend } from '../core/mf-core.mjs';
import * as A from '../domains/arch/room.mjs';
import { roomFromPhotoResult, provenanceBases } from '../domains/arch/photo_room.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const FIX = join(ROOT, 'fixtures/arch_photos'), EVD = join(ROOT, 'evidence/arch_photo');
mkdirSync(join(EVD, 'debug'), { recursive: true });
const results = [];
const check = (name, ok, detail = '') => { results.push({ name, ok: !!ok, detail }); console.log((ok ? 'PASS ' : 'FAIL ') + name + (detail ? '  ' + detail : '')); };
const tol = (truthFt) => Math.max(3, 0.03 * Math.abs(truthFt) * 12);   // inches
const gt = JSON.parse(readFileSync(join(FIX, 'ground_truth.json')));
check('fixtures are labelled SYNTHETIC', gt.SYNTHETIC === true && gt.rooms.every((r) => r.views.every((v) => v.file.startsWith('SYNTHETIC_'))));

const table = [], rooms = [];
for (const room of gt.rooms) {
  const tag = room.stress ? ' [stress]' : '';
  const args = [join(ROOT, 'tools/arch/photo_to_room.py'), ...room.views.map((v) => `${join(FIX, v.file)}:${v.corner}`), '--debug', join(EVD, 'debug')];
  let res, t0 = Date.now();
  try { res = JSON.parse(execFileSync('python3', args, { encoding: 'utf8', maxBuffer: 1 << 24, stdio: ['ignore', 'pipe', 'pipe'] })); }
  catch (e) { check(`${room.id}${tag}: pipeline runs`, false, String(e.stderr || e.message).trim().split('\n').pop()); rooms.push({ id: room.id, stress: !!room.stress, error: String(e.stderr || e.message) }); continue; }
  const secs = (Date.now() - t0) / 1000;
  writeFileSync(join(EVD, `${room.id}.photo_result.json`), JSON.stringify(res, null, 1));
  const rows = [];
  const cmp = (what, truthFt, q) => {
    if (!q) { rows.push({ room: room.id, what, truth_in: Math.round(truthFt * 12 * 100) / 100, got_in: null, err_in: null, est_err_in: null, tol_in: tol(truthFt), pass: false }); return; }
    const err = q.in - truthFt * 12;
    rows.push({ room: room.id, what, truth_in: Math.round(truthFt * 12 * 100) / 100, got_in: q.in, err_in: Math.round(err * 100) / 100, est_err_in: q.err_in, confidence: q.confidence, basis: q.basis, tol_in: Math.round(tol(truthFt) * 100) / 100, pass: Math.abs(err) <= tol(truthFt) + 1e-9 });
  };
  for (const k of ['W', 'D', 'H']) cmp(k, room[k], res[k]);
  for (const o of room.openings) {
    const m = res.openings.find((x) => x.kind === o.kind && x.wall === o.wall);
    const found = !!m;
    rows.push({ room: room.id, what: `${o.kind} found on ${o.wall} wall`, truth_in: null, got_in: found ? m.wall : (res.openings.find((x) => x.kind === o.kind) || {}).wall || null, pass: found });
    for (const k of ['offset', 'width', 'height', 'sill']) cmp(`${o.kind}.${k}`, o[k], m && m[k]);
  }
  const extra = res.openings.filter((x) => !room.openings.some((o) => o.kind === x.kind && o.wall === x.wall));
  rows.push({ room: room.id, what: 'no spurious openings', truth_in: null, got_in: extra.length, pass: extra.length === 0 });
  for (const r of rows) check(`${room.id}${tag}: ${r.what}`, r.pass, r.err_in != null ? `got ${r.got_in} in, truth ${r.truth_in} in, error ${r.err_in} in (est. ±${r.est_err_in}), tol ${r.tol_in} in` : r.got_in != null ? `got ${r.got_in}` : '');
  table.push(...rows);

  // record v2: converts, validates, imports
  const rec = roomFromPhotoResult(res, { projectId: 'photo-' + room.id, roomName: room.id, synthetic: true });
  const v = A.validate(rec);
  check(`${room.id}${tag}: record validates (A-R001..R008)`, v.every((x) => x.ok) && rec.import_check.ok, v.filter((x) => !x.ok).map((x) => x.rule + ' ' + x.msg).join('; '));
  const bases = provenanceBases(rec);
  check(`${room.id}${tag}: every value is basis assumed or estimated_from_photo`, bases.length > 10 && bases.every((b) => b === 'assumed' || b === 'estimated_from_photo'), `${bases.length} values`);
  const els = [rec.room, ...rec.walls, ...rec.openings];
  check(`${room.id}${tag}: every element status says reconstructed from photo`, els.every((e) => e.status.source === 'reconstructed_from_photo' && /photo/i.test(e.status.note)));
  check(`${room.id}${tag}: scale basis recorded as an assumption`, rec.project.scale_basis.basis === 'assumed' && /6'-8"/.test(rec.project.scale_basis.value));
  const store = new VersionStore(memoryBackend(), rec.project.id), h = await A.hashes(rec);
  const v1 = await store.commit(rec, h, 'imported from photo');
  const back = A.migrate((await store.latest()).record);
  const solids = A.solids(back), ex = await A.toPPMExchange(back);
  check(`${room.id}${tag}: imports (version store, migrate no-op, geometry, ProPorMit exchange)`, v1.label === 'g1.m1' && JSON.stringify(A.identity(back)) === JSON.stringify(A.identity(rec)) && !back.migrated_from
    && solids.some((s) => s.kind === 'door') && ex.components.length === 4 + rec.openings.length, `${solids.length} solids`);
  const ed = A.setRoom(rec, { W: rec.room.W + 1 });
  check(`${room.id}${tag}: editable (widen by 1 ft keeps openings in place, still validates)`, ed.room.W === rec.room.W + 1 && A.validate(ed).every((x) => x.ok) && JSON.stringify(ed.openings) === JSON.stringify(rec.openings));
  rooms.push({ id: room.id, stress: !!room.stress, seconds: secs, photos: room.views.map((x) => x.file), scale_basis: res.scale_basis, record_validates: v.every((x) => x.ok), record_room: { W: rec.room.W, D: rec.room.D, H: rec.room.H } });
}

console.log('\nroom            quantity             truth_in  got_in  err_in  est±  tol   pass');
for (const r of table.filter((r) => r.err_in !== undefined && r.truth_in != null)) console.log(`${r.room.padEnd(15)} ${r.what.padEnd(20)} ${String(r.truth_in).padStart(8)} ${String(r.got_in).padStart(7)} ${String(r.err_in).padStart(7)} ${String(r.est_err_in).padStart(5)} ${String(r.tol_in).padStart(5)}  ${r.pass ? 'yes' : 'NO'}`);
const failed = results.filter((x) => !x.ok);
console.log(`\n${results.length - failed.length}/${results.length} passed`);
const out = { test: 'photo_room (photo -> room record v2, SYNTHETIC fixtures)', at: new Date().toISOString(), node: process.version,
  tolerance: 'max(3% of the true value, 3 in)', synthetic_inputs: true, passed: results.length - failed.length, total: results.length,
  failures: failed.map((f) => f.name + (f.detail ? ': ' + f.detail : '')), table, rooms, results };
writeFileSync(join(EVD, 'results.json'), JSON.stringify(out, null, 1));
if (process.argv[2]) writeFileSync(process.argv[2], JSON.stringify(out, null, 1));
process.exit(failed.length ? 1 : 0);
