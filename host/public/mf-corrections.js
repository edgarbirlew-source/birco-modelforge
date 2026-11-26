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
 let target=null, dialog=null, generation=0, busy=false, uuid=null, draftKey=null, baseId=null, baseLabel='';
 function build(){
  const button=mkButton('Edit with instructions');
  const form=el('dialog',{id:'mfc-dialog','aria-labelledby':'mfc-title'});
  const title=el('h2',{id:'mfc-title'},'Edit with instructions'), model=el('p',{id:'mfc-model'});
  const explain=el('p',{},'Type or say what to change, in your own words. ModelForge makes the change on a copy, checks it for tears, loose pieces and parts cutting through each other, and shows you before and after. Accept saves it as a new version; you can go back to any version, and the original is always kept.');
  const label=el('label',{for:'mfc-directions'},'What should change?');
  const field=el('textarea',{id:'mfc-directions',maxlength:'2400',placeholder:'Examples: The windshield is not square and the side mirror is not attached. / The cab looks like a camper shell. Keep the wheels.'});
  const baseNote=el('p',{class:'mfc-base',hidden:''});
  const mic=mkButton('Use mic'),speechMsg=el('small',{role:'status'}),mics=el('div',{class:'mfc-panel'});
  mic.setAttribute('aria-label','Dictate instructions');mic.setAttribute('aria-pressed','false');
  const stop=dictate(field,mic,speechMsg);
  const info=el('p',{role:'status'}),error=el('p',{role:'alert',class:'mfc-error',hidden:''});
  const buttons=el('div',{class:'mfc-panel'}),save=mkButton('Make the change'),close=mkButton('Close');
  save.classList.add('mfc-go');
  const result=el('section',{class:'mfc-result','aria-live':'polite'});
  const versHead=el('h3',{},'Versions'),vers=el('ol',{class:'mfc-versions'});
  const historyHead=el('h3',{},'Earlier edits'),history=el('ol',{'data-mfc-history':''});
  mics.append(mic,speechMsg);buttons.append(save,close);
  form.append(title,model,explain,baseNote,label,field,mics,info,error,buttons,result,versHead,vers,historyHead,history);
  root.body.append(form);
  const resetErr=()=>{error.hidden=true;error.textContent='';};
  function err(s){error.textContent=s;error.hidden=false;}
  function update(){save.disabled=busy||!current||!field.value.trim();}
  let current=null;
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
  function report(r,box){
   box.replaceChildren();const rep=r.report;
   if(!rep){box.append(el('p',{},r.state==='preview_ready'?'Edited copy ready.':'Nothing was changed.'));return;}
   if(rep.done?.length){box.append(el('h4',{},'Done'));const ul=el('ul',{class:'mfc-done'});for(const d of rep.done){const li=el('li');li.append(el('strong',{},d.step),root.createTextNode(' · '+(d.target||'')+': '+d.result));ul.append(li);}box.append(ul);}
   if(rep.notDone?.length){box.append(el('h4',{},rep.done?.length?'Not done':'Nothing was changed'));const ul=el('ul',{class:'mfc-notdone'});for(const d of rep.notDone){const li=el('li');li.append(el('strong',{},d.step||'Not done'),root.createTextNode(' · “'+(d.text||'').slice(0,120)+'”: '+d.reason));ul.append(li);}box.append(ul);}
   if(rep.checks?.length){box.append(el('h4',{},'Checks'));const ul=el('ul',{class:'mfc-checks'});for(const c of rep.checks){const li=el('li',{class:c.pass===true?'ok':c.pass===false?'bad':'warn'});li.append(el('span',{},c.pass===true?'✓ ':c.pass===false?'✕ ':'… '),root.createTextNode(c.name+(c.detail?' ('+c.detail+')':'')));ul.append(li);}box.append(ul);}
   if(rep.size){const n=['width','height','length'],f=v=>(v*100).toFixed(1)+' cm';const diff=rep.size.before.map((v,i)=>Math.abs(v-rep.size.after[i])>0.0005?n[i]+' '+f(v)+' → '+f(rep.size.after[i]):null).filter(Boolean);box.append(el('p',{},diff.length?'Overall size: '+diff.join(', ')+'.':'Overall size unchanged.'));}
  }
  function actions(r){
   const acts=el('div',{class:'mfc-panel'});
   const url=String(r.preview?.url||'');
   if(r.state!=='preview_ready'||!PREVIEW.test(url))return acts;
   const view=mkButton('View edited copy');view.onclick=()=>{const asset={...target};form.close();window.dispatchEvent(new CustomEvent('mf:show-preview',{detail:{url,asset}}));};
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
    li.append(el('strong',{},r.state==='preview_ready'?'Edited copy':'Nothing changed'),root.createTextNode(' · '),when,el('div',{},r.instructions));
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
   if(draftKey!==key){field.value='';uuid=null;draftKey=key;setBase(null);result.replaceChildren();}
   current=null;resetErr();info.textContent='Checking the model version…';history.replaceChildren();
   model.textContent=t.title||t.id;update();
   if(!form.open)form.showModal();
   try{
    const j=await query(t);if(seq!==generation||!form.open)return;
    if(j.model.sha256!==t.sha256){info.textContent='';return err('The model changed since you opened the viewer. Reload it, then try again.');}
    current=j.model;model.textContent=j.model.title+(j.model.version?' · version '+j.model.version:' · original')+' · '+j.model.sha256.slice(0,8);
    info.textContent='';showVersions(j.versions);showHistory(j.corrections||[]);field.focus();
   }catch(e){if(seq===generation){info.textContent='';err(e.message);}}
   finally {update();}
  }
  button.onclick=open;
  field.addEventListener('input',()=>{uuid=null;resetErr();update();});
  close.onclick=()=>form.close();
  form.addEventListener('close',()=>{generation++;stop();current=null;return button.focus();});
  save.onclick=async()=>{
   if(busy||!current)return;
   const body={source:current.source,modelId:current.id,sourceSha256:current.sha256,instructions:field.value.trim(),requestId:uuid||(uuid=crypto.randomUUID()),...(baseId?{baseId}:{})};
   const seq=generation;busy=true;field.disabled=true;mic.disabled=true;stop();resetErr();result.replaceChildren();info.textContent='Reading your instructions and editing a copy… (a few seconds)';update();
   try{
    const j=await post('/api/corrections',body);
    if(draftKey===body.source+':'+body.modelId&&uuid===body.requestId){uuid=null;}
    if(seq!==generation)return;
    const c=j.correction;
    info.textContent=c.state==='preview_ready'?(c.report?.gatesPassed===false?'Edited copy made, but a check failed (see below). The original is unchanged.':'Edited copy ready. The original is unchanged.'):'Nothing was changed. Here is why:';
    report(c,result);result.append(actions(c));result.scrollIntoView({block:'start',behavior:'smooth'});
    if(c.state==='preview_ready')field.value='';
    await refresh({source:body.source,id:body.modelId}).catch(()=>null);
   }catch(e){if(seq===generation){info.textContent='';err(e.message);}}
   finally{busy=false;field.disabled=false;mic.disabled=false;update();}
  };
  window.addEventListener('pagehide',stop);
  return {button,form,openWith:t=>{open();if(t){field.value=t;uuid=null;resetErr();update();field.focus();}}};
 }
 function set(asset){
  const mount=root.getElementById('mfc-slot');
  if(!mount)return;
  if(!dialog){dialog=build();mount.append(dialog.button);}
  if(dialog.form.open&&(target?.source!==asset?.source||target?.id!==asset?.id))dialog.form.close();
  target=asset||null;dialog.button.hidden=!target;mount.hidden=!target;
 }
 async function sourceSHA(bytes){
  if(!window.crypto?.subtle)return null;
  try{return [...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(b=>b.toString(16).padStart(2,'0')).join('');}
  catch(e){return null;}
 }
 /* the part panel's “Describe a change…”: open the dialog with the part's name typed in */
 window.mfCorrections={set,sourceSHA,open:t=>{if(dialog&&target)dialog.openWith(t);}};
 if(root.readyState==='loading')root.addEventListener('DOMContentLoaded',attachGenerationMic,{once:true});else attachGenerationMic();
})();
