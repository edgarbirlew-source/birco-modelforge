// D1 contract v1 tests (INTEGRATION-CONTRACTS-MODELFORGE-v1 §6). Run: node tests/contract_d1.test.mjs
import { planToMF, mfToPlan, mintId, ifcGuid, canonical, sha256, VersionStore, memoryBackend } from '../core/mf-core.mjs';
import { toMeters, fromMeters, validateGeometryRecord } from '../core/mf-validate.mjs';
let pass = 0, fail = 0;
const ok = (c, m) => { if (c) pass++; else { fail++; console.log('FAIL', m); } };
const near = (a, b, t = 1e-9) => Math.abs(a - b) <= t;

// 1 unit round trip (ft, in, mm, m) within 1e-9 m
for (const u of ['m', 'mm', 'ft', 'in']) for (const v of [0, 1, 12.5, 0.0625, 1234.5678]) ok(near(toMeters(fromMeters(toMeters(v, u), u), u), toMeters(v, u)), `unit round trip ${v}${u}`);
ok(toMeters(1, 'ft') === 0.3048 && toMeters(1, 'in') === 0.0254 && toMeters(1, 'mm') === 0.001, 'exact conversion factors');
let threw = false; try { toMeters(1, 'yd'); } catch { threw = true; } ok(threw, 'unknown units throw');

// 2 frame round trip, 8 vectors; expected values written by hand from (x,y,z)ft -> (0.3048x, 0.3048z, -0.3048y)m
const V = [
  [[0, 0, 0], [0, 0, 0]], [[1, 0, 0], [0.3048, 0, 0]], [[0, 1, 0], [0, 0, -0.3048]], [[0, 0, 1], [0, 0.3048, 0]],
  [[10, 20, 8], [3.048, 2.4384, -6.096]], [[-5, 2.5, 1], [-1.524, 0.3048, -0.762]],
  [[30, 100, 9], [9.144, 2.7432, -30.48]], [[0.5, 0.25, 0.125], [0.1524, 0.0381, -0.0762]],
];
V.forEach(([ft, m], i) => {
  const a = planToMF(ft); ok(a.every((x, k) => near(x, m[k], 1e-9)), `vector ${i} plan->mf`);
  const b = mfToPlan(m); ok(b.every((x, k) => near(x, ft[k], 1e-9)), `vector ${i} mf->plan`);
  const c = mfToPlan(planToMF(ft)); ok(c.every((x, k) => near(x, ft[k], 1e-9)), `vector ${i} round trip`);
});

// 3 ID stability: ids minted once, GlobalId depends only on mf_id
const ids = Array.from({ length: 50 }, () => mintId('cmp'));
ok(new Set(ids).size === 50, 'minted ids unique');
const g1 = await Promise.all(ids.map(ifcGuid));
const g2 = await Promise.all([...ids].reverse().map(ifcGuid)); g2.reverse();
ok(g1.every((g, i) => g === g2[i]), 'GlobalId unchanged by reorder');
ok(g1.every((g) => g.length === 22), 'GlobalId is 22 chars');
ok(new Set(g1).size === 50, 'GlobalIds unique');
const sub = await Promise.all(ids.slice(10).map(ifcGuid)); ok(sub.every((g, i) => g === g1[i + 10]), 'GlobalId unchanged by removing elements');

// 4 hash separation
const rec = { schema: 'birco-geom-1', mf_id: ids[0], units: 'm', frame: 'mf-m-yup', parts: [{ mf_id: ids[1], verts: [0, 0, 0, 1, 0, 0, 0, 1, 0] }], material: { color: '#aa0000' } };
const gh = async (r) => sha256(canonical({ ...r, material: undefined }));
const mh = async (r) => sha256(canonical(r.material));
const base = { g: await gh(rec), m: await mh(rec) };
const mat = { ...rec, material: { color: '#00aa00' } };
ok((await gh(mat)) === base.g && (await mh(mat)) !== base.m, 'material change keeps geometry hash');
const geo = { ...rec, parts: [{ mf_id: ids[1], verts: [0, 0, 0, 2, 0, 0, 0, 1, 0] }] };
ok((await gh(geo)) !== base.g && (await mh(geo)) === base.m, 'geometry change alters geometry hash only');

// 5 save/reload fidelity + append-only chain
const store = new VersionStore(memoryBackend(), 'asset1');
await store.commit(rec, base, 'v1'); await store.commit(mat, { g: base.g, m: await mh(mat) }, 'mat');
const reloaded = new VersionStore(memoryBackend(JSON.parse(JSON.stringify(store.b.dump()))), 'asset1');
const lv = await reloaded.versions();
ok(lv.length === 2 && canonical(lv[0].record) === canonical(rec) && lv[0].record.parts[0].mf_id === ids[1], 'reload keeps ids and record');
ok((await reloaded.verify()).ok, 'chain verifies after reload');
const tampered = JSON.parse(JSON.stringify(store.b.dump())); tampered.versions[0].record.units = 'ft';
ok(!(await new VersionStore(memoryBackend(tampered), 'asset1').verify()).ok, 'tampered version detected');

// 6 validation rejects
ok(validateGeometryRecord(rec).length === 0, 'valid record accepted');
ok(validateGeometryRecord({ ...rec, parts: [{ verts: [NaN] }] }).length > 0, 'NaN rejected');
ok(validateGeometryRecord({ ...rec, parts: [{ verts: [Infinity] }] }).length > 0, 'Infinity rejected');
const { units, ...nou } = rec; ok(validateGeometryRecord(nou).length > 0, 'missing units rejected');
const { frame, ...nof } = rec; ok(validateGeometryRecord(nof).length > 0, 'missing frame rejected');
ok(validateGeometryRecord({ ...rec, frame: 'c3-unknown' }).length > 0, 'unknown frame rejected');
ok(validateGeometryRecord({ ...rec, units: 'yd' }).length > 0, 'unknown units rejected');

console.log(`${pass}/${pass + fail} passed`); process.exit(fail ? 1 : 0);
