// Owner-only instructions queue. It does not run a generator, share audio, or publish models.
import { createHash, randomUUID } from 'node:crypto';
import { createReadStream } from 'node:fs';
import { link, mkdir, readFile, readdir, stat, unlink, writeFile } from 'node:fs/promises';
import { join } from 'node:path';

const DIR = process.env.MF_CORRECTIONS_DIR || '/data/corrections';
const GEN = process.env.MF_GEN_DIR || '/data/gen';
const ID = /^[a-z0-9][a-z0-9_-]{0,79}$/i;
const RUN = /^\d{8}T\d{6}Z-[a-f0-9]{6}$/;
const UUID = /^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/i;
const DATE_LIMIT = 150;
const MAX_BYTES = 30000;
const shaMemo = new Map();
async function jsonFile(file) { return JSON.parse(await readFile(file, 'utf8')); }
async function modelSHA(file) {
  const st = await stat(file);
  if (!st.isFile()) return null;
  const key = st.mtimeMs + ':' + st.size, old = shaMemo.get(file);
  if (old?.key === key) return old.sha256;
  const h = createHash('sha256');
  for await (const b of createReadStream(file)) h.update(b);
  const sha256 = h.digest('hex');
  if (shaMemo.size > 160) shaMemo.clear();
  shaMemo.set(file, { key, sha256 });
  return sha256;
}

async function findModel(root, source, id) {
  let file, title;
  if (source === 'library' && ID.test(id)) {
    const catalog = await jsonFile(join(root, 'models/library.json'));
    const item = catalog.models.find(m => m.id === id);
    if (!item || !/^data\/[a-z0-9][a-z0-9_.-]{0,90}\.glb$/i.test(item.glb)) return null;
    file = join(root, 'models', item.glb); title = item.title;
  } else if (source === 'workbench' && ID.test(id)) {
    // A model explicitly offered by the production vehicle viewer, not an arbitrary upload.
    const html = await readFile(join(root, 'workbench/gt40.html'), 'utf8');
    const opt = Array.from(html.matchAll(/<option value="([a-z0-9_]+)">([^<]+)<\/option>/gi)).find(m => m[1] === id);
    if (!opt || !/^gt40_/.test(id)) return null;
    file = join(root, 'workbench/data', id + '.glb'); title = opt[2];
  } else if (source === 'generated' && RUN.test(id)) {
    const job = await jsonFile(join(GEN, id, 'job.json'));
    if (job.id !== id || job.status !== 'succeeded') return null;
    file = join(GEN, id, 'model.glb'); title = job.name || 'Generated model';
  } else return null;
  const sha256 = await modelSHA(file);
  return sha256 ? { source, id, title: String(title || id).slice(0, 140), sha256 } : null;
}

async function loadRequests(id, source) {
  const names = await readdir(DIR).catch(err => { if (err.code === 'ENOENT') return []; throw err; });
  // Include past source hashes, so a previous request remains visible after a library update.
  const rows = await Promise.all(names.filter(n => n.endsWith('.json') && UUID.test(n.slice(0, -5))).map(n => jsonFile(join(DIR, n))));
  return rows.filter(x => x.model?.id === id && x.model?.source === source).sort((a, b) => b.created.localeCompare(a.created)).slice(0, DATE_LIMIT);
}

async function addRequest(record) {
  await mkdir(DIR, { recursive: true, mode: 0o700 });
  const path = join(DIR, record.id + '.json'), temporary = join(DIR, '.' + randomUUID() + '.tmp');
  await writeFile(temporary, JSON.stringify(record) + '\n', { flag: 'wx', mode: 0o600 });
  try { await link(temporary, path); return { record, fresh: true }; }
  catch (err) {
    if (err.code !== 'EEXIST') throw err;
    const prior = await jsonFile(path);
    if (prior.model?.source !== record.model.source || prior.model.id !== record.model.id || prior.model.sha256 !== record.model.sha256 || prior.instructions !== record.instructions) return null;
    return { record: prior, fresh: false };
  } finally { await unlink(temporary).catch(() => {}); }
}

async function bodyJSON(req) {
  let length = 0; const pieces = [];
  for await (const chunk of req) {
    length += chunk.length;
    if (length > MAX_BYTES) {
      // Finish consuming this bounded request without storing any additional bytes.
      pieces.length = 0;
    } else pieces.push(chunk);
  }
  if (length > MAX_BYTES) throw new RangeError('too large');
  return JSON.parse(Buffer.concat(pieces).toString('utf8'));
}

export async function handleCorrections(req, res, url, { json, root }) {
  if (url.pathname !== '/api/corrections') return json(res, 404, { error: 'Not found.' });
  if (req.method !== 'GET' && req.method !== 'POST') return json(res, 405, { error: 'Method not allowed.' });
  let b = null;
  if (req.method === 'POST') {
    if (!/^application\/json(?:\s*;|$)/i.test(String(req.headers['content-type'] || ''))) return json(res, 415, { error: 'Use JSON.' });
    try { b = await bodyJSON(req); }
    catch (e) { return json(res, e instanceof RangeError ? 413 : 400, { error: 'Invalid correction request.' }); }
    if (!b || typeof b.source !== 'string' || typeof b.modelId !== 'string' || typeof b.sourceSha256 !== 'string' ||
      typeof b.instructions !== 'string' || typeof b.requestId !== 'string' || !UUID.test(b.requestId)) return json(res, 400, { error: 'Model, revision, description and request ID are required.' });
    if (b.instructions.length > 2400 || !b.instructions.trim()) return json(res, 400, { error: 'Enter correction instructions, up to 2,400 characters.' });
  }
  const source = b ? b.source : url.searchParams.get('source') || '';
  const id = b ? b.modelId : url.searchParams.get('modelId') || '';
  try {
    const model = await findModel(root, source, id).catch(err => { if (err.code === 'ENOENT') return null; throw err; });
    if (!model) return json(res, 404, { error: 'Choose a saved model that still exists.' });
    if (!b) return json(res, 200, { model, corrections: await loadRequests(id, source) });
    if (model.sha256 !== b.sourceSha256) return json(res, 409, { error: 'The model version changed. Reload and review the model before saving your correction.' });
    const instructions = b.instructions.trim();
    const entry = await addRequest({ id: b.requestId, model, instructions, state: 'saved_not_run', created: new Date().toISOString() });
    return entry ? json(res, entry.fresh ? 201 : 200, { correction: entry.record }) : json(res, 409, { error: 'That request was already used for a different correction.' });
  } catch (err) {
    console.error('correction store:', err.code || err.name);
    return json(res, 503, { error: 'Could not reach saved corrections. Nothing was started.' });
  }
}
