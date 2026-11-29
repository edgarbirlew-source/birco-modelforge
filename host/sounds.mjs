/* Car sounds: engine sound sets made on the Sounds page (public/sounds/) from a video or audio clip of the real car.
   Append-only versions per car, like looks: a new save never rewrites an older one, Restore picks which one is current,
   and only the signed-in owner can mark a version approved (approval binds to that version's file hashes).
   GET  /api/sounds                         every car with a sound (saved ones + the built-in library sounds)
   GET  /api/sounds/set?car[&v]             one version's manifest (current by default), with file urls
   GET  /api/sounds/file?car&v&f            one WAV (built-in library sounds are plain files under /sounds/lib/)
   POST /api/sounds                         {car, title, model?, manifest, files:{name: base64 WAV}, note} -> new version
   POST /api/sounds/restore                 {car, v}
   POST /api/sounds/approve                 {car, v, note}  the owner's OK for that exact version (not a game ship by itself) */
import { createHash, randomUUID } from 'node:crypto';
import { mkdir, readFile, rename, writeFile } from 'node:fs/promises';
import { join } from 'node:path';

const DIR = process.env.MF_SOUNDS_DIR || '/data/sounds';
const CAR = /^[a-z0-9][a-z0-9_]{0,59}$/, FILE = /^(idle|steady_\d{2,5}|rev_\d{1,2}|crackle_\d{1,2}|pullaway_\d{1,2})\.wav$/;
const MAX_BODY = 24 * 1024 * 1024, MAX_FILES = 16;
const sha = b => createHash('sha256').update(b).digest('hex');
async function body(req) { const parts = []; let n = 0; for await (const c of req) { n += c.length; if (n > MAX_BODY) throw new RangeError('too large'); parts.push(c); } return JSON.parse(Buffer.concat(parts).toString('utf8')); }
async function loadIndex(car) { try { return JSON.parse(await readFile(join(DIR, car, 'index.json'), 'utf8')); } catch (e) { if (e.code === 'ENOENT') return { current: 0, versions: [] }; throw e; } }
async function saveIndex(car, ix) { const d = join(DIR, car), t = join(d, '.' + randomUUID() + '.tmp'); await mkdir(d, { recursive: true, mode: 0o700 }); await writeFile(t, JSON.stringify(ix)); await rename(t, join(d, 'index.json')); }
async function library(root) { try { return JSON.parse(await readFile(join(root, 'sounds', 'lib', 'library.json'), 'utf8')).sounds || []; } catch { return []; } }
const isWav = b => b.length > 44 && b.toString('latin1', 0, 4) === 'RIFF' && b.toString('latin1', 8, 12) === 'WAVE';
const summary = v => ({ v: v.n, created: v.created, note: v.note, title: v.title, idleRpm: v.idleRpm, layers: v.layers, oneshots: v.oneshots, approved: v.approved || null });

