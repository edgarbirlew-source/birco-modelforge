/* Animal library: data rules shared by the page and the node tests (no browser, no three.js).

   Where the list comes from:
   - /animals/registry.json (the registry lane: tools/animal_registry.py) when it is there: { version, groups, animals }.
   - otherwise /animals/roster.json (Edgar's work-order list) joined to the creatures in /models/library.json.
   Either way every library creature shows up, also one no list names yet (it goes to "Other animals").
   Older versions come from library.json and archive.json: same animal key = same animal (cr2_trex_v2, cr2_trex_v1, cr_trex_v1). */

export const RIGS = {
  quadruped: 'Four-legged', primate: 'Primate', biped: 'Two-legged', bird: 'Bird', reptile: 'Reptile', snake: 'Snake and legless',
  fish: 'Fish', marine_mammal: 'Marine mammal', insect: 'Insect', multi_legged: 'Many-legged', tentacled: 'Tentacled',
};
export const norm = s => String(s || '').toLowerCase().replace(/[^a-z0-9]/g, '');
/* cr2_black_bear_v4 -> blackbear; elk_v3 -> elk; cr_longneck_v1 -> longneck */
export const modelKey = id => norm(String(id || '').replace(/^cr2?_/, '').replace(/_v\d+$/, '').replace(/^cr2?$/, ''));
export const versionOf = id => { const m = /_v(\d+)$/.exec(String(id || '')); return m ? +m[1] : 1; };
const keysOf = a => [norm(a.id), norm(a.name), ...(a.match || []).map(norm), ...(a.aliases || []).map(norm)].filter(Boolean);

/* QC from a model's checks ([name, true|false|null]). */
export function qcOf(checks = []) {
  const fail = checks.filter(c => c[1] === false).length, wait = checks.filter(c => c[1] == null).length, pass = checks.filter(c => c[1] === true).length;
  const look = checks.find(c => /look review|look check|owner look/i.test(c[0]));
  return { pass, fail, wait, total: checks.length, look: look ? look[1] : undefined,
    label: fail ? `${fail} check${fail === 1 ? '' : 's'} failed` : wait ? `${wait} waiting` : checks.length ? 'Checks pass' : 'No checks yet',
    cls: fail ? 'bad' : wait ? 'warn' : checks.length ? 'ok' : 'warn' };
}

/* The animal status shown on a card. */
export function statusOf(a) {
  if (a.registryStatus === 'approved' || a.qc?.look === true) return { id: 'approved', label: 'Look approved', cls: 'ok' };
  if (!a.model) return { id: 'planned', label: a.registryStatus === 'building' ? 'Being built' : 'Planned', cls: 'warn' };
  if (a.qc?.fail) return { id: 'waiting', label: a.qc.label, cls: 'bad' };
  return { id: 'waiting', label: 'Waiting for review', cls: 'warn' };
}

/* Join the list (registry or roster) to the library models. Returns { groups, animals, source }. */
/* Rejected kit-built animals (recon/creatures ckit.py, ids cr_*: Edgar 2026-11-28 "Your animals are terrible") and
   anything deleted (Archive > Deleted models) never show on the animal page, not even as an older version. */
export const isKit = m => /^cr_/.test(String(m?.id || '')) || /creature kit|ckit\.py/i.test(String(m?.source || ''));
export function buildCatalog({ registry = null, roster = null, library = { models: [] }, archive = { models: [] }, removed = new Set() }) {
  const list = registry || roster || { groups: [], animals: [] };
  const groups = [...(list.groups || [])];
  const ok = m => !removed.has(m.id) && !isKit(m);
  const libCreatures = (library.models || []).filter(m => (m.category === 'creatures' || m.kind === 'creature') && ok(m));
  const libById = Object.fromEntries((library.models || []).map(m => [m.id, m]));
  const fix = (u, base) => !u ? '' : /^(\/|https?:)/.test(u) ? u : base + u;
  const asModel = (m, where) => m && ({ ...m, glb: fix(m.glb, '/models/'), thumb: fix(m.thumb, '/models/'), photos: (m.photos || []).map(p => fix(p, '/models/')), where });
  // every stored version of an animal, newest first
  const allVersions = [...libCreatures.map(m => asModel(m, 'library')), ...(archive.models || []).filter(m => (m.category === 'creatures' || /^cr2?_/.test(m.id) || /^elk_/.test(m.id)) && ok(m)).map(m => asModel(m, 'archive'))];
  const animals = (list.animals || []).map(a => ({ ...a, keys: keysOf(a), registryStatus: a.status || null, versions: [] }));
  const byKey = new Map(); for (const a of animals) for (const k of a.keys) if (!byKey.has(k)) byKey.set(k, a);
  const owner = id => {
    const k = modelKey(id); if (byKey.has(k)) return byKey.get(k);
    for (const [kk, a] of byKey) if (kk.length > 3 && (k.endsWith(kk) || k.startsWith(kk))) return a; // e.g. whitetaildeer ~ deer, grizzly ~ grizzlybear
    return null;
  };
  // registry ties a model by id first
  for (const a of animals) for (const id of [a.models?.realistic, a.models?.stylized, ...(a.versions || []).map(v => v.id)].filter(Boolean)) byKey.set('id:' + id, a);
  let other = null;
  for (const v of allVersions) {
    let a = byKey.get('id:' + v.id) || owner(v.id);
    if (!a) { // a library creature no list names: still show it
      if (!other) { other = { id: 'other', label: 'Other animals' }; groups.push(other); }
      a = { id: modelKey(v.id), name: v.title.replace(/\s*\(.*\)\s*$/, ''), group: 'other', rig: 'quadruped', keys: [modelKey(v.id)], versions: [] };
      animals.push(a); for (const k of a.keys) byKey.set(k, a);
    }
    a.versions.push(v);
  }
  for (const a of animals) {
    const reg = (a.versions || []).filter(v => !v.where); // registry version rows ({id,date,note}) not yet matched
    a.versions = (a.versions || []).filter(v => v.where);
    for (const r of reg) if (!a.versions.some(v => v.id === r.id) && libById[r.id] && ok(libById[r.id])) a.versions.push(asModel(libById[r.id], 'library'));
    a.versions.sort((x, y) => (x.where === y.where ? 0 : x.where === 'library' ? -1 : 1) || String(y.date || '').localeCompare(String(x.date || '')) || versionOf(y.id) - versionOf(x.id) || (/^cr2_/.test(y.id) - /^cr2_/.test(x.id)));
    const want = a.models?.realistic && a.versions.find(v => v.id === a.models.realistic);
    // the finished version: the registry's pick, else the newest library one that is not a raw preview
    a.model = want || a.versions.find(v => v.where === 'library' && v.use !== 'preview') || a.versions.find(v => v.where === 'library') || null;
    a.stylized = a.models?.stylized && libById[a.models.stylized] && ok(libById[a.models.stylized]) ? asModel(libById[a.models.stylized], 'library') : null;
    a.qc = a.model ? qcOf(a.model.checks) : null;
    a.status = statusOf(a);
    a.search = norm([a.name, a.species, a.id, ...(a.match || []), ...(a.aliases || []), groups.find(g => g.id === a.group)?.label, RIGS[a.rig], a.model?.title].join(' '));
  }
  return { groups, animals, source: registry ? 'registry' : 'roster' };
}

