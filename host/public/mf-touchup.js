/* Touch up (Edgar 2026-11-30: "Can I correct issues on Cohen inside the software? Like his white hands? His holes in his
   eyes? His chin?"). Phone-friendly tools on the Workbench model:
   - Pick skin: tap the model where the colour is right; Fix skin: tap or drag to paint that colour on, soft-edged.
   - Smooth: tap or drag over a lump, dent or torn edge to even it out.
   - Fill hole: tap next to a small hole to close it with the points around it (it moves and talks with the model).
   Saved as a new touch-up version on the server (/api/touchup); the model file and earlier versions are never changed,
   and Original goes back to the model as it was. Free: it all runs in the browser. */
export function createTouchup({ THREE, el, camera, canvas, controls, reload }) {
  let root = null, asset = null, tool = null, pick = null, size = 3, versions = [], current = 0, busy = false, msg = '';
  const P = new Map();   // piece key -> state
  const undo = [];
  const ray = new THREE.Raycaster(), v2 = new THREE.Vector2();
  const lin = c => c.clone(), hex = c => '#' + c.clone().convertLinearToSRGB().getHexString();
  const keyOf = o => (o.userData.mfSplitFrom || o.name || 'piece') + '#' + o.geometry.attributes.position.count;
  const meshes = () => { const L = []; root?.traverse(o => { if (o.isMesh && o.visible && o.geometry?.attributes?.position) L.push(o); }); return L; };
  function piece(o) {
    const k = keyOf(o); let s = P.get(k); if (s) { if (!s.meshes.includes(o)) s.meshes.push(o); return s; }
    const g = o.geometry, pos = g.attributes.position;
    s = { key: k, meshes: [o], g, pos, count: pos.count, pos0: Float32Array.from(pos.array.length === pos.count * 3 ? pos.array : Array.from({ length: pos.count * 3 }, (_, i) => pos.getComponent(i / 3 | 0, i % 3))), col0: null, made: false, fill: [], grp: null, nbr: null, base: null };
    if (g.attributes.color) { const c = g.attributes.color; s.col0 = new Float32Array(c.count * 3); for (let i = 0; i < c.count; i++) { s.col0[i * 3] = c.getX(i); s.col0[i * 3 + 1] = c.getY(i); s.col0[i * 3 + 2] = c.getZ(i); } }
    P.set(k, s); return s;
  }
  function ensureColour(s) {   // a piece with no point colours gets white ones (no change); colours become plain RGB floats we can write
    const g = s.g, c = g.attributes.color;
    if (!c) { g.setAttribute('color', new THREE.BufferAttribute(new Float32Array(s.count * 3).fill(1), 3)); s.made = true; }
    else if (c.itemSize !== 3 || c.normalized || !(c.array instanceof Float32Array)) g.setAttribute('color', new THREE.BufferAttribute(Float32Array.from(s.col0), 3));
    s.colEdited = true;
    for (const o of s.meshes) { const m = o.material; if (m && !m.vertexColors) { const n = m.clone(); n.vertexColors = true; n.needsUpdate = true; if (o.userData.mat === m) o.userData.mat = n; o.material = n; } }
    return g.attributes.color;
  }
  const texCache = new Map();
  function texel(map, u, w) {   // a material texture's colour (linear) at uv, read once into a canvas
    let t = texCache.get(map); if (t === undefined) {
      t = null; const img = map?.image; try { if (img && img.width) { const c = document.createElement('canvas'); c.width = Math.min(1024, img.width); c.height = Math.round(c.width * img.height / img.width); const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(img, 0, 0, c.width, c.height); t = { w: c.width, h: c.height, d: x.getImageData(0, 0, c.width, c.height).data }; } } catch (e) { t = null; }
      texCache.set(map, t);
    }
    if (!t) return null; let U = u - Math.floor(u), V = w - Math.floor(w); if (map.flipY) V = 1 - V;
    const i = ((Math.min(t.h - 1, V * t.h | 0)) * t.w + Math.min(t.w - 1, U * t.w | 0)) * 4;
    return new THREE.Color(t.d[i] / 255, t.d[i + 1] / 255, t.d[i + 2] / 255).convertSRGBToLinear();
  }
  function baseAt(s, o, i) {   // what the point shows before its point colour: material colour x texture
    const m = o.material, c = (m.color ? m.color.clone() : new THREE.Color(1, 1, 1)), uv = s.g.attributes.uv;
    if (m.map && uv) { const t = texel(m.map, uv.getX(i), uv.getY(i)); if (t) c.multiply(t); }
    return c;
  }
  function colourAt(hit) {
    const o = hit.object, s = piece(o), i = hit.face.a, c = baseAt(s, o, i), ca = s.g.attributes.color;
    if (ca && o.material.vertexColors) c.multiply(new THREE.Color(ca.getX(i), ca.getY(i), ca.getZ(i)));
    return c;
  }
  function groups(s) {   // points at the same spot (texture seams) move together and count as one for holes
    if (s.grp) return s.grp; const n = s.count, g = new Int32Array(n), m = new Map(), a = s.pos0; let k = 0;
    for (let i = 0; i < n; i++) { const h = Math.round(a[i * 3] * 1e5) + ',' + Math.round(a[i * 3 + 1] * 1e5) + ',' + Math.round(a[i * 3 + 2] * 1e5); let v = m.get(h); if (v === undefined) { v = k++; m.set(h, v); } g[i] = v; }
    s.ng = k; s.rep = new Int32Array(k).fill(-1); for (let i = 0; i < n; i++) if (s.rep[g[i]] < 0) s.rep[g[i]] = i;
    return (s.grp = g);
  }
  function tris(s, o) { const ix = o.geometry.index; return ix ? ix.array : Uint32Array.from({ length: s.count }, (_, i) => i); }
  function neighbours(s, o) {
    if (s.nbr) return s.nbr; const g = groups(s), I = tris(s, o), deg = new Int32Array(s.ng + 1);
    for (let f = 0; f < I.length; f += 3) for (let e = 0; e < 3; e++) { deg[g[I[f + e]] + 1] += 2; }
    for (let i = 0; i < s.ng; i++) deg[i + 1] += deg[i];
    const at = deg.slice(), L = new Int32Array(deg[s.ng]);
    for (let f = 0; f < I.length; f += 3) for (let e = 0; e < 3; e++) { const a = g[I[f + e]], b = g[I[f + (e + 1) % 3]]; L[at[a]++] = b; L[at[b]++] = a; }
    return (s.nbr = { off: deg, L });
  }
  function centreOf(hit) {   // the tapped spot on the model at rest (works while it is posed, skinned or making a face)
    const o = hit.object, s = piece(o), a = s.pos.array, f = hit.face, ids = [f.a, f.b, f.c];
    const W = ids.map(i => { const v = new THREE.Vector3(); o.getVertexPosition ? o.getVertexPosition(i, v) : v.set(a[i * 3], a[i * 3 + 1], a[i * 3 + 2]); return v.applyMatrix4(o.matrixWorld); });
    const w = new THREE.Vector3(); THREE.Triangle.getBarycoord(hit.point, W[0], W[1], W[2], w);
    if (![w.x, w.y, w.z].every(Number.isFinite)) w.set(1 / 3, 1 / 3, 1 / 3);
    const c = new THREE.Vector3(); ids.forEach((i, k) => c.add(new THREE.Vector3(a[i * 3], a[i * 3 + 1], a[i * 3 + 2]).multiplyScalar(w.getComponent(k)))); return c;
  }
  function radius(o) { const b = new THREE.Box3().setFromObject(root), d = b.getSize(new THREE.Vector3()).length(); const sc = o.matrixWorld.getMaxScaleOnAxis() || 1; return d * size / 300 / sc; }
  function near(s, c, R, face) { const a = s.pos.array, out = []; const R2 = R * R; for (let i = 0; i < s.count; i++) { const dx = a[i * 3] - c.x, dy = a[i * 3 + 1] - c.y, dz = a[i * 3 + 2] - c.z, d = dx * dx + dy * dy + dz * dz; if (d < R2) out.push(i, Math.sqrt(d) / R); }
    if (!out.length && face) for (const i of [face.a, face.b, face.c]) out.push(i, 0.3);   // a coarse piece: at least the tapped triangle
    return out; }
  function snapshot(s) { undo.push({ s, pos: s.pos.array.slice(), col: s.g.attributes.color ? s.g.attributes.color.array.slice() : null, made: s.made, fill: s.fill.length, index: s.meshes[0].geometry.index ? s.meshes[0].geometry.index : null }); if (undo.length > 12) undo.shift(); }
  function paintAt(hit) {
    if (!pick) { say('Pick the skin colour first: tap Pick skin, then tap the model where the colour is right.'); return; }
    const o = hit.object, s = piece(o), ca = ensureColour(s), c = centreOf(hit), R = radius(o), N = near(s, c, R, hit.face), a = ca.array;
    for (let k = 0; k < N.length; k += 2) {
      const i = N[k], f = Math.pow(1 - N[k + 1], 2) * 0.7, b = baseAt(s, o, i), t = [pick.r / Math.max(b.r, 0.02), pick.g / Math.max(b.g, 0.02), pick.b / Math.max(b.b, 0.02)];
      for (let j = 0; j < 3; j++) a[i * 3 + j] += (Math.min(4, t[j]) - a[i * 3 + j]) * f;
    }
    ca.needsUpdate = true;
  }
  function smoothAt(hit) {
    const o = hit.object, s = piece(o), g = groups(s), { off, L } = neighbours(s, o), c = centreOf(hit), R = radius(o), N = near(s, c, R, hit.face), a = s.pos.array;
    const gp = new Map(); for (let k = 0; k < N.length; k += 2) { const q = g[N[k]]; if (!gp.has(q)) gp.set(q, N[k + 1]); }
    const at = q => s.rep[q] * 3;
    for (let it = 0; it < 3; it++) {
      const mv = [];
      for (const [q, d] of gp) { let x = 0, y = 0, z = 0, n = 0; for (let e = off[q]; e < off[q + 1]; e++) { const r = at(L[e]); x += a[r]; y += a[r + 1]; z += a[r + 2]; n++; } if (!n) continue; const r = at(q), f = 0.6 * Math.pow(1 - d, 1.5); mv.push(q, (x / n - a[r]) * f, (y / n - a[r + 1]) * f, (z / n - a[r + 2]) * f); }
      for (let k = 0; k < mv.length; k += 4) { const q = mv[k]; const r = at(q); a[r] += mv[k + 1]; a[r + 1] += mv[k + 2]; a[r + 2] += mv[k + 3]; }
    }
    for (let i = 0; i < s.count; i++) { const r = s.rep[g[i]]; if (r !== i && gp.has(g[i])) { a[i * 3] = a[r * 3]; a[i * 3 + 1] = a[r * 3 + 1]; a[i * 3 + 2] = a[r * 3 + 2]; } }
    for (let i = 0; i < s.count * 3; i++) { const d = a[i] - s.pos0[i]; if (d > 0.05) a[i] = s.pos0[i] + 0.05; else if (d < -0.05) a[i] = s.pos0[i] - 0.05; }
    s.pos.needsUpdate = true; if (s.g.attributes.normal) s.g.computeVertexNormals(); s.g.computeBoundingSphere();
    smoothColour(s, o, gp);
  }
  /* Edgar 2026-11-30 ("trying to fix the smoothness of the skin on his legs"): Smooth also evens out blotchy skin colour,
     not only lumps: each point's shown colour (texture x point colour) moves toward the average of its neighbours. */
  function smoothColour(s, o, gp) {
    const g = groups(s), { off, L } = neighbours(s, o), ca = ensureColour(s), A = ca.array, base = new Map();
    const b = i => { let v = base.get(i); if (!v) { v = baseAt(s, o, i); base.set(i, v); } return v; };
    const shown = q => { const i = s.rep[q], c = b(i); return [c.r * A[i * 3], c.g * A[i * 3 + 1], c.b * A[i * 3 + 2]]; };
    const members = new Map(); for (let i = 0; i < s.count; i++) if (gp.has(g[i])) { const m = members.get(g[i]); if (m) m.push(i); else members.set(g[i], [i]); }
    for (let it = 0; it < 3; it++) {
      const next = [];
      for (const [q, d] of gp) { const t = [0, 0, 0]; let n = 0; for (let e = off[q]; e < off[q + 1]; e++) { const c = shown(L[e]); t[0] += c[0]; t[1] += c[1]; t[2] += c[2]; n++; } if (!n) continue;
        const own = shown(q), f = 0.6 * Math.pow(1 - d, 1.5); next.push(q, own.map((v, j) => v + (t[j] / n - v) * f)); }
      for (let k = 0; k < next.length; k += 2) for (const i of members.get(next[k]) || []) { const c = b(i), w = next[k + 1];
        A[i * 3] = Math.min(4, w[0] / Math.max(c.r, 0.02)); A[i * 3 + 1] = Math.min(4, w[1] / Math.max(c.g, 0.02)); A[i * 3 + 2] = Math.min(4, w[2] / Math.max(c.b, 0.02)); }
    }
    ca.needsUpdate = true;
  }
  function holes(s, o) {   // boundary loops (by position, so texture seams are not holes)
    const g = groups(s), I = tris(s, o), cnt = new Map(), dir = new Map();
    for (let f = 0; f < I.length; f += 3) for (let e = 0; e < 3; e++) { const a = g[I[f + e]], b = g[I[f + (e + 1) % 3]]; if (a === b) continue; const k = a < b ? a * 4194304 + b : b * 4194304 + a; cnt.set(k, (cnt.get(k) || 0) + 1); dir.set(k, [a, b]); }
    const nxt = new Map(); for (const [k, n] of cnt) if (n === 1) { const [a, b] = dir.get(k); nxt.set(a, b); }
    const seen = new Set(), loops = [];
    for (const s0 of nxt.keys()) { if (seen.has(s0)) continue; const L = []; let x = s0; while (x !== undefined && !seen.has(x)) { seen.add(x); L.push(x); x = nxt.get(x); } if (x === s0 && L.length >= 3) loops.push(L); }
    return loops;
  }
  function fillAt(hit) {
    const o = hit.object, s = piece(o), c = centreOf(hit), R = radius(o) * 3, a = s.pos.array, loops = holes(s, o);
    let best = null, bd = Infinity;
    for (const L of loops) { if (L.length > 400) continue; let d = Infinity; for (const q of L) { const r = s.rep[q] * 3; d = Math.min(d, Math.hypot(a[r] - c.x, a[r + 1] - c.y, a[r + 2] - c.z)); } if (d < R && d < bd) { bd = d; best = L; } }
    if (!best) { say('No small hole right there. Tap closer to its edge, or make the brush bigger.'); return false; }
    const v = best.map(q => s.rep[q]), add = [];
    for (let i = 1; i + 1 < v.length; i++) add.push(v[0], v[i + 1], v[i], v[0], v[i], v[i + 1]);   // both faces, so it shows from either side
    applyFill(s, add); say(`Filled a hole (${best.length} edge points). Undo takes it back.`); return true;
  }
  function applyFill(s, add) {
    s.fill.push(...add);
    for (const o of s.meshes) { const g = o.geometry, old = g.index ? g.index.array : Uint32Array.from({ length: s.count }, (_, i) => i), n = new Uint32Array(old.length + add.length); n.set(old); n.set(add, old.length); g.setIndex(new THREE.BufferAttribute(n, 1)); }
    s.nbr = null;
  }
  /* edits <-> saved version */
  function edits() {
    const pieces = [];
    for (const s of P.values()) {
      const q = { key: s.key, count: s.count }, ca = s.g.attributes.color;
      if (ca && s.colEdited) { const ci = [], c = [], a = ca.array, st = 3; for (let i = 0; i < s.count; i++) { const o0 = s.col0 ? [s.col0[i * 3], s.col0[i * 3 + 1], s.col0[i * 3 + 2]] : [1, 1, 1]; if (Math.abs(a[i * st] - o0[0]) + Math.abs(a[i * st + 1] - o0[1]) + Math.abs(a[i * st + 2] - o0[2]) > 0.004) { ci.push(i); c.push(Math.min(1, a[i * st] / 4), Math.min(1, a[i * st + 1] / 4), Math.min(1, a[i * st + 2] / 4)); } } if (ci.length) { q.ci = ci; q.c = c; q.scale = 4; } }
      const mi = [], m = [], a = s.pos.array; for (let i = 0; i < s.count; i++) { const d = [a[i * 3] - s.pos0[i * 3], a[i * 3 + 1] - s.pos0[i * 3 + 1], a[i * 3 + 2] - s.pos0[i * 3 + 2]]; if (Math.abs(d[0]) + Math.abs(d[1]) + Math.abs(d[2]) > 1e-5) { mi.push(i); m.push(...d); } } if (mi.length) { q.mi = mi; q.m = m; }
      if (s.fill.length) q.fill = s.fill.slice();
      if (q.ci || q.mi || q.fill) pieces.push(q);
    }
    return { pieces };
  }
  function apply(e) {
    if (!e?.pieces) return 0; const by = new Map(); for (const o of meshes()) by.set(keyOf(o), o); let n = 0;
    for (const q of e.pieces) {
      const o = by.get(q.key); if (!o) continue; const s = piece(o); n++;
      if (q.ci) { const ca = ensureColour(s), a = ca.array, st = 3; for (let k = 0; k < q.ci.length; k++) for (let j = 0; j < 3; j++) a[q.ci[k] * st + j] = q.c[k * 3 + j] * 4; ca.needsUpdate = true; }
      if (q.mi) { const a = s.pos.array; for (let k = 0; k < q.mi.length; k++) for (let j = 0; j < 3; j++) a[q.mi[k] * 3 + j] = s.pos0[q.mi[k] * 3 + j] + q.m[k * 3 + j]; s.pos.needsUpdate = true; if (s.g.attributes.normal) s.g.computeVertexNormals(); }
      if (q.fill) applyFill(s, q.fill);
    }
    return n;
  }
  /* pointer: while a tool is on, taps and drags go to the model instead of turning the camera */
  let down = false, last = 0;
  function hitAt(ev) { const r = canvas.getBoundingClientRect(); v2.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1); ray.setFromCamera(v2, camera); return ray.intersectObjects(meshes(), false).find(h => h.face) || null; }
  function act(ev, first) {
    const h = hitAt(ev); if (!h) return;
    if (tool === 'pick') { pick = colourAt(h); say('Skin colour picked. Now tap Fix skin and paint where it is wrong.'); setTool('paint'); return; }
    if (first) snapshot(piece(h.object));
    if (tool === 'paint') paintAt(h); else if (tool === 'smooth') smoothAt(h); else if (tool === 'fill' && first) { if (!fillAt(h)) undo.pop(); }
    dirty = true; draw();
  }
  let dirty = false;
  /* Edgar 2026-11-30 ("I can't turn them, zoom in and out and twist them anymore"): a tool left on kept the camera
     switched off (the Turn slider too) and Done cleared the viewer's touch setting. Now the camera is never switched off:
     while a tool is on, one finger uses the tool, two fingers still zoom and move the view (the stroke the first
     finger just began is taken back), the Turn slider works, a Done chip sits on the view, and the tool lets go by
     itself when the Touch up panel is scrolled away or closed. */
  const shown = () => { if (el.hidden || el.offsetParent === null) return false; if (!el.getBoundingClientRect) return true;
    const r = el.getBoundingClientRect(), h = (typeof innerHeight === 'number' ? innerHeight : 1e9); return r.height > 0 && r.bottom > 0 && r.top < h; };
  const live = () => { if (tool && !shown()) { tool = null; down = false; held = null; grip(); chip(); draw(); } return !!tool; };
  let held = null, heldAt = 0;   // the first finger on the model while a tool is on
  // one finger uses the tool (the camera's one-finger turn is paused); two fingers still reach the camera: zoom and move
  let rot0 = null;   // the camera's own one-finger turn setting, put back when the tool lets go (phones use the trackball instead)
  const grip = () => { if (!controls) return; if (tool) { if (rot0 === null) rot0 = controls.enableRotate !== false; controls.enableRotate = false; controls.mfToolBusy = true; }
    else { if (rot0 !== null) controls.enableRotate = rot0; rot0 = null; controls.mfToolBusy = false; } };
  const pd = ev => {
    if (!live()) return;
    if (held && ev.pointerId !== held.pointerId) {   // a second finger: zoom and move; take back the stroke just begun
      held = null; down = false; if (performance.now() - heldAt < 600 && undo.length) doUndo(); return; }
    ev.preventDefault(); down = true; heldAt = performance.now(); held = { pointerId: ev.pointerId };
    act(ev, true);
  };
  const pm = ev => { if (!live() || !down || !held || ev.pointerId !== held.pointerId || tool === 'fill' || tool === 'pick') return; ev.preventDefault(); const t = performance.now(); if (t - last < 40) return; last = t; act(ev, false); };
  const pu = ev => { if (!held || !ev || ev.pointerId === held.pointerId) { down = false; held = null; } };
  window.addEventListener('pointercancel', pu);
  let chipEl = null;   // "Smooth is on · Done" on the view itself, so the way back to turning is always in sight
  function chip() {
    if (typeof document === 'undefined' || !canvas.parentElement) return;
    if (!tool) { chipEl?.remove(); chipEl = null; return; }
    if (!chipEl) { chipEl = document.createElement('div'); chipEl.id = 'tu-chip'; chipEl.setAttribute('role', 'status');
      chipEl.style.cssText = 'position:absolute;left:50%;top:8px;transform:translateX(-50%);z-index:9;display:flex;gap:6px;align-items:center;background:#fff;border:2px solid #e8590c;border-radius:6px;padding:4px 6px 4px 10px;font:600 13px system-ui;color:#222;box-shadow:0 2px 8px #0003;white-space:nowrap';
      const t = document.createElement('span'), b = document.createElement('button'); b.type = 'button'; b.textContent = 'Done'; b.style.cssText = 'background:#e8590c;color:#fff;border:0;border-radius:6px;padding:6px 12px;font:700 13px system-ui';
      b.onclick = () => { tool = null; down = false; held = null; grip(); chip(); draw(); }; chipEl.append(t, b);
      const box = canvas.parentElement; if (getComputedStyle(box).position === 'static') box.style.position = 'relative'; box.appendChild(chipEl); }
    const names = { pick: 'Pick skin', paint: 'Fix skin', smooth: 'Smooth', fill: 'Fill hole' };
    chipEl.firstChild.textContent = '🩹 ' + (names[tool] || tool) + ' is on · 2 fingers zoom';
  }
  canvas.addEventListener('click', ev => { if (live()) { ev.stopImmediatePropagation(); ev.preventDefault(); } }, { capture: true });
  canvas.addEventListener('pointerdown', pd, { capture: true }); canvas.addEventListener('pointermove', pm, { capture: true }); window.addEventListener('pointerup', pu);
  let watch = null;   // while a tool is on: the panel closed (another dock button) -> the tool lets go
  const watchPanel = () => { clearInterval(watch); watch = null; if (tool) { watch = setInterval(() => { if (!live()) { clearInterval(watch); watch = null; } }, 400); watch.unref?.(); } };
  function setTool(t) { tool = tool === t ? null : t; down = false; held = null; watchPanel(); grip(); chip(); draw(); }
  function say(t) { msg = t; draw(); }
  async function save() {
    if (!asset) return say('This model is not a saved library model, so touch-ups can be tried here but not saved.');
    const e = edits(); if (!e.pieces.length) return say('Nothing is touched up yet.');
    busy = true; draw();
    try {
      const r = await fetch('/api/touchup', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json', 'X-MF': '1' }, body: JSON.stringify({ source: asset.source, modelId: asset.id, sourceSha256: asset.sha256, edits: e, note: el.querySelector('#tu-note')?.value || '' }) });
      const j = await r.json().catch(() => ({})); if (!r.ok) throw new Error(j.error || 'Could not save.');
      versions = j.versions; current = j.current; say(`Saved as touch-up version ${current}. The original model is unchanged (Original brings it back).`);
    } catch (err) { say(err.message); } finally { busy = false; draw(); }
  }
  async function restore(n) {
    if (!asset) return; busy = true; draw();
    try { const r = await fetch('/api/touchup/restore', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json', 'X-MF': '1' }, body: JSON.stringify({ source: asset.source, modelId: asset.id, version: n }) }); if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || 'Could not switch.'); current = n; reload?.(); }
    catch (err) { say(err.message); } finally { busy = false; draw(); }
  }
  function doUndo() {
    const u = undo.pop(); if (!u) return say('Nothing to undo.'); const s = u.s;
    s.pos.array.set(u.pos); s.pos.needsUpdate = true; if (s.g.attributes.normal) s.g.computeVertexNormals();
    if (u.col && s.g.attributes.color && s.g.attributes.color.array.length === u.col.length) { s.g.attributes.color.array.set(u.col); s.g.attributes.color.needsUpdate = true; }
    if (s.fill.length > u.fill) { const drop = s.fill.length - u.fill; s.fill.length = u.fill; for (const o of s.meshes) { const g = o.geometry, a = g.index.array; g.setIndex(new THREE.BufferAttribute(a.slice(0, a.length - drop), 1)); } s.nbr = null; }
    say('Undone.');
  }
  function draw() {
    if (!root) { el.hidden = true; return; }
    el.hidden = false;
    const b = (id, label, on, title) => `<button type="button" data-tu="${id}" class="tu-b${on ? ' on' : ''}" title="${title || ''}"${busy ? ' disabled' : ''}>${label}</button>`;
    el.innerHTML = `<div class="tu-h"><b>Touch up</b> <span class="tu-sub">tap a tool, then tap or drag on the model</span></div>
      <div class="tu-row">${b('pick', '💧 Pick skin', tool === 'pick', 'Tap the model where the skin colour is right')}<span class="tu-sw" style="background:${pick ? hex(pick) : 'transparent'}" title="Picked colour"></span>
      ${b('paint', '🖌 Fix skin', tool === 'paint', 'Paint the picked colour on (hands, patches)')}${b('smooth', '〰 Smooth', tool === 'smooth', 'Even out a lump, dent or torn edge')}${b('fill', '🩹 Fill hole', tool === 'fill', 'Tap next to a small hole to close it')}</div>
      <label class="tu-row">Brush <input id="tu-size" type="range" min="1" max="10" step="0.5" value="${size}"> <span>${size}</span></label>
      <div class="tu-row">${b('undo', '↶ Undo')}${b('done', 'Done (turn the camera again)')}</div>
      <div class="tu-row"><input id="tu-note" placeholder="Note (optional)" maxlength="120">${b('save', '💾 Save as new version', false, 'Keeps the original model')}</div>
      <div class="tu-row tu-v">Versions: ${b('v0', 'Original', current === 0)}${versions.map(v => b('v' + v.n, v.note || 'Touch-up ' + v.n, current === v.n)).join('')}</div>
      <div class="tu-msg" role="status">${msg.replace(/[<>&]/g, '')}</div>`;
    el.querySelector('#tu-size').oninput = e => { size = +e.target.value; e.target.nextElementSibling.textContent = size; };
    for (const x of el.querySelectorAll('[data-tu]')) x.onclick = () => { const k = x.dataset.tu;
      if (k === 'undo') doUndo(); else if (k === 'done') { tool = null; down = false; held = null; grip(); chip(); draw(); }
      else if (k === 'save') save(); else if (k[0] === 'v' && /^v\d+$/.test(k)) restore(+k.slice(1)); else setTool(k); };
  }
  async function attach(r, a) {
    root = r; asset = a; P.clear(); undo.length = 0; tool = null; versions = []; current = 0; msg = ''; texCache.clear(); down = false; held = null; grip(); chip();
    if (!root) { el.hidden = true; return; }
    if (a) { try { const q = new URLSearchParams({ source: a.source, modelId: a.id }); const res = await fetch('/api/touchup?' + q, { credentials: 'same-origin' }); if (res.ok) { const j = await res.json(); versions = j.versions || []; current = j.current || 0; if (j.edits && root === r) { const n = apply(j.edits); msg = n ? `Touch-up version ${current} is on (Original shows the model without it).` : ''; } else if (j.stale) msg = 'A saved touch-up was made on an older copy of this model, so it is not shown.'; } } catch (e) { } }
    draw();
  }
  return { attach, edits, apply, setTool, get tool() { return tool; }, get picked() { return pick; }, pickColour: c => { pick = c; draw(); }, setSize: v => { size = v; draw(); }, _act: act, _hit: hitAt };
}
