// Model switcher (Edgar 2026-11-29: "I need a next button, a drop-down where I can select a lion or a tiger or a zebra or a
// Mustang or a Lamborghini, or a search bar... it has to be more efficient"). One bar above the 3D view:
//   [‹ Previous]  [ Current model ▾  3 of 8 · Animals ]  [Next ›]
// Tapping the name opens a list with a search box, category buttons and the last models opened (Recent), so any
// model is one tap (or a few letters) away without leaving the page or scrolling. Previous and Next step through the
// same category (animal to animal, car to car). Keys on a computer: [ and ] (or , and .) step, / opens search.
// No libraries. Each page passes its own list: items() -> [{ v, title, group, thumb, sub }], current() -> v, pick(v).
(function () {
  if (window.mfSwitcher) return;
  var RECENT_KEY = 'mf.recent.v1', RECENT_MAX = 8;
  var CSS = [
    '.mfsw-bar{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:6px;align-items:stretch;margin:0 0 8px}',
    '.mfsw-bar button{font:inherit;min-height:44px;border-radius:6px;border:1px solid var(--mf-line,#d3dae4);background:var(--mf-surface,#fff);color:var(--mf-ink,#0f1d2e);cursor:pointer;padding:4px 12px}',
    '.mfsw-bar .mfsw-step{font-weight:600;white-space:nowrap}',
    '.mfsw-bar.mfsw-stick{position:sticky;top:calc(var(--mf-shell-h,56px) + 4px);z-index:20;background:var(--mf-surface,#fff);padding:4px 0;margin-top:-4px}',
    'body.dressing .mfsw-bar.mfsw-stick{position:static}',
    '.mfsw-bar .mfsw-step[disabled]{opacity:.4;cursor:default}',
    '.mfsw-cur{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;text-align:left;gap:6px;border-color:var(--mf-accent,#e8590c)!important}',
    '.mfsw-cur b{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:15px;line-height:1.2}',
    '.mfsw-cur small{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;color:var(--mf-muted,#566579);font-size:12px;line-height:1.2}',
    '.mfsw-cur i{font-style:normal;color:var(--mf-accent,#e8590c);font-size:13px}',
    '@media (max-width:420px){.mfsw-bar .mfsw-step span{display:none}.mfsw-bar .mfsw-step{padding:4px 10px;font-size:20px;line-height:1}}',
    '.mfsw-sheet{position:fixed;inset:0;z-index:1200;background:rgba(0,0,0,.45);display:flex;justify-content:flex-end}',
    '.mfsw-sheet[hidden]{display:none}',
    '.mfsw-in{width:min(420px,100%);height:100%;display:flex;flex-direction:column;background:var(--mf-surface,#fff);color:var(--mf-ink,#0f1d2e);box-sizing:border-box;',
    'padding:max(12px,env(safe-area-inset-top,0px)) max(12px,env(safe-area-inset-right,0px)) 0 12px;font:15px/1.4 "IBM Plex Sans",system-ui,sans-serif}',
    '@media (max-width:600px){.mfsw-sheet{align-items:flex-end}.mfsw-in{width:100%;height:88dvh;border-radius:12px 12px 0 0;padding-left:max(12px,env(safe-area-inset-left,0px))}}',
    '.mfsw-top{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:8px;align-items:center}',
    '.mfsw-top input{width:100%;box-sizing:border-box;font:inherit;font-size:16px;min-height:44px;padding:8px 10px;border-radius:6px;border:1px solid var(--mf-line,#d3dae4);background:var(--mf-bg,#e9edf2);color:inherit}',
    '.mfsw-top button,.mfsw-cats button{font:inherit;min-height:44px;border-radius:6px;border:1px solid var(--mf-line,#d3dae4);background:var(--mf-bg,#e9edf2);color:inherit;cursor:pointer;padding:6px 12px}',
    '.mfsw-cats{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}',
    '.mfsw-cats button{min-height:38px;padding:4px 10px;font-size:13px}',
    '.mfsw-cats button.on{background:var(--mf-accent,#e8590c);border-color:var(--mf-accent,#e8590c);color:#fff}',
    '.mfsw-list{flex:1;overflow:auto;overscroll-behavior:contain;padding-bottom:calc(16px + env(safe-area-inset-bottom,0px));margin:0 -4px}',
    '.mfsw-h{font:600 13px "IBM Plex Sans",system-ui,sans-serif;text-transform:uppercase;letter-spacing:.04em;color:var(--mf-muted,#566579);margin:10px 4px 4px}',
    '.mfsw-row{display:grid;grid-template-columns:48px minmax(0,1fr);gap:10px;align-items:center;width:100%;text-align:left;font:inherit;color:inherit;background:transparent;border:0;border-radius:6px;padding:5px 4px;cursor:pointer;min-height:56px}',
    '.mfsw-row:hover,.mfsw-row:focus-visible{background:var(--mf-bg,#e9edf2)}',
    '.mfsw-row.on{background:var(--mf-bg,#e9edf2);box-shadow:inset 3px 0 0 var(--mf-accent,#e8590c)}',
    '.mfsw-row img,.mfsw-row .ph{width:48px;height:48px;border-radius:6px;object-fit:cover;background:var(--mf-bg,#e9edf2);display:grid;place-items:center;font-size:11px;color:var(--mf-muted,#566579)}',
    '.mfsw-row b{display:block;line-height:1.2;font-weight:600}.mfsw-row small{display:block;color:var(--mf-muted,#566579);font-size:12px;line-height:1.25}',
    '.mfsw-none{color:var(--mf-muted,#566579);padding:12px 4px}',
    '.mfsw-extra{display:block;margin:6px 4px 0;font-size:14px;font-weight:600;color:var(--mf-accent,#e8590c)}'
  ].join('');

  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function readRecent() { try { var a = JSON.parse(localStorage.getItem(RECENT_KEY) || '[]'); return Array.isArray(a) ? a.filter(function (x) { return typeof x === 'string'; }) : []; } catch (e) { return []; } }
  function pushRecent(v) { if (!v) return; var a = readRecent().filter(function (x) { return x !== v; }); a.unshift(v); try { localStorage.setItem(RECENT_KEY, JSON.stringify(a.slice(0, RECENT_MAX))); } catch (e) {} }
  function sget(k) { try { return sessionStorage.getItem('mf.sw.' + k) || ''; } catch (e) { return ''; } }
  function sset(k, v) { try { sessionStorage.setItem('mf.sw.' + k, v); } catch (e) {} }
  // every word must appear in the name, category or note: "red lambo", "t rex", "mustang"
  function matches(it, q) {
    var hay = (it.title + ' ' + (it.group || '') + ' ' + (it.sub || '') + ' ' + it.v).toLowerCase().replace(/[-_]/g, ' ');
    return q.toLowerCase().replace(/[-_]/g, ' ').split(/\s+/).filter(Boolean).every(function (w) { return hay.indexOf(w) >= 0; });
  }
  // Previous/Next: the neighbours in the same category, wrapping round; a category with one model steps through all.
  function neighbour(items, cur, dir, across) {
    var at = -1; for (var i = 0; i < items.length; i++) if (items[i].v === cur) { at = i; break; }
    if (at < 0) return items[0] || null;
    var same = items.filter(function (x) { return x.group === items[at].group; });
    var pool = !across && same.length > 1 ? same : items; if (pool.length < 2) return null;
    var j = pool.indexOf(items[at]); return pool[(j + dir + pool.length) % pool.length];
  }

  window.mfSwitcher = function (o) {
    if (!document.getElementById('mfsw-css')) { var st = document.createElement('style'); st.id = 'mfsw-css'; st.textContent = CSS; document.head.appendChild(st); }
    var noun = o.noun || 'model';
    var bar = document.createElement('div'); bar.className = 'mfsw-bar'; bar.setAttribute('role', 'group'); bar.setAttribute('aria-label', 'Switch ' + noun);
    bar.innerHTML = '<button type="button" class="mfsw-step" data-d="-1" title="Previous ' + noun + ' (key [ )" aria-label="Previous ' + noun + '">‹<span> Previous</span></button>' +
      '<button type="button" class="mfsw-cur" aria-haspopup="dialog" title="Pick or search any ' + noun + ' (key / )"><span><b>Loading…</b><small></small></span><i>▾ All</i></button>' +
      '<button type="button" class="mfsw-step" data-d="1" title="Next ' + noun + ' (key ] )" aria-label="Next ' + noun + '"><span>Next </span>›</button>';
    if (o.sticky) bar.classList.add('mfsw-stick');
    o.mount.parentNode.insertBefore(bar, o.mount);
    var sheet = document.createElement('div'); sheet.className = 'mfsw-sheet'; sheet.hidden = true; sheet.setAttribute('role', 'dialog'); sheet.setAttribute('aria-label', 'Pick a ' + noun);
    sheet.innerHTML = '<div class="mfsw-in"><div class="mfsw-top"><input type="search" placeholder="Search: lion, zebra, Mustang, Lamborghini…" aria-label="Search ' + noun + 's" autocomplete="off" enterkeyhint="go"><button type="button" class="mfsw-x">Close</button></div>' +
      '<div class="mfsw-cats" role="group" aria-label="Category"></div><div class="mfsw-list"></div></div>';
    document.body.appendChild(sheet);
    var q = sheet.querySelector('input'), cats = sheet.querySelector('.mfsw-cats'), list = sheet.querySelector('.mfsw-list');
    var group = sget(o.key + '.group'); q.value = sget(o.key + '.q');
    var lastCur = null;

    function rowHtml(it, cur) {
      var th = it.thumb ? '<img alt="" loading="lazy" decoding="async" src="' + esc(it.thumb) + '">' : '<span class="ph">3D</span>';
      return '<button type="button" class="mfsw-row' + (it.v === cur ? ' on' : '') + '" data-v="' + esc(it.v) + '"' + (it.v === cur ? ' aria-current="true"' : '') + '>' + th + '<span><b>' + esc(it.title) + '</b><small>' + esc(it.sub || it.group || '') + '</small></span></button>';
    }
    function renderSheet() {
      var items = o.items(), cur = o.current(), groups = [];
      items.forEach(function (x) { if (groups.indexOf(x.group) < 0) groups.push(x.group); });
      if (group && groups.indexOf(group) < 0) group = '';
      cats.innerHTML = '<button type="button" data-g=""' + (group ? '' : ' class="on"') + '>All <small>' + items.length + '</small></button>' + groups.map(function (g) {
        var n = items.filter(function (x) { return x.group === g; }).length;
        return '<button type="button" data-g="' + esc(g) + '"' + (g === group ? ' class="on"' : '') + '>' + esc(g) + ' <small>' + n + '</small></button>'; }).join('');
      var text = q.value.trim(), shown = items.filter(function (x) { return (!group || x.group === group) && (!text || matches(x, text)); });
      var html = '';
      if (!text && !group) {
        var recent = readRecent().map(function (v) { return items.find(function (x) { return x.v === v; }); }).filter(Boolean);
        if (recent.length) html += '<div class="mfsw-h">Recent</div>' + recent.map(function (x) { return rowHtml(x, cur); }).join('');
      }
      var last = null;
      shown.forEach(function (x) { if (x.group !== last) { html += '<div class="mfsw-h">' + esc(x.group) + '</div>'; last = x.group; } html += rowHtml(x, cur); });
      if (!shown.length) html += '<p class="mfsw-none">No ' + noun + ' matches “' + esc(text) + '”. Try fewer letters, or pick All.</p>';
      if (o.extra) html += o.extra(group);
      list.innerHTML = html;
    }
    function open() {
      renderSheet(); sheet.hidden = false;
      var on = list.querySelector('.mfsw-row.on:not(:first-of-type)') || list.querySelector('.mfsw-row.on'); if (on && !q.value) on.scrollIntoView({ block: 'center' });
      if (matchMedia('(pointer:fine)').matches) q.focus(); // phones: no keyboard until he taps the search box
    }
    function close() { sheet.hidden = true; }
    function go(v) { if (!v) return; close(); if (v !== o.current()) o.pick(v); }
    function step(d) { var n = neighbour(o.items(), o.current(), d, o.across); if (n) go(n.v); }
    function refresh() {
      var items = o.items(), cur = o.current(), it = items.find(function (x) { return x.v === cur; });
      if (cur && cur !== lastCur) { pushRecent(cur); lastCur = cur; }
      var same = it ? items.filter(function (x) { return x.group === it.group; }) : [];
      bar.querySelector('b').textContent = it ? it.title : (items.length ? 'Pick a ' + noun : 'Loading…');
      bar.querySelector('small').textContent = it ? (same.indexOf(it) + 1) + ' of ' + same.length + ' · ' + it.group : (items.length ? items.length + ' to choose from' : '');
      var can = items.length > 1;
      bar.querySelectorAll('.mfsw-step').forEach(function (b) { b.disabled = !can; });
      if (!sheet.hidden) renderSheet();
    }
    bar.addEventListener('click', function (e) {
      var s = e.target.closest('.mfsw-step'); if (s) { step(+s.dataset.d); return; }
      if (e.target.closest('.mfsw-cur')) open();
    });
    sheet.addEventListener('click', function (e) {
      if (e.target === sheet || e.target.closest('.mfsw-x')) { close(); return; }
      var g = e.target.closest('[data-g]'); if (g) { group = g.dataset.g; sset(o.key + '.group', group); renderSheet(); return; }
      var r = e.target.closest('[data-v]'); if (r) go(r.dataset.v);
    });
    var qt = null; q.addEventListener('input', function () { clearTimeout(qt); qt = setTimeout(function () { sset(o.key + '.q', q.value); renderSheet(); }, 80); });
    q.addEventListener('keydown', function (e) { if (e.key === 'Enter') { var first = q.value.trim() && list.querySelector('.mfsw-row'); if (first) go(first.dataset.v); } });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && !sheet.hidden) { close(); return; }
      var t = e.target, typing = t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName));
      if (typing || e.ctrlKey || e.metaKey || e.altKey || !sheet.hidden && e.key !== '/') return;
      if (e.key === '[' || e.key === ',') { e.preventDefault(); step(-1); }
      else if (e.key === ']' || e.key === '.') { e.preventDefault(); step(1); }
      else if (e.key === '/') { e.preventDefault(); open(); }
    });
    refresh();
    return { refresh: refresh, open: open, close: close, step: step, bar: bar, sheet: sheet };
  };
  window.mfSwitcher.neighbour = neighbour; window.mfSwitcher.matches = matches; window.mfSwitcher.readRecent = readRecent; window.mfSwitcher.pushRecent = pushRecent;
})();
