// ModelForge: floating option buttons on the 3D view (Edgar 2026-11-30: "I want to be able to see the view window and
// these options at the same time, so when I select something I can see it change in real time").
// window.mfDock({ stage, left: [item], right: [item], pin }) puts two columns of round buttons on the viewer. An item either
// opens a small see-through tray over the bottom of the view with its controls (content: the page's own element, moved
// in, so its buttons keep working) or runs onTap (for big panels: they open under the view, which stays pinned on screen).
// state() -> { disabled, on } keeps a button greyed or lit as the page changes. Nothing here changes a model.
(function () {
  const CSS = `
.mfd-col{position:absolute;top:var(--mfd-top,8px);display:flex;flex-direction:column;gap:6px;z-index:7;max-height:calc(100% - var(--mfd-top,8px) - 64px);overflow-y:auto;overflow-x:hidden;scrollbar-width:none;padding:2px;pointer-events:none}
.mfd-col::-webkit-scrollbar{display:none}
.mfd-col.l{left:6px}.mfd-col.r{right:6px}
.mfd-b{pointer-events:auto;width:56px;min-height:52px;padding:4px 2px;border-radius:12px;border:1px solid rgba(0,0,0,.14);background:rgba(255,255,255,.9);color:#0f1d2e;
  display:flex;flex-direction:column;align-items:center;justify-content:center;gap:1px;font:600 10.5px/1.1 "IBM Plex Sans",system-ui,sans-serif;cursor:pointer;
  box-shadow:0 1px 4px rgba(0,0,0,.22);touch-action:manipulation;-webkit-user-select:none;user-select:none;flex:none}
.mfd-b i{font-style:normal;font-size:19px;line-height:1.1}
.mfd-b.on{background:var(--mf-accent,#e8590c);border-color:var(--mf-accent,#e8590c);color:#fff}
.mfd-b:disabled{opacity:.42;cursor:default;box-shadow:none}
.mfd-fly{position:absolute;left:50%;transform:translateX(-50%);width:min(720px,calc(100% - 136px));box-sizing:border-box;bottom:60px;z-index:8;max-height:min(58%,420px);overflow:auto;border-radius:12px;padding:8px 10px 10px;
  background:rgba(255,255,255,.86);color:#0f1d2e;-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);box-shadow:0 4px 18px rgba(0,0,0,.28);font-size:14px}
.mfd-fly[hidden]{display:none}
.mfd-fh{display:flex;justify-content:space-between;align-items:center;gap:8px;margin:0 0 6px;font:600 12px "IBM Plex Sans",system-ui,sans-serif;text-transform:uppercase;letter-spacing:.05em;color:#566579}
.mfd-x{min-width:36px;min-height:32px;padding:0 8px;border-radius:8px;border:1px solid rgba(0,0,0,.15);background:#fff;color:#0f1d2e;font:600 15px system-ui;cursor:pointer}
.mfd-fly button,.mfd-fly select{min-height:40px}
.mfd-fly .wb-ml{display:none}
.mfd-fly .wb-mrow{display:flex;flex-wrap:wrap;gap:6px}
.mfd-fly [hidden]{display:none!important}
.mfd-hold{display:none}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]) .mfd-fly{background:rgba(17,29,43,.86);color:#e3eaf3}:root:not([data-theme="light"]) .mfd-fh{color:#93a3b8}
 :root:not([data-theme="light"]) .mfd-b{background:rgba(17,29,43,.88);color:#e3eaf3;border-color:rgba(255,255,255,.14)}:root:not([data-theme="light"]) .mfd-x{background:#1b2a3c;color:#e3eaf3}}
:root[data-theme="dark"] .mfd-fly{background:rgba(17,29,43,.86);color:#e3eaf3}:root[data-theme="dark"] .mfd-fh{color:#93a3b8}
:root[data-theme="dark"] .mfd-b{background:rgba(17,29,43,.88);color:#e3eaf3;border-color:rgba(255,255,255,.14)}:root[data-theme="dark"] .mfd-x{background:#1b2a3c;color:#e3eaf3}
@media (max-width:520px){.mfd-fly{left:62px;right:62px;width:auto;transform:none;bottom:58px;max-height:min(52%,360px);padding:6px 8px 8px}.mfd-fly button,.mfd-fly select{min-height:38px;padding:5px 9px}.mfd-b{width:52px;min-height:48px}}
/* the view stays pinned under the app header while the panels it opens scroll beneath it */
html:has(body.mfd-pin),body.mfd-pin{overflow-x:clip;overflow-y:visible}
body.mfd-pin .mfd-stage:not(.mf-full){position:sticky;top:var(--mf-pin-top,0px);z-index:6;box-shadow:0 8px 14px -6px rgba(0,0,0,.45);border-radius:6px}
body.mfd-pin .mfd-stage:not(.mf-full)>canvas#view{aspect-ratio:auto!important;height:min(64vh,640px)!important}
@media (max-width:860px),(pointer:coarse){body.mfd-pin .mfd-stage:not(.mf-full)>canvas#view{height:min(52vh,52dvh,560px)!important}body.mfd-pin .mf-hint{display:none}}
`;
  let styled = false;
  function style() { if (styled) return; styled = true; const s = document.createElement('style'); s.id = 'mf-dock-css'; s.textContent = CSS; document.head.appendChild(s); }
  function pinTop() { const hd = document.querySelector('.mf-shell-head'); const p = hd && getComputedStyle(hd).position; return (p === 'sticky' || p === 'fixed') ? hd.getBoundingClientRect().height : 0; }
  window.mfDock = function (o) {
    style();
    const stage = o.stage; stage.classList.add('mfd-stage'); if (getComputedStyle(stage).position === 'static') stage.style.position = 'relative';
    const hold = document.createElement('div'); hold.className = 'mfd-hold'; stage.appendChild(hold);
    const fly = document.createElement('div'); fly.className = 'mfd-fly'; fly.hidden = true; fly.setAttribute('role', 'dialog');
    const head = document.createElement('div'); head.className = 'mfd-fh'; const ttl = document.createElement('span'); const x = document.createElement('button'); x.type = 'button'; x.className = 'mfd-x'; x.textContent = '✕'; x.title = 'Close'; x.setAttribute('aria-label', 'Close');
    head.append(ttl, x); const body = document.createElement('div'); fly.append(head, body); stage.appendChild(fly);
    let open = null; const all = [];
    function show(it) {
      if (open && open.content) hold.appendChild(open.content);
      if (!it || open === it) { open = null; fly.hidden = true; o.onFly?.(null); refresh(); return; }
      open = it; ttl.textContent = it.label; body.appendChild(it.content); fly.hidden = false; fly.setAttribute('aria-label', it.label); o.onFly?.(it.key); refresh();
    }
    x.onclick = () => show(null);
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && open) show(null); });
    function col(side, items) {
      const c = document.createElement('div'); c.className = 'mfd-col ' + side; c.setAttribute('role', 'toolbar'); c.setAttribute('aria-label', 'Options on the view');
      for (const it of items || []) {
        if (!it || (it.content === null)) continue;
        const b = document.createElement('button'); b.type = 'button'; b.className = 'mfd-b'; b.dataset.k = it.key; b.title = it.title || it.label; b.setAttribute('aria-label', it.label);
        b.innerHTML = '<i aria-hidden="true"></i><span></span>'; b.firstChild.textContent = it.icon; b.lastChild.textContent = it.label;
        if (it.content) hold.appendChild(it.content);
        b.onclick = () => { if (it.content) { if (open !== it) it.onOpen?.(); show(it); } else { if (open) show(null); it.onTap?.(); setTimeout(refresh, 60); } };
        it.btn = b; all.push(it); c.appendChild(b);
      }
      stage.appendChild(c);
    }
    col('l', o.left); col('r', o.right);
    let q = 0;
    function refresh() {
      q = 0;
      for (const it of all) {
        const s = it.state ? it.state() : {}; const on = it.content ? open === it : !!s.on;
        if (it.btn.disabled !== !!s.disabled) it.btn.disabled = !!s.disabled;
        if (it.btn.classList.contains('on') !== on) it.btn.classList.toggle('on', on);
        it.btn.setAttribute('aria-pressed', String(on));
        if (s.title && it.btn.title !== s.title) it.btn.title = s.title;
      }
      const ov = stage.querySelector(o.over || '.mfv-top'); const tp = ov && ov.offsetHeight ? (ov.offsetTop + ov.offsetHeight + 6) + 'px' : '8px';
      if (stage.style.getPropertyValue('--mfd-top') !== tp) stage.style.setProperty('--mfd-top', tp);
      if (o.pin) { const t = pinTop() + 'px'; if (document.body.style.getPropertyValue('--mf-pin-top') !== t) document.body.style.setProperty('--mf-pin-top', t); }
    }
    const later = () => { if (!q) q = requestAnimationFrame(refresh); };
    new MutationObserver(later).observe(o.watch || document.body, { subtree: true, attributes: true, attributeFilter: ['disabled', 'hidden', 'class'], childList: true });
    if (o.pin) document.body.classList.add('mfd-pin');
    refresh();
    // bring a panel that opens under the view into sight just below the pinned view
    function reveal(el) {
      if (!el || el.hidden) return; const r = stage.getBoundingClientRect(); const pinned = o.pin && !stage.classList.contains('mf-full');
      const top = el.getBoundingClientRect().top + scrollY - (pinned ? pinTop() + r.height + 10 : 70);
      if (stage.classList.contains('mf-full')) stage.querySelector('button[aria-label="Full screen"]')?.click();
      window.scrollTo({ top: Math.max(0, top), behavior: 'smooth' });
    }
    return { show: k => show(all.find(i => i.key === k) || null), refresh, reveal, get open() { return open && open.key; } };
  };
  window.mfWhen = function (test, fn, tries) { let n = 0; const t = setInterval(() => { const v = test(); if (v || ++n > (tries || 300)) { clearInterval(t); if (v) fn(v); } }, 100); };
})();
