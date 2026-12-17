/* Say box (Edgar 2026-11-30): type a line, our voice engine or ElevenLabs speaks it (always through the ModelForge server,
   /api/say, with our keys: nobody needs an outside account). Voice picker, speed and pitch, saved per character; New voice
   makes one from a recorded or uploaded sample (consent box) or, with ElevenLabs, from a description. His mouth
   moves with the sound: the loudness opens the jaw, bright sounds (s, ee) part and widen the lips, dark ones (oo, o)
   round them. His body plays the Talk move without its own mouth track while he speaks.
   Speech mouth shapes (2026-12-17): a face that has them (tools/lifeucate/speech/visemes.py: funnel, pucker, stretch, press,
   lower lip roll, or baked viseme_* shapes) is driven from the typed words instead (mf-visemes.mjs): each sound gets its
   mouth shape (m b p press the lips, oo puckers, ee widens, ah opens), fitted onto the talking in the sound, with the loudness
   on top and the brows following the line. Mouth only plays the words with no sound (free, no voice engine needed);
   Sound file plays your own recording of the line. */
import { applyFaceMorph, bindFaceMorphs, restoreFaceMorphs } from './mf-face-bindings.mjs';
import { VISEMES, SHAPES, lineTimeline, sampleLine, sampleVisemes, envelope, fitToSound, gainAt } from './mf-visemes.mjs';

