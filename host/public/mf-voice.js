/* ModelForge voice and quick model switcher for the Workbench (Edgar 2026-11-29: "I need a microphone put into model
   forge so that I can tell it stuff to do ... and a way to better move between the model and the workbench").
   Over the 3D view: previous / next model, a "Find a model" list you can type into, recent models, and a big mic.
   Speech is turned into words by the browser itself (Chrome on Android and desktop); ModelForge never records or
   uploads audio. Only the words go to the server, like typed instructions.
   What you can say:
     "next" / "next animal" / "previous" / "go back"           -> the next or previous model in the list
     "open the triceratops" / "show me the black bear"        -> jump straight to that model
     "front view" / "side view" / "rear view" / "top view"     -> turn the camera
     "eat" / "make it roar" / "play walk" / "stop"              -> play a move the model already has
     "ask Gemini to make the horns longer" / "all three: ..."  -> pick who reads it (Claude, Gemini, OpenAI, all three)
     anything else ("make the tail thinner and paint it brown") -> Edit with instructions, run straight away.
   Edits always make an edited copy first; nothing is saved until Accept. */
(() => {
  'use strict';
  if (window.__mfVoice) return; window.__mfVoice = true;
  const $ = id => document.getElementById(id);
  const picker = () => $('model');
  const el = (tag, attrs = {}, text = '') => { const n = document.createElement(tag); for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v); if (text) n.textContent = text; return n; };

  /* ---------- the model list (the Workbench's own picker, in its order: grouped by category) ---------- */
  const options = () => [...(picker()?.options || [])].filter(o => !o.disabled && o.value);
  const groupOf = o => o.parentElement?.tagName === 'OPTGROUP' ? o.parentElement.label : '';
  const norm = s => String(s || '').toLowerCase().replace(/\(.*?\)/g, ' ').replace(/[^a-z0-9]+/g, ' ').trim();
  const RECENT = 'mf.recentModels';
  const recent = () => { try { return JSON.parse(localStorage.getItem(RECENT) || '[]').filter(v => typeof v === 'string'); } catch (e) { return []; } };
  const remember = v => { try { localStorage.setItem(RECENT, JSON.stringify([v, ...recent().filter(x => x !== v)].slice(0, 8))); } catch (e) {} };
  function go(value) {
    const p = picker(); if (!p || p.disabled || !value || p.value === value) return false;
    p.value = value; p.dispatchEvent(new Event('change', { bubbles: true })); return true;
  }
  function step(d) {
    const opts = options(), p = picker(); if (!opts.length || !p) return;
    let i = opts.findIndex(o => o.value === p.value);
    i = i < 0 ? 0 : (i + d + opts.length) % opts.length;
    go(opts[i].value);
  }
  /* best model for spoken or typed words: every word should appear in its name (or its category) */
  const STOP = new Set(['the', 'a', 'an', 'my', 'model', 'one', 'please', 'up', 'me', 'that', 'this', 'to', 'of', 'version']);
  function find(words) {
    const q = norm(words).split(' ').filter(w => w && !STOP.has(w)); if (!q.length) return [];
    const rec = recent();
    return options().map(o => {
      const name = norm(o.textContent), hay = (name + ' ' + norm(groupOf(o))).split(' ');
      let hit = 0; for (const w of q) if (hay.some(h => h === w || h.startsWith(w) || (w.length > 3 && w.endsWith('s') && h === w.slice(0, -1)))) hit++;
      const r = rec.indexOf(o.value);
      return { o, score: hit / q.length + (hit && name.startsWith(q[0]) ? 0.1 : 0) + (hit && r >= 0 ? 0.05 - r * 0.005 : 0) - name.length / 5000 };
    }).filter(x => x.score >= 0.5).sort((a, b) => b.score - a.score).map(x => x.o);
  }

  /* ---------- the bar over the 3D view ---------- */
  const CSS = `
.mfv-top{position:absolute;left:8px;right:8px;top:8px;display:flex;gap:6px;align-items:flex-start;z-index:7;pointer-events:none}
.mfv-top>*{pointer-events:auto}
.mfv-top button,.mfv-mic{min-width:44px;min-height:44px;padding:6px 10px;border-radius:8px;border:1px solid rgba(0,0,0,.15);background:rgba(255,255,255,.92);color:#0f1d2e;font:600 15px "IBM Plex Sans",system-ui,sans-serif;box-shadow:0 1px 4px rgba(0,0,0,.2);touch-action:manipulation;cursor:pointer;-webkit-user-select:none;user-select:none}
.mfv-name{flex:1;min-width:0;text-align:left;overflow:hidden;line-height:1.15}.mfv-name>span{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;overflow-wrap:anywhere}
.mfv-name small{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font-weight:400;font-size:.72rem;opacity:.7;line-height:1.1}
.mfv-top .mfv-mic{min-width:56px;min-height:56px;border-radius:50%;font-size:24px;line-height:1;padding:0;background:var(--mf-accent,#e8590c);color:#fff;border-color:transparent}
.mfv-top .mfv-mic.on{animation:mfv-pulse 1.1s ease-in-out infinite;background:#c42b2b}
@keyframes mfv-pulse{0%,100%{box-shadow:0 0 0 0 rgba(196,43,43,.55)}50%{box-shadow:0 0 0 12px rgba(196,43,43,0)}}
@media (prefers-reduced-motion:reduce){.mfv-top .mfv-mic.on{animation:none;outline:4px solid rgba(196,43,43,.5)}}
.mfv-say{position:absolute;left:8px;right:8px;top:62px;z-index:7;padding:10px 12px;border-radius:8px;background:rgba(15,29,46,.92);color:#fff;font:15px/1.35 "IBM Plex Sans",system-ui,sans-serif;box-shadow:0 2px 10px rgba(0,0,0,.3)}
.mfv-say .row{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.mfv-say button{min-height:40px;padding:4px 12px;border-radius:6px;border:1px solid rgba(255,255,255,.35);background:rgba(255,255,255,.12);color:#fff;font:600 14px "IBM Plex Sans",system-ui,sans-serif;cursor:pointer}
.mfv-find{position:absolute;left:8px;right:8px;top:62px;z-index:8;max-height:min(70%,460px);display:flex;flex-direction:column;border-radius:8px;background:var(--mf-surface,#fff);color:var(--mf-ink,#0f1d2e);border:1px solid var(--mf-line,#d3dae4);box-shadow:0 4px 18px rgba(0,0,0,.3);overflow:hidden}
.mfv-find input{font:inherit;font-size:16px;padding:10px 12px;border:0;border-bottom:1px solid var(--mf-line,#d3dae4);background:transparent;color:inherit;outline:none}
.mfv-find ul{position:relative;list-style:none;margin:0;padding:0;overflow:auto;-webkit-overflow-scrolling:touch}
.mfv-find li{padding:10px 12px;border-bottom:1px solid var(--mf-line,#d3dae4);cursor:pointer;min-height:24px}
.mfv-find li small{display:block;color:var(--mf-muted,#566579);font-size:.76rem}
.mfv-find li.on,.mfv-find li:hover{background:var(--mf-surface-2,#f3f5f8)}
.mfv-find li.cur{color:var(--mf-accent,#e8590c);font-weight:600}
.mfv-find .mfv-h{padding:6px 12px;font-size:.72rem;letter-spacing:.05em;text-transform:uppercase;color:var(--mf-muted,#566579);background:var(--mf-surface-2,#f3f5f8);cursor:default}
.mf-full .mfv-top{top:max(8px,env(safe-area-inset-top,0px))}
`;
  function ready(fn) { let n = 0; const t = setInterval(() => { const v = $('view'), st = v && (v.closest('.mf-stage') || (v.tagName !== 'CANVAS' ? v : null)); if (st && picker() || ++n > 150) { clearInterval(t); if (st) fn(st); } }, 100); }
  ready(stage => {
    document.head.append(el('style', {}, CSS));
    const top = el('div', { class: 'mfv-top' });
    const prev = el('button', { type: 'button', title: 'Previous model ( [ )', 'aria-label': 'Previous model' }, '◀');
    const name = el('button', { type: 'button', class: 'mfv-name', title: 'Find a model ( / )', 'aria-haspopup': 'listbox' });
    const next = el('button', { type: 'button', title: 'Next model ( ] )', 'aria-label': 'Next model' }, '▶');
    const mic = el('button', { type: 'button', class: 'mfv-mic', title: 'Say what to do', 'aria-label': 'Speak an instruction', 'aria-pressed': 'false' }, '🎤');
    top.append(prev, name, next, mic); stage.append(top);
    const bubble = el('div', { class: 'mfv-say', role: 'status', 'aria-live': 'polite', hidden: '' }); stage.append(bubble);
    let bubbleTimer = null;
    function say(text, buttons = [], ms = 0) {
      clearTimeout(bubbleTimer); bubble.replaceChildren(document.createTextNode(text));
      if (buttons.length) { const r = el('div', { class: 'row' }); for (const [t, f] of buttons) { const b = el('button', { type: 'button' }, t); b.onclick = f; r.append(b); } bubble.append(r); }
      bubble.style.top = (top.offsetTop + top.offsetHeight + 6) + 'px'; bubble.hidden = false; if (ms) bubbleTimer = setTimeout(() => { bubble.hidden = true; }, ms);
    }
    const hide = () => { clearTimeout(bubbleTimer); bubble.hidden = true; };

    function showName() {
      const p = picker(), o = p && p.selectedOptions[0], opts = options(), i = opts.findIndex(x => x.value === p?.value);
      name.replaceChildren(el('span', {}, o && !o.disabled ? o.textContent : 'Find a model'));
      if (o && i >= 0) name.append(el('small', {}, (groupOf(o) ? groupOf(o) + ' · ' : '') + (i + 1) + ' of ' + opts.length));
      prev.disabled = next.disabled = opts.length < 2 || p?.disabled;
    }
    prev.onclick = () => { closeFind(); step(-1); };
    next.onclick = () => { closeFind(); step(1); };
    const p = picker();
    p.addEventListener('change', () => { if (p.value) remember(p.value); showName(); });
    new MutationObserver(showName).observe(p, { childList: true, subtree: true, attributes: true, attributeFilter: ['disabled'] });
    setTimeout(() => { if (p.value) remember(p.value); showName(); }, 0);

    /* Find a model: type to filter; recent ones first; arrows and Enter work on a keyboard */
    let find_ = null;
    function closeFind() { if (find_) { find_.remove(); find_ = null; name.setAttribute('aria-expanded', 'false'); } }
    function openFind() {
      if (find_) return closeFind();
      hide();
      const box = el('div', { class: 'mfv-find' }), input = el('input', { type: 'search', placeholder: 'Find a model: type a name, e.g. bear', 'aria-label': 'Find a model', autocomplete: 'off', enterkeyhint: 'go' }), list = el('ul', { role: 'listbox' });
      box.append(input, list); box.style.top = (top.offsetTop + top.offsetHeight + 6) + 'px'; stage.append(box); find_ = box; name.setAttribute('aria-expanded', 'true');
      let rows = [], at = 0;
      const render = () => {
        list.replaceChildren(); rows = [];
        const q = input.value.trim(), cur = picker().value;
        const add = (o, head) => { if (head) list.append(el('li', { class: 'mfv-h', role: 'presentation' }, head));
          const li = el('li', { role: 'option' }); li.append(document.createTextNode(o.textContent), el('small', {}, groupOf(o)));
          if (o.value === cur) li.classList.add('cur'); li.onclick = () => { closeFind(); go(o.value); }; list.append(li); rows.push({ li, o }); };
        if (q) { const hits = find(q); hits.slice(0, 60).forEach(o => add(o)); if (!hits.length) list.append(el('li', { class: 'mfv-h' }, 'No model matches “' + q + '”.')); }
        else {
          const byVal = new Map(options().map(o => [o.value, o])), rec = recent().map(v => byVal.get(v)).filter(Boolean);
          rec.forEach((o, i) => add(o, i ? '' : 'Recent'));
          let g = null; for (const o of options()) { const gg = groupOf(o); add(o, gg !== g ? (g = gg) || 'Models' : ''); }
        }
        at = 0; mark();
      };
      const keep = () => { const li = rows[at]?.li; if (!li) return; if (li.offsetTop < list.scrollTop) list.scrollTop = li.offsetTop; else if (li.offsetTop + li.offsetHeight > list.scrollTop + list.clientHeight) list.scrollTop = li.offsetTop + li.offsetHeight - list.clientHeight; };
      const mark = () => rows.forEach((r, i) => r.li.classList.toggle('on', i === at && !!input.value.trim()));
      input.oninput = render;
      input.onkeydown = e => {
        if (e.key === 'ArrowDown') { at = Math.min(rows.length - 1, at + 1); mark(); keep(); e.preventDefault(); }
        else if (e.key === 'ArrowUp') { at = Math.max(0, at - 1); mark(); keep(); e.preventDefault(); }
        else if (e.key === 'Enter') { const r = rows[at]; if (r) { closeFind(); go(r.o.value); } e.preventDefault(); }
        else if (e.key === 'Escape') { closeFind(); name.focus(); }
      };
      render();
      if (matchMedia('(pointer:fine)').matches) input.focus();
      const cur = list.querySelector('li.cur'); if (cur) list.scrollTop = Math.max(0, cur.offsetTop - list.clientHeight / 2); // only the list scrolls, never the page
    }
    name.onclick = openFind;
    document.addEventListener('pointerdown', e => { if (find_ && !find_.contains(e.target) && e.target !== name && !name.contains(e.target)) closeFind(); }, true);

    // keyboard on a computer: [ and ] (or Page Up / Page Down) step through models, / finds one, M is the mic
    document.addEventListener('keydown', e => {
      const t = e.target; if (e.ctrlKey || e.metaKey || e.altKey || document.querySelector('dialog[open]')) return;
      if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
      if (e.key === ']' || e.key === 'PageDown') { step(1); e.preventDefault(); }
      else if (e.key === '[' || e.key === 'PageUp') { step(-1); e.preventDefault(); }
      else if (e.key === '/') { openFind(); e.preventDefault(); }
      else if (e.key === 'm' || e.key === 'M') { mic.click(); e.preventDefault(); }
    });

    /* ---------- the mic ---------- */
    const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
    const READER = [[/^(?:(?:ask|use|have|let)\s+)?(?:all three|all 3|all of them|every one|everyone|all the apis?)\b[\s,:]*(?:(?:to|and)\s+)?/i, 'all'],
      [/^(?:(?:ask|use|have|let)\s+)?(?:claude|cloud|clawed)\b[\s,:]*(?:(?:to|and)\s+)?/i, 'claude'],
      [/^(?:(?:ask|use|have|let)\s+)?(?:gemini|google)\b[\s,:]*(?:(?:to|and)\s+)?/i, 'gemini'],
      [/^(?:(?:ask|use|have|let)\s+)?(?:open ?ai|chat ?gpt|gpt)\b[\s,:]*(?:(?:to|and)\s+)?/i, 'openai']];
    const VIEWS = { front: 'front', side: 'side', rear: 'rear', back: 'rear', top: 'top', 'three quarter': 'front34', '3 4': 'front34', corner: 'front34' };
    const NAMES = { all: 'all three', claude: 'Claude', gemini: 'Gemini', openai: 'OpenAI' };
    /* what the words mean: a move between models or views here, or an edit for the readers */
    async function act(raw) {
      let t = String(raw || '').trim().replace(/[.!?]+$/, ''); const low = norm(t);
      if (!low) return say('I did not catch that. Tap the mic and try again.', [], 4000);
      if (/^(?:go (?:to the )?)?(?:next|next one|next model|next animal|forward|skip)(?: one| model| animal| please)?$/.test(low)) { step(1); return say('Next: ' + (picker().selectedOptions[0]?.textContent || ''), [], 2500); }
      if (/^(?:go back|back|previous|previous one|previous model|previous animal|last one|the one before)(?: one| model| animal| please)?$/.test(low)) { step(-1); return say('Back: ' + (picker().selectedOptions[0]?.textContent || ''), [], 2500); }
      const v = low.match(/^(?:show (?:me )?(?:the )?|go to (?:the )?|turn to (?:the )?)?(front|side|rear|back|top|three quarter|3 4|corner)(?: view| side)?$/);
      if (v) { const b = document.querySelector(`[data-v="${VIEWS[v[1]]}"]`); if (b) { b.click(); return say((v[1] === 'back' ? 'Rear' : v[1][0].toUpperCase() + v[1].slice(1)) + ' view', [], 2000); } }
      // moves the model already has: "eat", "make it roar", "play walk", "stop"
      const mv = low.match(/^(?:(?:make|have|let) (?:it|him|her|them|the \w+) |play (?:the )?|show (?:me )?(?:it |the \w+ )?|start )?(\w+?)(?:ing)?(?: animation| move)?$/);
      if (mv) { const bar = $('anims'), want = mv[1].replace(/^(stop|freeze|still)$/, 'still');
        const same = x => { const n = norm(x.textContent); return n === want || n === want + 'e' || n.replace(/e$/, '') === want || n === want.replace(/(.)\1$/, '$1'); };
        const btn = bar && !bar.hidden ? [...bar.children].filter(x => !x.disabled).find(same) : null;   // greyed moves are ones this model does not have
        if (btn) { btn.click(); return say(btn.textContent === 'Still' ? 'Stopped.' : 'Playing ' + btn.textContent + '.', [], 2500); }
        const more = $('moremoves'), opt = more && !more.disabled ? [...more.options].filter(o => o.value).find(same) : null;   // other moves (Flap, Glide, ...) sit under More moves
        if (opt) { more.value = opt.value; more.dispatchEvent(new Event('change')); return say('Playing ' + opt.textContent + '.', [], 2500); } }
      if (/^(?:show (?:me )?)?(?:the )?(?:results|copies|edits)$/.test(low)) { window.mfCorrections?.results?.(); return hide(); }
      const open = low.match(/^(?:open|show(?: me)?|go to|load|switch to|pull up|bring up|find|jump to)\s+(.+)$/);
      if (open) {
        const hits = find(open[1]);
        if (hits.length && (hits.length === 1 || find(open[1]).length < 40)) { go(hits[0].value); return say('Opened ' + hits[0].textContent + (hits.length > 1 ? '. Not that one? Tap the name above to pick.' : ''), [], 4000); }
      }
      // everything else is an edit; a reader named at the start picks who reads it
      let reader = null; for (const [re, k] of READER) { if (re.test(t)) { reader = k; t = t.replace(re, ''); break; } }
      t = t.trim(); if (!t) return say('Say what ' + NAMES[reader] + ' should change, e.g. “' + (reader === 'all' ? 'all three, ' : 'ask ' + NAMES[reader] + ' to ') + 'make the tail thinner”.', [], 6000);
      if (!window.mfCorrections?.hasModel?.()) return say('Open a model first: tap the name above, or say “open the black bear”.', [], 6000);
      say('“' + t + '”. ' + (reader ? NAMES[reader] + (reader === 'all' ? ' are' : ' is') + ' reading it' : 'Reading it') + ' and making an edited copy. Nothing is saved until you accept.');
      const ran = await window.mfCorrections.say(t, { reader });
      if (!ran) say('That could not start: the model is still loading or another edit is running. Try again in a moment.', [], 6000);
    }
    window.addEventListener('mf:edit-done', e => {
      const r = e.detail; if (!r) return hide();
      say(r.ready ? (r.total > 1 ? r.ready + ' of ' + r.total + ' edited copies are ready to compare.' : 'Edited copy ready.') + ' Look, then accept or say what else to change.' : 'Nothing was changed. The results say why.',
        [['Show results', () => { hide(); window.mfCorrections?.results?.(); }], ['Close', hide]]);
    });
    window.addEventListener('mf:show-preview', e => { const w = e.detail?.who; say('Showing ' + (w ? w + '’s' : 'the') + ' edited copy (not saved).', [['Back to results', () => { hide(); window.mfCorrections?.results?.(); }], ['Close', hide]]); });

    let live = null;
    mic.onclick = () => {
      if (live) { live.stop(); return; }
      closeFind();
      if (!Speech) { // Safari / Firefox without speech: open the edit box so the keyboard's own mic can be used
        say('This browser cannot listen here. Type, or use the mic on your keyboard, in the edit box.', [], 6000);
        window.mfCorrections?.open?.(''); return;
      }
      let finalText = '', heard = '';
      try {
        const rec = live = new Speech();
        rec.lang = document.documentElement.lang || navigator.language || 'en-US'; rec.continuous = false; rec.interimResults = true; rec.maxAlternatives = 1;
        rec.onresult = e => { if (live !== rec) return; let f = '', i = '';
          for (const r of e.results) { if (r.isFinal) f += r[0].transcript; else i += r[0].transcript; }
          finalText = f.trim(); heard = (f + ' ' + i).trim(); say('🎤 ' + (heard || 'Listening…')); };
        rec.onerror = e => { if (live !== rec) return; live = null; mic.classList.remove('on'); mic.setAttribute('aria-pressed', 'false');
          say(e.error === 'not-allowed' || e.error === 'service-not-allowed' ? 'The microphone is blocked. Allow it for this site (the lock icon by the address), then tap the mic again.' : e.error === 'no-speech' ? 'I did not hear anything. Tap the mic and speak.' : 'Listening stopped (' + e.error + '). Tap the mic to try again.', [], 7000); };
        rec.onend = () => { if (live !== rec) return; live = null; mic.classList.remove('on'); mic.setAttribute('aria-pressed', 'false');
          const t = finalText || heard; if (t) act(t); else say('I did not hear anything. Tap the mic and speak.', [], 4000); };
        rec.start(); mic.classList.add('on'); mic.setAttribute('aria-pressed', 'true');
        say('🎤 Listening… say what to change, or “next”, or “open the black bear”.');
      } catch (e) { live = null; say('The mic could not start. Type in Edit with instructions instead.', [], 6000); }
    };
    window.mfVoice = { act, find, step, go };
  });
})();