export async function handleSounds(req, res, url, { json, send, root }) {
  const p = url.pathname;
  try {
    if (req.method === 'GET') {
      if (p === '/api/sounds') {
        const lib = (await library(root)).map(s => ({ car: s.car, title: s.title, builtIn: true, dir: s.dir, idleRpm: s.idleRpm, model: s.model || null, note: s.note || null, approved: s.approved || null }));
        let saved = []; try { const { readdir } = await import('node:fs/promises'); for (const d of await readdir(DIR)) { if (!CAR.test(d)) continue; const ix = await loadIndex(d), cur = ix.versions.find(v => v.n === ix.current);
          if (cur) saved.push({ car: d, title: cur.title, model: cur.model || null, current: ix.current, versions: ix.versions.map(summary) }); } } catch (e) { if (e.code !== 'ENOENT') throw e; }
        return json(res, 200, { saved, builtIn: lib });
      }
      const car = url.searchParams.get('car') || ''; if (!CAR.test(car)) return json(res, 400, { error: 'Choose a car.' });
      const ix = await loadIndex(car), want = url.searchParams.has('v') ? +url.searchParams.get('v') : ix.current, v = ix.versions.find(x => x.n === want);
      if (!v) return json(res, 404, { error: 'That sound is not available.' });
      if (p === '/api/sounds/set') { const m = JSON.parse(await readFile(join(DIR, car, 'v' + v.n, 'manifest.json'), 'utf8'));
        return json(res, 200, { car, v: v.n, current: ix.current, manifest: m, approved: v.approved || null, files: Object.fromEntries(v.files.map(f => [f.name, `/api/sounds/file?car=${car}&v=${v.n}&f=${f.name}`])) }); }
      if (p === '/api/sounds/file') { const f = url.searchParams.get('f') || ''; if (!FILE.test(f) || !v.files.some(x => x.name === f)) return json(res, 404, { error: 'Not found.' });
        const b = await readFile(join(DIR, car, 'v' + v.n, f)); return send(res, 200, b, { 'Content-Type': 'audio/wav', 'Content-Length': b.length, 'Cache-Control': 'private, max-age=31536000, immutable' }); }
      return json(res, 404, { error: 'Not found.' });
    }
    if (req.method !== 'POST') return json(res, 405, { error: 'Method not allowed.' });
    if (!/^application\/json/i.test(String(req.headers['content-type'] || ''))) return json(res, 415, { error: 'Use JSON.' });
    let b; try { b = await body(req); } catch (e) { return json(res, e instanceof RangeError ? 413 : 400, { error: 'This sound is too large or damaged.' }); }
    if (typeof b.car !== 'string' || !CAR.test(b.car)) return json(res, 400, { error: 'Give the car a short name (letters, numbers, _).' });
    const ix = await loadIndex(b.car);
    if (p === '/api/sounds/restore') { if (!ix.versions.some(v => v.n === b.v)) return json(res, 404, { error: 'That sound is not available.' }); ix.current = b.v; await saveIndex(b.car, ix); return json(res, 200, { ok: true, current: ix.current }); }
    if (p === '/api/sounds/approve') { const v = ix.versions.find(x => x.n === b.v); if (!v) return json(res, 404, { error: 'That sound is not available.' });
      v.approved = { at: new Date().toISOString(), note: String(b.note || '').slice(0, 300), files: v.files.map(f => ({ name: f.name, sha256: f.sha256 })) }; await saveIndex(b.car, ix);
      return json(res, 200, { ok: true, approved: v.approved }); }
    if (p !== '/api/sounds') return json(res, 404, { error: 'Not found.' });
    const m = b.manifest; if (!m || m.format !== 'modelforge-sound/1' || !Array.isArray(m.layers) || !Array.isArray(m.oneshots)) return json(res, 400, { error: 'This is not a ModelForge sound.' });
    const names = Object.keys(b.files || {}); if (!names.length || names.length > MAX_FILES) return json(res, 400, { error: 'No sound pieces to save.' });
    const want = new Set([...m.layers, ...m.oneshots].map(x => x.file)); for (const f of want) if (!names.includes(f)) return json(res, 400, { error: `Missing ${f}.` });
    const files = []; for (const f of names) { if (!FILE.test(f) || !want.has(f)) return json(res, 400, { error: `Unexpected file ${f}.` });
      const buf = Buffer.from(String(b.files[f]), 'base64'); if (!isWav(buf)) return json(res, 400, { error: `${f} is not a WAV.` }); files.push({ name: f, buf }); }
    const model = b.model && typeof b.model.source === 'string' && typeof b.model.modelId === 'string' ? { source: b.model.source.slice(0, 20), modelId: b.model.modelId.slice(0, 80) } : null;
    const n = ix.versions.reduce((k, v) => Math.max(k, v.n), 0) + 1, d = join(DIR, b.car, 'v' + n); await mkdir(d, { recursive: true, mode: 0o700 });
    const clean = { ...m, title: String(b.title || m.title || b.car).slice(0, 100), model, approved: false };
    for (const f of files) await writeFile(join(d, f.name), f.buf);
    await writeFile(join(d, 'manifest.json'), JSON.stringify(clean));
    ix.versions.push({ n, created: new Date().toISOString(), note: String(b.note || '').slice(0, 300), title: clean.title, model, idleRpm: m.engine?.idleRpm ?? null,
      layers: m.layers.length, oneshots: m.oneshots.length, files: files.map(f => ({ name: f.name, bytes: f.buf.length, sha256: sha(f.buf) })) });
    ix.current = n; await saveIndex(b.car, ix);
    return json(res, 200, { ok: true, car: b.car, v: n });
  } catch (e) { console.error('sounds route:', e.message); return json(res, 500, { error: 'Something went wrong. Nothing was saved.' }); }
}
