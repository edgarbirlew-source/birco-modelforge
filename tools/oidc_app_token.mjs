// GitHub Actions OIDC tokens for the release-review app usually expire in about 5 minutes.
// Refresh before that, and again after a 401/403, so a longer batch does not fail mid-run.
export const TOKEN_FRESH_MS = 4 * 60 * 1000;

export function tokenIsFresh(issuedAt, now = Date.now(), freshMs = TOKEN_FRESH_MS) {
  return Number.isFinite(issuedAt) && now - issuedAt < freshMs;
}

export function shouldRetryAuth(status) {
  return status === 401 || status === 403;
}

export function createTokenSource({ mint, freshMs = TOKEN_FRESH_MS, now = Date.now } = {}) {
  if (typeof mint !== 'function') throw new Error('createTokenSource needs a mint function');
  let tok = null;
  let tokAt = 0;
  return async function freshToken({ force = false } = {}) {
    const t = now();
    if (!force && tok && tokenIsFresh(tokAt, t, freshMs)) return tok;
    tok = await mint();
    tokAt = t;
    return tok;
  };
}
