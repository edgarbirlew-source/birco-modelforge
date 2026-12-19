// Synthetic router/volume test; no real app requests, model provider, moderation, deployment, or job worker.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdtemp, mkdir, readdir, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { Readable } from 'node:stream';
const dir = await mkdtemp(join(tmpdir(), 'mf-owner-build-test-'));
const savedEnv = new Map();
function env(k,v) { savedEnv.set(k, process.env[k]); process.env[k]=v; }
env('MF_APP_REQUESTS_DIR',join(dir,'requests'));
env('MF_APP_KEYS_DIR',join(dir,'keys'));
env('MF_GEN_DIR',join(dir,'gen'));
env('MF_APP_OWNER_BUILDS','1');
env('MF_APP_REFERENCE_BUDGET_USD','0.48');
env('MF_APP_REFERENCE_RESERVE_USD','0.16');
env('GEMINI_API_KEY','mock-only-gemini');
env('OPENAI_API_KEY','mock-only-openai');
const originalFetch = globalThis.fetch;
const fetchCalls = [];
globalThis.fetch = async (url, init) => {
  fetchCalls.push([String(url), init?.method]);
  assert.match(String(url), /generativelanguage\.googleapis\.com\/v1beta\/models/);
  assert.ok(!JSON.parse(init.body).tools, 'pilot never calls grounded lookup');
  if (fetchCalls.length === 2) return Response.json({error:{message:'offline rate fixture'}},{status:429});
  return Response.json({candidates:[{content:{parts:[{inlineData:{mimeType:'image/png',data:'YWJj'}}]}}]});
};
const sha = raw => createHash('sha256').update(raw).digest('hex');
const primary = 'mfk_'+'a'.repeat(44), other = 'mfk_'+'b'.repeat(44);
const ids = Array.from({length:4},(_,i)=>'req-20261219-0000000'+i);
const rows = ids.map((id,i)=>({id, app:'perceptifx', title:'Fixture '+i, details:'Dummy prompt', references:[], status:'waiting',
  created:'2026-12-19T00:00:00Z', request_key_hash:sha(primary)}));
