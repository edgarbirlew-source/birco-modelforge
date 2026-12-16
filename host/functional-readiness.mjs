import { createHash } from 'node:crypto';
import { constants } from 'node:fs';
import { open } from 'node:fs/promises';
import { isAbsolute, join } from 'node:path';
import { evaluateFunctionalParts } from './functional-parts.mjs';

const shaPattern = /^[a-f0-9]{64}$/;
const MAX_PLAN_BYTES = 128 * 1024;
const MAX_EXPORT_BYTES = 64 * 1024 * 1024;

// Read a bounded snapshot of a regular file at an already trusted path.
// Don't follow an operator-plan symlink. A short or growing file is not a snapshot.
async function readBounded(path, maxBytes) {
  const fd = await open(path, constants.O_RDONLY | constants.O_NOFOLLOW | constants.O_NONBLOCK);
  try {
    const stat = await fd.stat();
    const { size } = stat;
    if (!stat.isFile() || size > maxBytes) throw new Error('EVIDENCE_SIZE_OR_TYPE');
    const buf = Buffer.alloc(size + 1);
    let offset = 0;
    while (offset < buf.length) {
      const { bytesRead } = await fd.read(buf, offset, buf.length - offset, offset);
      if (!bytesRead) break;
      offset += bytesRead;
    }
    if (offset !== size) throw new Error('EVIDENCE_CHANGED');
    return buf.subarray(0, size);
  } finally { await fd.close(); }
}

const mode = 'shadow';
const base = { mode, functionalReady: false, runtime: 'not_evaluated' };
const outcome = (structural, code, extra = {}) => ({
  ...base, structural, ...(code ? { code } : {}), ...extra,
});

// This read-only check may diagnose a fixed staged export. Its input inventory
// is a separate operator-owned record, never an upload, producer claim, or GLB extras.
// No runtime proof and no promotion/approval effect, including on structural pass.
export async function shadowStagedFunctionalReadiness({
  id, revision, lod, expectedSha256, file, planDir = process.env.MF_FUNCTIONAL_PLAN_DIR,
}) {
  if (!planDir) return outcome('not_evaluated', 'CHECK_DISABLED');
  if (!isAbsolute(planDir) || !shaPattern.test(expectedSha256)) {
    return outcome('incomplete', 'EVIDENCE_CONFIG_INVALID');
  }

  let record;
  try {
    const raw = await readBounded(join(planDir, expectedSha256 + '.json'), MAX_PLAN_BYTES);
    record = JSON.parse(raw.toString('utf8'));
  } catch (err) {
    return err.code === 'ENOENT' ? outcome('not_evaluated', 'TRUSTED_PLAN_MISSING')
      : outcome('incomplete', 'TRUSTED_PLAN_UNREADABLE');
  }
  if (record?.id !== id || record.revision !== revision || record.lod !== lod ||
      record.plan?.sha256 !== expectedSha256) {
    return outcome('incomplete', 'TRUSTED_PLAN_MISMATCH');
  }

  let bytes;
  try { bytes = await readBounded(file, MAX_EXPORT_BYTES); }
  catch { return outcome('incomplete', 'EXPORT_UNREADABLE'); }
  const sha256 = createHash('sha256').update(bytes).digest('hex');
  if (sha256 !== expectedSha256) return outcome('incomplete', 'EXPORT_HASH_MISMATCH', { sha256 });

  const result = evaluateFunctionalParts(bytes, record.plan);
  return outcome(result.status, null, {
    sha256: result.sha256,
    failures: result.failures.slice(0, 25),
    failureCount: result.failures.length,
  });
}
