// Storage on the Railway volume (2026-12-01). The /data volume filled up (5 GB) and every save after that failed with
// a bare ENOENT/ENOSPC, which the app showed as "Reports could not be reached". This module says plainly when storage
// is full, and gives the owner a size report per folder so it can be seen before it happens again.
import { readdir, lstat, statfs } from 'node:fs/promises';
import { join } from 'node:path';

const ROOT = () => process.env.MF_DATA_DIR || '/data';
export const FULL_MESSAGE = 'ModelForge’s storage is full, so nothing could be saved. Your words and pictures were not lost on your phone: try again after the storage is enlarged.';

/* Free and total bytes on the volume, or null where statfs is not available. */
export async function space(dir = ROOT()) {
  try { const s = await statfs(dir); return { total: s.blocks * s.bsize, free: s.bavail * s.bsize }; } catch { return null; }
}
/* True when an error from a write means the disk is full. Node's recursive mkdir reports ENOENT when the volume has no
   room left for a new folder, so ENOENT on a write also counts when the volume is nearly full. */
export async function isFull(e, dir = ROOT(), need = 0) {
  if (e?.code === 'ENOSPC' || e?.code === 'EDQUOT') return true;
  if (e && e.code !== 'ENOENT') return false;
  const s = await space(dir); return !!s && s.free < Math.max(64 * 1024 * 1024, need * 2);
}
/* Before a large write: refuse plainly when there is clearly no room. */
export async function hasRoom(need, dir = ROOT()) { const s = await space(dir); return !s || s.free > need + 32 * 1024 * 1024; }

let cache = null, cacheAt = 0;
async function du(p, depth = 0) {
  let st; try { st = await lstat(p); } catch { return 0; }
  if (!st.isDirectory()) return st.size;
  let n = 0, names = []; try { names = await readdir(p); } catch { return 0; }
  for (const x of names) n += await du(join(p, x), depth + 1);
  return n;
}
export async function report({ fresh = false } = {}) {
  if (!fresh && cache && Date.now() - cacheAt < 10 * 60e3) return cache;
  const root = ROOT(), s = await space(root), dirs = {};
  for (const x of await readdir(root).catch(() => [])) dirs[x] = await du(join(root, x));
  cache = { at: new Date().toISOString(), total: s?.total ?? null, free: s?.free ?? null, dirs: Object.fromEntries(Object.entries(dirs).sort((a, b) => b[1] - a[1])) }; cacheAt = Date.now();
  return cache;
}
