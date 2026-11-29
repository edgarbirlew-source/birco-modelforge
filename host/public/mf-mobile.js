// ModelForge hosted app: easy one-thumb controls for the 3D viewer on phones.
// Adds buttons over the viewer (turn left/right, spin, reset, full screen) and a turn slider under it.
// Works with any page that sets window.__mfView = { camera, controls, reset() } and has a #view canvas or #view box.
(function () {
  function ready(fn) { if (window.__mfView) return fn(window.__mfView); let n = 0; const t = setInterval(() => { if (window.__mfView || ++n > 200) { clearInterval(t); if (window.__mfView) fn(window.__mfView); } }, 100); }
  ready(V => {
    const { camera: cam, controls: ctl } = V;
    const view = document.getElementById('view'); if (!view) return;
    let stage = view;
    if (view.tagName === 'CANVAS') { stage = document.createElement('div'); stage.className = 'mf-stage'; view.parentNode.insertBefore(stage, view); stage.appendChild(view); }
    else stage.style.position = 'relative';
    // gentler, predictable touch: one finger turns, two fingers zoom and move
    ctl.rotateSpeed = 0.8; ctl.zoomSpeed = 0.9; ctl.panSpeed = 0.8; ctl.screenSpacePanning = true;
    const bar = document.createElement('div'); bar.className = 'mf-bar';
    const mk = (label, title) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = label; b.title = title; b.setAttribute('aria-label', title); bar.appendChild(b); return b; };
    const left = mk('⟲', 'Turn left'), right = mk('⟳', 'Turn right'), spin = mk('Spin', 'Spin the model'), reset = mk('Reset', 'Reset the view'), full = mk('⤢', 'Full screen');
    stage.appendChild(bar);
    let slider;
    const sync = () => {
      spin.classList.toggle('on', !!ctl.autoRotate);
      spin.setAttribute('aria-pressed', String(!!ctl.autoRotate));
      if (slider && document.activeElement !== slider) {
        const offset = cam.position.clone().sub(ctl.target);
        slider.value = Math.round(Math.atan2(offset.x, offset.z) * 180 / Math.PI);
      }
    };
    V.pauseSpin = () => { ctl.autoRotate = false; sync(); };
    const turnBy = rad => { const o = cam.position.clone().sub(ctl.target); const r = Math.hypot(o.x, o.z), a = Math.atan2(o.x, o.z) + rad; o.x = r * Math.sin(a); o.z = r * Math.cos(a); cam.position.copy(ctl.target).add(o); ctl.update(); sync(); };
    let hold = null; const startHold = d => { stopHold(); turnBy(d * 0.26); hold = setInterval(() => turnBy(d * 0.05), 30); };
    const stopHold = () => { clearInterval(hold); hold = null; };
    for (const [b, d] of [[left, 1], [right, -1]]) { b.addEventListener('pointerdown', e => { e.preventDefault(); startHold(d); }); for (const ev of ['pointerup', 'pointerleave', 'pointercancel']) b.addEventListener(ev, stopHold); }
    spin.onclick = () => { ctl.autoRotate = !ctl.autoRotate; ctl.autoRotateSpeed = 2.5; sync(); };
    reset.onclick = () => { V.pauseSpin(); V.reset?.(); sync(); };
    full.onclick = () => { const kOf = () => Math.max(1, (V.baseAspect || 16 / 9) / cam.aspect), k0 = kOf(); setTimeout(() => { const o = cam.position.clone().sub(ctl.target).multiplyScalar(kOf() / k0); cam.position.copy(ctl.target).add(o); ctl.update(); }, 120); const on = !stage.classList.contains('mf-full'); stage.classList.toggle('mf-full', on); document.body.classList.toggle('mf-lock', on); full.textContent = on ? '✕' : '⤢'; full.title = on ? 'Exit full screen' : 'Full screen'; window.dispatchEvent(new Event('resize')); setTimeout(() => window.dispatchEvent(new Event('resize')), 50); };
    if (V.modelAxes) { sync(); return; }
    // turn slider under the viewer: drag to walk around the model
    const turn = document.createElement('label'); turn.className = 'mf-turn'; turn.innerHTML = '<span>Turn</span><input type="range" min="-180" max="180" step="1" aria-label="Turn the model">';
    const hint = document.createElement('div'); hint.className = 'mf-hint'; hint.textContent = 'One finger turns the model, two fingers zoom and move. Or use the slider and buttons.';
    stage.after(turn); turn.after(hint);
    slider = turn.querySelector('input');
    slider.addEventListener('input', () => { V.pauseSpin(); const o = cam.position.clone().sub(ctl.target); const now = Math.atan2(o.x, o.z); turnBy(slider.value * Math.PI / 180 - now); });
    ctl.addEventListener('change', sync);
    sync();
  });
})();
