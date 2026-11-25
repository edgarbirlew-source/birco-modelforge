/* Owner mesh correction dialog and optional, user-initiated browser dictation. No audio upload by ModelForge. */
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
     field.dispatchEvent(new Event('input',{bubbles:true}));status.textContent='Dictation added. Review the text before running the repair.';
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
 let target=null, dialog=null, generation=0, busy=false, uuid=null, draftKey=null;
 function build(){
  const button=mkButton('Request correction');
  const form=el('dialog',{id:'mfc-dialog','aria-labelledby':'mfc-title'});
  const title=el('h2',{id:'mfc-title'},'Request correction'), model=el('p',{id:'mfc-model'});
  const explain=el('p',{},'Describe what to change and what to keep. ModelForge can close one small open seam now. It runs on a copy for you to inspect and will not replace the original or start a paid run.');
  const label=el('label',{for:'mfc-directions'},'Correction instructions');
  const field=el('textarea',{id:'mfc-directions',maxlength:'2400',placeholder:'Example: Repair the torn seam at the base of the tail. Keep the tail shape, fur color and existing moves.'});
  const mic=mkButton('Use mic'),speechMsg=el('small',{role:'status'}),mics=el('div',{class:'mfc-panel'});
  mic.setAttribute('aria-label','Dictate correction instructions');mic.setAttribute('aria-pressed','false');
  const stop=dictate(field,mic,speechMsg);
  const info=el('p',{role:'status'}),error=el('p',{role:'alert',class:'mfc-error',hidden:''});
  const buttons=el('div',{class:'mfc-panel'}),save=mkButton('Run correction'),close=mkButton('Close');
  const historyHead=el('h3',{},'Repair previews'),history=el('ol',{'data-mfc-history':''});
  mics.append(mic,speechMsg);buttons.append(save,close);
  form.append(title,model,explain,label,field,mics,info,error,buttons,historyHead,history);
  root.body.append(form);
  const resetErr=()=>{error.hidden=true;error.textContent='';};
  function err(s){error.textContent=s;error.hidden=false;}
  function update(){save.disabled=busy||!current||!field.value.trim();}
  let current=null;
  async function query(t){
   const query=new URLSearchParams({source:t.source, modelId:t.id});
   const r=await fetch('/api/corrections?'+query,{credentials:'same-origin',cache:'no-store'});
   const j=await r.json().catch(()=>({}));
   if(!r.ok)throw new Error(j.error||'Saved corrections could not be loaded.');
   return j;
  }
  function showHistory(rows){
   history.replaceChildren();
   if(!rows.length){history.append(el('li',{},'No repair previews yet.'));return;}
   for(const r of rows){
    const li=el('li'),when=el('small',{},new Date(r.created).toLocaleString());
    li.append(el('strong',{},r.state==='preview_ready'?'Repair preview ready':'Not run'),root.createTextNode(' · '),when,el('div',{},r.instructions));
    const previous=r.model?.sha256!==current?.sha256;
    if(previous)li.append(el('small',{},'Previous model version'));
    const url=String(r.preview?.url||'');
    if(!previous&&r.state==='preview_ready'&&/^\/api\/corrections\/preview\?id=[a-f0-9-]{36}$/i.test(url)){
     const before=r.preview.openEdgesBefore,after=r.preview.openEdgesAfter;
     li.append(el('small',{},`Open edges: ${before} before, ${after} after. Original preserved.`));
     const b=mkButton('View repaired copy');b.onclick=()=>{
      const asset={...target};form.close();
      window.dispatchEvent(new CustomEvent('mf:show-preview',{detail:{url,asset}}));
     };
     const download=el('a',{href:url,download:'modelforge-repair-preview.glb'},'Download repaired copy');
     const acts=el('div',{class:'mfc-panel'});acts.append(b,download);li.append(acts);
    }
    history.append(li);
   }
  }
  async function open(){
   if(!target)return;
   const t={...target}, key=t.source+':'+t.id, seq=++generation;
   if(draftKey!==key){field.value='';uuid=null;draftKey=key;}
   current=null;resetErr();info.textContent='Checking the model version…';history.replaceChildren();
   model.textContent=t.title||t.id;update();
   if(!form.open)form.showModal();
   try{
    const j=await query(t);if(seq!==generation||!form.open)return;
    if(j.model.sha256!==t.sha256){info.textContent='';return err('The model changed since you opened the viewer. Reload it, then run the repair.');}
    current=j.model;model.textContent=j.model.title+' · '+j.model.sha256.slice(0,8);
    info.textContent='';showHistory(j.corrections||[]);field.focus();
   }catch(e){if(seq===generation){info.textContent='';err(e.message);}}
   finally {update();}
  }
  button.onclick=open;
  field.addEventListener('input',()=>{uuid=null;resetErr();update();});
  close.onclick=()=>form.close();
  form.addEventListener('close',()=>{generation++;stop();current=null;return button.focus();});
  save.onclick=async()=>{
   if(busy||!current)return;
   const body={source:current.source,modelId:current.id,sourceSha256:current.sha256,instructions:field.value.trim(),requestId:uuid||(uuid=crypto.randomUUID())};
   const seq=generation;busy=true;field.disabled=true;mic.disabled=true;stop();resetErr();info.textContent='Checking the mesh and running the repair…';update();
   try{
    const r=await fetch('/api/corrections',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-MF':'1'},body:JSON.stringify(body)});
    const j=await r.json().catch(()=>({}));
    if(!r.ok)throw new Error(j.error||'Could not confirm the repair. Try again.');
    // The preview is already durable even if the next history read fails.
    if(draftKey===body.source+':'+body.modelId&&uuid===body.requestId){field.value='';uuid=null;}
    if(seq!==generation)return;
    info.textContent='Repair preview ready. The original is unchanged.';
    const list=await query({source:body.source,id:body.modelId}).catch(()=>null);
    if(seq===generation&&list)showHistory(list.corrections||[]);
   }catch(e){if(seq===generation){info.textContent='';err(e.message);}}
   finally{busy=false;field.disabled=false;mic.disabled=false;update();}
  };
  window.addEventListener('pagehide',stop);
  return {button,form};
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
 window.mfCorrections={set,sourceSHA};
 if(root.readyState==='loading')root.addEventListener('DOMContentLoaded',attachGenerationMic,{once:true});else attachGenerationMic();
})();
