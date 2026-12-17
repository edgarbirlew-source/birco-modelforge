// ModelForge hosted app: the BIRCO standard shell (BIRCO-DESIGN-SPEC-v1.1, PontiMax IQ is the standard).
// Header: wordmark left (MODEL silver, FORGE blue), gear (Settings) and initials avatar right.
// Phone (850px and below): bottom tab bar, 62px plus safe-area, active tab orange. Wider: left rail.
// v1.1 type: headings Barlow Condensed 600, body IBM Plex Sans, wordmark only Montserrat 800.
// v1.1 colors: accent PontiMax orange (light #e8590c, dark #ff7a2e); blue and silver are for the wordmark only.
// Uses the shared kit's class names (aside, .nav, .active) so pmx-kit.css can style it unchanged once it is
// copied in (MF-D3). Colors come from CSS variables with the spec values as fallbacks.
(function () {
  if (window.__mfShell) return; window.__mfShell = true;
  // No Animals tab (Edgar 2026-11-29: it repeated the Models list). The Animal library opens from Models > Animals and
  // creatures, and from the switcher; its page counts as Models in the bar.
  var TABS = [
    { href: '/models/', label: 'Models', icon: '◆' },
    { href: '/workbench/', label: 'Workbench', icon: '▦' },
    { href: '/uploads/', label: 'Uploads', icon: '⇧' },
    { href: '/capture/', label: 'Capture', icon: '◎' },
    { href: '/sounds/', label: 'Sounds', icon: '♪' },
    { href: '/status/', label: 'Status', icon: '✓' }
  ];
  // Same order and words as the spec. Sections ModelForge does not have yet show "Coming soon".
  var SETTINGS = ['Company profile', 'Team & roles', 'Connections', 'Subscription', 'Privacy, terms & legal',
    'Help & support', 'About ModelForge', 'Data & export'];
  // MF-HUB2: sections that exist link to their page; the rest show "Coming soon".
  var SETTINGS_LINKS = { 'Connections': '/settings/connections/', 'Help & support': '/settings/help/', 'About ModelForge': '/settings/#about' }; // MF-D2, MF-D2b
  var PHONE_MAX = 850;
  var ACCENT = { light: '#e8590c', dark: '#ff7a2e', onLight: '#ffffff', onDark: '#1a0d04' };
  var HEADING_FONT = '"Barlow Condensed",system-ui,sans-serif';
  var FONTS_HREF = 'https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600&family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@400;600&family=Montserrat:wght@700;800&display=swap';
  var CSS = [
    ':root{--wm-silver:#C0C6CC;--wm-blue:#007BFF;--wm-top:#0F2437;--mf-bg:#e9edf2;--mf-surface:#ffffff;--mf-surface-2:#f3f5f8;--mf-line:#d3dae4;--mf-ink:#0f1d2e;--mf-muted:#566579;--mf-rail:#0f2238;--mf-rail-ink:#dfe7f1;--mf-rail-muted:#8ea1b8;--mf-rail-active:#1b3654;--mf-shell-h:56px;--mf-tab-h:62px;--mf-rail-w:84px;--mf-accent:' + ACCENT.light + ';--mf-on-accent:' + ACCENT.onLight + ';--mf-radius:6px}',
    '@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--wm-top:#C0C6CC;--mf-bg:#0a131e;--mf-surface:#111d2b;--mf-surface-2:#172638;--mf-line:#253850;--mf-ink:#e3eaf3;--mf-muted:#93a3b8;--mf-rail:#070f19;--mf-rail-muted:#7f93ab;--mf-rail-active:#16283d;--mf-accent:' + ACCENT.dark + ';--mf-on-accent:' + ACCENT.onDark + '}}',
    ':root[data-theme="dark"]{--wm-top:#C0C6CC;--mf-bg:#0a131e;--mf-surface:#111d2b;--mf-surface-2:#172638;--mf-line:#253850;--mf-ink:#e3eaf3;--mf-muted:#93a3b8;--mf-rail:#070f19;--mf-rail-muted:#7f93ab;--mf-rail-active:#16283d;--mf-accent:' + ACCENT.dark + ';--mf-on-accent:' + ACCENT.onDark + '}',
    'h1,h2,h3{font-family:' + HEADING_FONT + ';font-weight:600}',
    'body.mf-shelled{padding-left:var(--mf-rail-w)}',
    '.mf-shell-head{position:sticky;top:0;z-index:60;display:flex;align-items:center;justify-content:space-between;gap:12px;',
    'height:var(--mf-shell-h);padding:0 max(14px,env(safe-area-inset-right,0px)) 0 max(14px,env(safe-area-inset-left,0px));',
    'background:var(--mf-surface);color:var(--mf-ink);border-bottom:1px solid var(--mf-line);box-sizing:border-box}',
    '.mf-wordmark{display:inline-flex;align-items:center;gap:8px;font:800 20px/1 Montserrat,system-ui,sans-serif;letter-spacing:.04em;text-decoration:none;color:var(--wm-top)}',
    '.mf-logo{width:32px;height:32px;border-radius:7px;display:block;flex:none}',
    '.mf-wordmark b{color:var(--wm-blue);font-weight:800}',
    '.mf-head-r{display:flex;align-items:center;gap:10px}',
    '.mf-back{color:var(--mf-muted);font:600 13px "IBM Plex Sans",system-ui,sans-serif;text-decoration:underline;white-space:nowrap}',
    '.mf-gear,.mf-avatar{width:36px;height:36px;border-radius:50%;border:1px solid var(--mf-line);background:transparent;',
    'color:var(--mf-muted);display:inline-flex;align-items:center;justify-content:center;font:700 14px Montserrat,system-ui,sans-serif;cursor:pointer;padding:0}',
    '.mf-avatar{background:var(--mf-accent);border-color:var(--mf-accent);color:var(--mf-on-accent)}',
    'aside.mf-rail{position:fixed;z-index:55;left:0;top:var(--mf-shell-h);bottom:0;width:var(--mf-rail-w);background:var(--mf-rail);box-sizing:border-box;padding:8px 0}',
    'aside.mf-rail .nav{display:flex;flex-direction:column;gap:4px;margin:0;padding:0}',
    'aside.mf-rail .nav a{display:flex;flex-direction:column;align-items:center;gap:2px;padding:8px 4px;color:var(--mf-rail-muted);position:relative;',
    'text-decoration:none;font:600 11px "IBM Plex Sans",system-ui,sans-serif;border-radius:var(--mf-radius);margin:0 6px}',
    'aside.mf-rail .nav a .i{font-size:18px;line-height:1}',
    'aside.mf-rail .nav a.active{color:var(--mf-rail-ink);background:var(--mf-rail-active)}',
    'aside.mf-rail .nav a.active::before{content:"";position:absolute;left:-6px;top:8px;bottom:8px;width:3px;background:var(--mf-accent);border-radius:2px}',
    '@media (max-width:' + PHONE_MAX + 'px){body.mf-shelled{padding-left:0;padding-bottom:calc(var(--mf-tab-h) + env(safe-area-inset-bottom,0px))}',
    'aside.mf-rail{top:auto;bottom:0;right:0;width:auto;height:calc(var(--mf-tab-h) + env(safe-area-inset-bottom,0px));padding:0 0 env(safe-area-inset-bottom,0px);border-top:1px solid var(--mf-rail-active)}',
    'aside.mf-rail .nav{flex-direction:row;height:var(--mf-tab-h);gap:0}',
    'aside.mf-rail .nav a{flex:1;justify-content:center;margin:0;border-radius:0}',
    'aside.mf-rail .nav a.active{background:transparent;color:var(--mf-rail-ink)}',
    'aside.mf-rail .nav a.active::before{left:25%;right:25%;top:0;bottom:auto;width:auto;height:3px;border-radius:0}}',
    '.mf-sheet{position:fixed;inset:0;z-index:80;background:rgba(0,0,0,.45);display:flex;justify-content:flex-end}',
    '.mf-sheet[hidden]{display:none}',
    '.mf-sheet-in{width:min(380px,100%);height:100%;overflow:auto;background:var(--mf-surface,#fff);color:var(--mf-ink,#0f1d2e);box-sizing:border-box;',
    'padding:16px max(16px,env(safe-area-inset-right,0px)) calc(16px + env(safe-area-inset-bottom,0px)) 16px;font:15px/1.4 "IBM Plex Sans",system-ui,sans-serif}',
    '.mf-sheet h2{font:600 22px/1.1 ' + HEADING_FONT + ';margin:4px 0 12px}',
    '.mf-sheet ul{list-style:none;margin:0;padding:0}',
    '.mf-sheet li{display:flex;justify-content:space-between;gap:8px;padding:12px 2px;border-bottom:1px solid var(--mf-line,#d3dae4)}',
    '.mf-sheet li small{color:var(--mf-muted,#566579)}',
    '.mf-sheet .mf-set-link{color:inherit;font-weight:600;text-decoration:none}',
    '.mf-sheet .mf-close{float:right;border:1px solid var(--mf-line,#d3dae4);background:transparent;color:inherit;border-radius:var(--mf-radius);padding:6px 10px;cursor:pointer}',
    '.mf-version{margin-top:16px;color:var(--mf-muted,#566579);font-size:12px}',
    // MF-D7g: the old dark page menu (body > nav) repeats the shell's tabs, so it is hidden once the shell is on.
    'body.mf-shelled>nav{display:none!important}',
    // MF-D8: page buttons follow the spec too: 6px corners everywhere, 42px tall at phone width.
    'body.mf-shelled button:not(.mf-gear):not(.mf-avatar),body.mf-shelled select{border-radius:var(--mf-radius)}',
    '@media (max-width:' + PHONE_MAX + 'px){body.mf-shelled button:not(.mf-gear):not(.mf-avatar),body.mf-shelled select{min-height:42px}}'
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
    if (!best) TABS.forEach(function (t) { if (!best && t.href.slice(-1) === '/' && path.indexOf(t.href) === 0) best = t.href; }); // the vehicle viewer (/workbench/gt40.html) sits under Workbench
    if (!best && path.indexOf('/animals/') === 0) best = '/models/';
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
  var assetKey = '';
  function assetHref(href, key) {
    if (!key) return href;
    if (href === '/models/') return href + '?m=' + encodeURIComponent(key);
    if (href === '/workbench/') return href + '?model=' + encodeURIComponent(key.startsWith('job-') ? key : 'lib:' + key);
    return href;
  }
  window.mfSetAssetNavigation = function (key) {
    assetKey = typeof key === 'string' && /^[a-z0-9_-]{1,100}$/i.test(key) ? key : '';
    document.querySelectorAll('.mf-rail [data-mf-tab]').forEach(function (a) {
      a.href = assetHref(a.dataset.mfTab, assetKey);
    });
  };
  function build() {
    if (document.querySelector('.mf-shell-head')) return;
    if (!document.getElementById('mf-shell-fonts')) document.head.appendChild(el('link', { id: 'mf-shell-fonts', rel: 'stylesheet', href: FONTS_HREF }));
    document.head.appendChild(el('style', { id: 'mf-shell-css', text: CSS }));
    // The old per-page top nav is replaced by the standard shell.
    var old = document.querySelector('body > nav'); if (old) { old.hidden = true; old.style.display = 'none'; } // MF-D7k: an inline display:flex beat [hidden] and the CSS rule

    var wm = el('a', { class: 'mf-wordmark', href: '/models/', 'aria-label': 'ModelForge home' });
    wm.appendChild(el('img', { class: 'mf-logo', src: '/icons/logo-mark-96.png', alt: '', width: '32', height: '32' })); // the cube logo mark (Edgar 2026-12-17)
    var wmText = el('span'); wmText.appendChild(document.createTextNode('MODEL')); wmText.appendChild(el('b', { text: 'FORGE' })); wm.appendChild(wmText);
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
      var a = el('a', { href: assetHref(t.href, assetKey), 'data-mf-tab': t.href }, [el('span', { class: 'i', 'aria-hidden': 'true', text: t.icon }), el('span', { text: t.label })]);
      if (t.href === act) { a.className = 'active'; a.setAttribute('aria-current', 'page'); }
      nav.appendChild(a);
    });
    var rail = el('aside', { class: 'mf-rail' }, [nav]);

    var list = el('ul', {});
    SETTINGS.forEach(function (s) {
      var to = SETTINGS_LINKS[s];
      list.appendChild(to ? el('li', {}, [el('a', { href: to, class: 'mf-set-link', text: s }), el('small', { text: 'Open' })])
        : el('li', {}, [el('span', { text: s }), el('small', { text: 'Coming soon' })]));
    });
    var close = el('button', { type: 'button', class: 'mf-close', text: 'Close' });
    var sheet = el('div', { class: 'mf-sheet', hidden: '', role: 'dialog', 'aria-label': 'Settings' },
      [el('div', { class: 'mf-sheet-in' }, [close, el('h2', {}, [el('a', { href: '/settings/', class: 'mf-set-link', text: 'Settings' })]), list, el('div', { class: 'mf-version', text: version() })])]);
    gear.onclick = function () { sheet.hidden = false;
      // MF-D2: real version stamp when signed in; public QC pages keep the plain label.
      if (!sheet._v) { sheet._v = 1; fetch('/api/version', { cache: 'no-store', redirect: 'manual' }).then(function (r) { return r.ok ? r.json() : null; })
        .then(function (v) { if (v && v.commit) sheet.querySelector('.mf-version').textContent = 'ModelForge web ' + v.commit; }).catch(function () {}); } };
    close.onclick = function () { sheet.hidden = true; };
    sheet.addEventListener('click', function (e) { if (e.target === sheet) sheet.hidden = true; });

    document.body.insertBefore(head, document.body.firstChild);
    document.body.appendChild(rail);
    document.body.appendChild(sheet);
    document.body.classList.add('mf-shelled');
  }
  window.__mfShellModel = { TABS: TABS, SETTINGS: SETTINGS, SETTINGS_LINKS: SETTINGS_LINKS, PHONE_MAX: PHONE_MAX, ACCENT: ACCENT, HEADING_FONT: HEADING_FONT, FONTS_HREF: FONTS_HREF, CSS: CSS, activeHref: activeHref, fromHub: fromHub, hubUrl: hubUrl };
  // New deploy while the app stays open (Edgar 2026-11-26: the home-screen app kept showing the truck from before a deploy).
  // An installed app is often resumed, not reloaded, so the page and its model are the ones it opened with. When the app
  // comes back to the front, ask /api/version which commit is live; if it changed since this page loaded, show a bar to
  // reload. Never reloads by itself, so nothing typed or uploading is lost. No bar when signed out (the call needs sign-in).
  var BOOT = null;
  function liveCommit() { return fetch('/api/version', { cache: 'no-store', credentials: 'same-origin' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) { return j && j.commit; }).catch(function () { return null; }); }
  function offerReload() {
    if (document.getElementById('mf-new-deploy')) return;
    var bar = document.createElement('button'); bar.id = 'mf-new-deploy'; bar.type = 'button';
    bar.textContent = 'A newer version of ModelForge is live. Tap to reload.';
    bar.style.cssText = 'position:fixed;left:12px;right:12px;bottom:calc(74px + env(safe-area-inset-bottom));z-index:9999;padding:12px 14px;border:0;border-radius:10px;font:600 15px/1.3 "IBM Plex Sans",system-ui,sans-serif;color:#fff;background:' + ACCENT + ';box-shadow:0 4px 16px rgba(0,0,0,.25);text-align:left;cursor:pointer';
    bar.addEventListener('click', function () { location.reload(); });
    document.body.appendChild(bar);
  }
  if (typeof fetch === 'function') liveCommit().then(function (c) { BOOT = c; });
  if (document.addEventListener) document.addEventListener('visibilitychange', function () {
    if (document.visibilityState !== 'visible' || !BOOT) return;
    liveCommit().then(function (c) { if (c && c !== BOOT) offerReload(); });
  });
  window.__mfShellDeployCheck = { liveCommit: liveCommit, offerReload: offerReload };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', build); else build();
})();