export function filterAnimals(animals, { q = '', group = '', status = '', rig = '' } = {}) {
  const words = String(q).toLowerCase().split(/\s+/).map(norm).filter(Boolean);
  return animals.filter(a => (!group || a.group === group) && (!rig || a.rig === rig) &&
    (!status || (status === 'built' ? !!a.model : status === 'planned' ? !a.model : a.status.id === status)) &&
    words.every(w => a.search.includes(w)));
}

/* Body part for a tapped point: from the bone that moves it most, or the mesh it is on (eyes, teeth, tongue ...). */
export function partOf(meshName, boneName) {
  const m = String(meshName || '').toLowerCase(), b = String(boneName || '').toLowerCase();
  if (/eye/.test(m)) return 'Eyes';
  if (/teeth|tooth|tusk|fang/.test(m)) return 'Teeth';
  if (/tongue/.test(m)) return 'Tongue';
  if (/lip|mouth|throat/.test(m) || /^jaw/.test(b)) return 'Mouth and jaw';
  if (/^(head|skull|snout)/.test(b)) return 'Head';
  if (/^neck/.test(b)) return 'Neck';
  if (/^tail/.test(b)) return 'Tail';
  if (/^wing/.test(b)) return 'Wings';
  if (/^fin/.test(b)) return 'Fins';
  if (/^arm|hand|finger/.test(b)) return 'Arms and hands';
  if (/(ankle|foot|paw|toe|hoof)/.test(b)) return /^leg[a-z]*f/.test(b) ? 'Front feet' : /^leg[a-z]*r/.test(b) ? 'Back feet' : 'Feet';
  if (/^leg/.test(b)) return /^legf/.test(b) ? 'Front legs' : /^legr/.test(b) ? 'Back legs' : 'Legs';
  if (/^(chest)/.test(b)) return 'Chest and shoulders';
  if (/^(hips|pelvis)/.test(b)) return 'Hips and back';
  return 'Body';
}
export const PARTS = ['Whole animal', 'Head', 'Eyes', 'Ears', 'Nose and nostrils', 'Mouth and jaw', 'Teeth', 'Tongue', 'Neck', 'Chest and shoulders', 'Body', 'Hips and back', 'Front legs', 'Back legs', 'Feet', 'Tail', 'Wings', 'Horns and antlers', 'Fur, skin and colour'];

/* Clips that are mostly the face (shown under Faces too). */
export const FACE_CLIP = /roar|snarl|growl|blink|yawn|chew|eat|drink|pant|sleep|smile|happy|sad|angry|scared|surprise|curious|confus|friend|sweet|excite|defens|attack|threat|squint|look|mouth|teeth|swallow|bark|howl|hiss|talk|viseme|expr/i;

/* The text that goes to the builder: the targeted fix, and what must not change. */
export function fixNote({ animal, model, part, note, only, clip, expression }) {
  const lines = [`Animal library fix request: ${animal}${model ? ` (${model})` : ''}.`, `Part: ${part || 'not picked'}.`, `What is wrong: ${String(note || '').trim()}`];
  if (only && part && part !== 'Whole animal') lines.push(`Change only the ${part.toLowerCase()}. Keep every other part, the rig, the moves and the colours exactly as they are; do not rebuild the animal.`);
  if (clip || expression) lines.push(`Seen while showing: ${[clip && 'move ' + clip, expression].filter(Boolean).join(', ')}.`);
  return lines.join('\n');
}
