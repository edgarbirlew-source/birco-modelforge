// Move to… (Edgar 2026-11-29: "I also need a way to move models from one category to another", and "I don't have any way to
// move my uploaded models to certain categories"). The owner picks a model on the Models page (one, or several at once) and
// moves it to another category (Characters, Vehicles, …) or to a folder such as "PDF 19 Architectural Specialty
// Interiors/Dental Operatory". The choice is stored per model id in one small list on the Railway volume (same place as
// Deleted models), so it survives redeploys, and the Models page puts the model there instead of its automatic category.
// Nothing about the model itself changes: its file, versions, looks and Approve / Deny decision stay as they are.
// Keys: library ids, app builds (job-<id>) and models uploaded on the Uploads screen (up-<stored name>).
import { readFile, writeFile, mkdir, rename } from 'node:fs/promises';
import { join } from 'node:path';
import { folderOf } from './builds.mjs';

const DIR = () => process.env.MF_CATEGORIES_DIR || '/data/categories';
const FILE = () => join(DIR(), 'moves.json');
export const MOVE_KEY = /^(job-|up-)?[A-Za-z0-9][A-Za-z0-9_.~-]{0,199}$/;
const CAT_ID = /^[a-z][a-z0-9_-]{0,39}$/;
const MAX_KEYS = 200;

/* Where a model goes: an automatic category id ("vehicles"), or "folder:" + a folder path (cleaned the same way as a
   build's `category` input). Empty / null = back to the automatic category. Returns undefined when it is not valid. */
export function placeOf(v) {
  if (v == null) return null;
  const s = String(v).trim();
  if (!s || s === 'auto') return null;
  if (/^folder:/i.test(s)) { const f = folderOf(s.slice(7)); return f ? 'folder:' + f : undefined; }
  return CAT_ID.test(s) && s !== 'auto' ? s : undefined;
}
async function readList() {
  try { const d = JSON.parse(await readFile(FILE(), 'utf8')); return { moves: d.moves || {}, log: Array.isArray(d.log) ? d.log : [] }; }
  catch { return { moves: {}, log: [] }; }
}
async function writeList(d) {
  await mkdir(DIR(), { recursive: true });
  const tmp = FILE() + '.part'; await writeFile(tmp, JSON.stringify(d, null, 1)); await rename(tmp, FILE());
}
let queue = Promise.resolve(); // one change at a time, so two quick moves never lose an entry
const locked = fn => (queue = queue.then(fn, fn));
async function body(req) {
  let b = ''; for await (const c of req) { b += c; if (b.length > 64 * 1024) throw new Error('too large'); }
  try { return JSON.parse(b || '{}'); } catch { return {}; }
}
const clean = (s, n) => String(s ?? '').replace(/[\u0000-\u001f]/g, ' ').trim().slice(0, n);

export async function handleCategories(req, res, url, { json }) {
  const path = url.pathname;
  if (path === '/api/categories' && req.method === 'GET') { const d = await readList(); return json(res, 200, { moves: d.moves }); }
  if (path !== '/api/categories/move') return json(res, 404, { error: 'Not found.' });
  if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed.' });
  let b; try { b = await body(req); } catch { return json(res, 413, { error: 'Too large.' }); }
  const keys = [...new Set(Array.isArray(b.keys) ? b.keys.map(String) : b.key != null ? [String(b.key)] : [])];
  if (!keys.length || keys.length > MAX_KEYS || !keys.every(k => MOVE_KEY.test(k))) return json(res, 400, { error: 'That is not a model ModelForge knows.' });
  const to = placeOf(b.to);
  if (to === undefined) return json(res, 400, { error: 'Pick a category, or type a folder name.' });
  const titles = b.titles && typeof b.titles === 'object' ? b.titles : {};
  return locked(async () => {
    const d = await readList(), at = new Date().toISOString(), out = {};
    for (const key of keys) {
      if (to) { d.moves[key] = { to, at, title: clean(titles[key], 200) || d.moves[key]?.title || key }; out[key] = d.moves[key]; }
      else { delete d.moves[key]; out[key] = null; }
      d.log.push({ action: to ? 'move' : 'auto', key, to, at });
    }
    d.log = d.log.slice(-1000);
    await writeList(d); return json(res, 200, { ok: true, to, moves: out });
  });
}
