import assert from 'node:assert/strict';
import test from 'node:test';
import { reviewDispatchPlan } from '../tools/app_builds.mjs';

test('review dispatch batches every succeeded id into one workflow_dispatch', () => {
  assert.equal(reviewDispatchPlan([]), null);
  assert.equal(reviewDispatchPlan(null), null);
  const p = reviewDispatchPlan(['20261130T154204Z-16e3b1', 'job-20261130T154207Z-1228b4', '20261130T154204Z-16e3b1', ''], { runId: '46459254111' });
  assert.equal(p.ref, 'main');
  assert.equal(p.inputs.ids, 'job-20261130T154204Z-16e3b1,job-20261130T154207Z-1228b4');
  assert.equal(p.inputs.tag, 'app-builds-46459254111');
});
