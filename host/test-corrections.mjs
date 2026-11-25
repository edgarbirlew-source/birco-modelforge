import assert from 'node:assert/strict';
import test from 'node:test';
import { createHash, randomUUID } from 'node:crypto';
import { spawn } from 'node:child_process';
import { mkdtemp, mkdir, readdir, readFile, rm, writeFile, copyFile } from 'node:fs/promises';
import { once } from 'node:events';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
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
 const serverPath=join(root,'server.mjs'), asset=join(root,'public/models/data/test.glb');
 for(const name of ['server.mjs','corrections.mjs','connect.mjs','gen.mjs','mesh-repair.mjs']) await copyFile(new URL(name,import.meta.url),join(root,name));
 await mkdir(join(root,'public/models/data'),{recursive:true});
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
 const env={...process.env, PORT:String(port),MF_PASSWORD:'test-password',MF_SECRET:'fixture-secret',MF_CORRECTIONS_DIR:queue,MF_GEN_DIR:gen,REPLICATE_API_TOKEN:''};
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
 const row={source:'library',modelId:'test_v3',sourceSha256:sha,instructions:'Close the open seam. Keep the shape.',requestId:randomUUID()};
 const post=(b,header, stringify=true)=>fetch(url+'/api/corrections',{method:'POST',headers:{Cookie,...(header?{'X-MF':'1'}:{}),'Content-Type':'application/json'},body:stringify?JSON.stringify(b):b});
 assert.deepEqual((await (await get()).json()).model,{source:'library',id:'test_v3',title:'Chip test fixture',sha256:sha});
 assert.equal((await post(row,false)).status,403);
 assert.equal((await post({...row,sourceSha256:'a'.repeat(64)},true)).status,409);
 assert.equal((await post({...row,modelId:'../server'},true)).status,404);
 assert.equal((await post({...row,instructions:' '},true)).status,400);
 assert.equal((await post('x'.repeat(30500),true,false)).status,413);
 assert.equal((await post({...row,instructions:'Smooth all the wrinkles and repaint'},true)).status,422);
 const accepted=await post(row,true);assert.equal(accepted.status,201);
 const repaired=(await accepted.json()).correction;
 assert.equal(repaired.preview.openEdgesBefore,3);assert.equal(repaired.preview.openEdgesAfter,0);
 assert.equal(repaired.preview.trianglesAdded,1);
 assert.equal((await fetch(url+repaired.preview.url)).status,401);
 const preview=await fetch(url+repaired.preview.url,{headers:{Cookie}});
 assert.equal(preview.status,200);
 assert.equal(createHash('sha256').update(Buffer.from(await preview.arrayBuffer())).digest('hex'),repaired.preview.sha256);
 assert.equal((await post(row,true)).status,200);
 assert.equal((await post({...row,instructions:'different'},true)).status,409);
 assert.equal((await readdir(queue)).length,2);
 assert.deepEqual(await readFile(asset),modelData);
 await assert.rejects(readdir(gen),err=>err.code==='ENOENT');
 const ended=once(child,'exit');child.kill();await ended;await start();
 let list=(await (await get()).json()).corrections;
 assert.equal(list.length,1);assert.equal(list[0].model.sha256,sha);assert.equal(list[0].state,'preview_ready');assert.equal(list[0].instructions,row.instructions);
 await writeFile(asset,'test-model-data: revision 2 is larger');
 assert.equal((await post({...row,requestId:randomUUID()},true)).status,409);
 list=(await (await get()).json()).corrections;
 assert.equal(list.length,1);assert.equal(list[0].model.sha256,sha);
});