const SPEECH_SHAPES = {
  jawOpen: ['jawOpen'],
  lipsApart: ['lipsApart', 'mouthUpperUpLeft', 'mouthUpperUpRight', 'mouthLowerDownLeft', 'mouthLowerDownRight'],
  smile: ['smile', 'mouthSmileLeft', 'mouthSmileRight'],
  funnel: ['funnel', 'mouthFunnel'],
  pucker: ['pucker', 'mouthPucker'],
};
export function attachSay(el, root, { THREE, clips = [], getMixer, stopAnims, model = null } = {}) {
  if (!el || !root) return null;
  const bindings = bindFaceMorphs(root, Object.values(SPEECH_SHAPES).flat());
  const vb = bindFaceMorphs(root, [...SHAPES, ...Object.keys(VISEMES).map(v => 'viseme_' + v)]);
  const lip = ['mouthFunnel', 'mouthPucker', 'mouthPressLeft', 'mouthStretchLeft'].filter(n => vb.has(n)).length >= 2 ? 'arkit' : vb.has('viseme_aa') ? 'baked' : null;
  if (!bindings.has('jawOpen') && !lip) return null;
  const targets = Object.fromEntries(Object.entries(SPEECH_SHAPES).map(([channel, [first, ...others]]) =>
    [channel, bindings.has(first) ? [first] : others.filter(name => bindings.has(name))]));
  const box = document.createElement('div'); box.className = 'say-box'; box.id = 'say-box';
  box.innerHTML = `<b>Say</b> <span class="say-sub">type a line and he says it</span>
    <div class="say-row"><input id="say-text" maxlength="240" placeholder="Hi, I'm Cohen!" aria-label="What he says"><button type="button" id="say-go">🔊 Say</button></div>
    <div class="say-row2" id="say-lip" hidden><button type="button" class="say-b" id="say-mouth">👄 Mouth only</button><label class="say-b say-file">🎵 Sound file<input type="file" id="say-lfile" accept="audio/*,.mp3,.m4a,.wav,.aac,.ogg,.opus,.flac" hidden></label><span class="say-sub">his mouth makes the shapes of the words you typed</span></div>
    <div class="say-voice" id="say-voice" hidden>
      <label class="say-l">Voice <select id="say-pick" aria-label="Voice"></select></label>
      <label class="say-l">Speed <span id="say-speed-v">1.00×</span><input type="range" id="say-speed" min="0.7" max="1.2" step="0.05" value="1" aria-label="Speed"></label>
      <label class="say-l" id="say-pitch-l" hidden>Pitch <span id="say-pitch-v">0</span><input type="range" id="say-pitch" min="-6" max="6" step="0.5" value="0" aria-label="Pitch"></label>
      <div class="say-row2"><button type="button" class="say-b" id="say-save">Use for this character</button><button type="button" class="say-b" id="say-rm" hidden>Remove voice</button></div>
    </div>
    <details class="say-new" id="say-new" hidden><summary>New voice</summary>
      <div class="say-tabs"><button type="button" class="say-b on" data-tab="rec">Record or upload</button><button type="button" class="say-b" data-tab="desc" id="say-tab-desc" hidden>Describe it</button></div>
      <div data-pane="rec" class="say-pane">
        <div class="say-sub">Read anything out loud for 10 to 30 seconds in a quiet room, or pick a video or sound file of the person talking (any length, up to 200 MB; the clearest 10 to 30 seconds are picked for you). Only you or someone who said yes.</div>
        <div class="say-row2"><button type="button" class="say-b" id="say-rec">● Record</button><label class="say-b say-file">Video<input type="file" id="say-file" accept="video/*,.mp4,.mov,.m4v,.webm" hidden></label><label class="say-b say-file">Sound file (MP3…)<input type="file" id="say-afile" accept="audio/*,audio/mpeg,audio/mp3,audio/mp4,audio/x-m4a,audio/wav,audio/aac,audio/ogg,.mp3,.m4a,.wav,.aac,.ogg,.opus,.flac" hidden></label><span id="say-len" class="say-sub"></span></div>
        <audio id="say-sample" controls hidden></audio>
        <div id="say-trim" class="say-pane" hidden>
          <div class="say-sub" id="say-trim-t"></div>
          <audio id="say-full" controls preload="auto"></audio>
          <label class="say-l">Start at <span id="say-st-v"></span><input type="range" id="say-st" min="0" max="0" step="0.1" value="0" aria-label="Start at"></label>
          <label class="say-l">Length <span id="say-ln-v"></span><input type="range" id="say-ln" min="6" max="30" step="0.5" value="20" aria-label="Length"></label>
          <div class="say-row2"><button type="button" class="say-b" id="say-play-sel">▶ Play this part</button><button type="button" class="say-b" id="say-auto">Best part</button></div>
          <label class="say-consent"><input type="checkbox" id="say-dn"> <span>Reduce background noise and music</span></label>
        </div>
        <input id="say-name" maxlength="40" placeholder="Voice name (e.g. Cohen 2)" aria-label="Voice name">
        <div class="say-row2" id="say-eng-row"><label><input type="radio" name="say-eng" value="mf" checked> Our engine</label><label id="say-eng-el" hidden><input type="radio" name="say-eng" value="el"> ElevenLabs</label></div>
        <label class="say-consent"><input type="checkbox" id="say-ok"> <span id="say-consent-t"></span></label>
        <button type="button" class="say-go2" id="say-make">Make this voice</button>
      </div>
      <div data-pane="desc" class="say-pane" hidden>
        <textarea id="say-desc" maxlength="1000" rows="3" placeholder="A cheerful 10-year-old American boy, quick and bright, a little cheeky" aria-label="Describe the voice"></textarea>
        <button type="button" class="say-go2" id="say-design">Make 3 samples</button>
        <div id="say-previews" class="say-previews"></div>
      </div>
    </details>
    <div class="say-msg" id="say-msg" role="status"></div>`;
  el.prepend(box);
  const $ = s => box.querySelector(s), msg = t => { $('#say-msg').textContent = t; };
  let st = null, cur = { voice: null, speed: 1, pitch: 0 };
  const vOf = k => st?.voices.find(v => v.key === k), engOf = k => st?.engines[vOf(k)?.engine] || { speed: [0.7, 1.2], pitch: false };
  function fill() {
    const pick = $('#say-pick'), groups = { mf: 'ModelForge (ours, no outside account)', el: 'ElevenLabs' }; pick.innerHTML = '';
    for (const g of ['mf', 'el']) { const vs = st.voices.filter(v => v.engine === g); if (!vs.length) continue; const og = document.createElement('optgroup'); og.label = groups[g];
      for (const v of vs) { const o = document.createElement('option'); o.value = v.key; o.textContent = v.label + (v.custom ? (v.kind === 'design' ? ' (described)' : ' (made here)') : ''); og.append(o); } pick.append(og); }
    pick.value = cur.voice; sliders();
  }
  function sliders() {
    const e = engOf(cur.voice), sp = $('#say-speed'); sp.min = e.speed[0]; sp.max = e.speed[1]; cur.speed = Math.min(e.speed[1], Math.max(e.speed[0], cur.speed)); sp.value = cur.speed; $('#say-speed-v').textContent = (+cur.speed).toFixed(2) + '×';
    $('#say-pitch-l').hidden = !e.pitch; if (!e.pitch) cur.pitch = 0; $('#say-pitch').value = cur.pitch; $('#say-pitch-v').textContent = (cur.pitch > 0 ? '+' : '') + cur.pitch;
    $('#say-rm').hidden = !vOf(cur.voice)?.custom;
  }
  const post = async (u, b) => { const r = await fetch(u, { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json', 'X-MF': '1' }, body: JSON.stringify(b) }); const j = await r.json().catch(() => ({})); if (!r.ok) throw new Error(j.error || 'That did not work.'); return j; };
  async function refresh(plan) {
    const r = await fetch('/api/say/status?' + new URLSearchParams({ ...(model ? { model } : {}), ...(plan ? { plan: '1' } : {}) }), { credentials: 'same-origin' }); if (!r.ok) return null;
    st = await r.json(); $('#say-text').maxLength = st.maxChars || 240; if (!cur.voice || !vOf(cur.voice)) cur = { ...st.current };
    $('#say-voice').hidden = !st.ready; $('#say-new').hidden = !(st.engines.mf.ready || st.engines.el.ready);
    $('#say-tab-desc').hidden = !st.engines.el.ready; $('#say-eng-el').hidden = !st.engines.el.ready || (st.elPlan?.known && !st.elPlan.canClone);
    if (!st.engines.mf.ready) { const r2 = box.querySelector('input[name=say-eng][value=el]'); if (r2) r2.checked = true; box.querySelector('input[name=say-eng][value=mf]').closest('label').hidden = true; }
    $('#say-consent-t').textContent = st.consent; fill(); return st;
  }
  refresh().then(j => { if (!j) return; msg(j.ready ? `Voice: ${j.voice}. Up to ${j.maxChars} characters; lines he said before play straight away.` : 'The voice is not switched on yet (no voice engine or ElevenLabs key on the server).'); }).catch(() => { });
  $('#say-pick').onchange = e => { cur.voice = e.target.value; sliders(); msg(vOf(cur.voice).label + ' picked. Tap Say to hear it, then “Use for this character” to keep it.'); };
  $('#say-speed').oninput = e => { cur.speed = +e.target.value; $('#say-speed-v').textContent = cur.speed.toFixed(2) + '×'; };
  $('#say-pitch').oninput = e => { cur.pitch = +e.target.value; $('#say-pitch-v').textContent = (cur.pitch > 0 ? '+' : '') + cur.pitch; };
  $('#say-save').onclick = async () => { if (!model) return msg('Open a saved character first.'); try { const j = await post('/api/voice/assign', { model, ...cur }); cur = { ...j.current }; msg(`Saved: ${j.voice} at ${(+cur.speed).toFixed(2)}× is this character’s voice.`); } catch (e) { msg(e.message); } };
  $('#say-rm').onclick = async () => { const v = vOf(cur.voice); if (!v?.custom || !confirm(`Remove the voice “${v.label}”? Characters using it go back to the standard voice.`)) return; try { await post('/api/voice/remove', { voice: v.key }); cur = { voice: null }; await refresh(); msg('Voice removed.'); } catch (e) { msg(e.message); } };
  /* phone: an open New voice becomes a full-screen sheet so the 3D view is out of the way (Edgar 2026-11-30) */
  const back = document.createElement('button'); back.type = 'button'; back.className = 'say-back'; back.textContent = '← Back to the model';
  let stay = false, woke = false; /* after a voice is made the sheet stays so the 'ready' note and Say are in view */
  back.onclick = () => { stay = false; $('#say-new').open = false; sheet(); }; box.prepend(back);
  const sheet = () => { const on = ($('#say-new').open || stay) && !$('#say-new').hidden && window.matchMedia('(max-width: 820px)').matches; box.classList.toggle('say-sheet', on); document.body.classList.toggle('mf-voice-full', on); if (on) box.scrollTop = 0; if ($('#say-new').open && st?.engines?.mf?.ready && !woke) { woke = true; fetch('/api/voice/wake', { credentials: 'same-origin' }).catch(() => { }); } };
  $('#say-new').addEventListener('toggle', sheet); window.addEventListener('resize', sheet);
  $('#say-new').ontoggle = () => { if ($('#say-new').open && st?.engines.el.ready && !st.elPlan) refresh(true).catch(() => { }); };
  box.querySelectorAll('.say-tabs .say-b').forEach(b => b.onclick = () => { box.querySelectorAll('.say-tabs .say-b').forEach(x => x.classList.toggle('on', x === b)); box.querySelectorAll('.say-pane').forEach(p => p.hidden = p.dataset.pane !== b.dataset.tab); });
  /* the sample: recorded here (up to 30 s) or a file; its length is measured before it is sent */
  let sample = null, rec = null;
  async function useSample(blob) {
    sample = null; $('#say-len').textContent = 'Checking…';
    if (blob.size > (st?.limits.sampleMaxBytes || 6291456)) { $('#say-len').textContent = ''; return msg('That file is too big (6 MB at most).'); }
    let secs = null; try { const c = new (window.AudioContext || window.webkitAudioContext)(); secs = (await c.decodeAudioData(await blob.arrayBuffer())).duration; c.close?.(); } catch (e) { }
    const [lo, hi] = st?.limits.sampleSeconds || [6, 30];
    if (secs !== null && secs < lo) { $('#say-len').textContent = secs.toFixed(1) + ' s'; return msg(`That is ${secs.toFixed(1)} seconds. Record at least ${lo} seconds (10 to 30 is best).`); }
    sample = blob; $('#say-len').textContent = secs ? secs.toFixed(1) + ' s' + (secs > hi ? ` (first ${hi} s used)` : '') : 'ready';
    const a = $('#say-sample'); a.src = URL.createObjectURL(blob); a.hidden = false; msg('Sample ready. Name it, tick the box and tap Make this voice.');
  }
  /* a video or sound file: the server takes out the sound, picks the clearest talking, and the stretch can be moved here */
  let xt = null;
  const fmt = t => { t = Math.max(0, t); return Math.floor(t / 60) + ':' + String(Math.floor(t % 60)).padStart(2, '0') + '.' + Math.floor((t * 10) % 10); };
  function trimShow() {
    if (!xt) return; const ln = $('#say-ln'), st = $('#say-st');
    ln.max = Math.min(30, xt.seconds).toFixed(1); ln.min = Math.min(6, xt.seconds).toFixed(1);
    st.max = Math.max(0, xt.seconds - +ln.value).toFixed(1); if (+st.value > +st.max) st.value = st.max;
    $('#say-st-v').textContent = fmt(+st.value) + ' to ' + fmt(+st.value + +ln.value); $('#say-ln-v').textContent = (+ln.value).toFixed(1) + ' s';
  }
  function trimSet(a, b) { $('#say-ln').value = Math.max(6, Math.min(30, b - a)); trimShow(); $('#say-st').value = a; trimShow(); }
  $('#say-st').oninput = trimShow; $('#say-ln').oninput = trimShow;
  $('#say-auto').onclick = () => { if (xt) { trimSet(xt.span[0], xt.span[1]); msg('Back to the part with the clearest talking.'); } };
  let selStop = null;
  $('#say-play-sel').onclick = () => {
    const a = $('#say-full'), s0 = +$('#say-st').value, e0 = s0 + +$('#say-ln').value;
    if (selStop) a.removeEventListener('timeupdate', selStop);
    selStop = () => { if (a.currentTime >= e0) { a.pause(); a.removeEventListener('timeupdate', selStop); selStop = null; } };
    a.addEventListener('timeupdate', selStop); a.currentTime = s0; a.play().catch(() => { });
  };
  /* The file is read into memory first (on Android the picked file can stop being readable once the picker is reset,
     which made the upload fail at once), then sent in 1 MB parts; each part is tried again up to 5 times. */
  async function upload(f) {
    sample = null; xt = null; $('#say-sample').hidden = true; $('#say-trim').hidden = true;
    const max = st?.limits.mediaMaxBytes || 209715200;
    if (f.size > max) return msg('That file is too big (200 MB at most). Trim the video first.');
    let data; try { data = await f.arrayBuffer(); } catch (e) { return msg('The phone could not read that file. If it is in the cloud or still downloading, save it to the phone first, then pick it again.'); }
    if (!data.byteLength) return msg('That file is empty or the phone could not read it. Try saving it to the phone first.');
    const type = f.type || 'application/octet-stream', CH = 1024 * 1024, parts = Math.max(1, Math.ceil(data.byteLength / CH));
    const up = 'u_' + [...crypto.getRandomValues(new Uint8Array(8))].map(v => v.toString(16).padStart(2, '0')).join('');
    const send = (i, onp) => new Promise(ok => {
      const x = new XMLHttpRequest(); x.open('POST', `/api/voice/extract?up=${up}&part=${i}&parts=${parts}&type=${encodeURIComponent(type)}`); x.withCredentials = true;
      x.setRequestHeader('Content-Type', 'application/octet-stream'); x.setRequestHeader('X-MF', '1');
      x.timeout = i === parts - 1 ? 15 * 60e3 : 120e3;
      x.upload.onprogress = e => onp(e.loaded);
      x.onerror = () => ok({ net: true }); x.ontimeout = () => ok({ net: true, slow: true });
      x.onload = () => { let j = {}; try { j = JSON.parse(x.responseText); } catch (e) { } ok({ code: x.status, j }); };
      x.send(data.slice(i * CH, Math.min(data.byteLength, (i + 1) * CH)));
    });
    $('#say-len').textContent = 'Uploading 0%'; msg('Uploading…');
    let r;
    for (let i = 0; i < parts; i++) {
      for (let tries = 1; ; tries++) {
        r = await send(i, n => { $('#say-len').textContent = 'Uploading ' + Math.min(100, Math.round((i * CH + n) / data.byteLength * 100)) + '%'; if (i === parts - 1 && i * CH + n >= data.byteLength) { $('#say-len').textContent = 'Finding the clearest talking…'; msg('Uploaded. Finding the clearest talking… (if the voice engine was asleep this can take up to a minute)'); } });
        if (!r.net && r.code !== 502 && r.code !== 503 && r.code !== 504) break;
        if (tries >= 5) { $('#say-len').textContent = ''; return msg(r.slow ? 'The upload is too slow right now. Try again on Wi-Fi or with a shorter clip.' : 'The upload keeps stopping. Check the connection (or turn Wi-Fi off and on), then try again.'); }
        msg(`The connection dropped. Trying again (${tries} of 4)…`); await new Promise(z => setTimeout(z, 1500 * tries));
      }
      if (r.code !== 200) { $('#say-len').textContent = ''; return msg(r.j.error || 'Could not take the sound out of that file.'); }
    }
    const j = r.j;
    xt = j; box.dataset.extract = j.extractId; $('#say-full').src = j.audio; $('#say-trim').hidden = false; $('#say-len').textContent = fmt(j.seconds) + ' of sound';
    if (j.seconds < 6) { $('#say-trim').hidden = true; xt = null; return msg(`That file has only ${j.seconds.toFixed(1)} seconds of sound. It needs at least 6 seconds of talking.`); }
    trimSet(j.span[0], j.span[1]);
    $('#say-trim-t').textContent = 'The part with the clearest talking is picked. Play it, move it if you like, then name the voice, tick the box and tap Make this voice.';
    msg('Sound taken out. Check the picked part, then make the voice.');
  }
  const pickFile = e => { const f = e.target.files?.[0]; if (!f) return msg('No file was picked. Tap the button again and choose a file.'); if (!f.size) return msg('That file is empty or the phone could not read it. Try saving it to the phone first.'); msg(`Got “${f.name}” (${(f.size / 1048576).toFixed(1)} MB). Uploading…`); upload(f).catch(err => msg('Something went wrong with that file: ' + (err?.message || err))).finally(() => { e.target.value = ''; }); };
  $('#say-file').onchange = pickFile; $('#say-afile').onchange = pickFile;
  $('#say-rec').onclick = async () => {
    if (rec) { rec.stop(); return; }
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) return msg('This browser cannot record here. Upload a file instead.');
    let stream; try { stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: true } }); } catch (e) { return msg('The microphone is blocked. Allow it for this site, or upload a file.'); }
    const chunks = [], t0 = Date.now(); rec = new window.MediaRecorder(stream); rec.ondataavailable = e => e.data.size && chunks.push(e.data);
    const tick = setInterval(() => { const s = (Date.now() - t0) / 1000; $('#say-len').textContent = s.toFixed(0) + ' s'; if (s >= 30) rec?.stop(); }, 250);
    rec.onstop = () => { clearInterval(tick); xt = null; $('#say-trim').hidden = true; stream.getTracks().forEach(t => t.stop()); $('#say-rec').textContent = '● Record'; const b = new Blob(chunks, { type: rec.mimeType || 'audio/webm' }); rec = null; useSample(b); };
    rec.start(250); $('#say-rec').textContent = '■ Stop'; msg('Recording… read out loud, then tap Stop (it stops by itself at 30 s).');
  };
  $('#say-make').onclick = async () => {
    if (!sample && !xt) return msg('Record, or pick a video or sound file first.'); if (!$('#say-ok').checked) return msg('Tick the box to confirm you have the right to use this voice.');
    const name = $('#say-name').value.trim(); if (!name) return msg('Give the voice a name.');
    const engine = box.querySelector('input[name=say-eng]:checked')?.value || 'mf';
    let src;
    if (xt) { const s0 = +$('#say-st').value; src = { extractId: xt.extractId, start: s0, end: s0 + +$('#say-ln').value, denoise: $('#say-dn').checked }; }
    else { const b64 = await new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(String(r.result).split(',')[1] || ''); r.onerror = no; r.readAsDataURL(sample); }); src = { audio_b64: b64, mime: sample.type || 'audio/webm' }; }
    $('#say-make').disabled = true; msg('Making the voice… (our engine may take up to a minute the first time)');
    try { const j = await post('/api/voice/clone', { name, consent: true, engine, ...src }); await refresh(); cur = { voice: j.voice.key, speed: 1, pitch: 0 }; fill(); stay = box.classList.contains('say-sheet'); $('#say-new').open = false; sheet(); msg(`“${j.voice.label}” is ready. Tap Say to hear it, then “Use for this character” to keep it.`); }
    catch (e) { msg(e.message); } finally { $('#say-make').disabled = false; }
  };
  $('#say-design').onclick = async () => {
    const description = $('#say-desc').value.trim(); if (description.length < 20) return msg('Describe the voice in at least 20 characters (age, accent, tone…).');
    $('#say-design').disabled = true; msg('Making 3 samples… (about 20 seconds)'); const box2 = $('#say-previews'); box2.innerHTML = '';
    try {
      const j = await post('/api/voice/design', { description });
      j.previews.forEach((p, i) => { const d = document.createElement('div'); d.className = 'say-prev'; d.innerHTML = `<b>Sample ${i + 1}</b><audio controls src="data:${p.mime};base64,${p.audio_b64}"></audio><button type="button" class="say-b">Keep this one</button>`;
        d.querySelector('button').onclick = async () => { const name = prompt('Name this voice', 'Voice ' + (i + 1)); if (!name) return; try { const k = await post('/api/voice/design/save', { generatedId: p.generatedId, name, description }); await refresh(); cur = { voice: k.voice.key, speed: 1, pitch: 0 }; fill(); stay = box.classList.contains('say-sheet'); $('#say-new').open = false; sheet(); msg(`“${k.voice.label}” is ready. Tap Say to hear it, then “Use for this character” to keep it.`); } catch (e) { msg(e.message); } };
        box2.append(d); });
      msg('Play the samples and keep the one you like.');
    } catch (e) { msg(e.message); } finally { $('#say-design').disabled = false; }
  };
  const set = (channel, value) => {
    for (const name of targets[channel]) applyFaceMorph(bindings, name, value);
  };
  let ctx = null, src = null, raf = 0, act = null, speechRest = [], silent = false;
  function stop() {
    cancelAnimationFrame(raf); raf = 0; try { src?.stop(); } catch (e) { } src = null; silent = false;
    for (const [mesh, index, weight] of speechRest) mesh.morphTargetInfluences[index] = weight;
    speechRest = [];
    if (lip) restoreFaceMorphs(vb);
    if (act) { act.fadeOut(0.3); const a = act; setTimeout(() => a.stop(), 350); act = null; }
    $('#say-go').textContent = '🔊 Say';
  }
  /* A line can take a while (the engine may be waking). The server keeps making it even if this page goes to the
     background; here we ask again (same line = same job) until it is ready, and wait for the page to be visible again
     if the phone cut the request off. Waking/no-answer errors are retried for about 90 s. */
  const visible = () => document.visibilityState === 'visible' ? null : new Promise(z => { const f = () => { if (document.visibilityState === 'visible') { document.removeEventListener('visibilitychange', f); z(); } }; document.addEventListener('visibilitychange', f); });
  async function sayFetch(body) {
    const t0 = Date.now(), secs = () => Math.round((Date.now() - t0) / 1000); let fails = 0, wakeFrom = 0;
    for (;;) {
      if (Date.now() - t0 > 360e3) throw new Error('This is taking too long. Tap Say again in a minute (the line is kept once it is made).');
      let r = null, hid = document.visibilityState !== 'visible';
      /* a phone can freeze a request while the app is in the background and never end it; so each ask gives up after
         30 s, and coming back to the page asks again at once (the same line joins the job already running) */
      const ctl = new AbortController(), cut = setTimeout(() => ctl.abort(), 30e3), back = () => { if (document.visibilityState === 'visible') ctl.abort(); };
      document.addEventListener('visibilitychange', back);
      try { r = await fetch('/api/say', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json', 'X-MF': '1' }, body, signal: ctl.signal }); } catch (e) { r = null; hid = hid || ctl.signal.aborted; } finally { clearTimeout(cut); document.removeEventListener('visibilitychange', back); }
      if (!r && ctl.signal.aborted && document.visibilityState === 'visible') { msg(`Still working on it… ${secs()} s`); continue; }
      if (r && r.status === 200) return r;
      if (r && r.status === 202) { fails = 0; wakeFrom = 0; msg(`Still working on it… ${secs()} s (it keeps going if you leave the page)`); await new Promise(z => setTimeout(z, 1500)); continue; }
      const j = r ? await r.json().catch(() => ({})) : {};
      const waking = r && (r.status === 502 || r.status === 503 || r.status === 504) && !/not switched on|not set/i.test(j.error || '');
      if (r && !waking) throw new Error(j.error || 'Could not make the voice.');
      if (hid || document.visibilityState !== 'visible') { msg('Still working… (paused while the page was in the background)'); await visible(); continue; }
      if (waking) { wakeFrom = wakeFrom || Date.now(); if (Date.now() - wakeFrom > 90e3) throw new Error('Our voice engine is not answering right now. Try again in a few minutes.'); msg(`Waking the voice engine… ${secs()} s`); await new Promise(z => setTimeout(z, 3000)); continue; }
      if (++fails > 6) throw new Error('The connection keeps dropping. Check the signal, then tap Say again (the line is kept if it was made).');
      msg(`Connection dropped. Trying again… (${fails})`); await new Promise(z => setTimeout(z, 1000 * fails));
    }
  }
  /* keep our engine warm while this page is open and visible (a light ping every 4 minutes) */
  const ping = () => { if (document.visibilityState === 'visible' && st?.engines?.mf?.ready) fetch('/api/voice/wake', { credentials: 'same-origin' }).catch(() => { }); };
  setTimeout(ping, 3000); const warm = setInterval(ping, 4 * 60e3); document.addEventListener('visibilitychange', ping);
  async function go() {
    if (src || silent) return stop();
    const text = $('#say-text').value.trim(); if (!text) return msg('Type what he should say first.');
    ctx = ctx || new (window.AudioContext || window.webkitAudioContext)(); await ctx.resume().catch(() => { });
    $('#say-go').disabled = true; msg(vOf(cur.voice)?.engine === 'mf' ? 'Making his voice on our engine… (the first line after a quiet spell takes longer)' : 'Making his voice…');
    let buf;
    try {
      const r = await sayFetch(JSON.stringify({ text, model, voice: cur.voice || undefined, speed: cur.speed, pitch: cur.pitch, wait: 20 }));
      const cached = r.headers.get('X-MF-Cached') === '1';
      buf = await ctx.decodeAudioData(await r.arrayBuffer()); box.dataset.dur = buf.duration.toFixed(3); box.dataset.cached = cached ? '1' : '0'; msg(cached ? 'Saying it (he has said this before, so it cost nothing).' : 'Saying it.');
    } catch (e) { msg(e.message); return; } finally { $('#say-go').disabled = false; }
    play(text, buf);
  }
  /* buf: decoded sound, or null for Mouth only (the words' own timing, no sound) */
  function play(text, buf) {
    stopAnims?.();
    speechRest = [...Object.values(targets).flat(), ...(lip ? [...vb.keys()] : [])].flatMap(name =>
      (bindings.get(name) ?? vb.get(name) ?? []).map(({ mesh, index }) => [mesh, index, mesh.morphTargetInfluences[index]]));
    const talk = clips.find(c => /^talk$/i.test(c.name)), mixer = getMixer?.();
    if (talk && mixer && THREE) { const body = new THREE.AnimationClip('say_body', talk.duration, talk.tracks.filter(t => !/morphTargetInfluences/.test(t.name))); act = mixer.clipAction(body); act.reset().fadeIn(0.25).play(); }
    if (lip) {   // speech mouth shapes from the words, fitted onto the sound
      const tl = lineTimeline(text, { rate: buf ? 1 : cur.speed || 1 });
      const fit = buf ? fitToSound(tl, envelope(buf.getChannelData(0), buf.sampleRate)) : tl;
      box.dataset.visemes = fit.events.map(e => e.v).join(' '); box.dataset.dur = (buf ? buf.duration : fit.duration).toFixed(3);
      let t0 = 0;
      const tick = () => {
        const t = buf ? ctx.currentTime - t0 : (performance.now() - t0) / 1000;
        if (!buf && t > fit.duration) { stop(); return; }
        const g = buf ? gainAt(fit, t) : 1, w = lip === 'arkit' ? sampleLine(fit, t, g) : sampleVisemes(fit, t, g);
        for (const [k, v] of Object.entries(w)) applyFaceMorph(vb, k, v);
        box.dataset.jaw = (w.jawOpen ?? w.viseme_aa ?? 0).toFixed(3);
        raf = requestAnimationFrame(tick);
      };
      if (buf) {
        src = ctx.createBufferSource(); src.buffer = buf; src.connect(ctx.destination);
        src.onended = () => { if (src) stop(); }; t0 = ctx.currentTime; src.start();
      } else { silent = true; t0 = performance.now(); }
      $('#say-go').textContent = '■ Stop'; tick(); return;
    }
    const an = ctx.createAnalyser(); an.fftSize = 1024; an.smoothingTimeConstant = 0.3;
    src = ctx.createBufferSource(); src.buffer = buf; src.connect(an); an.connect(ctx.destination);
    const td = new Float32Array(an.fftSize), fd = new Uint8Array(an.frequencyBinCount); let jaw = 0, wide = 0, round = 0;
    const hz = ctx.sampleRate / an.fftSize;
    const tick = () => {
      an.getFloatTimeDomainData(td); an.getByteFrequencyData(fd);
      let e = 0; for (const x of td) e += x * x; const rms = Math.sqrt(e / td.length);
      let lo = 0, hi = 0; for (let i = 0; i < fd.length; i++) { const f = i * hz; if (f > 250 && f < 1000) lo += fd[i]; else if (f > 2000 && f < 6000) hi += fd[i]; }
      const tone = hi + lo > 0 ? hi / (hi + lo) : 0;
      const tj = Math.min(0.75, Math.max(0, (rms - 0.015) * 7)), tw = tj > 0.05 ? Math.min(0.6, tone * 1.4) : 0, tr = tj > 0.05 ? Math.min(0.5, (0.35 - tone) * 1.6) : 0;
      const k = (a, b) => a + (b - a) * (b > a ? 0.55 : 0.3);
      jaw = k(jaw, tj); wide = k(wide, Math.max(0, tw)); round = k(round, Math.max(0, tr));
      set('jawOpen', jaw); set('lipsApart', Math.min(1, jaw * 0.8 + wide * 0.4)); set('smile', wide * 0.35); set('funnel', round * 0.6); set('pucker', round * 0.3);
      box.dataset.level = rms.toFixed(3); box.dataset.dur = buf.duration.toFixed(3); box.dataset.jaw = jaw.toFixed(3);
      raf = requestAnimationFrame(tick);
    };
    src.onended = () => { if (src) stop(); };
    src.start(); $('#say-go').textContent = '■ Stop'; tick();
  }
  const lineText = () => { const t = $('#say-text').value.trim(); if (!t) msg('Type what he should say first.'); return t; };
  if (lip) {
    $('#say-lip').hidden = false;
    $('#say-mouth').onclick = () => { if (src || silent) return stop(); const t = lineText(); if (!t) return; play(t, null); msg('Mouth only: no sound, his mouth makes the shapes of the words.'); };
    $('#say-lfile').onchange = async e => {
      const f = e.target.files?.[0]; e.target.value = ''; if (!f) return; const t = lineText(); if (!t) return;
      if (src || silent) stop();
      try { ctx = ctx || new (window.AudioContext || window.webkitAudioContext)(); await ctx.resume().catch(() => { }); const buf = await ctx.decodeAudioData(await f.arrayBuffer()); play(t, buf); msg(`Playing “${f.name}” with his mouth on the typed words.`); }
      catch (err) { msg('That sound file could not be read here. Try an MP3, M4A or WAV.'); }
    };
  }
  $('#say-go').onclick = go; $('#say-text').onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); go(); } };
  return { stop: () => { stop(); clearInterval(warm); document.removeEventListener('visibilitychange', ping); }, el: box };
}
