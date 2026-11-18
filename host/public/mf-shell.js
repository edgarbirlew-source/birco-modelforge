// ModelForge hosted app: the BIRCO standard shell (BIRCO-DESIGN-SPEC-v1).
// Header: wordmark left (MODEL silver, FORGE blue), gear (Settings) and initials avatar right.
// Phone (390px and below): bottom tab bar, 62px plus safe-area. Wider: left rail.
// Uses the shared kit's class names (aside, .nav, .active) so pmx-kit.css can style it unchanged once it is
// copied in (MF-D3). Colors come from CSS variables with the spec values as fallbacks.
(function () {
  if (window.__mfShell) return; window.__mfShell = true;
  var TABS = [
    { href: '/workbench/', label: 'Workbench', icon: '▦' },
    { href: '/workbench/gt40.html', label: 'GT40', icon: '◈' },
    { href: '/generator/', label: 'Generator', icon: '✦' },
    { href: '/uploads/', label: 'Uploads', icon: '⇧' },
    { href: '/status/', label: 'Status', icon: '✓' }
  ];
  // Same order and words as the spec. Sections ModelForge does not have yet show "Coming soon".
  var SETTINGS = ['Company profile', 'Team & roles', 'Connections', 'Subscription', 'Privacy, terms & legal',
    'Help & support', 'About ModelForge', 'Data & export'];
  var CSS = [
    ':root{--wm-silver:#C0C6CC;--wm-blue:#007BFF;--wm-top:#0F2437;--mf-shell-h:56px;--mf-tab-h:62px;--mf-rail-w:84px}',
    '@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--wm-top:#C0C6CC}}',
    ':root[data-theme="dark"]{--wm-top:#C0C6CC}',
    'body.mf-shelled{padding-left:var(--mf-rail-w)}',
    '.mf-shell-head{position:sticky;top:0;z-index:60;display:flex;align-items:center;justify-content:space-between;gap:12px;',
    'height:var(--mf-shell-h);padding:0 max(14px,env(safe-area-inset-right,0px)) 0 max(14px,env(safe-area-inset-left,0px));',
    'background:var(--wm-top);color:#fff;box-sizing:border-box}',
    '.mf-wordmark{font:800 20px/1 Montserrat,system-ui,sans-serif;letter-spacing:.04em;text-decoration:none;color:var(--wm-silver)}',
    '.mf-wordmark b{color:var(--wm-blue);font-weight:800}',
    ':root[data-theme="dark"] .mf-wordmark{color:#0F2437}',
    '@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .mf-wordmark{color:#0F2437}}',
    '.mf-head-r{display:flex;align-items:center;gap:10px}',
    '.mf-back{color:var(--wm-silver);font:600 13px system-ui,sans-serif;text-decoration:underline;white-space:nowrap}',
    '.mf-gear,.mf-avatar{width:36px;height:36px;border-radius:50%;border:1px solid var(--wm-silver);background:transparent;',
    'color:var(--wm-silver);display:inline-flex;align-items:center;justify-content:center;font:700 14px Montserrat,system-ui,sans-serif;cursor:pointer;padding:0}',
    '.mf-avatar{background:var(--wm-blue);border-color:var(--wm-blue);color:#fff}',
    'aside.mf-rail{position:fixed;z-index:55;left:0;top:var(--mf-shell-h);bottom:0;width:var(--mf-rail-w);background:var(--wm-top);box-sizing:border-box;padding:8px 0}',
    'aside.mf-rail .nav{display:flex;flex-direction:column;gap:4px;margin:0;padding:0}',
    'aside.mf-rail .nav a{display:flex;flex-direction:column;align-items:center;gap:2px;padding:8px 4px;color:var(--wm-silver);',
    'text-decoration:none;font:600 11px system-ui,sans-serif;border-radius:10px;margin:0 6px}',
    'aside.mf-rail .nav a .i{font-size:18px;line-height:1}',
    'aside.mf-rail .nav a.active{color:#fff;background:var(--wm-blue)}',
    '@media (max-width:390px){body.mf-shelled{padding-left:0;padding-bottom:calc(var(--mf-tab-h) + env(safe-area-inset-bottom,0px))}',
    'aside.mf-rail{top:auto;bottom:0;right:0;width:auto;height:calc(var(--mf-tab-h) + env(safe-area-inset-bottom,0px));padding:0 0 env(safe-area-inset-bottom,0px)}',
    'aside.mf-rail .nav{flex-direction:row;height:var(--mf-tab-h);gap:0}',
    'aside.mf-rail .nav a{flex:1;justify-content:center;margin:0;border-radius:0}',
    'aside.mf-rail .nav a.active{background:transparent;color:var(--wm-blue)}}',
    '.mf-sheet{position:fixed;inset:0;z-index:80;background:rgba(0,0,0,.45);display:flex;justify-content:flex-end}',
    '.mf-sheet[hidden]{display:none}',
    '.mf-sheet-in{width:min(380px,100%);height:100%;overflow:auto;background:#fff;color:#0F2437;box-sizing:border-box;',
    'padding:16px max(16px,env(safe-area-inset-right,0px)) calc(16px + env(safe-area-inset-bottom,0px)) 16px;font:15px/1.4 system-ui,sans-serif}',
    '.mf-sheet h2{font:800 18px Montserrat,system-ui,sans-serif;margin:4px 0 12px}',
    '.mf-sheet ul{list-style:none;margin:0;padding:0}',
    '.mf-sheet li{display:flex;justify-content:space-between;gap:8px;padding:12px 2px;border-bottom:1px solid #C0C6CC}',
    '.mf-sheet li small{color:#5f6268}',
    '.mf-sheet .mf-close{float:right;border:1px solid #C0C6CC;background:transparent;border-radius:8px;padding:6px 10px;cursor:pointer}',
    '.mf-version{margin-top:16px;color:#5f6268;font-size:12px}'
  ].join('');

  function el(tag, attrs, kids) {
    var n = document.createElement(tag);
    for (var k in attrs || {}) { if (k === 'text') n.textContent = attrs[k]; else n.setAttribute(k, attrs[k]); }
    (kids || []).forEach(function (c) { n.appendChild(c); });
    return n;
  }
  function activeHref(path) {
    var best = null;
    TABS.forEach(function (t) {
      var hit = t.href.slice(-1) === '/' ? (path === t.href || path === t.href + 'index.html') : path === t.href;
      if (hit) best = t.href;
    });
    if (!best) TABS.forEach(function (t) { if (!best && t.href.slice(-1) === '/' && path.indexOf(t.href) === 0 && path !== '/workbench/gt40.html') best = t.href; });
    return best;
  }
  // BIRCO-APPLINK-HUB v1: opened from PontiMax Assistant IQ (?from=pmiq) -> small text link back to the hub.
  var HUB = 'https://pm-assistant-iq-production.up.railway.app', HUBS = [HUB, 'https://app.pontimaxassistant.com'];
  function fromHub(search, stored) { return /(?:^|[?&])from=pmiq(?:&|$)/.test(search || '') || stored === '1'; }
  function hubUrl(ref) { var m = /^(https:\/\/[^\/?#]+)(?:[\/?#]|$)/.exec(ref || ''); return (m && HUBS.indexOf(m[1].toLowerCase()) >= 0 ? m[1].toLowerCase() : HUB) + '/'; }
  function version() {
    var m = document.querySelector('meta[name="mf-version"]');
    return 'ModelForge ' + (m && m.content ? m.content : 'web');
  }
  function build() {
    if (document.querySelector('.mf-shell-head')) return;
    document.head.appendChild(el('style', { id: 'mf-shell-css', text: CSS }));
    // The old per-page top nav is replaced by the standard shell.
    var old = document.querySelector('body > nav'); if (old) old.hidden = true;

    var wm = el('a', { class: 'mf-wordmark', href: '/workbench/', 'aria-label': 'ModelForge home' });
    wm.appendChild(document.createTextNode('MODEL')); wm.appendChild(el('b', { text: 'FORGE' }));
    var gear = el('button', { type: 'button', class: 'mf-gear', title: 'Settings', 'aria-label': 'Settings', text: '⚙' });
    var initials = '';
    try { initials = (localStorage.getItem('mf_initials') || '').replace(/[^A-Za-z]/g, '').slice(0, 2).toUpperCase(); } catch (e) {}
    var avatar = el('span', { class: 'mf-avatar', role: 'img', 'aria-label': 'Account', text: initials || 'MF' });
    var right = [gear, avatar], stored = null;
    try { if (/(?:^|[?&])from=pmiq(?:&|$)/.test(location.search)) sessionStorage.setItem('mf_from_pmiq', '1'); stored = sessionStorage.getItem('mf_from_pmiq'); } catch (e) {}
    if (fromHub(location.search, stored)) right.unshift(el('a', { class: 'mf-back', href: hubUrl(document.referrer), text: 'Back to PontiMax Assistant IQ' }));
    var head = el('header', { class: 'mf-shell-head' }, [wm, el('div', { class: 'mf-head-r' }, right)]);

    var nav = el('nav', { class: 'nav', 'aria-label': 'ModelForge' });
    var act = activeHref(location.pathname);
    TABS.forEach(function (t) {
      var a = el('a', { href: t.href }, [el('span', { class: 'i', 'aria-hidden': 'true', text: t.icon }), el('span', { text: t.label })]);
      if (t.href === act) { a.className = 'active'; a.setAttribute('aria-current', 'page'); }
      nav.appendChild(a);
    });
    var rail = el('aside', { class: 'mf-rail' }, [nav]);

    var list = el('ul', {});
    SETTINGS.forEach(function (s) { list.appendChild(el('li', {}, [el('span', { text: s }), el('small', { text: 'Coming soon' })])); });
    var close = el('button', { type: 'button', class: 'mf-close', text: 'Close' });
    var sheet = el('div', { class: 'mf-sheet', hidden: '', role: 'dialog', 'aria-label': 'Settings' },
      [el('div', { class: 'mf-sheet-in' }, [close, el('h2', { text: 'Settings' }), list, el('div', { class: 'mf-version', text: version() })])]);
    gear.onclick = function () { sheet.hidden = false; };
    close.onclick = function () { sheet.hidden = true; };
    sheet.addEventListener('click', function (e) { if (e.target === sheet) sheet.hidden = true; });

    document.body.insertBefore(head, document.body.firstChild);
    document.body.appendChild(rail);
    document.body.appendChild(sheet);
    document.body.classList.add('mf-shelled');
  }
  window.__mfShellModel = { TABS: TABS, SETTINGS: SETTINGS, activeHref: activeHref, fromHub: fromHub, hubUrl: hubUrl };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', build); else build();
})();
