/* Owner edit-by-instruction dialog and optional, user-initiated browser dictation. No audio upload by ModelForge. */
(() => {
 'use strict';
 const root = document;
 const el = (tag, attrs={}, text='') => {
  const node=root.createElement(tag);
  for(const [key,value] of Object.entries(attrs)) node.setAttribute(key,value);
  if(text) node.textContent=text;
  return node;
 };
 const mkButton=text=>el('button',{type:'button'},text);
 const speech = window.SpeechRecognition || window.webkitSpeechRecognition;
 function dictate(field, button, status) {
  let live=null, text='', offset=0, suffix='';
  if(!speech){button.hidden=true;status.textContent='You can type, or use the mic on your phone keyboard.';return () => {};}
  const ended=(m='')=>{live=null;button.textContent='Use mic';button.setAttribute('aria-pressed','false');if(m)status.textContent=m;};
  button.onclick=()=>{
   if(live){live.stop();return;}
   try{
    const rec=live=new speech(); rec.lang=(root.documentElement.lang||navigator.language||'en-US');rec.continuous=false;rec.interimResults=false;
    const a=field.selectionStart ?? field.value.length, b=field.selectionEnd ?? a;
    text=field.value.slice(0,a);offset=text.length;suffix=field.value.slice(b);
    if(text&&!/\s$/.test(text)) text+=' ';
    rec.onresult=e=>{
     if (live !== rec) return;
     const chunks=Array.from(e.results).filter(x=>x.isFinal).map(x=>x[0]?.transcript?.trim()).filter(Boolean);
     const joined=chunks.join(' ');if(!joined)return;
     field.value=(text+joined+(suffix&&!/^\s/.test(suffix)?' ':'')+suffix).slice(0,field.maxLength);
     const end=Math.min(text.length+joined.length,field.value.length);field.setSelectionRange(Math.max(offset,end),Math.max(offset,end));
     field.dispatchEvent(new Event('input',{bubbles:true}));status.textContent='Dictation added. Check the text, then choose Make the change.';
    };
    rec.onend=()=>{if(live===rec)ended(status.textContent==='Listening…'?'No speech added. Try again or type.':'');};
    rec.onerror=e=>{if(live===rec)ended(e.error==='not-allowed'?'Mic unavailable or permission denied. You can type or use your keyboard mic.':'Dictation wasn’t available. You can type or use your keyboard mic.');};
    rec.start();button.textContent='Stop mic';button.setAttribute('aria-pressed','true');status.textContent='Listening…';
   }catch(e){ended('Dictation couldn’t start. You can type or use your keyboard mic.');}
  };
  return ()=>{if(!live)return;const rec=live;ended();try{rec.abort();}catch(e){}};
 }
 function attachGenerationMic(){
  const f=root.getElementById('gprompt');if(!f||f.dataset.mic==='yes')return;
  f.dataset.mic='yes';
  const row=el('div',{class:'mfc-panel'}),btn=mkButton('Use mic'),status=el('small',{role:'status'});
  btn.setAttribute('aria-label','Dictate model description');btn.setAttribute('aria-pressed','false');
  row.append(btn,status);f.after(row);
  const stop=dictate(f,btn,status);
  window.addEventListener('pagehide',stop);
 }

 /* ---------- screenshots for problem reports and edits (2026-11-26) ----------
    Snap this view: a picture of the viewer plus the camera it was taken from, so a circle drawn on it can be turned into
    the part (and point) it circles. Add pictures: screenshots or photos from the phone (any number up to 6), or paste
    on a computer. Every picture can be drawn on; the marks are burned into the saved picture. */
 const MAXPX=1600, MAXN=6;
 const viewNameOf=cam=>{const v=window.__mfView,t=v?.controls?.target;if(!cam||!t)return '';
  const d=[cam.position.x-t.x,cam.position.y-t.y,cam.position.z-t.z],l=Math.hypot(...d)||1,[x,y,z]=d.map(c=>c/l);
  if(y>0.85)return 'top';if(y<-0.85)return 'underneath';
  const fb=z<-0.38?'front':z>0.38?'rear':'',lr=x>0.38?'right side':x<-0.38?'left side':'';
  return fb&&lr?fb+' '+lr.replace(' side','')+' corner':fb||lr||'perspective';};
 function camInfo(cam){const t=window.__mfView?.controls?.target;return cam?{position:[cam.position.x,cam.position.y,cam.position.z],target:t?[t.x,t.y,t.z]:null,fov:cam.fov??null}:null;}
 function loadImg(src){return new Promise((ok,bad)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=()=>bad(new Error('That picture could not be opened. Use a JPEG, PNG or a phone screenshot.'));i.src=src;});}
 function shrink(img){const k=Math.min(1,MAXPX/Math.max(img.naturalWidth||img.width,img.naturalHeight||img.height)),c=root.createElement('canvas');
  c.width=Math.max(1,Math.round((img.naturalWidth||img.width)*k));c.height=Math.max(1,Math.round((img.naturalHeight||img.height)*k));c.getContext('2d').drawImage(img,0,0,c.width,c.height);return c;}
 function Tray(onChange){
  const box=el('div',{class:'mfc-tray'}),row=el('div',{class:'mfc-panel'}),snap=mkButton('Snap this view'),add=mkButton('Add pictures');
  const file=el('input',{type:'file',accept:'image/*',multiple:'',hidden:''}),list=el('div',{class:'mfc-thumbs'}),msg=el('small',{role:'status'});
  snap.setAttribute('aria-label','Take a picture of the 3D view to draw on');add.setAttribute('aria-label','Add screenshots or photos');
  row.append(snap,add,file,msg);box.append(row,list);
  let items=[];
  const say=t=>{msg.textContent=t;};
  function draw(){list.replaceChildren();items.forEach((it,i)=>{
   const f=el('figure',{class:'mfc-thumb'}),im=el('img',{src:it.canvas.toDataURL('image/jpeg',0.6),alt:'Picture '+(i+1)});
   const cap=el('figcaption',{},(it.kind==='snapshot'?'View: '+(it.view||'3D'):'Picture')+(it.hits.length?' · circled '+[...new Set(it.hits.map(h=>h.nice||h.name))].join(', '):it.marks.length?' · marked':''));
   const mark=mkButton(it.marks.length?'Draw more':'Circle the problem'),rm=mkButton('Remove');
   mark.onclick=()=>markup(it);rm.onclick=()=>{items.splice(i,1);draw();onChange?.();};
   im.onclick=()=>markup(it);f.append(im,cap,mark,rm);list.append(f);});
   snap.hidden=!window.__mfLooks?.o?.canvas;}
  async function addSrc(src,extra={}){if(items.length>=MAXN){say('Up to '+MAXN+' pictures per report.');return;}
   const img=await loadImg(src),canvas=shrink(img);items.push({canvas,base:canvas,kind:'picture',marks:[],hits:[],strokes:[],...extra});draw();onChange?.();}
  async function addFiles(files){for(const f of files){if(!/^image\//.test(f.type)&&!/\.(heic|heif|jpe?g|png|webp)$/i.test(f.name)){say('“'+f.name+'” is not a picture.');continue;}
   const url=URL.createObjectURL(f);try{await addSrc(url,{name:f.name});say('');}catch(e){say(e.message);}finally{URL.revokeObjectURL(url);}}}
  snap.onclick=async()=>{const L=window.__mfLooks;if(!L?.o?.canvas)return;
   try{const cam=L.snapCamera(),c=L.o.canvas;await addSrc(c.toDataURL('image/png'),{kind:'snapshot',camera:cam,cam:camInfo(cam),view:viewNameOf(cam)});say('Snapped. Tap “Circle the problem” to mark it.');}
   catch(e){say('The view could not be captured. Take a phone screenshot and use Add pictures.');}};
  add.onclick=()=>file.click();
  file.onchange=()=>{addFiles([...file.files]);file.value='';};
  const paste=e=>{const fs=[...(e.clipboardData?.items||[])].filter(x=>x.kind==='file'&&/^image\//.test(x.type)).map(x=>x.getAsFile()).filter(Boolean);if(fs.length){e.preventDefault();addFiles(fs);}};
  function markup(it){
   const ov=el('div',{class:'mfc-mark',role:'dialog','aria-label':'Draw on the picture'}),c=root.createElement('canvas'),bar=el('div',{class:'mfc-panel'});
   const help=el('p',{},'Draw a circle round the problem with your finger. Draw more than one if needed.'),undo=mkButton('Undo'),clear=mkButton('Clear'),done=mkButton('Done');done.classList.add('mfc-go');
   c.width=it.base.width;c.height=it.base.height;const g=c.getContext('2d');let strokes=it.strokes.map(s=>s.slice()),cur=null;
   const paint=()=>{g.drawImage(it.base,0,0);g.lineWidth=Math.max(4,c.width/180);g.lineCap=g.lineJoin='round';g.strokeStyle='#ff2d2d';
    for(const s of strokes.concat(cur?[cur]:[])){g.beginPath();s.forEach(([x,y],k)=>k?g.lineTo(x*c.width,y*c.height):g.moveTo(x*c.width,y*c.height));if(s.length===1)g.lineTo(s[0][0]*c.width+0.5,s[0][1]*c.height);g.stroke();}};
   const at=e=>{const r=c.getBoundingClientRect();return [Math.min(1,Math.max(0,(e.clientX-r.left)/r.width)),Math.min(1,Math.max(0,(e.clientY-r.top)/r.height))];};
   c.addEventListener('pointerdown',e=>{c.setPointerCapture(e.pointerId);cur=[at(e)];paint();});
   c.addEventListener('pointermove',e=>{if(cur){cur.push(at(e));paint();}});
   const end=()=>{if(cur){strokes.push(cur);cur=null;paint();}};c.addEventListener('pointerup',end);c.addEventListener('pointercancel',end);
   undo.onclick=()=>{strokes.pop();paint();};clear.onclick=()=>{strokes=[];paint();};
   done.onclick=()=>{it.strokes=strokes;it.marks=strokes.map(s=>{const xs=s.map(p=>p[0]),ys=s.map(p=>p[1]),x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys);return {x:(x0+x1)/2,y:(y0+y1)/2,r:Math.max(x1-x0,y1-y0)/2};});
    it.hits=[];const L=window.__mfLooks;
    if(it.kind==='snapshot'&&L?.hitAt&&it.camera)for(const m of it.marks){ // the centre of a circle, then the stroke itself if the centre misses (a circle drawn round a thin mirror arm)
     const s=strokes[it.marks.indexOf(m)];let h=L.hitAt(m.x,m.y,it.camera);if(!h)for(const p of s.filter((_,k)=>k%Math.max(1,Math.floor(s.length/8))===0)){h=L.hitAt(p[0],p[1],it.camera);if(h)break;}
     if(h)it.hits.push(h);}
    const out=root.createElement('canvas');out.width=c.width;out.height=c.height;out.getContext('2d').drawImage(c,0,0);it.canvas=out;ov.remove();draw();onChange?.();};
   bar.append(undo,clear,done);ov.append(help,c,bar);(box.closest('dialog')||root.body).append(ov);paint();}
  draw();
  return {el:box,paste,get count(){return items.length;},clear(){items=[];draw();say('');},refresh:draw,
   payload(){return items.map(it=>({kind:it.kind,name:it.name||'',data:it.canvas.toDataURL('image/jpeg',0.85),marks:it.marks,hits:it.hits.map(({nice,...h})=>h),camera:it.cam||null,view:it.view||'',width:it.canvas.width,height:it.canvas.height}));},
   circled(){return [...new Set(items.flatMap(it=>it.hits.map(h=>h.nice||h.name)))];}};
 }
 async function postJSON(path,body){
  const r=await fetch(path,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-MF':'1'},body:JSON.stringify(body)});
  const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.error||(r.status===413?'The pictures are too large together. Send fewer at a time.':'That did not go through. Try again.'));return j;}
 async function sendReport(t,model,note,tray,extra={}){
  const L=window.__mfLooks,sel=L?.sel?.type==='parts'?L.meshes.filter(m=>L.sel.keys.includes(m.userData.mfKey)).map(m=>m.userData.mfNodeName).filter(Boolean):[];
  return (await postJSON('/api/issues',{source:t.source,modelId:t.id,title:model?.title||t.title||t.id,sha256:model?.sha256||t.sha256,version:model?.version??null,
   page:location.pathname+location.search,view:viewNameOf(window.__mfView?.camera),part:sel.join(', '),note,images:tray.payload(),...extra})).issue;}
 const nn=s=>String(s||'').replace(/_/g,' ');
 const when=s=>{try{return new Date(s).toLocaleString();}catch(e){return s;}};
 let target=null, dialog=null, reporter=null, generation=0, busy=false, uuid=null, draftKey=null, baseId=null, baseLabel='', fromIssue=null;
 function build(){
  const button=mkButton('Edit with instructions');
  const form=el('dialog',{id:'mfc-dialog','aria-labelledby':'mfc-title'});
  const title=el('h2',{id:'mfc-title'},'Edit with instructions'), model=el('p',{id:'mfc-model'});
  const explain=el('p',{},'Type or say what to change, in your own words. ModelForge makes the change on a copy, checks it for tears, loose pieces and parts cutting through each other, and shows you before and after. Accept saves it as a new version; you can go back to any version, and the original is always kept.');
  const headPanel=el('div',{class:'mfc-panel',hidden:''});
  const headButton=mkButton('Preview head stability');
  headPanel.append(headButton,el('small',{},'Compare how Milo’s head moves during Run. This does not change the saved model.'));
  const label=el('label',{for:'mfc-directions'},'What should change?');
  const field=el('textarea',{id:'mfc-directions',maxlength:'2400',placeholder:'Examples: The windshield is not square and the side mirror is not attached. / The cab looks like a camper shell. Keep the wheels.'});
  const baseNote=el('p',{class:'mfc-base',hidden:''});
  const mic=mkButton('Use mic'),speechMsg=el('small',{role:'status'}),mics=el('div',{class:'mfc-panel'});
  mic.setAttribute('aria-label','Dictate instructions');mic.setAttribute('aria-pressed','false');
  const stop=dictate(field,mic,speechMsg);
  /* who reads the words (Edgar 2026-11-29: use the three APIs, each one of them): Auto, one of the three, or all three
     side by side, each making its own edited copy to compare. The choice is remembered on this device. */
  const READ=[['team','Team'],['auto','Auto'],['claude','Claude'],['gemini','Gemini'],['openai','OpenAI'],['all','All three']];
  const readers=el('fieldset',{class:'mfc-readers'}),readHelp=el('small',{class:'mfc-readhelp'});
  readers.append(el('legend',{},'Who reads it'));
  let reader='team';try{const v=localStorage.getItem('mf.reader');if(READ.some(r=>r[0]===v))reader=v;}catch(e){} // Edgar 2026-11-29: one makes it, two check it, by default
  const radios={};
  for(const [v,t] of READ){const lab=el('label',{class:'mfc-chip'}),r=el('input',{type:'radio',name:'mfc-reader',value:v});r.checked=v===reader;
   r.onchange=()=>{if(r.checked){reader=v;try{localStorage.setItem('mf.reader',v);}catch(e){}sayReader();}};radios[v]={r,lab};lab.append(r,root.createTextNode(' '+t));readers.append(lab);}
  let have=null;
  function sayReader(){const n={claude:'Claude',gemini:'Gemini',openai:'OpenAI'};
   for(const k of Object.keys(n)){const off=have&&have[k]===false;radios[k].r.disabled=off;radios[k].lab.classList.toggle('off',off);radios[k].lab.title=off?n[k]+' is not connected to ModelForge':'';}
   readHelp.textContent=reader==='team'?'Team: Claude makes the edited copy, then Gemini and OpenAI check it against your words. If one disagrees, you can make its version with one tap.':reader==='auto'?'Auto: the built-in word reader first, then Claude, Gemini or OpenAI when it needs help.':reader==='all'?'All three: Claude, Gemini and OpenAI each read your words and make their own edited copy. Compare them and accept the one you like.':n[reader]+' reads your words and makes the edited copy.';}
  function setReader(v){if(!radios[v])return;reader=v;radios[v].r.checked=true;try{localStorage.setItem('mf.reader',v);}catch(e){}sayReader();}
  sayReader();
  const shotHead=el('h3',{},'Screenshots (optional)'),shotHelp=el('small',{},'Snap the view and circle the problem, then say “fix this”: the change goes to what you circled. Pictures are saved with the model’s problem list.');
  const tray=Tray(()=>{fromIssue=null;issueNote.hidden=true;}),issueNote=el('p',{class:'mfc-base',hidden:''});
  form.addEventListener('paste',e=>tray.paste(e));
  const info=el('p',{role:'status'}),error=el('p',{role:'alert',class:'mfc-error',hidden:''});
  const buttons=el('div',{class:'mfc-panel'}),save=mkButton('Make the change'),close=mkButton('Close');
  save.classList.add('mfc-go');
  const result=el('section',{class:'mfc-result','aria-live':'polite'});
  const versHead=el('h3',{},'Versions'),vers=el('ol',{class:'mfc-versions'});
  const historyHead=el('h3',{},'Earlier edits'),history=el('ol',{'data-mfc-history':''});
  mics.append(mic,speechMsg);buttons.append(save,close);
  form.append(title,model,explain,headPanel,baseNote,label,field,mics,readers,readHelp,shotHead,shotHelp,issueNote,tray.el,info,error,buttons,result,versHead,vers,historyHead,history);
  root.body.append(form);
  const resetErr=()=>{error.hidden=true;error.textContent='';};
  function err(s){error.textContent=s;error.hidden=false;}
  function update(){save.disabled=busy||!current||!field.value.trim();headButton.disabled=busy||!current;}
  let current=null,lastResults=null;
  async function query(t){
   const query=new URLSearchParams({source:t.source, modelId:t.id});
   const r=await fetch('/api/corrections?'+query,{credentials:'same-origin',cache:'no-store'});
   const j=await r.json().catch(()=>({}));
   if(!r.ok)throw new Error(j.error||'Saved edits could not be loaded.');
   return j;
  }
  async function post(path,body){
   const r=await fetch(path,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-MF':'1'},body:JSON.stringify(body)});
   const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.error||'That did not go through. Try again.');return j;
  }
  function setBase(id,text){baseId=id;baseLabel=text||'';baseNote.hidden=!id;baseNote.replaceChildren();
   if(id){baseNote.append(root.createTextNode('Next instruction builds on your edited copy ('+baseLabel.slice(0,80)+'). '));const x=mkButton('Start from the current model instead');x.onclick=()=>setBase(null);baseNote.append(x);}
   uuid=null;}
  function report(r,box,compact=false){
   box.replaceChildren();const rep=r.report;
   if(!rep){box.append(el('p',{},r.state==='preview_ready'?'Edited copy ready.':'Nothing was changed.'));return;}
   if(rep.understood?.error){box.append(el('p',{class:'mfc-error'},rep.understood.error));}
   if(rep.reviews?.length){const ul=el('ul',{class:'mfc-reviews'});
    for(const v of rep.reviews){const li=el('li');
     li.append(el('strong',{},v.error?v.by:v.agrees?'✓ '+v.by+' agrees':'✕ '+v.by+' disagrees'),root.createTextNode(v.error?' did not answer the check.':v.note?': '+v.note:'.'));
     if(!v.error&&!v.agrees&&v.ai&&r.model){const b=mkButton('Make '+v.by+'’s version'),out=el('div');
      b.onclick=async()=>{b.disabled=true;b.textContent=v.by+' is making its copy…';
       try{const j=await post('/api/corrections',{source:r.model.source,modelId:r.model.id,sourceSha256:r.model.sha256,instructions:r.instructions,requestId:crypto.randomUUID(),ai:v.ai});
        const c=j.correction;b.remove();out.replaceChildren(el('h4',{},v.by+'’s version: '+(c.state==='preview_ready'?(c.report?.gatesPassed===false?'copy made, but a check failed':'edited copy ready'):'nothing changed')));
        const bx=el('div');report(c,bx,true);out.append(actions(c,v.by),bx);}
       catch(e){b.disabled=false;b.textContent='Make '+v.by+'’s version';out.textContent=e.message;}};
      li.append(el('div',{class:'mfc-panel'},''),out);li.lastChild.previousSibling.append(b);}
     ul.append(li);}
    box.append(el('h4',{},'Checked by'),ul);}
   if(rep.vote){const v=rep.vote;box.append(el('p',{class:'mfc-vote'},'Vote: '+v.ready+' of '+v.of+' AIs said ready'+(v.by?.length?' ('+v.by.map(x=>(x.ready?'✓ ':'✕ ')+x.by).join(', ')+')':'')+(v.passed?'.':'; two are needed to save a version.')));}
   if(rep.understood?.text){const u=el('p',{class:'mfc-understood'});u.append(el('strong',{},(rep.understood.by?rep.understood.by+' understood: ':'Understood: ')),root.createTextNode(rep.understood.text+(rep.understood.commands?.length?' Ran: '+rep.understood.commands.join('; ')+'.':'')));box.append(u);}
   if(rep.done?.length){box.append(el('h4',{},'Done'));const ul=el('ul',{class:'mfc-done'});for(const d of rep.done){const li=el('li');li.append(el('strong',{},d.step),root.createTextNode(' · '+(d.target||'')+': '+d.result));ul.append(li);}box.append(ul);}
   if(rep.notDone?.length){box.append(el('h4',{},rep.done?.length?'Not done':'Nothing was changed'));const ul=el('ul',{class:'mfc-notdone'});for(const d of rep.notDone){const li=el('li');li.append(el('strong',{},d.step||'Not done'),root.createTextNode(' · “'+(d.text||'').slice(0,120)+'”: '+d.reason));ul.append(li);}box.append(ul);}
   if(rep.build){buildCard(rep.build,box);}
   if(rep.builder){box.append(el('p',{class:'mfc-builder'},rep.builder.issueId?'Sent to a builder: what I could not do is saved as problem report '+rep.builder.issueId+' with your words'+(rep.screenshot?' and pictures':'')+'. It is listed under Report a problem for this model and goes to GitHub at the next copy.':rep.builder.error));}
   if(rep.screenshot){box.append(el('p',{class:'mfc-shot'},rep.screenshot.readBy?(rep.screenshot.used?'Screenshot: aimed at what you circled, and ':'Screenshot: ')+rep.screenshot.readBy+' looked at your picture'+(rep.screenshot.pictures>1?'s':'')+' to see what you circled. Saved with the model’s problem list.':rep.screenshot.used?'Screenshot: aimed at what you circled ('+(rep.screenshot.circled.map(nn).join(', ')||'the circled area')+'). Saved with the model’s problem list.':'Screenshot saved with the model’s problem list'+(rep.screenshot.circled?.length?'':' (no picture reader was available, so the words alone chose what to change)')+'.'));}
   if(rep.checks?.length){const ul=el('ul',{class:'mfc-checks'});
    if(compact){const bad=rep.checks.filter(c=>c.pass===false).length,d=el('details');d.append(el('summary',{},bad?'Checks: '+bad+' failed':'Checks: all passed'),ul);box.append(d);}else box.append(el('h4',{},'Checks'),ul);for(const c of rep.checks){const li=el('li',{class:c.pass===true?'ok':c.pass===false?'bad':'warn'});li.append(el('span',{},c.pass===true?'✓ ':c.pass===false?'✕ ':'… '),root.createTextNode(c.name+(c.detail?' ('+c.detail+')':'')));ul.append(li);}}
   if(rep.size){const n=['width','height','length'],f=v=>(v*100).toFixed(1)+' cm';const diff=rep.size.before.map((v,i)=>Math.abs(v-rep.size.after[i])>0.0005?n[i]+' '+f(v)+' → '+f(rep.size.after[i]):null).filter(Boolean);box.append(el('p',{},diff.length?'Overall size: '+diff.join(', ')+'.':'Overall size unchanged.'));}
  }
  // a rebuild started from here: its progress, and an Open button once the model is back
  const BST={queued:'Waiting for the builder',building:'Building on the GPU',succeeded:'Ready',failed:'Did not finish'};
  function buildCard(b,box){
   const card=el('div',{class:'mfc-build'}),line=el('p',{}),open=el('a',{href:b.open,class:'mfc-open',target:'_top'},'Open in Workbench');
   card.append(el('h4',{},'Rebuild started: '+b.name),line,open);box.append(card);
   const show=j=>{line.textContent=(BST[j.status]||j.status)+(j.step&&j.status!=='succeeded'?' · '+j.step:'')+(j.error?' · '+j.error:'')+(j.cost!=null?' · cost about $'+(+j.cost).toFixed(2):'');open.hidden=j.status!=='succeeded';};
   show(b);
   const tick=async()=>{if(!card.isConnected)return;try{const r=await fetch('/api/builds',{credentials:'same-origin',cache:'no-store'});const j=(await r.json()).builds?.find(x=>x.id===b.id);if(j){show(j);if(j.status==='succeeded'||j.status==='failed')return;}}catch{}setTimeout(tick,20000);};
   setTimeout(tick,20000);
  }
  function actions(r,who=''){
   const acts=el('div',{class:'mfc-panel'});
   const url=String(r.preview?.url||'');
   if(r.state!=='preview_ready'||!PREVIEW.test(url))return acts;
   const diagnostic=r.op==='diagnostic_head_preview';
   const view=mkButton(diagnostic?'View head-stability preview':who?'View '+who+'’s copy':'View edited copy');view.onclick=()=>{const asset={...target};form.close();window.dispatchEvent(new CustomEvent('mf:show-preview',{detail:{url,asset,who}}));};
   if(diagnostic){acts.append(view,el('small',{},'Preview only. The saved model is unchanged.'));return acts;}
   const more=mkButton('Keep editing this copy');more.onclick=()=>{setBase(r.id,r.chain||r.instructions);field.value='';field.focus();update();};
   const ok=mkButton('Accept as new version');ok.disabled=r.report?.gatesPassed===false;
   if(ok.disabled)ok.title='A check failed, so this copy cannot become a version.';
   ok.onclick=async()=>{ok.disabled=true;resetErr();try{const j=await post('/api/corrections/accept',{id:r.id});info.textContent='Saved as version '+j.version+'. Reloading the viewer…';setTimeout(()=>location.reload(),700);}catch(e){err(e.message);ok.disabled=false;}};
   const dl=el('a',{href:url,download:'modelforge-edited.glb'},'Download');
   acts.append(view,ok,more,dl);
   if(r.report?.gatesPassed===false)acts.append(el('small',{},'A check failed: you can look at it, but it cannot be accepted.'));
   return acts;
  }
  const PREVIEW=/^\/api\/corrections\/preview\?id=[a-f0-9-]{36}$/i;
  function showVersions(v){
   vers.replaceChildren();const list=[{n:0,instructions:'Original as built',created:null},...(v?.list||[])];
   for(const x of list){const li=el('li');const cur=(v?.current||0)===x.n;
    li.append(el('strong',{},x.n?'Version '+x.n:'Original'),root.createTextNode(cur?' · showing now':''));
    if(x.created)li.append(root.createTextNode(' · '+new Date(x.created).toLocaleString()));
    li.append(el('div',{},x.instructions||''));
    if(!cur){const b=mkButton(x.n?'Go back to version '+x.n:'Go back to the original');b.onclick=async()=>{b.disabled=true;resetErr();try{await post('/api/corrections/restore',{source:current.source,modelId:current.id,version:x.n});info.textContent='Switched. Reloading the viewer…';setTimeout(()=>location.reload(),600);}catch(e){err(e.message);b.disabled=false;}};li.append(b);}
    vers.append(li);}
  }
  function showHistory(rows){
   history.replaceChildren();
   if(!rows.length){history.append(el('li',{},'No edits yet.'));return;}
   for(const r of rows.slice(0,20)){
    const li=el('li'),when=el('small',{},new Date(r.created).toLocaleString());
    li.append(el('strong',{},r.op==='diagnostic_head_preview'?'Head-stability preview':r.state==='preview_ready'?'Edited copy':'Nothing changed'),root.createTextNode(' · '),when,el('div',{},r.instructions));
    const previous=r.model?.sha256!==current?.sha256;
    if(previous){li.append(el('small',{},'Made from an earlier version'));history.append(li);continue;}
    const box=el('div');report(r,box);const det=el('details');det.append(el('summary',{},'What happened'),box);li.append(det,actions(r));
    history.append(li);
   }
  }
  async function refresh(t){const j=await query(t);showVersions(j.versions);showHistory(j.corrections||[]);return j;}
  async function open(){
   if(!target)return;
   const t={...target}, key=t.source+':'+t.id, seq=++generation;
   if(draftKey!==key){field.value='';uuid=null;draftKey=key;setBase(null);result.replaceChildren();tray.clear();fromIssue=null;issueNote.hidden=true;}
   tray.refresh();
   current=null;headPanel.hidden=true;resetErr();info.textContent='Checking the model version…';history.replaceChildren();
   model.textContent=t.title||t.id;update();
   if(!form.open)form.showModal();
   try{
    const j=await query(t);if(seq!==generation||!form.open)return;
    if(j.model.sha256!==t.sha256){info.textContent='';return err('The model changed since you opened the viewer. Reload it, then try again.');}
    have=j.readers||null;sayReader();
    current=j.model;headPanel.hidden=j.headStabilityPreview!==true;model.textContent=j.model.title+(j.model.version?' · version '+j.model.version:' · original')+' · '+j.model.sha256.slice(0,8);
    info.textContent='';showVersions(j.versions);showHistory(j.corrections||[]);field.focus();
   }catch(e){if(seq===generation){info.textContent='';err(e.message);}}
   finally {update();}
  }
  button.onclick=open;
  field.addEventListener('input',()=>{uuid=null;resetErr();update();});
  close.onclick=()=>form.close();
  form.addEventListener('close',()=>{generation++;stop();current=null;return button.focus();});
  headButton.onclick=async()=>{
   if(busy||!current||headPanel.hidden)return;
   const picked={...target},seq=generation;
   const body={source:current.source,modelId:current.id,sourceSha256:current.sha256};
   busy=true;update();resetErr();info.textContent='Preparing a private preview…';
   try{
    const {correction:c}=await post('/api/corrections/head-preview',body);
    if(seq!==generation||!form.open||target?.source!==picked.source||target?.id!==picked.id||target?.sha256!==picked.sha256)return;
    if(c?.op!=='diagnostic_head_preview'||!PREVIEW.test(c?.preview?.url||''))throw new Error('The checked preview could not be opened.');
    info.textContent='Preview only. The saved model is unchanged.';result.replaceChildren(actions(c));
    form.close();window.dispatchEvent(new CustomEvent('mf:show-preview',{detail:{url:c.preview.url,asset:picked}}));
   }catch(e){if(seq===generation){info.textContent='';err(e.message);}}
   finally{busy=false;update();}
  };
  save.onclick=async()=>{
   if(busy||!current)return;
   const body={source:current.source,modelId:current.id,sourceSha256:current.sha256,instructions:field.value.trim(),requestId:uuid||(uuid=crypto.randomUUID()),...(baseId?{baseId}:{})};
   const seq=generation;busy=true;field.disabled=true;mic.disabled=true;stop();resetErr();result.replaceChildren();lastResults=null;info.textContent='Reading your instructions and editing a copy… (a few seconds)';update();
   try{
    if(tray.count&&!fromIssue){const n=tray.count;info.textContent='Step 1 of 3: saving your '+n+' picture'+(n>1?'s':'')+' with the problem list…';
     // 2026-12-01: a picture that cannot be saved no longer stops the change; the words still go to the AIs, and the reason is shown
     try{const iss=await sendReport(current,current,body.instructions,tray,{from:'edit'});fromIssue={id:iss.id};tray.clear();issueNote.hidden=false;issueNote.textContent='Screenshots saved with the problem list'+(iss.images.some(i=>i.hits.length)?' (circled: '+[...new Set(iss.images.flatMap(i=>i.hits.map(h=>nn(h.name))))].join(', ')+')':'')+'.';}
     catch(e){issueNote.hidden=false;issueNote.textContent='Your pictures could not be saved: '+e.message+' The change is still being made from your words.';}}
    info.textContent=(fromIssue?'Step 2 of 3: ':'')+(reader==='team'?'Claude is reading your words'+(fromIssue?' and pictures':'')+' and editing a copy, then Gemini and OpenAI check it… (up to a minute)':'Reading your instructions and editing a copy… (up to a minute)');
    if(fromIssue)body.issueId=fromIssue.id;
    if(reader==='all'){
     const names={claude:'Claude',gemini:'Gemini',openai:'OpenAI'},use=Object.keys(names).filter(k=>!have||have[k]!==false);
     info.textContent=use.map(k=>names[k]).join(', ')+' are each reading your words and making a copy… (up to a minute)';
     const grid=el('div',{class:'mfc-compare'});result.append(grid);
     const cards=use.map(k=>{const c=el('section',{class:'mfc-card'}),st=el('p',{class:'mfc-cardst'},'Reading…');c.append(el('h4',{},names[k]),st);grid.append(c);return {k,c,st};});
     const outs=await Promise.all(cards.map(async x=>{try{const j=await post('/api/corrections',{...body,ai:x.k,requestId:crypto.randomUUID()});return {x,c:j.correction};}catch(e){return {x,e};}}));
     uuid=null;if(seq!==generation)return;
     let ready=0, diagnostics=0;
     for(const o of outs){const {x}=o;if(o.e){x.st.textContent='Did not finish: '+o.e.message;continue;}
      const c=o.c;if(c.op==='diagnostic_head_preview'){diagnostics++;x.st.textContent='Head stabilization selected. Preview only; other defects unchanged.';x.c.append(actions(c,names[x.k]));continue;}
      if(c.state==='preview_ready'&&c.report?.gatesPassed!==false)ready++;
      x.st.textContent=c.state==='preview_ready'?(c.report?.gatesPassed===false?'Copy made, but a check failed.':'Edited copy ready.'):'Nothing changed.';
      const box=el('div');report(c,box,true);x.c.append(actions(c,names[x.k]),box);}
     info.textContent=diagnostics&&!ready?'The readers that selected head stabilization use the same checked preview. Nothing was saved.':ready?ready+' of '+cards.length+' copies are ready. Tap “View edited copy” on each to look, then accept the one you want. Nothing is saved until you accept.':'None of the readers could make that change. See why below.';
     lastResults={ready,total:cards.length};
     grid.scrollIntoView({block:'start',behavior:'smooth'});
    }else{
    if(reader!=='auto')body.ai=reader;
    const j=await post('/api/corrections',body);
    if(draftKey===body.source+':'+body.modelId&&uuid===body.requestId){uuid=null;}
    if(seq!==generation)return;
    const c=j.correction,vt=c.report?.vote;
    if(c?.op==='diagnostic_head_preview'){
     info.textContent=(j.repairPlanner?j.repairPlanner+' selected head stabilization. ':'')+'Preview only. Hair, elbows and facial controls were not changed.';
     result.append(actions(c));result.scrollIntoView({block:'start',behavior:'smooth'});
     return;
    }
    info.textContent=j.saved?.version?'Done: saved as version '+j.saved.version+' ('+vt.ready+' of '+vt.of+' AIs said ready, every check passed). Tap “Show version '+j.saved.version+' now” to see it; “Go back to the original” undoes it.'
     :c.state==='preview_ready'?(c.report?.gatesPassed===false?'Edited copy made, but a check failed (see below), so it was not saved as a version. The model is unchanged.'
     :vt&&!vt.passed?'Edited copy made, but only '+vt.ready+' of '+vt.of+' AIs said ready, so it was not saved as a version. Look at it below and accept it yourself if you like it.'
     :j.saved?.error?'Edited copy ready, but it could not be saved as a version: '+j.saved.error:'Edited copy ready. The model is unchanged until you accept it.'):'Nothing was changed. Here is why:';
    report(c,result);result.append(actions(c));
    if(j.saved?.version){const rl=mkButton('Show version '+j.saved.version+' now');rl.onclick=()=>location.reload();result.append(el('div',{class:'mfc-panel'},''));result.lastChild.append(rl);}result.scrollIntoView({block:'start',behavior:'smooth'});
    lastResults={ready:c.state==='preview_ready'&&c.report?.gatesPassed!==false?1:0,total:1};
    }
    if(lastResults.ready)field.value='';
    await refresh({source:body.source,id:body.modelId}).catch(()=>null);
   }catch(e){if(seq===generation){info.textContent='';err(e.message);}}
   finally{busy=false;field.disabled=false;mic.disabled=false;update();window.dispatchEvent(new CustomEvent('mf:edit-done',{detail:lastResults}));}
  };
  window.addEventListener('pagehide',stop);
  /* voice: open with the spoken words and make the change straight away (an edited copy only; nothing is saved
     until Accept). reader: a reader named in the words ("ask Gemini to ...") for this request and the next. */
  async function say(text,opts={}){
   if(opts.reader)setReader(opts.reader);
   if(busy)return false;
   if(!form.open||!current)await open();
   if(!current)return false;
   field.value=String(text||'').slice(0,2400);uuid=null;resetErr();update();
   if(!field.value.trim())return false;
   await save.onclick();return true;
  }
  return {button,form,say,reopen:()=>{if(!form.open&&target)form.showModal();},openWith:(t,issue)=>{open().then(()=>{if(issue){fromIssue={id:issue.id};tray.clear();issueNote.hidden=false;const c=[...new Set(issue.images.flatMap(i=>i.hits.map(h=>nn(h.name))))];issueNote.textContent='Using your problem report from '+when(issue.created)+(issue.images.length?' ('+issue.images.length+' picture'+(issue.images.length>1?'s':'')+(c.length?', circled: '+c.join(', '):'')+')':'')+'.';}});if(t){field.value=t;uuid=null;resetErr();update();field.focus();}}};
 }

 function buildReport(){
  const button=mkButton('Report a problem');button.classList.add('mfc-report-btn');
  const form=el('dialog',{id:'mfi-dialog','aria-labelledby':'mfi-title'});
  const title=el('h2',{id:'mfi-title'},'Report a problem'),model=el('p',{});
  const explain=el('p',{},'Snap the view or add screenshots, circle what is wrong, and say what you see. The report is saved with this model, the view and the version, for the builders to fix. You can also try a fix yourself straight away.');
  const tray=Tray(update),label=el('label',{for:'mfi-note'},'What is wrong?');
  const field=el('textarea',{id:'mfi-note',maxlength:'4000',placeholder:'Example: The front bumper sticks out on the left, and the grille looks flat.'});
  const mic=mkButton('Use mic'),speechMsg=el('small',{role:'status'}),mics=el('div',{class:'mfc-panel'});mic.setAttribute('aria-pressed','false');mics.append(mic,speechMsg);
  const stop=dictate(field,mic,speechMsg);
  const info=el('p',{role:'status'}),error=el('p',{role:'alert',class:'mfc-error',hidden:''});
  const buttons=el('div',{class:'mfc-panel'}),send=mkButton('Send report'),close=mkButton('Close');send.classList.add('mfc-go');buttons.append(send,close);
  const listHead=el('h3',{},'Problems reported on this model'),list=el('ol',{class:'mfi-list'});
  form.append(title,model,explain,tray.el,label,field,mics,info,error,buttons,listHead,list);root.body.append(form);
  form.addEventListener('paste',e=>tray.paste(e));
  let cur=null,busyR=false,mdl=null,seq=0;
  function update(){send.disabled=busyR||!cur||(!field.value.trim()&&!tray.count);}
  const err=s=>{error.textContent=s;error.hidden=!s;};
  async function load(t){const r=await fetch('/api/issues?'+new URLSearchParams({source:t.source,modelId:t.id}),{credentials:'same-origin',cache:'no-store'});const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.error||'Reports could not be loaded.');return j.issues||[];}
  function show(rows){list.replaceChildren();if(!rows.length){list.append(el('li',{},'None yet.'));return;}
   for(const i of rows){const li=el('li',{class:'mfi-'+i.state});
    const head=el('div');head.append(el('strong',{},i.state==='open'?'Open':i.state==='fixed'?'Fixed':'Closed'),root.createTextNode(' · '+when(i.created)+(i.view?' · '+i.view:'')+(i.model.version?' · version '+i.model.version:'')+(i.from==='edit'?' · from an edit':'')));
    li.append(head);if(i.note)li.append(el('div',{},i.note));
    const c=[...new Set(i.images.flatMap(m=>m.hits.map(h=>nn(h.name))))];if(c.length)li.append(el('small',{},'Circled: '+c.join(', ')));
    if(i.images.length){const th=el('div',{class:'mfc-thumbs'});for(const m of i.images){const a=el('a',{href:m.url,target:'_blank',rel:'noopener'});a.append(el('img',{src:m.url,alt:'Picture '+m.n,loading:'lazy'}));th.append(a);}li.append(th);}
    if(i.github?.number)li.append(el('small',{},'Sent to the builders as GitHub issue #'+i.github.number+'.'));
    else li.append(el('small',{},'Waiting to be picked up by the builders.'));
    const acts=el('div',{class:'mfc-panel'});
    if(i.state==='open'){const fix=mkButton('Try a fix now');fix.onclick=()=>{form.close();window.mfCorrections?.openIssue?.(i);};acts.append(fix);}
    const st=mkButton(i.state==='open'?'Mark fixed':'Reopen');st.onclick=async()=>{st.disabled=true;try{await postJSON('/api/issues/state',{id:i.id,state:i.state==='open'?'fixed':'open'});show(await load(cur));}catch(e){err(e.message);st.disabled=false;}};
    acts.append(st);li.append(acts);list.append(li);}}
  async function open(){if(!target)return;const t={...target},n=++seq;cur=t;mdl=null;err('');info.textContent='';
   if(!cur||cur.source+':'+cur.id!==form.dataset.key){field.value='';tray.clear();form.dataset.key=t.source+':'+t.id;}
   tray.refresh();model.textContent=t.title||t.id;update();if(!form.open)form.showModal();
   try{const q=await fetch('/api/corrections?'+new URLSearchParams({source:t.source,modelId:t.id}),{credentials:'same-origin',cache:'no-store'}).then(r=>r.ok?r.json():null).catch(()=>null);
    if(n!==seq)return;if(q?.model){mdl=q.model;model.textContent=q.model.title+(q.model.version?' · version '+q.model.version:' · original');}
    const v=viewNameOf(window.__mfView?.camera);if(v)model.textContent+=' · view: '+v;
    show(await load(t));}catch(e){if(n===seq)err(e.message);}}
  button.onclick=open;field.addEventListener('input',()=>{err('');update();});close.onclick=()=>form.close();
  form.addEventListener('close',()=>{seq++;stop();button.focus();});
  send.onclick=async()=>{if(busyR||!cur)return;busyR=true;update();err('');info.textContent=tray.count?'Sending '+tray.count+' picture'+(tray.count>1?'s':'')+'…':'Sending…';
   try{const i=await sendReport(cur,mdl,field.value.trim(),tray);field.value='';tray.clear();
    const c=[...new Set(i.images.flatMap(m=>m.hits.map(h=>nn(h.name))))];
    info.textContent='Report saved with this model'+(c.length?' (circled: '+c.join(', ')+')':'')+'. The builders get it on their next check; you can also tap “Try a fix now”.';
    show(await load(cur));list.scrollIntoView({block:'start',behavior:'smooth'});}
   catch(e){info.textContent='';err(e.message);}finally{busyR=false;update();}};
  return {button,form,open};
 }
 function set(asset){
  const mount=root.getElementById('mfc-slot');
  if(!mount)return;
  if(!dialog){dialog=build();reporter=buildReport();mount.append(dialog.button,reporter.button);}
  if(reporter.form.open&&(target?.source!==asset?.source||target?.id!==asset?.id))reporter.form.close();
  if(dialog.form.open&&(target?.source!==asset?.source||target?.id!==asset?.id))dialog.form.close();
  target=asset||null;dialog.button.hidden=!target;reporter.button.hidden=!target;mount.hidden=!target;
 }
 async function sourceSHA(bytes){
  if(!window.crypto?.subtle)return null;
  try{return [...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(b=>b.toString(16).padStart(2,'0')).join('');}
  catch(e){return null;}
 }
 /* the part panel's “Describe a change…”: open the dialog with the part's name typed in */
 window.mfCorrections={set,sourceSHA,open:t=>{if(dialog&&target)dialog.openWith(t);},
  openIssue:i=>{if(dialog&&target)dialog.openWith(i.note||'Fix this.',i);},
  say:(t,o)=>dialog&&target?dialog.say(t,o):Promise.resolve(false),results:()=>{if(dialog&&target)dialog.reopen();},hasModel:()=>!!target,report:()=>{if(reporter&&target)reporter.open();}};
 if(root.readyState==='loading')root.addEventListener('DOMContentLoaded',attachGenerationMic,{once:true});else attachGenerationMic();
})();
