
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {planCharacter, planCharacterSheet, validCharacterPlan, PROVIDERS} from './character-worker-plan.mjs';
import {turnaroundPanels} from './turnaround_preprocessor.mjs';
import {gpuJob} from '../tools/app_builds.mjs';

const original = Buffer.from('plain photo');
const good = key=>({by:PROVIDERS[key],verdict:'ready',problems:[]});
const set = word=>['front','left','back'].map(view=>({view,bytes:Buffer.from(view+word)}));
test('clean single photo is reviewed unchanged, once, by all three', async()=>{
  let count=0;
  const r=await planCharacter({source:original,instruction:'one character',
    makeCandidate:async()=>({bytes:original,source:'original'}),
    review:async(key,_,pics)=>{count++;assert.equal(pics[0].data,pics[1].data);return good(key);}});
  assert.equal(count,3);assert.ok(validCharacterPlan(r.plan,original));assert.equal(r.plan.version,1);
});
test('sheet rejects bad crop, recovers, then selects exact distinct RunPod views', async()=>{
  const saved=[];
  const r=await planCharacterSheet({source:original,instruction:'all views',
    makeViews:async({i})=>set(i),
    checkpoint:async a=>saved.push(structuredClone(a)),
    review:async(key,_,pics)=>{
      assert.equal(pics.length,4);assert.equal(pics[0].data,original.toString('base64'));
      if(pics[1].data===set(0)[0].bytes.toString('base64')) return {by:PROVIDERS[key],verdict:'fix first',problems:[{severity:'major',problem:'Front missing feet'}]};
      return good(key);
    }});
  assert.equal(saved.length,1);assert.equal(r.attempts.length,2);
  const photos=r.plan.views.map(({n})=>({n,ext:'jpg'}));
  const job={id:'synthetic',photos,views:{front:0,left:1,back:2},characterPlan:r.plan};
  const worker=gpuJob(job,'synthetic');
  assert.equal(worker.model,'hunyuan3d_2mv');assert.deepEqual(worker.views,{front:'photo_0.jpg',left:'photo_1.jpg',back:'photo_2.jpg'});
  assert.throws(()=>gpuJob({...job,views:{front:0,left:2,back:1}},'synthetic'));
  const resumed=await planCharacterSheet({source:original,previous:saved[0],makeViews:async({i})=>{assert.equal(i,1);return set(1);},review:async key=>good(key)});
  assert.equal(resumed.plan.sha256,r.plan.sha256);
});
test('incomplete, duplicate pixels and content hold never lead to approval', async()=>{
  let calls=0;
  for(const candidate of [set('x').slice(0,1),[{view:'front',bytes:original},{view:'back',bytes:original}]]){
    const r=await planCharacterSheet({source:original,makeViews:async()=>candidate,review:async key=>{calls++;return good(key);}});
    assert.equal(r.plan,undefined);
  }
  assert.equal(calls,0);
  const hold=await planCharacterSheet({source:original,makeViews:async({i})=>{assert.equal(i,0);return set('a');},
    review:async key=>({...good(key),content_concern:key==='gemini'})});
  assert.equal(hold.failure.code,'content_hold');
});
test('only complete supported sheet boxes are kept',()=>{
  const b={xmin:15,ymin:15,xmax:200,ymax:900};
  assert.deepEqual(turnaroundPanels({layout:'single',panels:[]},1000,800),{layout:'single',panels:[]});
  const result=turnaroundPanels({layout:'sheet',panels:[{view:'front',complete:true,bbox:b},{view:'side',complete:true,bbox:b},{view:'back',complete:false,bbox:b}]},1000,800);
  assert.deepEqual(result.panels.map(p=>p.view),['front']);
});
