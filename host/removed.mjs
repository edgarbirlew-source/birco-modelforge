// Delete button (Edgar 2026-11-28): take a model off the Models page and the Workbench picker.
// Nothing is erased: the model's file, versions and looks stay where they are, and the model moves to
// "Deleted models" on the Archive page with a Restore button. One small list on the Railway volume.
// A model linked to the game only leaves ModelForge's lists; the game keeps its own copy.
import { readFile, writeFile, mkdir, rename } from 'node:fs/promises';
import { join } from 'node:path';

const DIR = process.env.MF_REMOVED_DIR || '/data/removed';
const FILE = () => join(DIR, 'removed.json');
// library ids, app builds (job-<id>) and archived ids; nothing that could be a path
const KEY = /^(job-)?[A-Za-z0-9][A-Za-z0-9_.~-]{0,119}$/;

async function readList() {
  try { const d = JSON.parse(await readFile(FILE(), 'utf8')); return { removed: d.removed || {}, log: Array.isArray(d.log) ? d.log : [] }; }
  catch { return { removed: {}, log: [] }; }
}
async function writeList(d) {
  await mkdir(DIR, { recursive: true });
  const tmp = FILE() + '.part'; await writeFile(tmp, JSON.stringify(d, null, 1)); await rename(tmp, FILE());
}
let queue = Promise.resolve(); // one change at a time, so two quick taps never lose an entry
const locked = fn => (queue = queue.then(fn, fn));

async function body(req) {
  let b = ''; for await (const c of req) { b += c; if (b.length > 8192) throw new Error('too large'); }
  try { return JSON.parse(b || '{}'); } catch { return {}; }
}
const clean = (s, n) => String(s ?? '').replace(/[\u0000-\u001f]/g, ' ').trim().slice(0, n);

export async function handleRemoved(req, res, url, { json }) {
  const path = url.pathname;
  if (path === '/api/removed' && req.method === 'GET') { const d = await readList(); return json(res, 200, { removed: d.removed }); }
  if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed.' });
  let b; try { b = await body(req); } catch { return json(res, 413, { error: 'Too large.' }); }
  const key = String(b.key || '');
  if (!KEY.test(key)) return json(res, 400, { error: 'That is not a model ModelForge knows.' });
  if (path === '/api/removed/delete') return locked(async () => {
    const d = await readList(), at = new Date().toISOString();
    const entry = { title: clean(b.title, 200) || key, from: clean(b.from, 40) || 'library', game: clean(b.game, 300), at };
    d.removed[key] = entry; d.log.push({ action: 'delete', key, ...entry }); d.log = d.log.slice(-500);
    await writeList(d); return json(res, 200, { ok: true, key, entry });
  });
  if (path === '/api/removed/restore') return locked(async () => {
    const d = await readList(); const was = d.removed[key];
    if (!was) return json(res, 404, { error: 'That model is not in Deleted models.' });
    delete d.removed[key]; d.log.push({ action: 'restore', key, title: was.title, at: new Date().toISOString() }); d.log = d.log.slice(-500);
    await writeList(d); return json(res, 200, { ok: true, key });
  });
  return json(res, 404, { error: 'Not found.' });
}