const origin = 'https://model.invalid';
let starts = 0;
const json = (_,status,body) => { response=[status,body]; }; // each call below gets its own collector
let response;
try {
  await mkdir(process.env.MF_APP_REQUESTS_DIR);
  await mkdir(process.env.MF_APP_KEYS_DIR);
  await mkdir(process.env.MF_GEN_DIR);
  const file = join(process.env.MF_APP_REQUESTS_DIR,'requests.json');
  await writeFile(file, JSON.stringify({requests:rows}));
  await writeFile(join(process.env.MF_APP_KEYS_DIR,'keys.json'),JSON.stringify({keys:[
    {app:'perceptifx',hash:sha(primary),id:'fixture-primary'},
    {app:'perceptifx',hash:sha(other),id:'fixture-other'}
  ]}));
  const {handleAppRequests,handleApps} = await import('./apps-api.mjs');
  const {drawReferences} = await import('./references.mjs');
  function req(method, headers, payload) { return Object.assign(Readable.from(payload ? [JSON.stringify(payload)] : []),{method,headers}); }
  const startBuild = async ({instruction}, {appBuildId}) => {
    starts++;
    const id = appBuildId;
    assert.match(id,/^\d{8}T\d{6}Z-[a-f0-9]{6}$/);
    if (instruction.includes('Fixture 1')) return [422,{error:'Fixture validation failed.'}];
    if (instruction.includes('Fixture 2')) throw Error('lost response after an unknown result');
    await mkdir(join(process.env.MF_GEN_DIR,id));
    await writeFile(join(process.env.MF_GEN_DIR,id,'job.json'),JSON.stringify({id,status:'queued'}));
    return [200,{job:{id}}];
  };
  const decide = async (id, { owner=true, confirm=true, decision='approve-and-build', xmf='1' }={}) => {
    let out;
    await handleAppRequests(req('POST',{'x-mf':xmf,authorization:'Bearer '+primary},{id,decision,confirm_build:confirm}),null,
      new URL(origin+'/api/app-requests/decide'),{json:(_,status,body)=>{out=[status,body];},authed:()=>owner,startBuild});
    return out;
  };
  const list = async key => {
    await handleApps(req('GET',{authorization:'Bearer '+key}),null,new URL(origin+'/api/apps/v1/requests'),{json,root:dir,origin});
    return response;
  };
  assert.equal((await decide(ids[0],{owner:false}))[0],401);
  assert.equal((await decide(ids[0],{confirm:false}))[0],400);
  assert.equal((await decide(ids[0],{xmf:''}))[0],403);
  assert.equal((await decide(ids[0],{decision:'approved'}))[0],200);
  assert.equal(starts,0,'normal Approve never starts a build');
  const [a,b]=await Promise.all([decide(ids[0]),decide(ids[0])]);
  assert.deepEqual([a[0],b[0]].sort(),[200,202]);
  assert.equal(starts,1);
  assert.equal(a[1].request.build.id,b[1].request.build.id);
  const jobId = a[1].request.build.id;
  assert.equal((await list(other))[1].requests.length,0,'another key for this app must not see new requests or build details');
  const [providerListStatus,providerList] = await list(primary);
  assert.equal(providerListStatus,200);
  assert.equal(providerList.requests.find(x=>x.id === ids[0]).build.status,'queued');
  assert.ok(!JSON.stringify(providerList).includes(sha(primary)),'no key fingerprint in receipt');
  await writeFile(join(process.env.MF_GEN_DIR,jobId,'job.json'),JSON.stringify({id:jobId,status:'succeeded',model:'model.glb'}));
  const receipt = (await list(primary))[1].requests.find(x=>x.id===ids[0]).build;
  assert.equal(receipt.workbench_url,origin+'/workbench/?model=job-'+jobId);
  assert.equal((await decide(ids[1]))[0],422);
  assert.equal((await decide(ids[1]))[1].request.build.status,'failed');
  assert.equal((await decide(ids[2]))[0],502);
  assert.equal((await decide(ids[2]))[1].request.build.status,'start-unconfirmed');
  assert.equal(starts,3,'known and unknown failures never repeat a paid start');
  assert.equal((await decide(ids[3]))[0],429);
  assert.equal(starts,3);
  const current=JSON.parse(await readFile(file,'utf8')).requests.find(x=>x.id===ids[3]);
  assert.equal(current.status,'waiting');
  assert.ok(!current.build_id,'budget refusal costs no job ID or permanent start marker');
  assert.ok(!(await readdir(join(process.env.MF_APP_REQUESTS_DIR,'build-starts'))).includes(ids[3]));
  const {handleBuilds} = await import('./builds.mjs');
  const retryFile = join(process.env.MF_GEN_DIR,jobId,'job.json');
  const retryFixture = JSON.stringify({id:jobId,status:'failed',route:'gpu',from_words:true,app_reference_pilot:true,inputs:[]});
  await writeFile(retryFile,retryFixture);
  let retry;
  await handleBuilds(req('POST',{'x-mf':'1'}),null,new URL(origin+'/api/builds/retry?id='+jobId),{
    json:(_,status,body)=>{retry=[status,body];},authed:()=>true
  });
  assert.equal(retry[0],409);
  assert.match(retry[1].error,/one reference allowance/);
  assert.equal(await readFile(retryFile,'utf8'),retryFixture,'retry refusal leaves the job untouched');
  assert.equal(fetchCalls.length,0,'synthetic router integration never reaches a provider');
  const references=await drawReferences('synthetic bench',{boundedPilot:true});
  assert.equal(references.views.length,3);
  assert.equal(fetchCalls.length,4,'one attempt per view: no retry, no fallback, no lookup');
  console.log('ok synthetic app owner build: authorizations, once-only start, status, key isolation, and reference allowance');
} finally {
  globalThis.fetch=originalFetch;
  for (const [k,v] of savedEnv) { if(v===undefined)delete process.env[k];else process.env[k]=v; }
  await rm(dir,{recursive:true,force:true});
}
