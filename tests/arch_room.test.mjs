// Test 2 (architectural) at the record level: node tests/arch_room.test.mjs [out.json]
// Shared core + architecture domain with no DOM: edits, identity, hashes, version integrity, ProPorMit exchange.
import { VersionStore, memoryBackend, planToMF, mfToPlan, ifcGuid, parseFtIn, fmtFtIn } from '../core/mf-core.mjs';
import * as A from '../domains/arch/room.mjs';
import { readFileSync, writeFileSync } from 'node:fs';

const results = [];
const check = (name, ok, detail = '') => { results.push({ name, ok: !!ok, detail }); console.log((ok ? 'PASS ' : 'FAIL ') + name + (detail ? '  ' + detail : '')); };
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const allOk = (r) => A.validate(r).every((x) => x.ok);
const rule = (r, id) => A.validate(r).find((x) => x.rule === id);

// ---- sample and wall build-up
let r = A.sampleRoom();
const id0 = A.identity(r), h0 = await A.hashes(r);
check('sample room validates (A-R001..R008)', allOk(r), A.validate(r).filter((x) => !x.ok).map((x) => x.rule).join(','));
check('sample has 4 walls, a door, a window, a cabinet', r.walls.length === 4 && r.openings.some((o) => o.kind === 'door') && r.openings.some((o) => o.kind === 'window') && r.items.length === 1);
check('wall is the P1 build-up: 5/8 + 3-5/8 + 5/8 = 4-7/8 in', fmtFtIn(r.room.wall_t) === `0'-4 7/8"` && Math.abs(A.WALL_TYPES.P1.layers.reduce((s, l) => s + l[1], 0) - r.room.wall_t) < 1e-12);
check('ft-in entry parses architectural notation', parseFtIn(`12'-6 1/2"`) === 12 + 6.5 / 12 && parseFtIn('150"') === 12.5 && parseFtIn('12 6') === 12.5 && Number.isNaN(parseFtIn('abc')));

const backend = memoryBackend(), store = new VersionStore(backend, r.project.id);
const v1 = await store.commit(r, h0, 'sample created');
check('first save is g1.m1 with a record hash and chain', v1.label === 'g1.m1' && /^[0-9a-f]{64}$/.test(v1.chain) && /^[0-9a-f]{64}$/.test(v1.record_hash));

// ---- 1 resize (numeric and by dragging the east / north wall)
r = A.setRoom(r, { W: parseFtIn(`14'-0"`), D: parseFtIn(`15'-6"`) });
const id1 = A.identity(r);
check('resize keeps every component id', eq(id0.ids, id1.ids));
check('resize keeps every opening and cabinet size and plan position', eq(id0.dims.openings, id1.dims.openings) && eq(id0.dims.items, id1.dims.items));
check('resize changes the room only', eq(id1.dims.room.slice(0, 3), [14, 15.5, 9]));
const rw = A.moveWall(r, 'E', 15.03);
check('dragging the east wall sets the width (1 in snap) and moves nothing else', rw.room.W === 15 && eq(A.identity(rw).dims.items, id1.dims.items));
let threw = false; try { A.moveWall(r, 'S', 1); } catch { threw = true; }
check('the south and west walls carry the plan origin and do not move', threw);
check('resized room validates', allOk(r));

// ---- 2 move the cabinet; conflicts are reported, never silently fixed
const cab = r.items[0].id, wall = (s) => r.walls.find((w) => w.side === s).id;
r = A.moveHosted(r, cab, { offset: 6.04 });
check('move snaps to 1 in and keeps the cabinet on its wall', Math.abs(r.items[0].offset - 6.0) < 1e-9 && r.items[0].host === wall('N'), `offset ${r.items[0].offset}`);
const bad = A.moveHosted(r, cab, { host: wall('S'), offset: 2 });
check('cabinet in the door swing fails A-R004 and is left where it was put', !rule(bad, 'A-R004').ok && bad.items[0].offset === 2 && rule(bad, 'A-R004').ids.includes(cab));
check('the rejected try left the working record unchanged', r.items[0].host === wall('N'));

// ---- 3 direct editing of openings
const win = r.openings.find((o) => o.kind === 'window').id;
const rwin = A.resizeHosted(r, win, { width: parseFtIn(`5'-0"`), sill: parseFtIn(`2'-6"`) });
const wEl = rwin.openings.find((o) => o.id === win);
check('window resize keeps id and records that the size departs from the library', wEl.width === 5 && wEl.sill === 2.5 && /modified/.test(wEl.size_source));
const rhi = A.resizeHosted(r, win, { sill: 5 });
check('a window head within 6 in of the ceiling fails A-R008', !rule(rhi, 'A-R008').ok);
const door = r.openings.find((o) => o.kind === 'door').id, rdm = A.moveHosted(r, door, { offset: 0.1 }, 0);
check('a door 1-3/16 in from a corner fails A-R002 (4 in end clearance)', !rule(rdm, 'A-R002').ok);

// ---- 4 add and remove: other ids and IFC GlobalIds never change
const g0 = await Promise.all(A.identity(r).ids.map(ifcGuid));
const { record: radd, id: newCab } = A.addHosted(r, 'base_cabinet_24', wall('W'), 6);
const g1 = await Promise.all(A.identity(radd).ids.filter((x) => x !== newCab).map(ifcGuid));
check('adding a cabinet mints one new id and keeps every other id', A.identity(radd).ids.length === id0.ids.length + 1 && eq(A.identity(radd).ids.filter((x) => x !== newCab), A.identity(r).ids));
check('adding a cabinet changes no other IFC GlobalId', eq(g0, g1) && g0.every((g) => /^[0-9A-Za-z_$]{22}$/.test(g)));
const rdel = A.removeHosted(radd, newCab);
check('removing it restores the previous geometry hash', (await A.hashes(rdel)).geometry === (await A.hashes(r)).geometry);

