// node host/test-face-review.mjs : request checks, cleaning and the two-vote median merge (no network)
import assert from 'node:assert/strict';
import { checkRequest, clean, merge, reviewFace } from './face-review.mjs';
const shapes = ['jawOpen', 'mouthSmileLeft', 'eyeBlinkLeft', 'eyeSquintLeft'];
assert.ok(checkRequest({}).error);
assert.ok(checkRequest({ shapes, pictures: [{ mime: 'image/gif', data: 'AAAA' }] }).error);
const ok = checkRequest({ shapes, pictures: [{ mime: 'image/jpeg', data: 'AAAA', label: 'ref 1' }], context: 'x' }); assert.equal(ok.pics.length, 1);
const c = clean({ score: 14, channels: [{ shape: 'jawOpen', gain: 9, clamp: 0.5 }, { shape: 'bogus', gain: 1, clamp: 1 }], couplings: [{ driver: 'eyeBlinkLeft', target: 'eyeSquintLeft', amount: 0.3 }], shader: { skin_pores: 2 } }, 'X', 'm', shapes);
assert.equal(c.score, 10); assert.equal(c.channels.length, 1); assert.equal(c.channels[0].gain, 2); assert.equal(c.shader.skin_pores, 2); assert.equal(c.shader.freckles, 1);
const r = (g, extra = {}) => clean({ score: 5, channels: g == null ? [] : [{ shape: 'jawOpen', gain: g, clamp: 0.6 }], couplings: [{ driver: 'eyeBlinkLeft', target: 'eyeSquintLeft', amount: 0.3 }], shader: { skin_pores: 2 }, ...extra }, 'X', 'm', shapes);
const m = merge([r(1.4), r(1.2), r(null)]);
assert.equal(m.channels.length, 1); assert.equal(m.channels[0].gain, 1.2); assert.equal(m.channels[0].votes, 2);
assert.equal(m.couplings[0].amount, 0.3); assert.equal(m.shader.skin_pores, 2);
assert.equal(merge([r(1.4), r(null), r(null)]).channels.length, 0);   // one vote is not enough
const fake = { claude: async () => r(1.5), gemini: async () => r(1.3), openai: async () => ({ by: 'OpenAI', error: 'HTTP 500' }) };
const out = await reviewFace(ok, fake); assert.equal(out.merged.answered, 2); assert.equal(out.merged.channels[0].gain, 1.4);
console.log('face-review ok');
// route: refused without sign-in or key, accepted with the key (fake providers are not reachable here, so only auth is checked)
import { spawn } from 'node:child_process';
const port = 18000 + Math.floor(Math.random() * 1000);
const srv = spawn(process.execPath, ['server.mjs'], { cwd: new URL('.', import.meta.url), env: { ...process.env, PORT: String(port), MF_PASSWORD: 'p', MF_FACE_REVIEW_KEY: 'face-key', ANTHROPIC_API_KEY: '', GEMINI_API_KEY: '', OPENAI_API_KEY: '' }, stdio: 'ignore' });
try {
  for (let i = 0; i < 50; i++) { try { await fetch(`http://127.0.0.1:${port}/healthz`); break; } catch { await new Promise(r => setTimeout(r, 100)); } }
  let x = await fetch(`http://127.0.0.1:${port}/api/face-review`, { method: 'POST', body: '{}' }); assert.equal(x.status, 401);
  x = await fetch(`http://127.0.0.1:${port}/api/face-review`, { method: 'POST', body: '{}', headers: { authorization: 'Bearer wrong' } }); assert.equal(x.status, 401);
  x = await fetch(`http://127.0.0.1:${port}/api/face-review`, { method: 'POST', body: '{}', headers: { authorization: 'Bearer face-key' } }); assert.equal(x.status, 400);
  console.log('face-review route ok');
} finally { srv.kill(); }

// Manual Face and Say share the same deformation-backed binding check.
import { applyFaceMorph, bindFaceMorphs, restoreFaceMorphs } from './public/mf-face-bindings.mjs';
const pos = array => ({itemSize:3,count:array.length/3,
  getX:i=>array[3*i],getY:i=>array[3*i+1],getZ:i=>array[3*i+2]});
const mesh=(names, data, relative, weights)=>{
  const base = pos([1,2,3,4,5,6]);
  return {isMesh:true,morphTargetDictionary:Object.fromEntries(names.map((n,i)=>[n,i])),morphTargetInfluences:weights,
    geometry:{attributes:{position:base},morphAttributes:{position:data.map(pos)},morphTargetsRelative:relative}};
};
const valid=mesh(['blink','dummy','nan','wrongLength','unrelated'],
  [[0,0,0,0,-.2,0],[0,0,0,0,0,0],[.4,0,0,0,NaN,0],[.4,0,0],[.4,0,0,0,0,0]],true,[.2,0,0,0,.7]);
const absolute=mesh(['jawOpen','sameAsRest'],[[1,2,3,4,5.1,6],[1,2,3,4,5,6]],false,[.15,0]);
const impostor=mesh(['jawOpen'],[[0,0,0,0,0,0]],true,[.3]);
const malicious=mesh(['jawOpen'],[[0,0,.1,0,0,0]],true,[0]); malicious.morphTargetDictionary.jawOpen=99;
const bound=bindFaceMorphs({traverse:fn=>[valid,absolute,impostor,malicious].forEach(fn)},
  ['blink','dummy','nan','wrongLength','jawOpen','sameAsRest']);
assert.deepEqual([...bound.keys()],['blink','jawOpen']);
applyFaceMorph(bound,'blink',.9);applyFaceMorph(bound,'jawOpen',.6);applyFaceMorph(bound,'blink',Infinity);
assert.deepEqual(valid.morphTargetInfluences,[.9,0,0,0,.7]);
assert.deepEqual(absolute.morphTargetInfluences,[.6,0]);assert.deepEqual(impostor.morphTargetInfluences,[.3]);
restoreFaceMorphs(bound);
assert.deepEqual(valid.morphTargetInfluences,[.2,0,0,0,.7]);
assert.deepEqual(absolute.morphTargetInfluences,[.15,0]);
console.log('face controls bind only to finite nonzero authored deformation; unrelated weights are preserved');
