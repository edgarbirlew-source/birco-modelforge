/* Say box (Edgar 2026-11-30): type a line, ElevenLabs speaks it (through the ModelForge server, /api/say) and his mouth
   moves with the sound: the loudness opens the jaw, bright sounds (s, ee) part and widen the lips, dark ones (oo, o)
   round them. His body plays the Talk move without its own mouth track while he speaks. */
export function attachSay(el, root, { THREE, clips = [], getMixer, stopAnims } = {}) {
  if (!el || !root) return null;
  const faces = []; root.traverse(o => { if (o.morphTargetDictionary && 'jawOpen' in o.morphTargetDictionary) faces.push(o); });
  if (!faces.length) return null;
  const box = document.createElement('div'); box.className = 'say-box'; box.id = 'say-box';
  box.innerHTML = `<b>Say</b> <span class="say-sub">type a line and he says it (ElevenLabs voice)</span>
    <div class="say-row"><input id="say-text" maxlength="240" placeholder="Hi, I'm Cohen!" aria-label="What he says"><button type="button" id="say-go">🔊 Say</button></div>
    <div class="say-msg" id="say-msg" role="status"></div>`;
  el.prepend(box);
  const $ = s => box.querySelector(s), msg = t => { $('#say-msg').textContent = t; };
  fetch('/api/say/status', { credentials: 'same-origin' }).then(r => r.ok ? r.json() : null).then(j => {
    if (!j) return; $('#say-text').maxLength = j.maxChars || 240;
    msg(j.ready ? `Voice: ${j.voice}. Up to ${j.maxChars} characters; lines he said before play straight away.` : 'The voice is not switched on yet (the ElevenLabs key is not set on the server).');
  }).catch(() => { });
  const set = (name, v) => { for (const o of faces) { const i = o.morphTargetDictionary[name]; if (i !== undefined) o.morphTargetInfluences[i] = v; } };
  let ctx = null, src = null, raf = 0, act = null;
  function stop() {
    cancelAnimationFrame(raf); raf = 0; try { src?.stop(); } catch (e) { } src = null;
    for (const k of ['jawOpen', 'lipsApart', 'smile', 'funnel', 'pucker']) set(k, 0);
    if (act) { act.fadeOut(0.3); const a = act; setTimeout(() => a.stop(), 350); act = null; }
    $('#say-go').textContent = '🔊 Say';
  }
  async function go() {
    if (src) return stop();
    const text = $('#say-text').value.trim(); if (!text) return msg('Type what he should say first.');
    ctx = ctx || new (window.AudioContext || window.webkitAudioContext)(); await ctx.resume().catch(() => { });
    $('#say-go').disabled = true; msg('Making his voice…');
    let buf;
    try {
      const r = await fetch('/api/say', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json', 'X-MF': '1' }, body: JSON.stringify({ text }) });
      if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || 'Could not make the voice.');
      const cached = r.headers.get('X-MF-Cached') === '1';
      buf = await ctx.decodeAudioData(await r.arrayBuffer()); msg(cached ? 'Saying it (he has said this before, so it cost nothing).' : 'Saying it.');
    } catch (e) { msg(e.message); return; } finally { $('#say-go').disabled = false; }
    stopAnims?.();
    const talk = clips.find(c => /^talk$/i.test(c.name)), mixer = getMixer?.();
    if (talk && mixer && THREE) { const body = new THREE.AnimationClip('say_body', talk.duration, talk.tracks.filter(t => !/morphTargetInfluences/.test(t.name))); act = mixer.clipAction(body); act.reset().fadeIn(0.25).play(); }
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
      box.dataset.level = rms.toFixed(3); box.dataset.jaw = jaw.toFixed(3);
      raf = requestAnimationFrame(tick);
    };
    src.onended = () => { if (src) stop(); };
    src.start(); $('#say-go').textContent = '■ Stop'; tick();
  }
  $('#say-go').onclick = go; $('#say-text').onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); go(); } };
  return { stop, el: box };
}