// ---- 5 finishes: material hash only
const hg = await A.hashes(r), rf = A.setFinish(A.setFinish(r, 'cabinet', 'wood_walnut'), 'floor', 'sealed_concrete'), hf = await A.hashes(rf);
check('finish change keeps the geometry hash and changes the material hash', hg.geometry === hf.geometry && hg.material !== hf.material);
r = rf;

// ---- 6 save, reopen, restore, integrity
const v2 = await store.commit(r, hf, 'resized, cabinet moved, walnut, concrete');
check('second save is g2.m1 and links to the first', v2.label === 'g2.m1' && v2.parent_seq === 1);
const reopened = new VersionStore(memoryBackend(backend.dump()), store.assetId), last = await reopened.latest();
check('reopen restores every id, dimension and finish', eq(A.identity(last.record), A.identity(r)));
check('reopened hashes recompute identically', eq(await A.hashes(last.record), last.hashes));
const v3 = await reopened.restore(1, 'tester');
check('restore appends #3 labelled g1.m1 and keeps #2', (await reopened.versions()).length === 3 && v3.label === 'g1.m1' && v3.restored_from === 1);
const vr = await reopened.verify(A.hashes);
check('version chain verifies (3 versions, no problems)', vr.ok && vr.versions === 3, JSON.stringify(vr.problems));
const tampered = backend.dump(); tampered.versions[0].record.room.W = 99;
const vt = await new VersionStore(memoryBackend(tampered), store.assetId).verify(A.hashes);
check('editing a saved version afterwards is detected', !vt.ok && vt.problems.some((p) => /seq 1: record changed/.test(p)), vt.problems[0]);
const dropped = backend.dump(); dropped.versions.splice(0, 1);
const vd = await new VersionStore(memoryBackend(dropped), store.assetId).verify();
check('deleting a saved version is detected', !vd.ok, vd.problems[0]);

// ---- 7 approvals and status claims
let refused = false; try { await reopened.decide({ stage: 'B', hash: hf.geometry, decision: 'approved', by: 'agent' }); } catch { refused = true; }
check('approval without a verified human is refused', refused);
const st = A.setRoom(r, {}); st.items[0].status.maturity = 'construction_ready';
check('construction-ready claim without a human record fails A-R007', !rule(st, 'A-R007').ok);

// ---- 8 v1 records migrate to plan-origin offsets without moving anything
const v1rec = JSON.parse(JSON.stringify(A.sampleRoom())); delete v1rec.offset_ref; delete v1rec.record_version;
v1rec.items[0].offset = 1;    // v1: 1 ft from the NE corner on the north wall
const mig = A.migrate(v1rec);
check('v1 record migrates (north-wall cabinet 1 ft from the east corner -> x = 8 ft)', mig.items[0].offset === 8 && mig.offset_ref === 'plan-origin' && mig.migrated_from === 1);

// ---- 9 ProPorMit plan: read a space, never rewrite the plan, return a change set
const fp = JSON.parse(readFileSync(new URL('../fixtures/ppm_sample_floorplan.json', import.meta.url)));
const fpCopy = JSON.stringify(fp);
const pr = A.roomFromPPM(fp, 'L1', 'OFFICE 101', { projectId: 'fixture', sample: true });
check('reads OFFICE 101 from a ProPorMit-format plan (12 x 14 ft, its door on the north wall)', pr.room.W === 12 && pr.room.D === 14 && pr.openings.length === 1 && A.hostSide(pr, pr.openings[0]) === 'N' && pr.openings[0].offset === 1.5);
const cs0 = A.ppmChangeSet(fp, 'L1', pr);
check('unchanged room: change set only adds mf_ids (no geometry changes)', cs0.length === 2 && cs0.every((c) => c.op === 'add' && /mf_id$/.test(c.path)), JSON.stringify(cs0.map((c) => c.path)));
let pr2 = A.setRoom(pr, { W: 13 }); pr2 = A.moveHosted(pr2, pr2.openings[0].id, { offset: 3 });
const cs1 = A.ppmChangeSet(fp, 'L1', pr2).filter((c) => c.op === 'set');
check('resize + door move: exactly x1 and the door start/end change', eq(cs1.map((c) => [c.path.split('.').pop(), c.to]), [['x1', 13.75], ['start', 3.75], ['end', 6.75]]), JSON.stringify(cs1));
check('the ProPorMit plan object itself was never modified', JSON.stringify(fp) === fpCopy);

// ---- 10 frames and exchange
const p = [12, 14, 9], back = mfToPlan(planToMF(p));
check('plan ft <-> ModelForge m round trip', back.every((v, i) => Math.abs(v - p[i]) < 1e-9));
const ex = await A.toPPMExchange(r);
check('exchange v0.2 carries mf ids, IFC GlobalIds, feet and the disclaimer', ex.schema === 'birco-ppm-exchange-0.2' && ex.units === 'ft' && ex.components.length === 7 && ex.components.every((c) => c.mf_id && c.ifc_guid.length === 22) && /not permit-ready/i.test(ex.disclaimer));

const failed = results.filter((x) => !x.ok).length;
console.log(`\n${results.length - failed}/${results.length} passed`);
if (process.argv[2]) writeFileSync(process.argv[2], JSON.stringify({ test: 'arch_room (record level, v2)', at: new Date().toISOString(), node: process.version, passed: results.length - failed, total: results.length, results }, null, 1));
process.exit(failed ? 1 : 0);
