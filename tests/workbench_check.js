// Headless browser check of the ModelForge Workbench (studio/workbench). Serve that folder on :8767 and put three@0.160.0
// in $WB_DIR/cdn/package (offline copy of the CDN build). usage: WB_DIR=/tmp/wb node tests/workbench_check.js
const {chromium}=require('playwright');const P=(process.env.WB_DIR||'/tmp/wb')+'/';require('fs').mkdirSync(P+'shots',{recursive:true});const fs=require('fs');
(async()=>{const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-webgl','--ignore-gpu-blocklist','--enable-unsafe-swiftshader']});
const ctx=await b.newContext({viewport:{width:1360,height:1000}});const p=await ctx.newPage();const errs=[];const R=[];
const ok=(n,c,d='',kd=null)=>{const st=c?'PASS':(kd?'KNOWN-DEFECT':'FAIL');R.push({name:n,pass:!!c,status:st,detail:String(d).slice(0,300),known_defect:kd});console.log(st,n,d)};
p.on('console',m=>{if(m.type()=='error')errs.push(m.text())});p.on('pageerror',e=>errs.push('PAGE '+e.message));
await p.route('https://cdn.jsdelivr.net/npm/three@0.160.0/**',r=>{const u=r.request().url().replace('https://cdn.jsdelivr.net/npm/three@0.160.0/','');r.fulfill({path:P+'cdn/package/'+u,contentType:'application/javascript'})});
await p.route('https://fonts.googleapis.com/**',r=>r.fulfill({body:'',contentType:'text/css'}));
await p.goto('http://127.0.0.1:8767/index.html');
await p.waitForFunction(()=>window.__wb&&window.__wb.P&&window.__wb.P.parts.length>40,null,{timeout:90000});
let n=await p.evaluate(()=>__wb.P.parts.length);ok('open: F-350 loads with its components',n>=60,n);
await p.waitForTimeout(800);await p.screenshot({path:P+'shots/wb_f350.png'});
// edit isolation
const iso=await p.evaluate(()=>{const W=__wb,P=W.P;const f=P.parts.find(q=>q.name==='fender_FL');W.select(f);const others=P.parts.filter(q=>q!==f).map(W.hashPart);const h0=W.hashPart(f);
 W.edit(f,{off:25});const h1=W.hashPart(f);const same=P.parts.filter(q=>q!==f).map(W.hashPart).every((h,i)=>h===others[i]);W.undo();const h2=W.hashPart(f);W.redo();const h3=W.hashPart(f);
 return {h0,h1,h2,h3,same,msg:document.getElementById('iso').textContent}});
ok('edit: surface offset on fender_FL changes only fender_FL',iso.h0!==iso.h1&&iso.same,iso.msg);
ok('undo/redo: undo restores the exact hash, redo re-applies it',iso.h2===iso.h0&&iso.h3===iso.h1,JSON.stringify(iso));
await p.evaluate(()=>{const W=__wb,P=W.P;const h=P.parts.find(q=>q.name==='hood');W.edit(h,{col:'#8a1c1c'});W.edit(P.parts.find(q=>q.name==='bullbar'),{t:[0,0,-0.1]});});
await p.waitForTimeout(500);await p.screenshot({path:P+'shots/wb_edited.png'});
// save -> reopen
await p.fill('#pname','acceptance-f350');await p.evaluate(()=>__wb.saveProject());await p.waitForTimeout(500);
const saved=await p.evaluate(()=>document.getElementById('saved').textContent);ok('save: project stored in this browser',saved.includes('acceptance-f350'),saved);
await p.reload();await p.waitForFunction(()=>window.__wb&&window.__wb.P&&window.__wb.P.parts.length>40,null,{timeout:90000});
await p.evaluate(()=>__wb.reopen('acceptance-f350'));await p.waitForTimeout(500);
const ro=await p.evaluate(()=>{const P=__wb.P;const f=P.parts.find(q=>q.name==='fender_FL'),h=P.parts.find(q=>q.name==='hood'),bb=P.parts.find(q=>q.name==='bullbar');return {n:P.parts.length,off:f.st.off,col:h.st.col,t:bb.st.t,name:P.name}});
ok('reopen: after a page reload the saved project comes back with its edits',ro.n===n&&ro.off===25&&ro.col==='#8a1c1c'&&Math.abs(ro.t[2]+0.1)<1e-9,JSON.stringify(ro));
// export
await p.evaluate(()=>__wb.exportGLB());const ex=await p.evaluate(()=>{const e=window.__lastExport;const dv=new DataView(e.glb);const len=dv.getUint32(12,true);const js=JSON.parse(new TextDecoder().decode(new Uint8Array(e.glb,20,len)));return {glb:e.glbBytes,zip:e.zipBytes,magic:dv.getUint32(0,true)===0x46546c67,nodes:js.nodes.length,meshes:js.meshes.length,names:js.nodes.map(x=>x.name).slice(0,5)}});
ok('export: a valid GLB with one node per component',ex.magic&&ex.nodes===n,JSON.stringify(ex));
// photos -> quick reconstruction
await p.click('#newPhotos');await p.click('#sampleTable');await p.waitForTimeout(200);await p.waitForFunction(()=>!__wb.loading&&!document.getElementById('recon').disabled,null,{timeout:60000});
await p.evaluate(()=>__wb.reconstruct());const tb=await p.evaluate(()=>({n:__wb.P.parts.length,names:__wb.P.parts.map(q=>q.name),note:document.getElementById('reconNote').textContent}));
ok('photos: synthetic table photos reconstruct into top + 4 legs in the browser',tb.n===5,JSON.stringify(tb));
await p.waitForTimeout(500);await p.screenshot({path:P+'shots/wb_table.png'});
await p.click('#sampleTruck');await p.waitForTimeout(200);await p.waitForFunction(()=>!__wb.loading&&!document.getElementById('recon').disabled,null,{timeout:60000});await p.evaluate(()=>__wb.reconstruct());
const tr=await p.evaluate(()=>({n:__wb.P.parts.length,names:__wb.P.parts.map(q=>q.name),note:document.getElementById('reconNote').textContent}));
ok('photos: vehicle sheet views reconstruct with wheels split off',tr.names.filter(x=>x.startsWith('wheel')).length>=2,JSON.stringify(tr),'in-browser quick carve: the ground shadow under the sheet views joins the tyres into one band, so wheels do not separate; the Python loft pipeline models wheels separately');
await p.waitForTimeout(500);await p.screenshot({path:P+'shots/wb_truck_quick.png'});
await p.click('[data-tab=tracks]');await p.screenshot({path:P+'shots/wb_full.png',fullPage:true});
await p.setViewportSize({width:400,height:900});await p.waitForTimeout(400);const sw=await p.evaluate(()=>document.documentElement.scrollWidth);ok('layout: no horizontal scroll at phone width',sw<=400,sw);
await p.screenshot({path:P+'shots/wb_phone.png',fullPage:false});
ok('no page errors',errs.length===0,errs.join(' | '));
// hood benchmark: loads on its own, and the clay / wireframe / material display modes switch without touching geometry
const hb=await p.evaluate(async()=>{const W=__wb;const sel=document.getElementById('ver');sel.value='hood';sel.dispatchEvent(new Event('change'));
 for(let i=0;i<200&&!(W.P&&W.P.version==='hood');i++)await new Promise(r=>setTimeout(r,100));
 const P=W.P;const h0=P.parts.map(W.hashPart).join();const d=document.getElementById('dmode');const modes={};
 for(const m of ['clay','wire','material']){d.value=m;d.dispatchEvent(new Event('change'));modes[m]=P.parts[0].mesh.material.wireframe+'/'+P.parts[0].mesh.material.color.getHexString();}
 d.value='clay';d.dispatchEvent(new Event('change'));
 return {n:P.parts.length,names:P.parts.map(q=>q.name),same:P.parts.map(W.hashPart).join()===h0,modes,note:document.getElementById('qcNote').textContent.slice(0,80)}});
ok('hood benchmark opens on its own (one component)',hb.n===1&&hb.names[0]==='hood',JSON.stringify(hb.names));
ok('display modes: clay, wireframe and material switch, geometry unchanged',hb.same&&hb.modes.wire.startsWith('true')&&hb.modes.clay.startsWith('false')&&hb.modes.clay!==hb.modes.material,JSON.stringify(hb.modes));
await p.waitForTimeout(800);await p.screenshot({path:P+'shots/wb_hood_clay.png'});
await p.evaluate(()=>{const d=document.getElementById('dmode');d.value='wire';d.dispatchEvent(new Event('change'));});await p.waitForTimeout(500);await p.screenshot({path:P+'shots/wb_hood_wire.png'});
ok('no console errors after the hood steps',errs.length===0,errs.join(' | '));
// whole truck G2: one frame, shared panel edges; evidence layer from vertex colours; editing one part leaves the rest
await p.setViewportSize({width:1360,height:1000});
for(const v of ['g2','g2_2026','g3','g3_2026']){
const g=await p.evaluate(async(v)=>{const W=__wb;const sel=document.getElementById('ver');sel.value=v;sel.dispatchEvent(new Event('change'));
 for(let i=0;i<300&&!(W.P&&W.P.version===v);i++)await new Promise(r=>setTimeout(r,100));
 const P=W.P;const names=P.parts.map(q=>q.name);const h0=P.parts.map(W.hashPart).join();const d=document.getElementById('dmode');
 d.value='evidence';d.dispatchEvent(new Event('change'));const hood=P.parts.find(q=>q.name==='hood');const ev=!!hood.mesh.material.vertexColors&&!!hood.mesh.geometry.attributes.color;
 const modes={};for(const m of ['clay','wire','material','evidence']){d.value=m;d.dispatchEvent(new Event('change'));modes[m]=hood.mesh.material.wireframe+'/'+(hood.mesh.material.vertexColors?'vc':hood.mesh.material.color.getHexString());}
 return {n:P.parts.length,names,ev,modes,same:P.parts.map(W.hashPart).join()===h0,note:document.getElementById('qcNote').textContent.slice(0,120)}},v);
ok(v+': whole truck opens as separate components (hood, fenders, doors, glass, bed'+(/_2026/.test(v)?'':', camper shell')+')',g.n>40&&['hood','fender_R','fender_L','front_door_R','windshield','bed_side_R'].every(x=>g.names.includes(x))&&(!/_2026/.test(v))===g.names.includes('camper_shell'),g.n+' parts');
ok(v+': evidence layer shows vertex colours; clay, wireframe and material still switch; geometry unchanged',g.ev&&g.same&&g.modes.wire.startsWith('true')&&g.modes.evidence.endsWith('vc'),JSON.stringify(g.modes));
await p.waitForTimeout(900);await p.screenshot({path:P+'shots/wb_'+v+'_evidence.png'});
}
// owner review: the model in each photo's solved camera, over the original photo; click-to-select still works
for(const [ph,kind] of [['A','g3'],['B','g3'],['A','g2']]){
await p.evaluate(()=>window.scrollTo(0,0));
const r=await p.evaluate(async([ph,kind])=>{const W=__wb;document.getElementById('view').scrollIntoView({block:'start'});document.getElementById('rvPhoto').value=ph;document.getElementById('rvModel').value=kind;await W.matchPhoto();
 await new Promise(r=>setTimeout(r,800));document.getElementById('view').scrollIntoView({block:'start'});await new Promise(r=>setTimeout(r,400));const img=document.getElementById('photoBg');for(let i=0;i<50&&!img.complete;i++)await new Promise(r=>setTimeout(r,100));
 const want=kind+(ph==='B'?'_2026':'');const v=document.getElementById('view').getBoundingClientRect();
 // pick at the screen point where the hood's centre projects: the hood must be the selected component
 const hood=W.P.parts.find(q=>q.name==='hood');hood.mesh.geometry.computeBoundingBox();const c=hood.mesh.geometry.boundingBox.getCenter(new hood.mesh.position.constructor());c.y=hood.mesh.geometry.boundingBox.max.y-0.02;
 const s=c.clone().project(W.camera);return {ver:W.P.version,want,matched:!!W.matched,photo:img.naturalWidth>0,ar:+(v.width/v.height).toFixed(3),sx:v.left+(s.x+1)/2*v.width,sy:v.top+(1-s.y)/2*v.height,vr:[v.left,v.top,v.width,v.height].map(Math.round),sxy:[s.x,s.y],shell:W.P.parts.some(q=>q.name==='camper_shell')}},[ph,kind]);
 await p.mouse.click(r.sx,r.sy);await p.waitForTimeout(300);const picked=await p.evaluate(()=>document.querySelector('#parts .sel')?.dataset.n||null);
 ok('owner review '+kind+' in photo '+ph+': photo shown, camera matched, right configuration, a click on the hood in the photo selects the hood (or a part on it)',r.matched&&r.photo&&r.ver===r.want&&(ph==='A')===r.shell&&/^hood/.test(picked||''),JSON.stringify({ver:r.ver,aspect:r.ar,picked,click:[Math.round(r.sx),Math.round(r.sy)],vr:r.vr}));
 await (await p.$('#view')).screenshot({path:P+'shots/wb_review_'+kind+'_'+ph+'.png'});await p.screenshot({path:P+'shots/wb_review_'+kind+'_'+ph+'_page.png'});
}
await p.evaluate(()=>__wb.exitMatch());
await p.evaluate(()=>{const d=document.getElementById('dmode');d.value='material';d.dispatchEvent(new Event('change'));});await p.waitForTimeout(500);await p.screenshot({path:P+'shots/wb_g2_2026_material.png'});
await p.setViewportSize({width:400,height:900});await p.waitForTimeout(400);await p.screenshot({path:P+'shots/wb_g2_phone.png'});
ok('no console errors after the whole-truck steps',errs.length===0,errs.join(' | '));
fs.writeFileSync(P+'wb_results.json',JSON.stringify(R,null,1));console.log(R.filter(r=>r.pass).length+'/'+R.length+' passed, '+R.filter(r=>r.status==='KNOWN-DEFECT').length+' known defect(s), '+R.filter(r=>r.status==='FAIL').length+' failed');await b.close();})();
