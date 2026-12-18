import './test-character-normals.mjs';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { historicalIntakeMessage, intakeFailureMessage, planCharacter, PROVIDERS, validCharacterPlan } from './character-worker-plan.mjs';
import { decide } from './review-gate.mjs';
import { gpuJob } from '../tools/app_builds.mjs';

const original = Buffer.from('original contact sheet');
const wrong = Buffer.from('bad vertical strip');
const front = Buffer.from('single front view');
const pass = key => ({ by: PROVIDERS[key], verdict: 'ready', problems: [], missing_references: [] });
const fail = key => ({ by: PROVIDERS[key], verdict: 'fix first', problems: [{ severity: 'major', problem: 'Feet on top; head missing; second figure below' }] });

test('all reviewers see exact candidate; repair precedes GPU delegation', async () => {
  let calls = 0;
  const result = await planCharacter({ source: original, instruction: 'one character',
    makeCandidate: ({ i, feedback }) => {
      if (i) assert.match(feedback, /head missing/);
      return { bytes: i ? front : wrong };
    },
    review: async (key, _, pics) => {
      calls++;
      assert.equal(pics[0].data, original.toString('base64'));
      return pics[1].data === wrong.toString('base64') ? fail(key) : pass(key);
    }
  });
  assert.equal(calls, 6);
  assert.equal(result.attempts.length, 2);
  assert.ok(validCharacterPlan(result.plan, front));
  assert.equal(validCharacterPlan(result.plan, wrong), false);
  const build = { id: 'test', photos: [{ n: 0, ext: 'jpg' }], faces: 80000, characterPlan: result.plan };
  const worker = gpuJob(build, 'test_a1');
  assert.deepEqual(worker.character_plan, result.plan);
  assert.deepEqual(worker.images, ['photo_0.jpg']);
  assert.equal(worker.gpu_max_faces, 80000);
  assert.equal(worker.model, 'hunyuan3d_2');
  assert.throws(() => gpuJob({ ...build, views: { front: 0, back: 0 } }, 'test'), /Invalid/);
});

test('repeated rejected pixels and unavailable providers never authorize the worker', async () => {
  for (const outage of [false, true]) {
    let calls = 0;
    const result = await planCharacter({ source: original, instruction: 'one character',
      makeCandidate: () => ({ bytes: wrong }),
      review: async key => {
        calls++;
        return key === 'gemini' ? (outage ? { by: 'Gemini', error: 'timeout' } : fail(key)) : pass(key);
      }
    });
    assert.equal(calls, 3);
    assert.equal(result.plan, null);
  }
});

test('an explicit fix-first without a major finding is not a reviewer pass', () => {
  const reviews = Object.keys(PROVIDERS).map(pass);
  reviews[1].verdict = 'fix first';
  assert.equal(decide(reviews, { sha256: 'a'.repeat(64), sources: 2, renders: 3 }).passed, false);
});


test('crop rejection without a major description still triggers one automatic correction', async () => {
  const result = await planCharacter({ source: original, instruction: 'one character',
    makeCandidate: ({i, feedback}) => {
      if (i) assert.match(feedback, /head-to-toe/);
      return { bytes: i ? front : original, source: i ? 'crop' : 'original' };
    },
    review: async (key, _, pics) => pics[1].data === original.toString('base64')
      ? { ...pass(key), verdict: 'fix first' } : pass(key)
  });
  assert.deepEqual(result.attempts.map(a => a.source), ['original', 'crop']);
  assert.ok(validCharacterPlan(result.plan, front));
});

test('diagnostics distinguish unusable providers from rejected pixels without leaking details', async () => {
  const result = await planCharacter({ source: original, makeCandidate: () => ({ bytes: front }),
    review: async key => key === 'gemini' ? { by: PROVIDERS[key], error: 'HTTP 429 private provider response' } : pass(key)
  });
  assert.equal(result.plan, null);
  assert.equal(result.attempts.length, 1);
  const explanation = intakeFailureMessage(result.failure);
  assert.match(explanation, /Gemini \(usage or billing limit\).*No GPU was started/);
  assert.doesNotMatch(JSON.stringify(result) + explanation, /private provider response/);
  assert.match(intakeFailureMessage({ code: 'repeated_candidate' }), /did not change the rejected image/);
});

test('preserved old runs show the recorded class of failure without rewriting the job', () => {
  const job = { error: 'The three reviewers could not verify one complete character image. No GPU was started.',
    characterWorker: { state: 'blocked', attempts: [{ reviews: [
      { by: 'Claude', verdict: 'ready', error: false }, { by: 'Gemini', error: true }, { by: 'OpenAI', verdict: 'ready', error: false }
    ] }] } };
  assert.match(historicalIntakeMessage(job), /Gemini \(no valid response\)/);
  job.characterWorker.attempts[0].reviews[1] = { by: 'Gemini', verdict: 'fix first', error: false };
  assert.match(historicalIntakeMessage(job), /did not approve a complete front view/);
  assert.equal(historicalIntakeMessage({ ...job, error: 'Could not read the reference.' }), null);
});
