import { test } from 'node:test';
import assert from 'node:assert/strict';
import { TOKEN_FRESH_MS, tokenIsFresh, shouldRetryAuth, createTokenSource } from './oidc_app_token.mjs';

test('a token is fresh until 4 minutes, then not', () => {
  const issued = 1_000_000;
  assert.equal(tokenIsFresh(issued, issued), true);
  assert.equal(tokenIsFresh(issued, issued + TOKEN_FRESH_MS - 1), true);
  assert.equal(tokenIsFresh(issued, issued + TOKEN_FRESH_MS), false);
  assert.equal(tokenIsFresh(undefined, issued), false);
  assert.equal(tokenIsFresh(NaN, issued), false);
});

test('401 and 403 are retried; other errors are not', () => {
  assert.equal(shouldRetryAuth(401), true);
  assert.equal(shouldRetryAuth(403), true);
  assert.equal(shouldRetryAuth(400), false);
  assert.equal(shouldRetryAuth(502), false);
  assert.equal(shouldRetryAuth(200), false);
});

test('freshToken reuses a live token and remints after 4 minutes or force', async () => {
  let n = 0;
  let now = 5_000;
  const freshToken = createTokenSource({ mint: async () => 'tok-' + (++n), now: () => now });
  assert.equal(await freshToken(), 'tok-1');
  now += TOKEN_FRESH_MS - 1;
  assert.equal(await freshToken(), 'tok-1');
  now += 1;
  assert.equal(await freshToken(), 'tok-2');
  assert.equal(await freshToken({ force: true }), 'tok-3');
  assert.equal(n, 3);
});
