
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {planCharacter, planCharacterSheet, validCharacterPlan, PROVIDERS} from './character-worker-plan.mjs';
import {turnaroundPanels, prepareTurnaroundViews} from './turnaround_preprocessor.mjs';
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

test('vision boxes produce real isolated JPEGs from a synthetic sheet',async()=>{
  const {default:sharp}=await import('sharp');
  const svg=Buffer.from('<svg width="600" height="300" xmlns="http://www.w3.org/2000/svg"><rect width="600" height="300" fill="white"/><rect x="55" y="28" width="100" height="242" fill="red"/><rect x="245" y="28" width="100" height="242" fill="lime"/><rect x="435" y="28" width="100" height="242" fill="blue"/></svg>');
  const original=await sharp(svg).jpeg().toBuffer();
  const contents={layout:'sheet',panels:[['front',90,260],['left',403,580],['back',720,900]].map(([view,xmin,xmax])=>({view,complete:true,bbox:{xmin,xmax,ymin:85,ymax:915}}))};
  const mock={chat:{completions:{create:async()=>({choices:[{finish_reason:'stop',message:{content:JSON.stringify(contents)}}]})}}};
  const result=await prepareTurnaroundViews(original,mock);
  assert.deepEqual(result.views.map(x=>x.view),['front','left','back']);
  for (const [channel,view] of result.views.entries()){
    const {data,info}=await sharp(view.bytes).raw().toBuffer({resolveWithObject:true});
    const mid=(Math.floor(info.height/2)*info.width+Math.floor(info.width/2))*info.channels;
    assert.ok(data[mid+channel]>215);
    assert.ok([0,1,2].filter(i=>i!==channel).every(i=>data[mid+i]<45));
    assert.ok(info.width<250);
  }
});
