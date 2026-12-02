const CANDIDATES_PATH = '/api/model-candidates';

export function candidateItem(candidate) {
  return {
    ...candidate,
    candidate: true,
    key: 'candidate-' + candidate.id,
    glb: candidate.levels[0].glb,
    sub: candidate.batch ? `Batch ${candidate.batch} · ${candidate.version}` : 'Saved candidate',
  };
}

export function candidateBadge(item) {
  if (item.decision?.decision === 'approve') return ['Approved', 'ok'];
  if (item.decision?.decision === 'deny') return ['Denied', 'bad'];
  if (item.status === 'Fix First') return ['Fix First', 'warn'];
  const flag = reviewFlag(item.review, item.sha256 || item.levels?.[0]?.sha256);
  return [flag.tag, flag.cls];
}

// Render in a persistent, visible status region for the selected kit asset.
// Older manifest approvals lack a saved timestamp and must not imply a new write.
export function candidateDecisionFeedback(item) {
  const revision = item.version ? ` · ${item.version}` : '';
  if (item.saving) return { text: 'Saving decision…' + revision, tone: 'warn' };
  if (item.voteError) return { text: item.voteError + revision, tone: 'bad' };
  const [state, tone] = candidateBadge(item);
  const saved = item.decision?.at && item.decision.id === item.id &&
    item.decision.version === item.version && item.revision &&
    (!item.decision.revision || item.decision.revision === item.revision) && ['approve', 'deny'].includes(item.decision.decision);
  const ai = reviewFlag(item.review, item.sha256 || item.levels?.[0]?.sha256);
  if (!item.decision) return { text: ai.text + revision, tone: ai.tone };
  return { text: state + (saved ? ' · saved' : '') + revision + ' · ' + ai.tag, tone };
}

async function parseResponse(response, fallback) {
  const result = await response.json().catch(() => null);
  if (!response.ok || !result) throw new Error(typeof result?.error === 'string' ? result.error : fallback);
  return result;
}

function matchesDecision(value, item, decision) {
  return value && value.id === item.id && value.version === item.version &&
    value.decision === decision && typeof value.at === 'string' && value.at.length > 0;
}

export async function saveCandidateDecision(item, decision, request = globalThis.fetch) {
  if (!item.id || !item.version || !item.revision || !['approve', 'deny'].includes(decision)) {
    throw new Error('The asset revision is missing. Reload Models before deciding.');
  }
  // Snapshot immediately: kit selection can change while the save is in flight.
  const versioned = { id: item.id, version: item.version, revision: item.revision };
  let acknowledged;
  try {
    const response = await request(CANDIDATES_PATH + '/decision', {
      method: 'POST',
      cache: 'no-store',
      headers: { 'Content-Type': 'application/json', 'X-MF': '1' },
      body: JSON.stringify({ id: versioned.id, revision: versioned.revision, decision }),
    });
    acknowledged = await parseResponse(response, 'Could not save the decision. Try again.');
  } catch (error) {
    if (error instanceof TypeError) throw new Error('Could not confirm the decision. Check your connection and reload Models.');
    throw error;
  }
  const unconfirmed = 'The decision was sent, but I could not confirm it. Reload Models before retrying.';
  if (!matchesDecision(acknowledged.decision, versioned, decision)) throw new Error(unconfirmed);

  try {
    const response = await request(CANDIDATES_PATH, { cache: 'no-store' });
    const result = await parseResponse(response, unconfirmed);
    const stored = result.candidates?.find(candidate => candidate.id === versioned.id &&
      candidate.version === versioned.version && candidate.revision === versioned.revision)?.decision;
    if (!matchesDecision(stored, versioned, decision) || stored.at !== acknowledged.decision.at) {
      throw new Error(unconfirmed);
    }
    return { ...stored, revision: versioned.revision };
  } catch {
    throw new Error(unconfirmed);
  }
}

export function escapeHtml(s) {
  return String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

export function reviewFlag(review, sha256) {
  if (!review) {
    return { tag: 'Needs AI review', cls: 'warn', tone: 'warn', missing: true,
      text: 'AI review has not run yet. The three APIs vote first; you are the final say.' };
  }
  if (review.sha256 && sha256 && review.sha256 !== sha256) {
    return { tag: 'Needs new AI review', cls: 'warn', tone: 'warn', stale: true,
      text: 'AI review is for an older file. Needs a new review.' };
  }
  const parts = (review.reviews || []).map(r => {
    if (r.error) return `${r.by}: no answer (${r.error})`;
    const score = r.score != null ? ` ${r.score}/10` : '';
    return `${r.by}${score} ${r.verdict || '—'}`.trim();
  });
  const votes = `${review.ready_votes ?? 0} of 3`;
  const passed = !!review.passed;
  const majors = (review.reviews || []).flatMap(r => (r.problems || []).filter(p => p.severity === 'major')
    .map(p => (p.part ? p.part + ': ' : '') + p.problem)).slice(0, 3);
  const main = passed ? `Passed ${votes}. Ready for your final say.` : `${votes} ready. Fix first.`;
  return {
    tag: passed ? 'AI: ready for you' : 'AI: fix first',
    cls: passed ? 'ok' : 'bad', tone: passed ? 'ok' : 'bad', passed,
    text: [main, parts.join(' · '), !passed && majors.length ? 'Main issues: ' + majors.join(' | ') : '']
      .filter(Boolean).join(' '),
  };
}

export function reviewerShort(review) {
  if (!review?.reviews?.length) return '';
  return review.reviews.map(r => r.error ? `${r.by}: no answer (${r.error})` : `${r.by} ${r.score ?? '—'} ${r.verdict || ''}`.trim())
    .join(' · ') + ` · ${review.ready_votes ?? 0} of 3`;
}

export function aiReviewHtml(item, { compact = false } = {}) {
  const sha = item.sha256 || item.levels?.[0]?.sha256 || null;
  const f = reviewFlag(item.review, sha);
  const detail = compact ? reviewerShort(item.review) : f.text;
  const rest = detail && detail !== f.tag ? ` — ${escapeHtml(detail)}` : '';
  const state = f.missing ? 'missing' : f.stale ? 'stale' : f.passed ? 'passed' : 'failed';
  return `<p class="ai-vote ${f.tone}" data-ai-review="${state}"><strong>${escapeHtml(f.tag)}</strong>${rest}</p>`;
}

