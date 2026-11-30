import assert from 'node:assert/strict';
import test from 'node:test';
import { candidateBadge, candidateDecisionFeedback, reviewFlag, aiReviewHtml, reviewerShort } from './public/models/candidates.mjs';

const sha = 'a'.repeat(64);
const passed = {
  at: '2026-11-30T16:00:00.000Z', sha256: sha, ready_votes: 2, all_answered: true, passed: true,
  reviews: [
    { by: 'Claude', verdict: 'ready', score: 8 },
    { by: 'Gemini', verdict: 'ready', score: 7 },
    { by: 'OpenAI', verdict: 'fix first', score: 5 },
  ],
};
const failed = {
  at: '2026-11-30T16:00:00.000Z', sha256: sha, ready_votes: 0, all_answered: true, passed: false,
  reviews: [
    { by: 'Claude', verdict: 'fix first', score: 5, problems: [{ part: 'hands', problem: 'wrong colour', severity: 'major' }] },
    { by: 'Gemini', verdict: 'fix first', score: 4 },
    { by: 'OpenAI', verdict: 'fix first', score: 6 },
  ],
};

test('reviewFlag: missing, stale, passed and failed votes', () => {
  assert.equal(reviewFlag(null).tag, 'Needs AI review');
  assert.equal(reviewFlag(null).missing, true);
  assert.equal(reviewFlag(passed, 'b'.repeat(64)).stale, true);
  assert.equal(reviewFlag(passed, sha).passed, true);
  assert.match(reviewFlag(passed, sha).text, /Passed 2 of 3/);
  assert.equal(reviewFlag(failed, sha).passed, false);
  assert.equal(reviewFlag(failed, sha).cls, 'bad');
  assert.match(reviewFlag(failed, sha).text, /0 of 3 ready/);
  assert.match(reviewFlag(failed, sha).text, /hands: wrong colour/);
});

test('candidate badge and feedback put the AI verdict first', () => {
  const item = { review: failed, levels: [{ sha256: sha }] };
  assert.deepEqual(candidateBadge(item), ['AI: fix first', 'bad']);
  assert.match(candidateDecisionFeedback(item).text, /0 of 3 ready/);
  assert.equal(candidateDecisionFeedback(item).tone, 'bad');
  const approved = { ...item, decision: { decision: 'approve', id: 'x', version: 'v1', at: '2026-11-30T16:00:00.000Z' }, id: 'x', version: 'v1', revision: 'r' };
  assert.deepEqual(candidateBadge(approved), ['Approved', 'ok']);
  assert.match(candidateDecisionFeedback(approved).text, /AI: fix first/);
  const ready = { review: passed, levels: [{ sha256: sha }] };
  assert.deepEqual(candidateBadge(ready), ['AI: ready for you', 'ok']);
});

test('aiReviewHtml marks missing, passed and failed and escapes text', () => {
  assert.match(aiReviewHtml({}), /data-ai-review="missing"/);
  assert.match(aiReviewHtml({ review: passed, sha256: sha }), /data-ai-review="passed"/);
  assert.match(aiReviewHtml({ review: failed, sha256: sha }), /data-ai-review="failed"/);
  const nasty = { review: { ...failed, reviews: [{ by: 'Claude', verdict: 'fix first', score: 1, error: '<xss>' }] }, sha256: sha };
  assert.match(aiReviewHtml(nasty, { compact: true }), /&lt;xss&gt;/);
  assert.doesNotMatch(aiReviewHtml(nasty, { compact: true }), /<xss>/);
  assert.match(reviewerShort(passed), /Claude 8 ready · Gemini 7 ready · OpenAI 5 fix first · 2 of 3/);
});
