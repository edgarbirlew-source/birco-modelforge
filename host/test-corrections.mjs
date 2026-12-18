import assert from 'node:assert/strict';
import test from 'node:test';
import { createHash, randomUUID } from 'node:crypto';
import { spawn } from 'node:child_process';
import { mkdtemp, mkdir, readdir, readFile, rm, writeFile, copyFile, symlink } from 'node:fs/promises';
import { once } from 'node:events';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createServer } from 'node:net';

function openFixture() {
 const points=[[0,0,0],[0.03,0,0],[0,0.03,0],[0,0,1]];
 const idx=[0,1,3,1,2,3,2,0,3],raw=Buffer.alloc(68);
 points.flat().forEach((x,i)=>raw.writeFloatLE(x,i*4));idx.forEach((x,i)=>raw.writeUInt16LE(x,48+i*2));
 const data={asset:{version:'2.0'},meshes:[{primitives:[{attributes:{POSITION:0},indices:1}]}],
  buffers:[{byteLength:raw.length}], bufferViews:[{buffer:0,byteOffset:0,byteLength:48},{buffer:0,byteOffset:48,byteLength:18}],
  accessors:[{bufferView:0,componentType:5126,count:4,type:'VEC3',min:[0,0,0],max:[0.03,0.03,1]},{bufferView:1,componentType:5123,count:9,type:'SCALAR'}]};
 const str=JSON.stringify(data), j=Buffer.from(str+' '.repeat((4-str.length%4)%4)),h=Buffer.alloc(20),b=Buffer.alloc(8);
 h.write('glTF');h.writeUInt32LE(2,4);h.writeUInt32LE(28+j.length+raw.length,8);h.writeUInt32LE(j.length,12);h.write('JSON',16);
 b.writeUInt32LE(raw.length);b.write('BIN',4);
 return Buffer.concat([h,j,b,raw]);
}
test('signed-in ModelForge performs an isolated edit, preserves source and refuses unsupported or stale requests', async t => {
 const root=await mkdtemp(join(tmpdir(),'mf-correction-test-'));
 t.after(()=>rm(root,{recursive:true,force:true}));
 // The isolated server imports the project's pinned sharp dependency (ESM ignores NODE_PATH).
 await symlink(fileURLToPath(new URL('./node_modules/', import.meta.url)), join(root,'node_modules'), 'dir');
 const serverPath=join(root,'server.mjs'), asset=join(root,'public/models/data/test.glb');
 for(const name of ['server.mjs','apps-api.mjs','corrections.mjs','rig-deformation.mjs','wardrobe.mjs','connect.mjs','gen.mjs','turnaround_preprocessor.mjs','turnaround-silhouette.mjs','character-worker-plan.mjs','providers.mjs','mesh-repair.mjs','edit-engine.mjs','edit-plan.mjs','edit-understand.mjs','rig.mjs','appearance.mjs','issues.mjs','builds.mjs','photo-prep.mjs','moderation.mjs','references.mjs','removed.mjs','categories.mjs','sounds.mjs','sound-listen.mjs','style-sheet.mjs','audiocom.mjs','release-review.mjs','review-gate.mjs','reviewer-guide.mjs','face-review.mjs','model-candidates.mjs','candidate-kit-pack.mjs','build-kits.mjs','touchup.mjs','say.mjs','voice-providers.mjs','storage.mjs','scans.mjs','upload-sets.mjs','lineage.mjs']) await copyFile(new URL(name,import.meta.url),join(root,name));
 const readerPath=join(root,'edit-understand.mjs'), readerCode=await readFile(readerPath,'utf8');
 const readerMarker="ai = 'auto' }) {\n  const user = ";
 assert.ok(readerCode.includes(readerMarker));
 await writeFile(readerPath,readerCode.replace(readerMarker,"ai = 'auto' }) {\n  if (title === 'Single mesh fixture') return { by:'OpenAI', understood:'Local hair cleanup', commands:[], rebuild:'A reader suggested a full rebuild.' };\n  const user = "));
 // Tripwire in this isolated test server: even one accidental rebuild would be visible in the response.
 const buildPath=join(root,'builds.mjs'), buildCode=await readFile(buildPath,'utf8');
 const rebuildMarker='export async function rebuildFrom(';
 assert.ok(buildCode.includes(rebuildMarker));
 await writeFile(buildPath,buildCode.replace(rebuildMarker,'async function unusedRealRebuildFrom(')+"\nexport async function rebuildFrom(){ return {id:'unexpected-rebuild',name:'unexpected-rebuild',status:'queued'}; }\n");
 await mkdir(join(root,'public/models/data'),{recursive:true});
 await copyFile(new URL('public/mf-look.mjs',import.meta.url),join(root,'public/mf-look.mjs'));
 await copyFile(new URL('public/mf-paint.mjs',import.meta.url),join(root,'public/mf-paint.mjs'));
 const vendor='public/vendor/three/addons/libs';
 await mkdir(join(root,vendor),{recursive:true});
 await copyFile(new URL(vendor+'/meshopt_decoder.module.js',import.meta.url),join(root,vendor,'meshopt_decoder.module.js'));
 await writeFile(join(root,'package.json'),'{"type":"module"}');
 await writeFile(join(root,'public/models/library.json'),JSON.stringify({models:[{id:'test_v3',title:'Chip test fixture',glb:'data/test.glb'}]}));
 const modelData=openFixture(), sha=createHash('sha256').update(modelData).digest('hex');
 await writeFile(asset,modelData);
 const queue=join(root,'requests'),gen=join(root,'gen');
 const free=createServer();free.listen(0,'127.0.0.1');await once(free,'listening');const port=free.address().port;await new Promise(ok=>free.close(ok));
 const url='http://127.0.0.1:'+port;
 const env={...process.env, PORT:String(port),MF_PASSWORD:'test-password',MF_SECRET:'fixture-secret',MF_CORRECTIONS_DIR:queue,MF_GEN_DIR:gen,MF_ISSUES_DIR:join(root,'issues'),REPLICATE_API_TOKEN:''};
 let child;
 t.after(()=>{if(child)child.kill();});
 async function start(){
  child=spawn(process.execPath,[serverPath],{env,stdio:['ignore','pipe','inherit']});
  await new Promise((ok,no)=>{child.stdout.once('data',ok);child.once('error',no);child.once('exit',()=>no(new Error('Server exited before listening')));});
 }
 await start();
 const qs='/api/corrections?source=library&modelId=test_v3';
 assert.equal((await fetch(url+qs)).status,401);
 const login=await fetch(url+'/login',{method:'POST',body:new URLSearchParams({password:'test-password'}),redirect:'manual'});
 assert.equal(login.status,303);
 const Cookie=login.headers.get('set-cookie').split(';')[0], get=()=>fetch(url+qs,{headers:{Cookie}});
 const pilotPath='/api/corrections/head-preview';
 const pilotBody=JSON.stringify({source:'library',modelId:'test_v3',sourceSha256:sha});
 const pilotHeaders={'Content-Type':'application/json'};
 assert.equal((await fetch(url+pilotPath,{method:'POST',headers:{...pilotHeaders,'X-MF':'1'},body:pilotBody})).status,401);
 assert.equal((await fetch(url+pilotPath,{method:'POST',headers:{...pilotHeaders,Cookie},body:pilotBody})).status,403);
 assert.equal((await fetch(url+pilotPath,{method:'POST',headers:{...pilotHeaders,Cookie,'X-MF':'1'},body:pilotBody})).status,422);
 assert.equal((await (await get()).json()).headStabilityPreview,undefined);
 const row={source:'library',modelId:'test_v3',sourceSha256:sha,instructions:'Close the open seam. Keep the shape.',requestId:randomUUID()};
 const post=(b,header, stringify=true)=>fetch(url+'/api/corrections',{method:'POST',headers:{Cookie,...(header?{'X-MF':'1'}:{}),'Content-Type':'application/json'},body:stringify?JSON.stringify(b):b});
 assert.deepEqual((await (await get()).json()).model,{source:'library',id:'test_v3',title:'Chip test fixture',sha256:sha,version:0});
 assert.equal((await post(row,false)).status,403);
 const stale=await post({...row,sourceSha256:'a'.repeat(64)},true); assert.equal(stale.status,409);
 const staleJ=await stale.json(); assert.equal(staleJ.error,'The model version changed. Reload before running an edit.'); assert.equal(staleJ.currentSha256,sha);
 assert.equal((await post({...row,modelId:'../server'},true)).status,404);
 assert.equal((await post({...row,instructions:' '},true)).status,400);
 assert.equal((await post('x'.repeat(30500),true,false)).status,413);
 const vague=await post({...row,instructions:'Make it nicer somehow',requestId:randomUUID()},true);assert.equal(vague.status,201);
 const vr=(await vague.json()).correction;assert.equal(vr.state,'not_changed');assert.match(vr.report.notDone[0].reason,/needs a builder/);assert.match(vr.report.builder.issueId,/^\d{8}T\d{6}Z-[a-f0-9]{6}$/,'filed for a builder');
 const accepted=await post(row,true);assert.equal(accepted.status,201);
 const repaired=(await accepted.json()).correction;
 assert.equal(repaired.state,'preview_ready');assert.equal(repaired.report.done[0].step,'Close open seam');
 assert.match(repaired.report.done[0].result,/open edges 3 → 0, 1 triangles added/);
 assert.equal((await fetch(url+repaired.preview.url)).status,401);
 const preview=await fetch(url+repaired.preview.url,{headers:{Cookie}});
 assert.equal(preview.status,200);
 assert.equal(createHash('sha256').update(Buffer.from(await preview.arrayBuffer())).digest('hex'),repaired.preview.sha256);
 assert.equal((await post(row,true)).status,200);
 assert.equal((await post({...row,instructions:'different'},true)).status,409);
 assert.equal((await readdir(queue)).filter(n=>!n.startsWith('versions')).length,3);
 assert.deepEqual(await readFile(asset),modelData);
 await assert.rejects(readdir(gen),err=>err.code==='ENOENT');
 const ended=once(child,'exit');child.kill();await ended;await start();
 let list=(await (await get()).json()).corrections;
 assert.equal(list.length,2);const kept=list.find(x=>x.id===row.requestId);assert.equal(kept.model.sha256,sha);assert.equal(kept.state,'preview_ready');assert.equal(kept.instructions,row.instructions);
 // accept as a new version: the viewer path now serves it, ?original serves the shipped file, restore goes back
 const glb=()=>fetch(url+'/models/data/test.glb',{headers:{Cookie}}).then(r=>r.arrayBuffer()).then(b=>createHash('sha256').update(Buffer.from(b)).digest('hex'));
 const acc=await fetch(url+'/api/corrections/accept',{method:'POST',headers:{Cookie,'X-MF':'1','Content-Type':'application/json'},body:JSON.stringify({id:row.requestId})});
 assert.equal(acc.status,201);assert.equal((await acc.json()).version,1);
 assert.equal(await glb(),repaired.preview.sha256);
 const now=(await (await get()).json());assert.equal(now.model.version,1);assert.equal(now.model.sha256,repaired.preview.sha256);assert.equal(now.versions.current,1);
 const orig=await fetch(url+'/models/data/test.glb?original=1',{headers:{Cookie}});assert.deepEqual(Buffer.from(await orig.arrayBuffer()),modelData);
 const back=await fetch(url+'/api/corrections/restore',{method:'POST',headers:{Cookie,'X-MF':'1','Content-Type':'application/json'},body:JSON.stringify({source:'library',modelId:'test_v3',version:0})});
 assert.equal(back.status,200);assert.equal(await glb(),sha);
 assert.deepEqual(await readFile(asset),modelData);
 await writeFile(asset,'test-model-data: revision 2 is larger');
 assert.equal((await post({...row,requestId:randomUUID()},true)).status,409);
 list=(await (await get()).json()).corrections;
 assert.equal(list.length,2);assert.ok(list.every(x=>x.model.sha256===sha));
 const run='20261216T120000Z-ff1212', runDir=join(gen,run);
 await mkdir(runDir,{recursive:true});
 await writeFile(join(runDir,'job.json'),JSON.stringify({id:run,name:'Single mesh fixture',kind:'character',status:'succeeded'}));
 await writeFile(join(runDir,'model.glb'),modelData);
 const mask={source:'generated',modelId:run,sourceSha256:sha,ai:'openai',instructions:'Remove only the hair clump inside the circle. Keep the rest unchanged.'};
 for(let i=0;i<2;i++){
  const res=await post({...mask,requestId:randomUUID()},true);assert.equal(res.status,201);
  const record=(await res.json()).correction;
  assert.equal(record.state,'not_changed');assert.equal(record.report.build,undefined);
  assert.ok(record.report.notDone.some(d=>d.step==='Local edit unavailable'&&/No new build was started/.test(d.reason)));
  assert.ok(record.report.builder?.issueId);
 }
 assert.deepEqual(await readdir(gen),[run]);
 assert.deepEqual(await readFile(join(runDir,'model.glb')),modelData);
});
