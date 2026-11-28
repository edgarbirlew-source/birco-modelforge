/* Delete button (Edgar 2026-11-28), shared by the Models page and the Workbench.
   Delete = take the model off the lists and put it in "Deleted models" on the Archive page, where Restore brings it
   back. Nothing is erased (file, versions and looks are kept). A model linked to the game gets a clear warning;
   deleting it here never changes the game, which keeps its own copy. */
(function () {
  'use strict';
  var removed = {};
  var GAME_TEXT = /Cross Country Chaos|game slot|in the game|Recon Games|car-game PR/i;
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function css() {
    if (document.getElementById('mf-rm-css')) return;
    var st = document.createElement('style'); st.id = 'mf-rm-css';
    st.textContent = '.mf-rm-mini{float:right;margin:-2px 0 0 6px;min-height:34px;padding:4px 10px!important;font-size:13px!important;border-color:var(--bad,#c42b2b)!important;color:var(--bad,#c42b2b)!important;background:transparent!important}' +
      '.mf-rm-btn{border-color:var(--bad,#c42b2b)!important;color:var(--bad,#c42b2b)!important;background:transparent!important;min-height:40px}' +
      '.mf-rm-back{position:fixed;inset:0;z-index:9999;background:rgba(5,10,18,.55);display:flex;align-items:flex-end;justify-content:center;padding:0 0 env(safe-area-inset-bottom,0)}' +
      '@media (min-width:640px){.mf-rm-back{align-items:center}}' +
      '.mf-rm{width:min(480px,100%);background:var(--panel,#fff);color:var(--ink,#0f1d2e);border:1px solid var(--line,#d3dae4);border-radius:10px 10px 0 0;padding:18px 16px 16px;box-shadow:0 -6px 30px rgba(0,0,0,.25);font:15px/1.5 "IBM Plex Sans",system-ui,sans-serif}' +
      '@media (min-width:640px){.mf-rm{border-radius:10px}}' +
      '.mf-rm h3{margin:0 0 6px;font-size:18px}.mf-rm p{margin:0 0 10px}' +
      '.mf-rm .mf-rm-game{border:2px solid var(--warn,#a15c00);border-radius:6px;padding:10px;margin:0 0 12px}' +
      '.mf-rm .mf-rm-game b{color:var(--warn,#a15c00)}' +
      '.mf-rm .mf-rm-row{display:flex;gap:8px;justify-content:flex-end;flex-wrap:wrap}' +
      '.mf-rm .mf-rm-row button{min-height:44px;min-width:110px;font:inherit;font-weight:600;border-radius:6px;padding:8px 14px;cursor:pointer;border:1px solid var(--line,#d3dae4);background:var(--bg,#e9edf2);color:var(--ink,#0f1d2e)}' +
      '.mf-rm .mf-rm-row button.mf-rm-go{background:var(--bad,#c42b2b);border-color:var(--bad,#c42b2b);color:#fff}' +
      '.mf-rm .mf-rm-err{color:var(--bad,#c42b2b);font-size:14px;min-height:1em;margin:0 0 8px}';
    document.head.appendChild(st);
  }
  function post(path, body) {
    return fetch(path, { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json', 'X-MF': '1' }, body: JSON.stringify(body) })
      .then(function (r) { return r.json().catch(function () { return {}; }).then(function (j) { if (r.status === 401) { location.href = '/login'; } if (!r.ok) throw new Error(j.error || ('HTTP ' + r.status)); return j; }); });
  }
  var api = {
    load: function () {
      return fetch('/api/removed', { credentials: 'same-origin', cache: 'no-cache' })
        .then(function (r) { return r.ok ? r.json() : { removed: {} }; })
        .then(function (d) { removed = d.removed || {}; return removed; })
        .catch(function () { return removed; });
    },
    has: function (key) { return Object.prototype.hasOwnProperty.call(removed, key); },
    list: function () { return removed; },
    /* where the model stands in the game: "game" in library.json says it outright; otherwise its notes name a game slot */
    gameNote: function (m) {
      if (!m) return '';
      if (m.game) return String(m.game);
      var t = [m.summary, m.source].filter(Boolean).join(' ');
      return GAME_TEXT.test(t) ? 'Its notes say it has a slot or a copy in the game.' : '';
    },
    /* opens the confirm sheet; resolves true once the server has it in Deleted models */
    ask: function (o) {
      css();
      return new Promise(function (done) {
        var back = document.createElement('div'); back.className = 'mf-rm-back'; back.setAttribute('role', 'dialog'); back.setAttribute('aria-modal', 'true'); back.setAttribute('aria-labelledby', 'mf-rm-h');
        back.innerHTML = '<div class="mf-rm"><h3 id="mf-rm-h">Delete “' + esc(o.title) + '”?</h3>' +
          '<p>It comes off the Models list and the Workbench, and goes to <b>Deleted models</b> on the Archive page. You can restore it there at any time. Nothing is erased: the file, its versions and its looks are kept.</p>' +
          (o.game ? '<div class="mf-rm-game"><b>This model is linked to the game.</b> ' + esc(o.game) + ' Deleting it here does <b>not</b> take it out of the game: the game keeps its own copy and nothing in the game changes.</div>' : '') +
          '<p class="mf-rm-err" role="alert"></p><div class="mf-rm-row"><button type="button" class="mf-rm-no">Keep it</button><button type="button" class="mf-rm-go">Delete</button></div></div>';
        document.body.appendChild(back);
        var go = back.querySelector('.mf-rm-go'), no = back.querySelector('.mf-rm-no'), err = back.querySelector('.mf-rm-err');
        function close(v) { document.removeEventListener('keydown', key); back.remove(); done(v); }
        function key(e) { if (e.key === 'Escape') close(false); }
        document.addEventListener('keydown', key);
        back.addEventListener('click', function (e) { if (e.target === back) close(false); });
        no.onclick = function () { close(false); };
        go.onclick = function () {
          go.disabled = no.disabled = true; go.textContent = 'Deleting…'; err.textContent = '';
          post('/api/removed/delete', { key: o.key, title: o.title, from: o.from || 'library', game: o.game || '' })
            .then(function (j) { removed[o.key] = j.entry || { title: o.title }; close(true); })
            .catch(function (e) { err.textContent = 'Not deleted: ' + e.message; go.disabled = no.disabled = false; go.textContent = 'Delete'; });
        };
        no.focus();
      });
    },
    restore: function (key) { return post('/api/removed/restore', { key: key }).then(function () { delete removed[key]; return true; }); },
    button: function (label) { css(); var b = document.createElement('button'); b.type = 'button'; b.className = 'mf-rm-btn'; b.textContent = label || 'Delete'; return b; }
  };
  window.mfRemove = api;
  if (document.head) css(); else document.addEventListener('DOMContentLoaded', css); // the red Delete look is ready before the first list draws
})();
