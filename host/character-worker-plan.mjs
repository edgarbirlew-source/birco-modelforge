import { createHash } from 'node:crypto';

const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const hash = /^[a-f0-9]{64}$/;
export const PROVIDERS = Object.freeze({ claude: 'Claude', gemini: 'Gemini', openai: 'OpenAI' });
const ready = r => r?.verdict === 'ready' && !r.error && !r.content_concern && !r.missing_references?.length &&
  Array.isArray(r.problems) && r.problems.every(p => p.severity === 'minor');

// Publish fixed status labels only; never include raw provider errors.
function reviewerState(r) {
  if (r?.content_concern) return 'content_hold';
  if (ready(r)) return 'accepted';
  if (!r?.error && ['ready', 'fix first'].includes(r?.verdict)) return 'rejected';
  const e = String(r?.error || '');
  if (/privacy setting/i.test(e)) return 'privacy_setup';
  if (/\b(?:401|403)\b|not set/i.test(e)) return 'access';
  if (/\b(?:402|429)\b|quota|billing/i.test(e)) return 'limit';
  if (/timeout|aborted/i.test(e)) return 'timeout';
  return 'unavailable';
}
export function intakeFailureMessage(failure) {
  const tail = ' No GPU was started.';
  if (failure?.code === 'review_unavailable') {
    const names = failure.reviewers.map(({ by, state }) => by + ({
      privacy_setup: ' (privacy setting not verified)', access: ' (access error)', limit: ' (usage or billing limit)',
      timeout: ' (timed out)', unavailable: ' (no valid response)'
    }[state] || '')).join(', ');
    return 'Character review could not finish: ' + names + '.' + tail;
  }
  if (failure?.code === 'content_hold') return 'A reviewer flagged the character reference for a content check.' + tail;
  if (failure?.code === 'repeated_candidate') return 'The automatic crop did not change the rejected image.' + tail;
  if (failure?.code === 'candidate_missing') return 'ModelForge could not prepare a character image to review.' + tail;
  return 'The reviewers did not approve a complete front view of one character.' + tail;
}

// Candidates must be actual images, not a model's description of its own bbox.
export async function planCharacter({ source, instruction, makeCandidate, review }) {
  const attempts = [];
  let feedback = '';
  for (let i = 0; i < 2; i++) {
    const candidate = await makeCandidate({ i, feedback });
    if (!candidate?.bytes?.length) return { plan: null, attempts, failure: { code: 'candidate_missing' } };
    const sha256 = sha(candidate.bytes);
    if (attempts.some(a => a.sha256 === sha256)) return { plan: null, attempts, failure: { code: 'repeated_candidate' } };
    const pictures = [
      { label: '1: original upload, reference only', mime: 'image/jpeg', data: source.toString('base64') },
      { label: '2: candidate worker input', mime: 'image/jpeg', data: candidate.bytes.toString('base64') }
    ];
    const user = 'Build intent: ' + String(instruction).slice(0, 600) +
      '\nCompare picture 2 with the character in picture 1. Is picture 2 one full head-to-toe subject, with both feet and all limbs in-frame, without fragments of other views, input frames, badges, captions, or adjacent figures? Report the precise visible defect and what region to isolate. For intake, only the single front view is required. Do not request rear or side views, a 3D render, or details that are not needed to verify the head-to-toe framing. A turnaround must use its single full front view; a normal photo can use one clear full view. Mark fix first and major for a cut-off subject, duplicate, neighboring fragment, text, wrong subject, or unclear evidence.';
    const reviews = await Promise.all(Object.entries(PROVIDERS).map(async ([key, name]) => {
      try {
        const r = await review(key, user, pictures);
        return r && r.by === name ? r : { by: name, error: 'Invalid reviewer response' };
      } catch (e) { return { by: name, error: e?.name === 'TimeoutError' || e?.name === 'AbortError' ? 'timeout' : Number.isInteger(e?.status) ? 'HTTP ' + e.status : 'Reviewer unavailable' }; }
    }));
    const states = reviews.map(r => ({ by: r.by, state: reviewerState(r) }));
    attempts.push({ sha256, source: candidate.source === 'crop' ? 'crop' : 'original', reviews: reviews.map((r, index) => ({
      by: r.by, verdict: ['ready', 'fix first'].includes(r.verdict) ? r.verdict : null, error: !!r.error, content_concern: !!r.content_concern, state: states[index].state
    })) });
    if (reviews.every(ready)) return { plan: { version: 1, recipe: 'single_character', sha256, reviewers: Object.values(PROVIDERS) }, bytes: candidate.bytes, attempts };
    if (states.some(r => r.state === 'content_hold')) return { plan: null, attempts, failure: { code: 'content_hold' } };
    const unavailable = states.filter(r => !['accepted', 'rejected'].includes(r.state));
    if (unavailable.length) return { plan: null, attempts, failure: { code: 'review_unavailable', reviewers: unavailable } };
    feedback = reviews.filter(r => !ready(r)).flatMap(r => (r.problems || []).filter(p => p.severity === 'major').map(p => p.problem)).join('; ').slice(0, 420)
      || 'A reviewer could not verify the first candidate. Re-examine the sheet, isolate only the straight-on head-to-toe view, and exclude neighboring poses and captions.';
  }
  return { plan: null, attempts, failure: { code: 'crop_rejected' } };
}

export function validCharacterPlan(plan, bytes) {
  return plan?.version === 1 && plan.recipe === 'single_character' && hash.test(plan.sha256 || '') &&
    Array.isArray(plan.reviewers) && plan.reviewers.join(',') === Object.values(PROVIDERS).join(',') &&
    (!bytes || sha(bytes) === plan.sha256);
}

export function historicalIntakeMessage(job) {
  if (job?.characterWorker?.state !== 'blocked' ||
      job.error !== 'The three reviewers could not verify one complete character image. No GPU was started.') return null;
  const last = job.characterWorker.attempts?.at(-1)?.reviews;
  if (!Array.isArray(last) || !last.length) return null;
  if (last.some(r => r.content_concern === true)) return intakeFailureMessage({ code: 'content_hold' });
  const reviewers = last.filter(r => Object.values(PROVIDERS).includes(r.by) && r.error === true)
    .map(r => ({ by: r.by, state: 'unavailable' }));
  return intakeFailureMessage(reviewers.length ? { code: 'review_unavailable', reviewers } : { code: 'crop_rejected' });
}
