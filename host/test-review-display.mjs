import assert from 'node:assert/strict';
import test from 'node:test';
import { candidateBadge, candidateDecisionFeedback, reviewFlag, aiReviewHtml, reviewerShort } from './public/models/candidates.mjs';

const sha = 'a'.repeat(64);
// 2026-12-04: the review is a gate. Status comes from the server (review-gate.mjs); a record without one is not a pass.
const passed = {
  at: '2026-11-30T16:00:00.000Z', sha256: sha, ready_votes: 3, all_answered: true, passed: true, status: 'passed',
  reviews: [
    { by: 'Claude', verdict: 'ready', score: 8 },
    { by: 'Gemini', verdict: 'ready', score: 7 },
    { by: 'OpenAI', verdict: 'ready', score: 7 },
  ],
};
const failed = {
  at: '2026-11-30T16:00:00.000Z', sha256: sha, ready_votes: 2, all_answered: true, passed: false, status: 'needs correction',
  reviews: [
    { by: 'Claude', verdict: 'fix first', score: 5, problems: [{ view: 'RENDER 2', part: 'hands', problem: 'wrong colour', severity: 'major' }] },
    { by: 'Gemini', verdict: 'ready', score: 7 },
    { by: 'OpenAI', verdict: 'ready', score: 8 },
  ],
};
const incomplete = { ...passed, passed: false, status: 'review incomplete', reasons: ['OpenAI: unavailable (HTTP 429)'],
  reviews: [passed.reviews[0], passed.reviews[1], { by: 'OpenAI', error: 'HTTP 429' }] };

test('reviewFlag: missing, stale, passed, needs correction and incomplete', () => {
  assert.equal(reviewFlag(null).tag, 'Review incomplete');
  assert.equal(reviewFlag(null).missing, true);
  assert.equal(reviewFlag(passed, 'b'.repeat(64)).stale, true);
  assert.equal(reviewFlag(passed, 'b'.repeat(64)).passed, false, 'a pass on an older file never carries over');
  assert.equal(reviewFlag(passed, sha).passed, true);
  assert.match(reviewFlag(passed, sha).text, /Passed: all three reviewers answered/);
  assert.equal(reviewFlag(failed, sha).passed, false, 'two ready and one major finding is not a pass');
  assert.equal(reviewFlag(failed, sha).tag, 'Needs correction');
  assert.equal(reviewFlag(failed, sha).cls, 'bad');
  assert.match(reviewFlag(failed, sha).text, /RENDER 2: hands: wrong colour/);
  assert.equal(reviewFlag(incomplete, sha).tag, 'Review incomplete');
  assert.equal(reviewFlag(incomplete, sha).passed, false);
  assert.match(reviewFlag(incomplete, sha).text, /OpenAI: unavailable/);
  const { status, ...oldVote } = passed;
  assert.equal(reviewFlag(oldVote, sha).passed, false, 'an old 2-of-3 vote record without a gate status is not a pass');
});

test('candidate badge and feedback put the gate first', () => {
  const item = { review: failed, levels: [{ sha256: sha }] };
  assert.deepEqual(candidateBadge(item), ['Needs correction', 'bad']);
  assert.match(candidateDecisionFeedback(item).text, /major problem/);
  assert.equal(candidateDecisionFeedback(item).tone, 'bad');
  const approved = { ...item, decision: { decision: 'approve', id: 'x', version: 'v1', at: '2026-11-30T16:00:00.000Z' }, id: 'x', version: 'v1', revision: 'r' };
  assert.deepEqual(candidateBadge(approved), ['Approved', 'ok']);
  assert.match(candidateDecisionFeedback(approved).text, /Needs correction/);
  const ready = { review: passed, levels: [{ sha256: sha }] };
  assert.deepEqual(candidateBadge(ready), ['AI: ready for you', 'ok']);
  assert.deepEqual(candidateBadge({ review: incomplete, levels: [{ sha256: sha }] }), ['Review incomplete', 'warn']);
});

test('aiReviewHtml marks missing, passed and failed and escapes text', () => {
  assert.match(aiReviewHtml({}), /data-ai-review="missing"/);
  assert.match(aiReviewHtml({ review: passed, sha256: sha }), /data-ai-review="passed"/);
  assert.match(aiReviewHtml({ review: failed, sha256: sha }), /data-ai-review="failed"/);
  const nasty = { review: { ...failed, reviews: [{ by: 'Claude', verdict: 'fix first', score: 1, error: '<xss>' }] }, sha256: sha };
  assert.match(aiReviewHtml(nasty, { compact: true }), /&lt;xss&gt;/);
  assert.doesNotMatch(aiReviewHtml(nasty, { compact: true }), /<xss>/);
  assert.match(reviewerShort(passed), /Claude 8 ready · Gemini 7 ready · OpenAI 7 ready/);
});
