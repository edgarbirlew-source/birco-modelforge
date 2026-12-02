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
    // FREE TURN (Edgar 2026-11-29): one finger or the left mouse button grabs the model and turns it any way at once,
    // over the top and underneath too, like holding it in your hand. No picking X, then Y, then Z. Two fingers, the wheel
    // and the right mouse button (or Shift/Ctrl + drag) still zoom and move, as before. Only the camera moves; models are never changed.
    if (!V.axisTurn) freeTurn();
    function freeTurn() {
      const el = ctl.domElement; if (!el || ctl.__mfFree) return; ctl.__mfFree = true;
      ctl.enableRotate = false; // the trackball below replaces the orbit turn (which stops at the top and bottom)
      const Q = cam.quaternion.constructor, V3 = cam.position.constructor;
      const qa = new Q(), qb = new Q(), ax = new V3(), off = new V3(), Y = new V3(0, 1, 0);
      const ptrs = new Map(); let last = null, vel = null, raf = 0;
      const k = () => 2 * Math.PI * 0.8 / Math.max(200, el.clientHeight); // same feel as the old one-finger turn
      // Turntable with no limits (fix 2026-11-29, Edgar: "all kinds of messed up"): left/right turns the model around its
      // own upright line, up/down tips it toward or away from you, right over the top and underneath. The horizon never
      // tilts sideways (the first free turn rolled it, so circles left the model lying crooked and Spin snapped it back).
      // cam.up is always straight up or, after going over the top, straight down, so Spin and the turn buttons agree with it.
      function turn(dx, dy) {
        if (!dx && !dy) return;
        const sgn = cam.up.y < 0 ? -1 : 1; cam.up.set(0, sgn, 0);
        off.copy(cam.position).sub(ctl.target);
        if (dx) { qa.setFromAxisAngle(Y, -dx * k() * sgn); off.applyQuaternion(qa); }
        if (dy) {
          cam.updateMatrixWorld(); ax.setFromMatrixColumn(cam.matrixWorld, 0); ax.y = 0;
          if (ax.lengthSq() < 1e-8) ax.set(-off.z, 0, off.x); ax.normalize();
          const hx = off.x, hz = off.z;
          qb.setFromAxisAngle(ax, -dy * k()); off.applyQuaternion(qb);
          if (hx * off.x + hz * off.z < 0) cam.up.set(0, -sgn, 0); // went over the top or under the bottom: keep the picture the same way up
        }
        cam.position.copy(ctl.target).add(off); cam.lookAt(ctl.target);
        ctl.update(); ctl.dispatchEvent({ type: 'change' });
      }
      function glide() { raf = 0; if (!vel || last) return; vel.x *= 0.85; vel.y *= 0.85; if (Math.hypot(vel.x, vel.y) < 0.1) { vel = null; return; } turn(vel.x, vel.y); raf = requestAnimationFrame(glide); }
      const isTurn = e => e.pointerType === 'touch' || e.pointerType === 'pen' ? ptrs.size === 1 : e.button === 0 && !e.shiftKey && !e.ctrlKey && !e.metaKey;
      el.addEventListener('pointerdown', e => {
        ptrs.set(e.pointerId, 1); vel = null;
        if (ctl.enabled === false || ctl.mfToolBusy || !isTurn(e)) { last = null; return; }   // mfToolBusy: a Touch up tool has the one-finger strokes
        last = { id: e.pointerId, x: e.clientX, y: e.clientY, t: performance.now() };
        if (ctl.autoRotate) V.pauseSpin ? V.pauseSpin() : (ctl.autoRotate = false);
      });
      el.addEventListener('pointermove', e => {
        if (!last || e.pointerId !== last.id) return;
        if (ptrs.size > 1) { last = null; return; } // second finger: zoom and move instead
        const dx = e.clientX - last.x, dy = e.clientY - last.y, t = performance.now(), dt = Math.max(8, t - last.t);
        last.x = e.clientX; last.y = e.clientY; last.t = t;
        const cap = v => Math.max(-20, Math.min(20, v * 16 / dt)); vel = vel ? { x: vel.x * 0.5 + cap(dx) * 0.5, y: vel.y * 0.5 + cap(dy) * 0.5 } : { x: cap(dx), y: cap(dy) }; // smooth, capped let-go glide
        turn(dx, dy);
      });
      const end = e => { ptrs.delete(e.pointerId); if (!last || e.pointerId !== last.id) return; if (performance.now() - last.t > 80) vel = null; last = null; if (vel && !raf) raf = requestAnimationFrame(glide); };
      el.addEventListener('pointerup', end); el.addEventListener('pointercancel', end);
      // views and Reset stand the model upright again
      V.upright = () => { vel = null; cam.up.set(0, 1, 0); ctl.update(); };
    }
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
    const turnBy = rad => { if (cam.up.y < 0) rad = -rad; const o = cam.position.clone().sub(ctl.target); const r = Math.hypot(o.x, o.z), a = Math.atan2(o.x, o.z) + rad; o.x = r * Math.sin(a); o.z = r * Math.cos(a); cam.position.copy(ctl.target).add(o); ctl.update(); sync(); };
    let hold = null; const startHold = d => { stopHold(); turnBy(d * 0.26); hold = setInterval(() => turnBy(d * 0.05), 30); };
    const stopHold = () => { clearInterval(hold); hold = null; };
    for (const [b, d] of [[left, 1], [right, -1]]) { b.addEventListener('pointerdown', e => { e.preventDefault(); startHold(d); }); for (const ev of ['pointerup', 'pointerleave', 'pointercancel']) b.addEventListener(ev, stopHold); }
    spin.onclick = () => { ctl.autoRotate = !ctl.autoRotate; ctl.autoRotateSpeed = 2.5; sync(); };
    reset.onclick = () => { V.pauseSpin(); V.upright?.(); V.reset?.(); sync(); };
    full.onclick = () => { const kOf = () => Math.max(1, (V.baseAspect || 16 / 9) / cam.aspect), k0 = kOf(); setTimeout(() => { const o = cam.position.clone().sub(ctl.target).multiplyScalar(kOf() / k0); cam.position.copy(ctl.target).add(o); ctl.update(); }, 120); const on = !stage.classList.contains('mf-full'); stage.classList.toggle('mf-full', on); document.body.classList.toggle('mf-lock', on); full.textContent = on ? '✕' : '⤢'; full.title = on ? 'Exit full screen' : 'Full screen'; window.dispatchEvent(new Event('resize')); setTimeout(() => window.dispatchEvent(new Event('resize')), 50); };
    if (V.noTurnSlider) { sync(); return; }
    // turn slider under the viewer: drag to walk around the model
    const turn = document.createElement('label'); turn.className = 'mf-turn'; turn.innerHTML = '<span>Turn</span><input type="range" min="-180" max="180" step="1" aria-label="Turn the model">';
    const hint = document.createElement('div'); hint.className = 'mf-hint'; hint.textContent = 'Drag with one finger (or the mouse) to turn the model any way you like. Two fingers zoom and move.';
    stage.after(turn); turn.after(hint);
    slider = turn.querySelector('input');
    slider.addEventListener('input', () => { V.pauseSpin(); const o = cam.position.clone().sub(ctl.target); const now = Math.atan2(o.x, o.z); turnBy(slider.value * Math.PI / 180 - now); });
    ctl.addEventListener('change', sync);
    sync();
  });
})();
