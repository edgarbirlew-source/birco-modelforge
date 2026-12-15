import { createHash } from 'node:crypto';

const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const hash = /^[a-f0-9]{64}$/;
export const PROVIDERS = Object.freeze({ claude: 'Claude', gemini: 'Gemini', openai: 'OpenAI' });
const ready = r => r?.verdict === 'ready' && !r.error && !r.content_concern && !r.missing_references?.length &&
  Array.isArray(r.problems) && r.problems.every(p => p.severity === 'minor');

// Candidates must be actual images, not a model's description of its own bbox.
export async function planCharacter({ source, instruction, makeCandidate, review }) {
  const attempts = [];
  let feedback = '';
  for (let i = 0; i < 2; i++) {
    const candidate = await makeCandidate({ i, feedback });
    if (!candidate?.bytes?.length) break;
    const sha256 = sha(candidate.bytes);
    if (attempts.some(a => a.sha256 === sha256)) break;
    const pictures = [
      { label: '1: original upload, reference only', mime: 'image/jpeg', data: source.toString('base64') },
      { label: '2: candidate worker input', mime: 'image/jpeg', data: candidate.bytes.toString('base64') }
    ];
    const user = 'Build intent: ' + String(instruction).slice(0, 600) +
      '\nCompare picture 2 with the character in picture 1. Is picture 2 one full head-to-toe subject, with both feet and all limbs in-frame, without fragments of other views, input frames, badges, captions, or adjacent figures? Report the precise visible defect and what region to isolate. A turnaround must use its single full front view; a normal photo can use one clear full view. Mark fix first and major for a cut-off subject, duplicate, neighboring fragment, text, wrong subject, or unclear evidence.';
    const reviews = await Promise.all(Object.entries(PROVIDERS).map(async ([key, name]) => {
      try {
        const r = await review(key, user, pictures);
        return r && r.by === name ? r : { by: name, error: 'Invalid reviewer response' };
      } catch { return { by: name, error: 'Reviewer unavailable' }; }
    }));
    attempts.push({ sha256, reviews: reviews.map(r => ({ by: r.by, verdict: r.verdict || null, error: !!r.error, content_concern: !!r.content_concern })) });
    if (reviews.every(ready)) return { plan: { version: 1, recipe: 'single_character', sha256, reviewers: Object.values(PROVIDERS) }, bytes: candidate.bytes, attempts };
    if (reviews.some(r => r.error || r.content_concern)) break;
    feedback = reviews.filter(r => !ready(r)).flatMap(r => (r.problems || []).filter(p => p.severity === 'major').map(p => p.problem)).join('; ').slice(0, 500);
    if (!feedback) break;
  }
  return { plan: null, attempts };
}

export function validCharacterPlan(plan, bytes) {
  return plan?.version === 1 && plan.recipe === 'single_character' && hash.test(plan.sha256 || '') &&
    Array.isArray(plan.reviewers) && plan.reviewers.join(',') === Object.values(PROVIDERS).join(',') &&
    (!bytes || sha(bytes) === plan.sha256);
}
