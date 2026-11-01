// Test 2 (architectural) at the record level: node tests/arch_room.test.mjs [out.json]
// Same steps the browser test drives through the UI, run against the shared core with no DOM.
import { VersionStore, memoryBackend, planToMF, mfToPlan } from '../core/mf-core.mjs';
import * as A from '../domains/arch/room.mjs';
import { writeFileSync } from 'node:fs';

const results = [];
const check = (name, ok, detail = '') => { results.push({ name, ok: !!ok, detail }); console.log((ok ? 'PASS ' : 'FAIL ') + name + (detail ? '  ' + detail : '')); };
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const allOk = (r) => A.validate(r).every((x) => x.ok);

let r = A.sampleRoom();
const id0 = A.identity(r), h0 = await A.hashes(r);
check('sample room validates (A-R001..R007)', allOk(r), A.validate(r).filter((x) => !x.ok).map((x) => x.rule).join(','));
check('sample has 4 walls, a door, a window, a cabinet', r.walls.length === 4 && r.openings.some((o) => o.kind === 'door') && r.openings.some((o) => o.kind === 'window') && r.items.length === 1);

const backend = memoryBackend(), store = new VersionStore(backend, r.project.id + '/' + r.room.id);
const v1 = await store.commit(r, h0, 'sample created');
check('first save is g1.m1', v1.label === 'g1.m1');

// 1. modify room dimensions
r = A.setRoom(r, { W: 14, D: 15.5 });
const id1 = A.identity(r);
check('resize keeps every component id', eq(id0.ids, id1.ids));
check('resize keeps door, window and cabinet dimensions and offsets', eq(id0.dims.openings, id1.dims.openings) && eq(id0.dims.items, id1.dims.items));
check('resize changes the room only', eq(id1.dims.room, [14, 15.5, 9, 0.375]));
check('resized room validates', allOk(r));

// 2. move the cabinet (along its wall, then to another wall)
const cab = r.items[0].id, north = r.walls.find((w) => w.side === 'N').id, south = r.walls.find((w) => w.side === 'S').id;
r = A.moveHosted(r, cab, { offset: 6.04 });
check('move snaps to 1 in and keeps the cabinet on its wall', Math.abs(r.items[0].offset - 6.0) < 1e-9 && r.items[0].host === north, `offset ${r.items[0].offset}`);
const bad = A.moveHosted(r, cab, { host: south, offset: 2 });
const r4 = A.validate(bad).find((x) => x.rule === 'A-R004');
check('cabinet in the door swing is reported, not silently moved', !r4.ok && bad.items[0].offset === 2 && r4.ids.includes(cab));
check('the rejected try left the working record unchanged', r.items[0].host === north);
const before = r.items.map((i) => [i.width, i.depth, i.height]);
check('move keeps the cabinet size', eq(before, [[3, 2, 3]]));

// 3. change a finish: material hash moves, geometry hash does not
const hg = await A.hashes(r), rf = A.setFinish(r, 'cabinet', 'wood_walnut'), hf = await A.hashes(rf);
check('finish change keeps the geometry hash', hg.geometry === hf.geometry);
check('finish change changes the material hash', hg.material !== hf.material);
r = rf;

// 4. save and reopen (a new store over the persisted data = a fresh session)
const v2 = await store.commit(r, hf, 'resized, cabinet moved, walnut');
check('second save is a new geometry label', v2.label === 'g2.m1', v2.label);
const reopened = new VersionStore(memoryBackend(backend.dump()), store.assetId), last = await reopened.latest();
const idR = A.identity(last.record);
check('reopen restores every id', eq(idR.ids, id0.ids));
check('reopen restores every dimension', eq(idR.dims, A.identity(r).dims));
check('reopen restores finishes', eq(idR.finishes, r.finishes));
check('reopened hashes recompute identically', eq(await A.hashes(last.record), last.hashes));

// 5. restore is a new version, never an overwrite
const v3 = await reopened.restore(1, 'tester');
const all = await reopened.versions();
check('restore appends (3 versions) and reuses the g1.m1 label', all.length === 3 && v3.label === 'g1.m1' && v3.restored_from === 1);
check('earlier versions are untouched', all[1].hashes.geometry === hf.geometry);

// 6. approvals: AI cannot approve; rejection needs a reason
let refused = false; try { await reopened.decide({ stage: 'B', hash: hf.geometry, decision: 'approved', by: 'agent' }); } catch { refused = true; }
check('approval without a verified human is refused', refused);
let noReason = false; try { await reopened.decide({ stage: 'B', hash: hf.geometry, decision: 'rejected', by: 'owner', verifiedHuman: true }); } catch { noReason = true; }
check('rejection without a reason is refused', noReason);
const st = A.setRoom(r, {}); st.items[0].status.maturity = 'construction_ready';
check('construction-ready claim without a human record fails A-R007', !A.validate(st).find((x) => x.rule === 'A-R007').ok);

// 7. frames and exchange
const p = [12, 14, 9], back = mfToPlan(planToMF(p));
check('plan ft <-> ModelForge m round trip', back.every((v, i) => Math.abs(v - p[i]) < 1e-9));
const ex = A.toPPMExchange(r);
check('ProPorMit exchange carries ids, units ft and the disclaimer', ex.units === 'ft' && ex.components.length === 7 && ex.components.every((c) => c.mf_id) && /not permit-ready/i.test(ex.disclaimer));

const failed = results.filter((x) => !x.ok).length;
console.log(`\n${results.length - failed}/${results.length} passed`);
if (process.argv[2]) writeFileSync(process.argv[2], JSON.stringify({ test: 'arch_room (record level)', at: new Date().toISOString(), node: process.version, results }, null, 1));
process.exit(failed ? 1 : 0);
