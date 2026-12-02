/* Touch-up versions (Edgar 2026-11-30: "Can I correct issues on Cohen inside the software? Like his white hands? His holes
   in his eyes? His chin?"). The Workbench Touch up tools (Fix skin brush, Smooth, Fill hole) save their edits here as a
   new version: per-point colours, small point moves and filled holes, by piece. Append-only: the model file and every
   earlier version are never rewritten; version 0 is the original.
   GET  /api/touchup?source&modelId                  current edits + version list
   POST /api/touchup        {source, modelId, sourceSha256, edits, note}  -> new version
   POST /api/touchup/restore {source, modelId, version}  (0 = original) */
import { randomUUID } from 'node:crypto';
import { mkdir, readFile, rename, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { findModel } from './corrections.mjs';

const DIR = process.env.MF_TOUCHUP_DIR || '/data/touchup';
const MAX_BODY = 8 * 1024 * 1024, MAX_PIECES = 64, MAX_POINTS = 400000, MAX_FILL = 60000;
export const TOUCHUP_FORMAT = 'modelforge-touchup/1';
const tdir = (source, id) => join(DIR, source + '__' + id);
const safe = s => typeof s === 'string' && /^[A-Za-z0-9_.:-]{1,160}$/.test(s);
async function loadIndex(source, id) { try { return JSON.parse(await readFile(join(tdir(source, id), 'index.json'), 'utf8')); } catch (e) { if (e.code === 'ENOENT') return { current: 0, versions: [] }; throw e; } }
async function saveIndex(source, id, ix) { const d = tdir(source, id), t = join(d, '.' + randomUUID() + '.tmp'); await mkdir(d, { recursive: true, mode: 0o700 }); await writeFile(t, JSON.stringify(ix)); await rename(t, join(d, 'index.json')); }
const summary = v => ({ n: v.n, created: v.created, note: v.note, pieces: v.edits.pieces.length, points: v.edits.pieces.reduce((s, p) => s + (p.ci?.length || 0) + (p.mi?.length || 0), 0) });
const ints = (a, max) => Array.isArray(a) && a.every(x => Number.isInteger(x) && x >= 0 && x < max);
const nums = (a, lo, hi) => Array.isArray(a) && a.every(x => typeof x === 'number' && Number.isFinite(x) && x >= lo && x <= hi);

/* Keep only well-formed edits: {pieces:[{key, count, ci:[point], c:[r,g,b,...], mi:[point], m:[dx,dy,dz,...], fill:[a,b,c,...]}]} */
export function cleanEdits(e) {
  if (!e || !Array.isArray(e.pieces) || !e.pieces.length) throw new Error('Nothing is touched up yet. Use Fix skin, Smooth or Fill hole first.');
  if (e.pieces.length > MAX_PIECES) throw new Error('Too many pieces in one touch-up.');
  let total = 0; const pieces = [];
  for (const p of e.pieces) {
    if (!p || typeof p.key !== 'string' || p.key.length > 200 || !Number.isInteger(p.count) || p.count < 1 || p.count > 5e6) throw new Error('A touched-up piece is not on this model.');
    const q = { key: p.key, count: p.count };
    if (p.ci?.length) { if (!ints(p.ci, p.count) || !nums(p.c, 0, 1) || p.c.length !== p.ci.length * 3) throw new Error('The skin colours are damaged.'); q.ci = p.ci; q.c = p.c.map(x => Math.round(x * 1000) / 1000); }
    if (p.mi?.length) { if (!ints(p.mi, p.count) || !nums(p.m, -0.05, 0.05) || p.m.length !== p.mi.length * 3) throw new Error('The smoothing is damaged (moves are limited to 5 cm).'); q.mi = p.mi; q.m = p.m.map(x => Math.round(x * 1e5) / 1e5); }
    if (p.fill?.length) { if (!ints(p.fill, p.count) || p.fill.length % 3 || p.fill.length > MAX_FILL) throw new Error('A filled hole is damaged.'); q.fill = p.fill; }
    total += (q.ci?.length || 0) + (q.mi?.length || 0) + (q.fill?.length || 0) / 3;
    if (q.ci || q.mi || q.fill) pieces.push(q);
  }
  if (!pieces.length) throw new Error('Nothing is touched up yet. Use Fix skin, Smooth or Fill hole first.');
  if (total > MAX_POINTS) throw new Error('This touch-up is too large to save in one version.');
  return { format: TOUCHUP_FORMAT, pieces };
}

async function body(req) { let n = 0; const c = []; for await (const x of req) { n += x.length; if (n > MAX_BODY) throw new RangeError('too large'); c.push(x); } return JSON.parse(Buffer.concat(c).toString('utf8')); }

export async function handleTouchup(req, res, url, { json, root }) {
  const p = url.pathname;
  try {
    if (req.method === 'GET') {
      if (p !== '/api/touchup') return json(res, 404, { error: 'Not found.' });
      const source = url.searchParams.get('source') || '', id = url.searchParams.get('modelId') || '';
      if (!safe(source) || !safe(id)) return json(res, 400, { error: 'Choose a model.' });
      const t = await findModel(root, source, id).catch(e => { if (e.code === 'ENOENT') return null; throw e; });
      if (!t) return json(res, 404, { error: 'Choose a saved model that still exists.' });
      const ix = await loadIndex(source, id), cur = ix.versions.find(v => v.n === ix.current) || null;
      return json(res, 200, { current: ix.current, edits: cur && cur.baseSha256 === t.info.sha256 ? cur.edits : null, stale: !!cur && cur.baseSha256 !== t.info.sha256, versions: ix.versions.map(summary) });
    }
    if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed.' });
    if (!/^application\/json/i.test(String(req.headers['content-type'] || ''))) return json(res, 415, { error: 'Use JSON.' });
    let b; try { b = await body(req); } catch (e) { return json(res, e instanceof RangeError ? 413 : 400, { error: 'This touch-up is too large or damaged.' }); }
    if (!safe(b.source) || !safe(b.modelId)) return json(res, 400, { error: 'Choose a model.' });
    const t = await findModel(root, b.source, b.modelId).catch(e => { if (e.code === 'ENOENT') return null; throw e; });
    if (!t) return json(res, 404, { error: 'Choose a saved model that still exists.' });
    const ix = await loadIndex(b.source, b.modelId);
    if (p === '/api/touchup/restore') {
      if (!Number.isInteger(b.version) || b.version < 0 || (b.version && !ix.versions.some(v => v.n === b.version))) return json(res, 404, { error: 'That version is not available.' });
      ix.current = b.version; await saveIndex(b.source, b.modelId, ix);
      return json(res, 200, { ok: true, current: ix.current, edits: ix.versions.find(v => v.n === ix.current)?.edits || null });
    }
    if (p !== '/api/touchup') return json(res, 404, { error: 'Not found.' });
    if (b.sourceSha256 !== t.info.sha256) return json(res, 409, { error: 'The model changed since you opened it. Reload, then touch it up again.' });
    let edits; try { edits = cleanEdits(b.edits); } catch (e) { return json(res, 400, { error: e.message }); }
    const n = ix.versions.reduce((m, v) => Math.max(m, v.n), 0) + 1;
    ix.versions.push({ n, created: new Date().toISOString(), note: String(b.note || '').trim().slice(0, 120) || 'Touch-up ' + n, edits, baseSha256: t.info.sha256 });
    ix.current = n; await saveIndex(b.source, b.modelId, ix);
    return json(res, 201, { ok: true, current: n, versions: ix.versions.map(summary) });
  } catch (e) { console.error('touchup:', e.code || e.name, e.message); return json(res, 503, { error: 'Could not reach saved touch-ups. Nothing was changed.' }); }
}
