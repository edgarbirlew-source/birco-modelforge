import assert from 'node:assert/strict';
import { mkdir, writeFile, rm, readFile } from 'node:fs/promises';
import { join } from 'node:path';
import { tmpdir } from 'node:os';
import { jobIdOf, fileNamesFor, listFromDirs, findVoteFile, recordPayload, parseArgs, recordVotes } from './record_reviews.mjs';

const work = join(tmpdir(), 'mf-record-test-' + process.pid);
await rm(work, { recursive: true, force: true });
await mkdir(work, { recursive: true });

assert.equal(jobIdOf('job-20261130T034707Z-921514'), '20261130T034707Z-921514');
assert.equal(jobIdOf('JOB-20261130t034707z-921514'), '20261130T034707Z-921514');
assert.equal(jobIdOf('20261130T034707Z-921514'), '20261130T034707Z-921514');
assert.equal(jobIdOf('wagon'), null);
assert.deepEqual(fileNamesFor('job-20261130T034707Z-921514'), ['job-20261130T034707Z-921514.json', '20261130T034707Z-921514.json']);

const woA = join(work, 'reviews', '20261130T155835Z-wo-a-humans-frontier');
const woB = join(work, 'reviews', '20261130T161411Z-wo-b-frontier');
const woC = join(work, 'reviews', '20261130T162833Z-wo-c-frontier-retry');
await mkdir(woA, { recursive: true });
await mkdir(woB, { recursive: true });
await mkdir(woC, { recursive: true });

const woman = {
  id: 'job-20261130T034707Z-921514', title: 'Athletic Woman', at: '2026-11-30T15:59:09.000Z',
  glb_sha256: 'a'.repeat(64), all_answered: true, ready_votes: 0, release: false,
  reviews: [
    { by: 'Claude', model: 'claude-opus-5-5', verdict: 'fix first', score: 4, problems: [], summary: 'Speckle.' },
    { by: 'Gemini', model: 'gemini-3.8-flash', verdict: 'fix first', score: 4, problems: [], summary: 'Hands.' },
    { by: 'OpenAI', model: 'gpt-4.1', verdict: 'fix first', score: 5, problems: [], summary: 'Face.' },
  ],
};
const tinOld = { ...woman, id: 'job-20261130T102610Z-e1d7e8', title: 'Pressed Tin Ceiling Panel', glb_sha256: 'b'.repeat(64), ready_votes: 0, reviews: woman.reviews };
const tinNew = { ...tinOld, glb_sha256: 'c'.repeat(64), at: '2026-11-30T16:31:00.000Z', title: 'Pressed Tin Ceiling Panel' };
await writeFile(join(woA, 'job-20261130T034707Z-921514.json'), JSON.stringify(woman));
await writeFile(join(woB, 'job-20261130T102610Z-e1d7e8.json'), JSON.stringify(tinOld));
await writeFile(join(woC, 'job-20261130T102610Z-e1d7e8.json'), JSON.stringify(tinNew));

const dirs = await listFromDirs([join(work, 'reviews')]);
assert.deepEqual(dirs.map(d => d.slice(d.lastIndexOf('wo-') >= 0 ? d.lastIndexOf('20') : 0)).slice(-3).map(d => d.split('/').pop()),
  ['20261130T155835Z-wo-a-humans-frontier', '20261130T161411Z-wo-b-frontier', '20261130T162833Z-wo-c-frontier-retry']);
assert.equal(findVoteFile('job-20261130T034707Z-921514', dirs).endsWith('job-20261130T034707Z-921514.json'), true);
// newest folder wins for the retried tin ceiling
assert.equal(findVoteFile('job-20261130T102610Z-e1d7e8', dirs), join(woC, 'job-20261130T102610Z-e1d7e8.json'));
assert.equal(findVoteFile('job-20261130T032741Z-06078b', dirs), null);

const body = recordPayload(tinNew, '20261130T102610Z-e1d7e8');
assert.equal(body.record, true);
assert.equal(body.id, 'job-20261130T102610Z-e1d7e8');
assert.equal(body.glb_sha256, 'c'.repeat(64));
assert.equal(body.sha256, 'c'.repeat(64));
assert.equal(body.reviews.length, 3);
assert.ok(!('pictures' in body));

assert.throws(() => recordPayload({ id: 'job-20261130T034707Z-921514' }, 'job-20261130T034707Z-921514'), /reviews/);

const parsed = parseArgs(['--from', 'reviews', '--from', 'extra', '--out', 'out/t', 'job-20261130T034707Z-921514', '20261130T102610Z-e1d7e8']);
assert.deepEqual(parsed, { fromDirs: ['reviews', 'extra'], outDir: 'out/t', ids: ['job-20261130T034707Z-921514', '20261130T102610Z-e1d7e8'] });

const posted = [];
const outDir = join(work, 'out');
const { failed, results, summary } = await recordVotes({
  ids: ['job-20261130T034707Z-921514', 'job-20261130T102610Z-e1d7e8', 'job-20261130T032741Z-06078b'],
  fromDirs: [join(work, 'reviews')],
  outDir,
  post: async (payload) => {
    posted.push(payload);
    assert.equal(payload.record, true);
    return { ok: true, status: 200, data: { ok: true, review: { passed: false, ready_votes: payload.id.includes('921514') ? 0 : 0, sha256: payload.sha256 } } };
  },
});
assert.equal(failed, 1);
assert.equal(posted.length, 2);
assert.equal(posted[0].id, 'job-20261130T034707Z-921514');
assert.equal(posted[1].glb_sha256, 'c'.repeat(64)); // wo-c, not wo-b
assert.equal(results[2].ok, false);
assert.equal(results[2].error, 'no saved vote found');
assert.match(summary, /Did not call Claude, Gemini, or OpenAI/);
const saved = JSON.parse(await readFile(join(outDir, 'job-20261130T034707Z-921514.recorded.json'), 'utf8'));
assert.equal(saved.ok, true);

// A rejected post does not invent a vote
const { failed: failed2 } = await recordVotes({
  ids: ['job-20261130T034707Z-921514'],
  fromDirs: [woA],
  outDir: join(work, 'out2'),
  post: async () => ({ ok: false, status: 403, text: 'Forbidden', data: { error: 'Forbidden' } }),
});
assert.equal(failed2, 1);

await rm(work, { recursive: true, force: true });
console.log('ok');
