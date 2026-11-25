// Owner-only request and deterministic mesh preview. No paid generators or automatic publishing.
import { createHash, randomUUID } from 'node:crypto';
import { createReadStream } from 'node:fs';
import { link, mkdir, readFile, readdir, stat, unlink, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { repairSingleSeam } from './mesh-repair.mjs';

const DIR = process.env.MF_CORRECTIONS_DIR || '/data/corrections';
const GEN = process.env.MF_GEN_DIR || '/data/gen';
const ID = /^[a-z0-9][a-z0-9_-]{0,79}$/i;
const RUN = /^\d{8}T\d{6}Z-[a-f0-9]{6}$/;
const UUID = /^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/i;
const DATE_LIMIT = 150;
const MAX_BYTES = 30000;
const shaMemo = new Map();
let activeRepair = false;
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
  return sha256 ? { info: { source, id, title: String(title || id).slice(0, 140), sha256 }, file } : null;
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
    if (!sameRequest(prior, record)) return null;
    return { record: prior, fresh: false };
  } finally { await unlink(temporary).catch(() => {}); }
}

const sameRequest = (prior,now)=>prior.model?.source===now.model.source && prior.model.id===now.model.id && prior.model.sha256===now.model.sha256 && prior.instructions===now.instructions;
async function priorRequest(id) {
  return jsonFile(join(DIR,id+'.json')).catch(err=>{if(err.code==='ENOENT')return null;throw err;});
}
function repairMode(text) {
  // Conservative first command. Do not treat compound operation requests as approval to discard half of them.
  const request = text.split(/[.!?]/, 1)[0];
  const fill=/(?:close|repair|seal|fill|fix|patch)\b.{0,75}\b(?:opening|open seam|open hole|hole|tears?|torn (?:seam|tail)|split seam|gaps?)\b/i.test(request);
  const other=/(?:smoo(?:th|thing)|wrink|repaint|recolor|resiz|rebuild|replace|chang(?:e|ing)|reshape|flatten|remove|decimat|regenerat)/i.test(text);
  return fill && !other ? 'close_seam' : null;
}
async function addPreview(id, bytes) {
  await mkdir(DIR,{recursive:true,mode:0o700});
  const stage=join(DIR,'.'+randomUUID()+'.tmp'),file=join(DIR,id+'.preview.glb');
  await writeFile(stage,bytes,{flag:'wx',mode:0o600});
  try{await link(stage,file);}
  catch(e){if(e.code!=='EEXIST')throw e;}
  finally{await unlink(stage).catch(()=>{});}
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

export async function handleCorrections(req, res, url, { json, send, root }) {
  if (url.pathname === '/api/corrections/preview') {
    if (req.method !== 'GET') return json(res,405,{error:'Method not allowed.'});
    const id=url.searchParams.get('id')||'';
    if (!UUID.test(id)) return json(res,404,{error:'Preview not found.'});
    try{
      const item=await priorRequest(id);
      if(item?.state!=='preview_ready') return json(res,404,{error:'Preview not found.'});
      const b=await readFile(join(DIR,id+'.preview.glb'));
      return send(res,200,b,{'Content-Type':'model/gltf-binary','Cache-Control':'no-store','Content-Length':b.length,'X-Content-Type-Options':'nosniff'});
    } catch(e){return json(res,e.code==='ENOENT'?404:503,{error:'Preview unavailable.'});}
  }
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
    const target = await findModel(root, source, id).catch(err => { if (err.code === 'ENOENT') return null; throw err; });
    if (!target) return json(res, 404, { error: 'Choose a saved model that still exists.' });
    const model=target.info;
    if (!b) return json(res, 200, { model, corrections: await loadRequests(id, source) });
    if (model.sha256 !== b.sourceSha256) return json(res, 409, { error: 'The model version changed. Reload before running a repair.' });
    const instructions = b.instructions.trim(), record={id:b.requestId,model,instructions};
    const prior=await priorRequest(record.id);
    if(prior) return sameRequest(prior,record) ? json(res,200,{correction:prior}) : json(res,409,{error:'That request was already used for another repair.'});
    const op=repairMode(instructions);
    if(!op)return json(res,422,{error:'This version can close a small open seam. Smoothing, resizing and other edits are not supported yet. Nothing was changed.'});
    if(activeRepair)return json(res,429,{error:'Another repair is running. Try again shortly.'});
    activeRepair=true;
    try{
      const fs=await stat(target.file);
      if(fs.size>24*1024*1024)return json(res,422,{error:'This model is too large for automatic seam repair.'});
      const original=await readFile(target.file);
      if(createHash('sha256').update(original).digest('hex')!==model.sha256)return json(res,409,{error:'The source changed. Reload before repairing.'});
      let preview;
      try{preview=await repairSingleSeam(original);}
      catch(e){return json(res,422,{error:String(e.message||'The repair could not be applied.').slice(0,220)});}
      await addPreview(record.id,preview.bytes);
      const entry=await addRequest({...record,op,createState:'isolated',state:'preview_ready',created:new Date().toISOString(),
       preview:{url:'/api/corrections/preview?id='+record.id,sha256:createHash('sha256').update(preview.bytes).digest('hex'),openEdgesBefore:preview.openBefore,openEdgesAfter:preview.openAfter,trianglesAdded:preview.trianglesAdded}});
      return entry?json(res,entry.fresh?201:200,{correction:entry.record}):json(res,409,{error:'That request ID belongs to another repair.'});
    }finally{activeRepair=false;}
  } catch (err) {
    console.error('correction store:', err.code || err.name);
    return json(res, 503, { error: 'Could not reach saved corrections. Nothing was started.' });
  }
}
