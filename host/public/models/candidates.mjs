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
  return item.status === 'Fix First' ? ['Fix First', 'warn'] : ['Awaiting decision', 'warn'];
}

export async function saveCandidateDecision(item, decision) {
  const response = await fetch('/api/model-candidates/decision', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-MF': '1' },
    body: JSON.stringify({ id: item.id, revision: item.revision, decision }),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || 'Could not save the decision.');
  return result.decision;
}
