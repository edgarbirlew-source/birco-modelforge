import {test} from 'node:test';
import assert from 'node:assert/strict';
import {verifyElbowMotion} from './public/mf-elbow-motion.mjs';

const sha='a'.repeat(64);
const fixture=()=>({
  expectedSha256:sha,actualSha256:sha,anchors:{proximal:[0,1,2,3],distal:[4,5,6,7]},vertexCount:8,
  readJoints:()=>[[0,0,0],[1,0,0],[1,1,0]],
  readSkinned:i=>i<4?[.5,i/10,0]:[1,.5,(i-4)/10],
  predictFromSegment:(_,i)=>i<4?[.5,i/10,0]:[1,.5,(i-4)/10],
  requestedDegrees:90,angleToleranceDegrees:2,maxRelativeError:.05
});
test('actual bend and attached proximal and distal skin qualify for strain assessment',()=>{
  const out=verifyElbowMotion(fixture());
  assert.equal(out.observedDegrees,90); assert.equal(out.strainEvidenceEligible,true);
});
test('a frozen arm cannot pass merely because the pose was labeled 90 degrees',()=>{
  const out=verifyElbowMotion({...fixture(),readJoints:()=>[[0,0,0],[1,0,0],[2,0,0]]});
  assert.equal(out.observedDegrees,0); assert.equal(out.strainEvidenceEligible,false);
});
test('rigid translation relative to the rig fails despite an actual joint bend',()=>{
  const f=fixture();
  const out=verifyElbowMotion({...f,readSkinned:i=>f.readSkinned(i).map((x,j)=>j===2?x+.2:x)});
  assert.equal(out.bendObserved,true); assert.equal(out.skinAttached,false);
  assert(out.attachment.proximal.relativeMax>.19 && out.attachment.distal.relativeMax>.19);
});
test('stale bytes and overlapping attachment regions are rejected',()=>{
  assert.throws(()=>verifyElbowMotion({...fixture(),actualSha256:'b'.repeat(64)}),/export changed/);
  const f=fixture();f.anchors.distal[0]=0;
  assert.throws(()=>verifyElbowMotion(f),/repeated anchor/);
});
