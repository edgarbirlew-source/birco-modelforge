import test from 'node:test';
import assert from 'node:assert/strict';
import {measureElbow} from './public/mf-elbow-audit.mjs';
const h='a'.repeat(64), pos=Array.from({length:25},(_,i)=>[i%5,Math.floor(i/5),0]), ids=[];
for(let y=0;y<4;y++)for(let x=0;x<4;x++){const a=y*5+x;ids.push(a,a+1,a+5,a+5,a+1,a+6);}
const fixture = {
  expectedSha256:h,actualSha256:h,indexCount:ids.length,referenceLength:4,
  elbowFaces:Array.from({length:32},(_,i)=>i),readIndex:i=>ids[i],readRest:i=>pos[i],
  poses:[{label:'90° rigid',sample:i=>[-pos[i][1]+4,pos[i][0]-1,2]},
    {label:'135° crushed',sample:i=>[pos[i][0]/10,pos[i][1]/10,0]}],
};
test('unchanged mesh under rigid rotation stays neutral; crushed patch is visible quantitatively',()=>{
  const [good,bad]=measureElbow(fixture);
  for(const key of ['edgeP05','edgeP95','areaP05','areaP95'])assert.equal(good[key],1);
  assert.equal(good.areaBelowQuarter,0);assert.equal(bad.areaBelowQuarter,32);
  assert(bad.edgeP05<.11 && bad.areaP05<.02);
});
test('refuses wrong export, insufficient reviewed sample and malformed data',()=>{
  for(const bad of [{actualSha256:'b'.repeat(64)},{elbowFaces:[0]},{elbowFaces:Array(32).fill(2)},
    {poses:[{label:'bad skin',sample:()=>[0,NaN,1]}]},{readRest:()=>[0,0,0]}])
    assert.throws(()=>measureElbow({...fixture,...bad}),/Elbow audit:/);
});
