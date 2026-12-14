// Upload sets (Edgar 2026-12-13: "very difficult to find them in the uploads ... it needs to be grouped").
// Every file sent together from the Uploads page carries one set id (X-Set). Older files, sent before sets existed,
// are grouped the same way after the fact: one Capture session = one set; otherwise files with the same note sent
// within a few minutes of each other = one set. The owner can rename any set; names live in sets.json on the volume.
import { readFile, writeFile } from 'node:fs/promises';
import { join } from 'node:path';

export const SET_ID = /^[A-Za-z0-9_.-]{4,80}$/;
const GAP_MS = 15 * 60e3;   // files with the same note sent less than 15 minutes apart were one batch

export const cleanSetId = v => SET_ID.test(String(v || '')) ? String(v) : null;
export const cleanSetName = v => String(v ?? '').replace(/[\u0000-\u001f\u007f<>]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 80);

const kindOf = it => /^image\//.test(it.type || '') || /\.(jpe?g|png|webp|gif|heic|heif)$/i.test(it.name) ? 'photo'
  : /\.(glb|gltf|obj|ply|usdz|usdc|fbx|stl)$/i.test(it.name) ? 'model' : 'file';

// items: the flat upload list (any order). names: { setId: name } saved by the owner. Returns sets, newest first.
export function groupUploads(items, names = {}) {
  const asc = [...items].sort((a, b) => a.uploaded.localeCompare(b.uploaded));
  const sets = new Map(); let last = null;   // last implicit set, to join the next file to
  for (const it of asc) {
    let id = it.set || (it.capture?.session ? 'cap-' + it.capture.session : null);
    if (!id) {
      const t = Date.parse(it.uploaded);
      if (last && last.note === (it.note || '') && t - last.t <= GAP_MS) id = last.id;
      else id = 'auto-' + it.name;
      last = { id, note: it.note || '', t };
    }
    let s = sets.get(id);
    if (!s) { s = { id, items: [], from: it.capture?.session ? 'capture' : it.set ? 'upload' : 'earlier' }; sets.set(id, s); }
    s.items.push(it);
  }
  const out = [];
  for (const s of sets.values()) {
    const items = s.items.sort((a, b) => b.uploaded.localeCompare(a.uploaded)), first = items[items.length - 1];
    const note = items.find(x => x.note)?.note || '';
    const counts = { photo: 0, model: 0, file: 0 }; for (const x of items) counts[kindOf(x)]++;
    const when = new Date(first.uploaded);
    const auto = s.from === 'capture' ? 'Capture, ' + items.length + ' photos'
      : note ? note.slice(0, 80)
      : items.length === 1 ? first.original : first.original + ' and ' + (items.length - 1) + ' more';
    out.push({ id: s.id, name: cleanSetName(names[s.id]) || auto, named: !!cleanSetName(names[s.id]), auto_name: auto, note, from: s.from,
      started: first.uploaded, latest: items[0].uploaded, count: items.length, counts, size: items.reduce((n, x) => n + (x.size || 0), 0),
      private: items.some(x => x.private), items, day: when.toISOString().slice(0, 10) });
  }
  return out.sort((a, b) => b.latest.localeCompare(a.latest));
}

const file = dir => join(dir, 'sets.json');
export async function readSetNames(dir) { try { const j = JSON.parse(await readFile(file(dir), 'utf8')); return j && typeof j === 'object' ? j : {}; } catch { return {}; } }
export async function saveSetName(dir, id, name) {
  if (!cleanSetId(id)) return false;
  const names = await readSetNames(dir), n = cleanSetName(name);
  if (n) names[id] = n; else delete names[id];
  await writeFile(file(dir), JSON.stringify(names));
  return true;
}

// Builds moved to the front (Edgar 2026-12-13: "move the 3d curly head character to the front of the builds").
// The newest pin comes first. Kept beside sets.json on the volume.
const PIN_ID = /^[A-Za-z0-9_-]{4,80}$/;
const pinFile = dir => join(dir, 'build-pins.json');
export async function readPins(dir) { try { const j = JSON.parse(await readFile(pinFile(dir), 'utf8')); return Array.isArray(j) ? j.filter(x => PIN_ID.test(x)) : []; } catch { return []; } }
export async function savePin(dir, id, pin) {
  if (!PIN_ID.test(String(id || ''))) return null;
  const pins = (await readPins(dir)).filter(x => x !== id);
  if (pin) pins.unshift(id);
  await writeFile(pinFile(dir), JSON.stringify(pins.slice(0, 100)));
  return pins.slice(0, 100);
}
export const NOT_UPLOADS = new Set(['sets.json', 'build-pins.json']);
