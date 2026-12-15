/* Three-reviewer gate (Edgar 2026-12-04: "Make three-provider review a real gate"). Replaces the 2-of-3 vote.
   A candidate reaches Models > Approve/Deny only when, for that exact file (sha256):
     - Anthropic, OpenAI and Gemini all answered with a valid structured review (an error, a refusal, a text-only or
       malformed answer is no answer),
     - every one of them was given the labelled source photos and renders of the candidate file,
     - none of them names a major mismatch or defect, and none says a reference it needs is missing.
   A single supported major finding is enough to stop it: findings are never voted away.
   Outcomes: 'passed', 'needs correction' (a major finding), 'review incomplete' (a reviewer, photo, render or hash missing).
   Results are stored per candidate id on the volume and bound to the reviewed hash; a pass never carries to a new file. */
import { mkdir, readFile, rename, writeFile } from 'node:fs/promises';
import { join } from 'node:path';

export const REVIEWERS = ['Claude', 'Gemini', 'OpenAI'];
export const PROVIDER = { Claude: 'Anthropic', Gemini: 'Gemini', OpenAI: 'OpenAI' };
const HASH = /^[0-9a-f]{64}$/;
const ID = /^[A-Za-z0-9_.-]{1,80}$/;
const gateDir = () => process.env.MF_REVIEW_GATE_DIR || '/data/review-gate';

/* One reviewer's answer, checked strictly. Anything that is not the agreed structure counts as no answer. */
export function strictAnswer(o, by, model) {
  if (!o || typeof o !== 'object' || Array.isArray(o)) return { by, model, error: 'no structured answer' };
  if (o.verdict !== 'ready' && o.verdict !== 'fix first') return { by, model, error: 'answer without a verdict' };
  if (!Array.isArray(o.problems)) return { by, model, error: 'answer without a findings list' };
  const score = Number(o.score);
  if (!Number.isFinite(score)) return { by, model, error: 'answer without a score' };
  const problems = o.problems.slice(0, 30).map(p => ({
    view: String(p?.view || '').slice(0, 80), part: String(p?.part || '').slice(0, 80), problem: String(p?.problem || '').slice(0, 400),
    evidence: String(p?.evidence || '').slice(0, 200), severity: p?.severity === 'major' ? 'major' : 'minor',
  })).filter(p => p.problem);
  const missing = (Array.isArray(o.missing_references) ? o.missing_references : []).map(s => String(s || '').slice(0, 200)).filter(Boolean).slice(0, 10);
  const majors = problems.some(p => p.severity === 'major');
  return { by, model, verdict: o.verdict === 'ready' && !majors && !missing.length ? 'ready' : 'fix first',
    score: Math.max(1, Math.min(10, Math.round(score))), looks_like: String(o.looks_like || '').slice(0, 300), problems,
    missing_references: missing, summary: String(o.summary || '').slice(0, 800),
    ...(o.content_concern === true ? { content_concern: true, content_reason: String(o.content_reason || '').slice(0, 200) } : {}) };
}

/* The gate decision for one review run. inputs: { sha256, sources, renders } as counts/labels actually sent. */
export function decide(reviews, { sha256, sources = 0, renders = 0 } = {}) {
  const reasons = [];
  if (!HASH.test(String(sha256 || ''))) reasons.push('no file hash: the review is not tied to a candidate file');
  if (!sources) reasons.push('no source photos were sent, so nobody could compare the model with the real subject');
  if (!renders) reasons.push('no renders of the candidate file were sent');
  const by = Object.fromEntries((reviews || []).map(r => [r?.by, r]));
  for (const name of REVIEWERS) {
    const r = by[name];
    if (!r) reasons.push(`${PROVIDER[name]}: missing`);
    else if (r.error) reasons.push(`${PROVIDER[name]}: unavailable (${String(r.error).slice(0, 120)})`);
    else if (r.missing_references?.length) reasons.push(`${PROVIDER[name]}: missing reference: ${r.missing_references.join('; ')}`);
  }
  const majors = (reviews || []).filter(r => r && !r.error).flatMap(r => (r.problems || []).filter(p => p.severity === 'major')
    .map(p => ({ by: r.by, view: p.view, part: p.part, problem: p.problem, evidence: p.evidence })));
  const incomplete = reasons.length > 0;
  const decline = (reviews || []).some(r => !r?.error && r?.verdict === 'fix first' && !r.missing_references?.length);
  const status = majors.length ? 'needs correction' : incomplete ? 'review incomplete' : decline ? 'needs correction' : 'passed';
  return { status, passed: status === 'passed', majors, reasons };
}

const file = id => join(gateDir(), id + '.json');
export async function saveGate(id, result) {
  if (!ID.test(String(id || '')) || !HASH.test(String(result?.sha256 || ''))) return null;
  await mkdir(gateDir(), { recursive: true });
  const rec = { id, sha256: result.sha256, at: result.at || new Date().toISOString(), status: result.gate.status, passed: result.gate.passed,
    reasons: result.gate.reasons, majors: result.gate.majors.slice(0, 20), inputs: result.inputs || null,
    reviews: (result.reviews || []).map(r => r.error ? { by: r.by, model: r.model || null, error: r.error }
      : { by: r.by, model: r.model, verdict: r.verdict, score: r.score, problems: r.problems.slice(0, 12), missing_references: r.missing_references, summary: r.summary }) };
  const tmp = file(id) + '.tmp'; await writeFile(tmp, JSON.stringify(rec, null, 1)); await rename(tmp, file(id));
  return rec;
}
export async function readGate(id) {
  if (!ID.test(String(id || ''))) return null;
  try { return JSON.parse(await readFile(file(id), 'utf8')); } catch { return null; }
}
/* The gate as it applies to a file now: a stored result for another hash is stale and does not count. */
export function gateFor(rec, sha256) {
  if (!rec) return { status: 'review incomplete', passed: false, reasons: ['not reviewed yet'] };
  if (!sha256 || rec.sha256 !== sha256) return { ...rec, status: 'review incomplete', passed: false, stale: true, reasons: ['the review was for an older file'] };
  return rec;
}

/* May the owner approve this file? Only after a passed gate for exactly this file. Deny is always allowed. */
export function approvable(review, sha256) {
  const g = gateFor(review && typeof review === 'object' ? review : null, sha256);
  if (g.passed && g.status === 'passed') return { ok: true };
  const why = g.status === 'needs correction' ? 'Needs correction' : 'Review incomplete';
  return { ok: false, status: g.status, error: `${why}: this file has not passed the three-reviewer check, so it is not in your approval queue yet.` };
}
