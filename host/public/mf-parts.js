/* Tap a part, change how it looks (ModelForge, 2026-11-26).
   Tap or pick a part -> it lights up and opens as a layer with its own colour, finish (paint, gloss, matte, chrome,
   brushed metal, glass, tinted film, mirror lens, rubber), see-through, tint, shine, metal and show/hide.
   Changes touch only that part, never the geometry. They save as appearance versions on the server (appearance.mjs),
   with undo, redo, reset, show-original and restore. One-piece models (AI scans with no part names) fall back to
   picking an area by colour and shape around the tap. Part and look vocabulary is shared with Edit with instructions
   and the server through mf-look.mjs. */
import * as THREE from 'three';
import { FINISHES, resolveLook, niceName, alikeKey, kindOf, partKey, packTris, unpackTris, describeLook, isEmptyLook, linearToHex } from '/mf-look.mjs';

const css = document.createElement('link'); css.rel = 'stylesheet'; css.href = '/mf-parts.css?v=20261129s'; document.head.appendChild(css);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const clone = o => JSON.parse(JSON.stringify(o));
const GENERIC = /^(geometry|mesh|object|node|default|model|scene|group|material|tripo|rodin|hunyuan|untitled)?[_ .-]*\d*$/i;

/* Give every mesh a key that the server can find again in the GLB: node index + primitive index. Call right after loading. */
export function stampKeys(gltf) {
  const P = gltf?.parser, J = P?.json || {}, A = P?.associations;
  if (!A || !gltf.scene) return;
  gltf.scene.traverse(o => {
    if (!o.isMesh || o.userData.mfKey) return;
    let n = o, node = null;
    while (n) { const a = A.get(n); if (a && a.nodes != null) { node = a.nodes; break; } n = n.parent; }
    if (node == null) return;
    const a = A.get(o) || {};
    let prim = a.primitives;
    if (prim == null) { const sib = (n === o ? [o] : n.children.filter(c => c.isMesh && (A.get(c) || {}).nodes == null)); prim = Math.max(0, sib.indexOf(o)); }
    const nd = J.nodes?.[node] || {}, mesh = J.meshes?.[nd.mesh] || {}, pr = mesh.primitives?.[prim] || {};
    o.userData.mfKey = partKey(node, prim); o.userData.mfNode = node;
    o.userData.mfNodeName = nd.name || mesh.name || o.name || 'part ' + node;
    o.userData.mfMatName = J.materials?.[pr.material]?.name || '';
    o.userData.mfPrims = (mesh.primitives || []).length || 1;
  });
}

/* shown on screen: the mesh and every parent visible (layered people hide a whole outfit piece by its node) */
const shown = o => { for (let x = o; x; x = x.parent) if (!x.visible) return false; return true; };
const OVERLAY = () => new THREE.MeshBasicMaterial({ color: 0xff7a2e, transparent: true, opacity: 0.35, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, side: THREE.DoubleSide, toneMapped: false });

export class PartLooks {
  /* opts: { canvas, camera, controls, mount, origMaterial?(mesh), assign?(mesh, material), onSelect?(meshes), onPick?() } */
  constructor(opts) {
    this.o = opts; this.meshes = []; this.look = { parts: {}, regions: [] }; this.saved = '{"parts":{},"regions":[]}';
    this.undo = []; this.redo = []; this.pending = null; this.sel = null; this.compare = false; this.overlays = []; this.asset = null;
    this.saved = JSON.stringify(normal(this.look));
    this.mode = 'part'; this.spread = 0.4; this.addMore = false; this.versions = []; this.current = 0; this.seq = 0;
    this.ui(); this.tap();
    window.__mfLooks = this; // problem reports (mf-corrections.js) snapshot this viewer and find what a drawn mark circles
    this.lit = 0; // the picked part glows for about 1.5 s, then keeps a faint tint so its real colour shows; while a slider moves it goes clear
    const pulse = () => { requestAnimationFrame(pulse); if (!this.overlays.length) return; const t = performance.now() - this.lit;
      const a = performance.now() < (this.quiet || 0) ? 0 : t < 1600 ? 0.2 + 0.22 * (0.5 + 0.5 * Math.sin(t / 160)) : 0.07; for (const ov of this.overlays) { ov.material.opacity = a; ov.visible = shown(ov.userData.mfSrc); } };
    pulse();
  }

  /* ---------- attach to a shown model ---------- */
  async attach(object, gltf, asset, { readOnly = '' } = {}) {
    this.detach(); const seq = ++this.seq;
    if (gltf) stampKeys(gltf);
    this.object = object; this.asset = asset || null; this.readOnly = readOnly;
    this.meshes = []; object.traverse(o => { if (o.isMesh && o.userData.mfKey && !o.userData.mfOverlay) this.meshes.push(o); });
    for (const m of this.meshes) { const ud = m.userData; // userData survives a clone only as JSON, so anything that is not a real material/array is redone
      if (!ud.mfOrig?.isMaterial) { ud.mfOrig = this.o.origMaterial?.(m) || m.material; ud.mfOwn = null; ud.mfAreaMats = null; ud.mfSplit = null; ud.mfTriOrder = null; }
      if (!ArrayBuffer.isView(ud.mfOrigIndex)) ud.mfOrigIndex = m.geometry.index ? m.geometry.index.array.slice() : null;
      if (Array.isArray(ud.mfOrig)) ud.mfOrig = ud.mfOrig[0]; }
    const tris = m => (m.userData.mfOrigIndex ? m.userData.mfOrigIndex.length : m.geometry.attributes.position.count) / 3;
    const total = this.meshes.reduce((s, m) => s + tris(m), 0), big = this.meshes.slice().sort((a, b) => tris(b) - tris(a))[0];
    this.onePiece = !!big && (this.meshes.length === 1 || (tris(big) / total > 0.85 && GENERIC.test(big.userData.mfNodeName)));
    this.mode = this.onePiece ? 'area' : 'part';
    this.look = { parts: {}, regions: [] }; this.saved = JSON.stringify(normal(this.look)); this.undo = []; this.redo = []; this.sel = null; this.compare = false; this.versions = []; this.current = 0;
    this.el.hidden = !this.meshes.length;
    this.say(this.onePiece ? 'This model is one piece with no named parts, so a tap picks the area around it by its colour and shape. Use Spread to grow or shrink the area.' : 'Tap a part in the 3D view, or open All parts below.');
    this.render();
    if (this.asset && !readOnly) {
      try {
        const r = await fetch(`/api/appearance?source=${encodeURIComponent(asset.source)}&modelId=${encodeURIComponent(asset.id)}`, { cache: 'no-store' });
        const j = await r.json(); if (seq !== this.seq) return;
        if (!r.ok) throw new Error(j.error || 'Could not load saved looks.');
        this.versions = j.versions || []; this.current = j.current || 0;
        if (j.look) this.setLook(fromSaved(j.look), true);
      } catch (e) { if (seq === this.seq) this.say(e.message, true); }
      this.render();
    }
  }
  detach() {
    this.seq++; this.clearOverlays();
    for (const m of this.meshes) { const ud = m.userData; if (ud.mfOrigIndex && ud.mfSplit) { m.geometry.setIndex(new THREE.BufferAttribute(ud.mfOrigIndex.slice(), 1)); m.geometry.clearGroups(); ud.mfSplit = null; ud.mfTriOrder = null; } this.assign(m, ud.mfOrig); ud.mfOwn = null; ud.mfAreaMats = null; }
    this.meshes = []; this.object = null; this.sel = null; if (this.el) this.el.hidden = true; this.pin(false);
  }
  pin(on) {
    const el = this.o.pinEl; if (!el) return; on = on && matchMedia('(max-width: 860px)').matches;
    if (on && !this.ph) { this.ph = document.createElement('div'); this.ph.className = 'mfp-ph'; this.ph.style.height = el.offsetHeight + 'px'; el.before(this.ph); el.classList.add('mfp-pinned'); }
    else if (!on && this.ph) { el.classList.remove('mfp-pinned'); this.ph.remove(); this.ph = null; }
  }
  assign(m, mat) { if (this.o.assign) this.o.assign(m, mat); else m.material = mat; }
  /* the material a host should show for a mesh in its own "materials" mode */
  materialFor(m) { return m.userData.mfShown || null; }

  /* ---------- the look on screen ---------- */
  setLook(look, asSaved = false) { this.look = { parts: clone(look.parts), regions: look.regions.map(a => ({ ...a, tris: new Set(a.tris) })) }; if (asSaved) { this.saved = JSON.stringify(normal(this.look)); this.undo = []; this.redo = []; } this.apply(); this.render(); }
  apply() {
    const byPart = {}; for (const r of this.look.regions) (byPart[r.part] = byPart[r.part] || []).push(r);
    for (const m of this.meshes) {
      const ud = m.userData, key = ud.mfKey, pl = this.look.parts[key], areas = byPart[key] || [];
      if (this.compare) { if (ud.mfSplit) { m.geometry.setIndex(new THREE.BufferAttribute(ud.mfOrigIndex.slice(), 1)); m.geometry.clearGroups(); ud.mfSplit = null; ud.mfTriOrder = null; } ud.mfShown = ud.mfOrig; this.assign(m, ud.mfOrig); continue; }
      let base = ud.mfOrig;
      if (pl && !isEmptyLook(pl)) { ud.mfOwn = shownMat(ud, ud.mfOwn, pl); paint(ud.mfOwn, ud.mfOrig, pl); base = ud.mfOwn; }
      const sig = areas.map(a => a.id + ':' + a.tris.size).join('|');
      if (areas.length && ud.mfOrigIndex) {
        if (ud.mfSplit !== sig) { // rest first, then each area, as draw groups
          const nt = ud.mfOrigIndex.length / 3, owner = new Int16Array(nt).fill(-1); areas.forEach((a, i) => { for (const t of a.tris) if (t < nt && owner[t] < 0) owner[t] = i; });
          const idx = new (ud.mfOrigIndex.constructor)(ud.mfOrigIndex.length), order = new Int32Array(nt); let w = 0; m.geometry.clearGroups();
          for (let g = -1; g < areas.length; g++) { const start = w; for (let t = 0; t < nt; t++) if (owner[t] === g) { idx.set(ud.mfOrigIndex.subarray(t * 3, t * 3 + 3), w * 3); order[w++] = t; } if (w > start) m.geometry.addGroup(start * 3, (w - start) * 3, g + 1); }
          m.geometry.setIndex(new THREE.BufferAttribute(idx, 1)); ud.mfTriOrder = order; ud.mfSplit = sig;
        }
        ud.mfAreaMats = ud.mfAreaMats || {};
        const mats = [base, ...areas.map(a => { const mm = ud.mfAreaMats[a.id] = shownMat(ud, ud.mfAreaMats[a.id], a.look); paint(mm, ud.mfOrig, a.look); return mm; })];
        ud.mfShown = mats; this.assign(m, mats);
      } else {
        if (ud.mfSplit) { m.geometry.setIndex(new THREE.BufferAttribute(ud.mfOrigIndex.slice(), 1)); m.geometry.clearGroups(); ud.mfSplit = null; ud.mfTriOrder = null; }
        ud.mfShown = base; this.assign(m, base);
      }
    }
  }

  /* ---------- picking ---------- */
  tap() {
    const cv = this.o.canvas, ptrs = new Map(); let down = null;
    cv.addEventListener('pointerdown', e => { ptrs.set(e.pointerId, 1); down = ptrs.size === 1 ? { x: e.clientX, y: e.clientY, t: performance.now() } : null; });
    const up = e => { ptrs.delete(e.pointerId); if (!down || e.type !== 'pointerup') { if (!ptrs.size) down = null; return; }
      const d = down; down = null; if (Math.hypot(e.clientX - d.x, e.clientY - d.y) > 8 || performance.now() - d.t > 650 || !this.meshes.length) return;
      if (this.o.paused?.()) return; // another panel (painting) owns taps right now
      this.pickAt(e.clientX, e.clientY); };
    cv.addEventListener('pointerup', up); cv.addEventListener('pointercancel', up);
  }
  /* What is under a point of a snapshot (nx, ny in 0..1 of the canvas), seen from the camera the snapshot was taken
     with. local = the point in the part's own node space, so the server can find it in the GLB. */
  hitAt(nx, ny, camera = this.o.camera) {
    const ray = new THREE.Raycaster(); ray.setFromCamera(new THREE.Vector2(nx * 2 - 1, -ny * 2 + 1), camera);
    const h = ray.intersectObjects(this.meshes.filter(shown), false)[0]; if (!h) return null;
    const m = h.object, loc = m.worldToLocal(h.point.clone());
    return { name: m.userData.mfNodeName || m.name || '', node: Number.isInteger(m.userData.mfNode) ? m.userData.mfNode : null, nice: niceName(m.userData.mfNodeName || m.name || ''), point: h.point.toArray().map(v => +v.toFixed(4)), local: m.isSkinnedMesh ? null : loc.toArray().map(v => +v.toFixed(4)) };
  }
  snapCamera() { const c = this.o.camera.clone(); c.updateMatrixWorld(true); return c; }
  pickAt(x, y) {
    const r = this.o.canvas.getBoundingClientRect(), ray = new THREE.Raycaster();
    ray.setFromCamera(new THREE.Vector2((x - r.left) / r.width * 2 - 1, -(y - r.top) / r.height * 2 + 1), this.o.camera);
    for (const m of this.meshes) if (m.isSkinnedMesh) { m.computeBoundingSphere(); m.computeBoundingBox?.(); } // a rigged model's pose moves it away from its cached bounds (Stand, moves)
    const hits = ray.intersectObjects(this.meshes.filter(shown), false).filter(h => { const mt = Array.isArray(h.object.material) ? h.object.material[h.face?.materialIndex ?? 0] : h.object.material; return mt?.visible !== false || this.compare; });
    const h = hits[0];
    if (!h) { this.select(null); return; }
    if (this.o.controls) this.o.controls.autoRotate = false;
    const m = h.object, ud = m.userData, tri = ud.mfTriOrder ? ud.mfTriOrder[h.faceIndex] : h.faceIndex;
    if (this.mode === 'part') {
      const inArea = this.look.regions.find(a => a.part === ud.mfKey && a.tris.has(tri));
      if (inArea) return this.select({ type: 'area', id: inArea.id });
      return this.select({ type: 'parts', keys: [ud.mfKey], scope: 'piece', base: ud.mfKey });
    }
    // area mode: grow an area from the tapped triangle
    const grown = growArea(m, tri, this.spread);
    if (!grown.size) return;
    const cur = this.sel?.type === 'area' ? this.look.regions.find(a => a.id === this.sel.id) : null;
    if (cur && this.addMore && cur.part === ud.mfKey) { this.mutate(() => { for (const t of grown) cur.tris.add(t); cur.seed.push(tri); }); this.highlight(); this.say(`Added to ${cur.label}: now ${cur.tris.size.toLocaleString()} triangles.`); return; }
    const hit = this.look.regions.find(a => a.part === ud.mfKey && a.tris.has(tri));
    if (hit && !this.addMore) return this.select({ type: 'area', id: hit.id });
    const n = this.look.regions.reduce((mx, a) => Math.max(mx, +String(a.id).replace(/\D/g, '') || 0), 0) + 1;
    const area = { id: 'a' + n, part: ud.mfKey, tris: grown, seed: [tri], label: 'Area ' + n, look: {} };
    this.mutate(() => this.look.regions.push(area));
    this.select({ type: 'area', id: area.id });
    this.say(`Picked ${area.label} (${grown.size.toLocaleString()} triangles${grown.piece ? ', a separate piece of the model, taken whole' : ''}). Change its look below. Spread grows or shrinks it; “Add more spots” lets you tap more places into it.`);
  }
  selectMeshes(meshes) { const keys = meshes.map(m => m.userData.mfKey).filter(Boolean); this.select(keys.length ? { type: 'parts', keys, scope: keys.length > 1 ? 'whole' : 'piece', base: keys[0] } : null, true); }
  select(sel, fromHost = false) {
    this.sel = sel; this.highlight(); this.render();
    if (!fromHost) this.o.onSelect?.(sel?.type === 'parts' ? this.meshes.filter(m => sel.keys.includes(m.userData.mfKey)) : sel?.type === 'area' ? this.meshes.filter(m => m.userData.mfKey === this.look.regions.find(a => a.id === sel.id)?.part) : []);
    this.pin(!!sel); // phones: the 3D view stays on screen above the controls while a part is picked
  }
  scopeKeys(scope) {
    const b = this.meshes.find(m => m.userData.mfKey === this.sel.base); if (!b) return [];
    const ud = b.userData;
    if (scope === 'whole') return this.meshes.filter(m => m.userData.mfKey.split('.')[0] === ud.mfKey.split('.')[0]).map(m => m.userData.mfKey);
    if (scope === 'alike') { const ak = alikeKey(ud.mfNodeName), p = ud.mfKey.split('.')[1]; return this.meshes.filter(m => alikeKey(m.userData.mfNodeName) === ak && m.userData.mfKey.split('.')[1] === p && m.userData.mfMatName === ud.mfMatName).map(m => m.userData.mfKey); }
    if (scope === 'alikeWhole') { const ak = alikeKey(ud.mfNodeName); return this.meshes.filter(m => alikeKey(m.userData.mfNodeName) === ak).map(m => m.userData.mfKey); }
    return [ud.mfKey];
  }
  clearOverlays() { for (const ov of this.overlays) { ov.parent?.remove(ov); ov.geometry.dispose?.(); ov.material.dispose(); } this.overlays = []; }
  highlight() {
    this.lit = performance.now(); this.clearOverlays(); const s = this.sel; if (!s || !this.object) return;
    const add = (m, tris) => {
      const g = new THREE.BufferGeometry(); for (const [k, a] of Object.entries(m.geometry.attributes)) g.setAttribute(k, a);
      const src = m.userData.mfOrigIndex;
      if (tris) { const list = [...tris], I = new Uint32Array(list.length * 3); list.forEach((t, i) => { if (src) I.set(src.subarray(t * 3, t * 3 + 3), i * 3); else I.set([t * 3, t * 3 + 1, t * 3 + 2], i * 3); }); g.setIndex(new THREE.BufferAttribute(I, 1)); }
      else if (src) g.setIndex(new THREE.BufferAttribute(src, 1));
      let ov;
      if (m.isSkinnedMesh) { ov = new THREE.SkinnedMesh(g, OVERLAY()); ov.bind(m.skeleton, m.bindMatrix); m.parent.add(ov); ov.position.copy(m.position); ov.quaternion.copy(m.quaternion); ov.scale.copy(m.scale); }
      else { ov = new THREE.Mesh(g, OVERLAY()); m.add(ov); }
      ov.userData.mfOverlay = true; ov.userData.mfSrc = m; ov.raycast = () => {}; ov.renderOrder = 999; ov.frustumCulled = false; this.overlays.push(ov);
    };
    if (s.type === 'parts') for (const m of this.meshes) { if (s.keys.includes(m.userData.mfKey)) add(m, null); }
    else { const a = this.look.regions.find(x => x.id === s.id); const m = a && this.meshes.find(x => x.userData.mfKey === a.part); if (m) add(m, a.tris); }
  }

  /* ---------- changes, undo, redo ---------- */
  mutate(fn, live = false) { if (live) this.quiet = performance.now() + 1200; if (!this.pending) this.pending = this.snapshot(); fn(); this.apply(); if (!live) this.commit(); else this.renderButtons(); }
  commit() { if (!this.pending) return; const now = this.snapshot(); if (now !== this.pending) { this.undo.push(this.pending); this.redo = []; } this.pending = null; this.render(); }
  snapshot() { return JSON.stringify({ parts: this.look.parts, regions: this.look.regions.map(a => ({ ...a, tris: [...a.tris] })) }); }
  restoreSnap(s) { const j = JSON.parse(s); this.look = { parts: j.parts, regions: j.regions.map(a => ({ ...a, tris: new Set(a.tris) })) }; if (this.sel?.type === 'area' && !this.look.regions.some(a => a.id === this.sel.id)) this.sel = null; this.apply(); this.highlight(); this.render(); }
  targets() { // the looks the panel edits right now
    const s = this.sel; if (!s) return [];
    if (s.type === 'area') { const a = this.look.regions.find(x => x.id === s.id); return a ? [a.look] : []; }
    return s.keys.map(k => this.look.parts[k] = this.look.parts[k] || {});
  }
  set(field, value, live = false) {
    this.mutate(() => { for (const l of this.targets()) {
      if (value == null || value === false) delete l[field]; else l[field] = value;
      if (field === 'finish' && value) { delete l.color; delete l.gloss; delete l.metal; delete l.opacity; delete l.tint; delete l.keepTexture; }
    } this.prune(); }, live);
  }
  prune() { for (const [k, l] of Object.entries(this.look.parts)) if (isEmptyLook(l) && !(this.sel?.type === 'parts' && this.sel.keys.includes(k))) delete this.look.parts[k]; }

  /* ---------- saving ---------- */
  savedDoc() {
    const parts = {}; for (const [k, l] of Object.entries(this.look.parts)) if (!isEmptyLook(l)) parts[k] = l;
    const names = {}; for (const m of this.meshes) if (parts[m.userData.mfKey]) names[m.userData.mfKey] = this.nameOf(m);
    return { parts, regions: this.look.regions.filter(a => a.tris.size && !isEmptyLook(a.look)).map(a => ({ id: a.id, part: a.part, tris: packTris([...a.tris]), label: a.label, look: a.look })), names };
  }
  dirty() { return JSON.stringify(normal(this.look)) !== this.saved; }
  async save() {
    if (!this.asset || this.readOnly) return;
    const note = this.el.querySelector('.mfp-note').value.trim(), btn = this.el.querySelector('.mfp-save'); btn.disabled = true; this.say('Saving the look…');
    try {
      const r = await fetch('/api/appearance', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-MF': '1' }, body: JSON.stringify({ source: this.asset.source, modelId: this.asset.id, sourceSha256: this.asset.sha256, note, look: this.savedDoc() }) });
      const j = await r.json(); if (!r.ok) throw new Error(j.error || 'Could not save.');
      this.versions = j.versions; this.current = j.current; this.saved = JSON.stringify(normal(this.look)); this.el.querySelector('.mfp-note').value = '';
      this.say(`Saved as look ${j.current}. The model's shape is unchanged; only the looks of the parts you changed are stored.`);
    } catch (e) { this.say(e.message, true); }
    finally { btn.disabled = false; this.render(); }
  }
  async restore(n) {
    if (!this.asset) return;
    try {
      const r = await fetch('/api/appearance/restore', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-MF': '1' }, body: JSON.stringify({ source: this.asset.source, modelId: this.asset.id, version: n }) });
      const j = await r.json(); if (!r.ok) throw new Error(j.error || 'Could not restore.');
      this.current = j.current; this.sel = null; this.setLook(j.look ? fromSaved(j.look) : { parts: {}, regions: [] }, true);
      this.say(n ? `Look ${n} is the current look again. Nothing was deleted.` : 'Back to the original look. Your saved looks are still in the list.');
    } catch (e) { this.say(e.message, true); }
  }

  /* ---------- panel ---------- */
  nameOf(m) { const ud = m.userData; const n = niceName(ud.mfNodeName); return ud.mfPrims > 1 && ud.mfMatName ? `${n} · ${niceName(ud.mfMatName).toLowerCase()}` : n; }
  say(t, bad = false) { const el = this.el?.querySelector('.mfp-msg'); if (el) { el.textContent = t; el.classList.toggle('bad', !!bad); } }
  ui() {
    const el = this.el = document.createElement('section'); el.className = 'mfp'; el.hidden = true;
    el.innerHTML = `<div class="mfp-head"><b>Parts and looks</b><div class="mfp-mode" role="group" aria-label="What a tap picks"><span>Tap picks</span><button type="button" data-mode="part">Whole parts</button><button type="button" data-mode="area">An area</button></div></div>
<p class="mfp-msg" role="status"></p>
<div class="mfp-sel" hidden>
 <div class="mfp-title"><span class="mfp-sw"></span><b class="mfp-name"></b><small class="mfp-what"></small></div>
 <div class="mfp-scope" role="group" aria-label="Which parts change"></div>
 <div class="mfp-area" hidden><label class="mfp-row"><span>Spread</span><input type="range" class="mfp-spread" min="0" max="100" value="40"><output></output></label><div class="mfp-chips"><button type="button" class="mfp-more">Add more spots</button><button type="button" class="mfp-rename">Rename</button><button type="button" class="mfp-delarea">Remove area</button></div></div>
 <div class="mfp-chips mfp-fin" role="group" aria-label="Finish">${Object.entries(FINISHES).map(([k, f]) => `<button type="button" data-fin="${k}">${esc(f.label)}</button>`).join('')}</div>
 <label class="mfp-row"><span>Colour</span><input type="color" class="mfp-color" value="#888888"><button type="button" class="mfp-nocolor">Original colour</button></label>
 <label class="mfp-row"><span>See-through</span><input type="range" class="mfp-op" min="0" max="95" value="0"><output></output></label>
 <label class="mfp-row"><span>Tint</span><input type="range" class="mfp-tint" min="0" max="100" value="0"><output></output></label>
 <label class="mfp-row"><span>Shine</span><input type="range" class="mfp-gloss" min="0" max="100" value="50"><output></output></label>
 <label class="mfp-row"><span>Metal</span><input type="range" class="mfp-metal" min="0" max="100" value="0"><output></output></label>
 <label class="mfp-check mfp-keepwrap"><input type="checkbox" class="mfp-keep"> Keep the picture detail under the new colour</label>
 <div class="mfp-chips"><button type="button" class="mfp-hide">Hide</button><button type="button" class="mfp-reset">Reset this</button><button type="button" class="mfp-describe">Describe a change…</button><button type="button" class="mfp-done">Done</button></div>
</div>
<div class="mfp-chips mfp-bar"><button type="button" class="mfp-undo">Undo</button><button type="button" class="mfp-redo">Redo</button><button type="button" class="mfp-cmp" aria-pressed="false">Show original</button><button type="button" class="mfp-resetall">Reset all</button></div>
<div class="mfp-savebar"><input type="text" class="mfp-note" maxlength="120" placeholder="Name this look (optional), e.g. Chrome mirror, red wheels"><button type="button" class="mfp-save primary">Save look</button><select class="mfp-versions" aria-label="Saved looks"></select></div>
<p class="mfp-ro note" hidden></p>
<p class="mfp-export note" hidden></p>
<details class="mfp-list"><summary>All parts</summary><input type="search" class="mfp-filter" placeholder="Find a part"><div class="mfp-rows"></div></details>`;
    (this.o.mount || document.body).appendChild(el);
    const q = s => el.querySelector(s);
    el.addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      if (b.dataset.mode) { this.mode = b.dataset.mode; this.say(this.mode === 'area' ? 'A tap now picks the area around it by colour and shape (for example the lenses of a pair of glasses, or a stripe).' : 'A tap now picks a whole part.'); this.render(); }
      else if (b.dataset.fin) this.set('finish', this.cur()?.finish === b.dataset.fin ? null : b.dataset.fin);
      else if (b.dataset.scope) { this.sel = { ...this.sel, keys: this.scopeKeys(b.dataset.scope), scope: b.dataset.scope }; const src = this.look.parts[this.sel.base]; if (src && !isEmptyLook(src)) this.mutate(() => { for (const k of this.sel.keys) this.look.parts[k] = clone(src); }); this.highlight(); this.render(); this.o.onSelect?.(this.meshes.filter(m => this.sel.keys.includes(m.userData.mfKey))); }
      else if (b.dataset.pick) { const [type, id] = b.dataset.pick.split(':'); this.select(type === 'area' ? { type: 'area', id } : { type: 'parts', keys: [id], scope: 'piece', base: id }); }
      else if (b.dataset.eye) { const k = b.dataset.eye; this.mutate(() => { const l = this.look.parts[k] = this.look.parts[k] || {}; if (l.hidden) delete l.hidden; else l.hidden = true; this.prune(); }); }
    });
    q('.mfp-color').addEventListener('input', e => this.set('color', e.target.value, true)); q('.mfp-color').addEventListener('change', () => this.commit());
    q('.mfp-nocolor').onclick = () => this.set('color', null);
    const slider = (cls, field, conv) => { const i = q(cls); i.addEventListener('input', () => this.set(field, conv(+i.value), true)); i.addEventListener('change', () => this.commit()); };
    slider('.mfp-op', 'opacity', v => v ? 1 - v / 100 : null); slider('.mfp-tint', 'tint', v => v ? v / 100 : null); slider('.mfp-gloss', 'gloss', v => v / 100); slider('.mfp-metal', 'metal', v => v / 100);
    q('.mfp-keep').onchange = e => this.set('keepTexture', e.target.checked);
    q('.mfp-hide').onclick = () => this.set('hidden', !this.cur()?.hidden);
    q('.mfp-reset').onclick = () => this.mutate(() => { for (const l of this.targets()) for (const k of Object.keys(l)) delete l[k]; this.prune(); });
    q('.mfp-done').onclick = () => this.select(null);
    q('.mfp-describe').onclick = () => { const n = q('.mfp-name').textContent; window.mfCorrections?.open?.(`The ${n.toLowerCase()} `); };
    q('.mfp-undo').onclick = () => { const s = this.undo.pop(); if (s == null) return; this.redo.push(this.snapshot()); this.restoreSnap(s); };
    q('.mfp-redo').onclick = () => { const s = this.redo.pop(); if (s == null) return; this.undo.push(this.snapshot()); this.restoreSnap(s); };
    q('.mfp-cmp').onclick = () => { this.compare = !this.compare; this.apply(); this.render(); this.say(this.compare ? 'Showing the original look. Tap Show my changes to go back.' : 'Showing your changes.'); };
    q('.mfp-resetall').onclick = () => { this.mutate(() => { this.look = { parts: {}, regions: [] }; }); this.sel = null; this.highlight(); this.render(); this.say('Every part is back to the look it was saved with on the model. Undo brings your changes back; Save look keeps this.'); };
    q('.mfp-save').onclick = () => this.save();
    q('.mfp-versions').onchange = e => { const v = e.target.value; if (v === '') return; if (this.dirty() && !confirm('You have changes that are not saved. Switch looks anyway?')) { this.render(); return; } this.restore(+v); };
    const sp = q('.mfp-spread'); sp.addEventListener('input', () => { this.spread = +sp.value / 100; sp.nextElementSibling.textContent = sp.value + '%'; });
    sp.addEventListener('change', () => { const a = this.curArea(); if (!a) return; const m = this.meshes.find(x => x.userData.mfKey === a.part); if (!m) return; this.mutate(() => { const t = new Set(); for (const s of a.seed) for (const x of growArea(m, s, this.spread)) t.add(x); a.tris = t; }); this.highlight(); this.say(`${a.label}: ${a.tris.size.toLocaleString()} triangles.`); });
    q('.mfp-more').onclick = () => { this.addMore = !this.addMore; this.render(); this.say(this.addMore ? 'Tap more places on the model to add them to this area. Tap Add more spots again to stop.' : 'Taps pick a new area again.'); };
    q('.mfp-rename').onclick = () => { const a = this.curArea(); if (!a) return; const n = prompt('Name for this area', a.label); if (n && n.trim()) this.mutate(() => { a.label = n.trim().slice(0, 60); }); };
    q('.mfp-delarea').onclick = () => { const a = this.curArea(); if (!a) return; this.mutate(() => { this.look.regions = this.look.regions.filter(x => x !== a); }); this.select(null); };
    q('.mfp-filter').addEventListener('input', () => this.renderList());
  }
  cur() { return this.targets()[0] || null; }
  curArea() { return this.sel?.type === 'area' ? this.look.regions.find(a => a.id === this.sel.id) : null; }
  renderButtons() {
    const q = s => this.el.querySelector(s), dirty = this.dirty();
    q('.mfp-undo').disabled = !this.undo.length && !this.pending; q('.mfp-redo').disabled = !this.redo.length;
    q('.mfp-cmp').textContent = this.compare ? 'Show my changes' : 'Show original'; q('.mfp-cmp').setAttribute('aria-pressed', String(this.compare)); q('.mfp-cmp').classList.toggle('on', this.compare);
    q('.mfp-save').disabled = !this.asset || !!this.readOnly || !dirty; q('.mfp-save').textContent = dirty ? 'Save look' : 'Saved';
    q('.mfp-resetall').disabled = !Object.keys(this.look.parts).length && !this.look.regions.length;
  }
  render() {
    if (!this.el) return; const q = s => this.el.querySelector(s);
    this.el.querySelectorAll('[data-mode]').forEach(b => b.classList.toggle('on', b.dataset.mode === this.mode));
    const s = this.sel, box = q('.mfp-sel'); box.hidden = !s;
    if (s) {
      const area = this.curArea(), base = area ? this.meshes.find(m => m.userData.mfKey === area.part) : this.meshes.find(m => m.userData.mfKey === s.base);
      const l = this.cur() || {}, mat = base?.userData.mfOrig, origHex = mat?.color ? '#' + mat.color.getHexString() : '#888888';
      q('.mfp-name').textContent = area ? area.label : s.keys.length > 1 ? `${base ? this.nameOf(base) : 'Part'} + ${s.keys.length - 1} more` : base ? this.nameOf(base) : 'Part';
      q('.mfp-what').textContent = area ? `area of ${base ? this.nameOf(base) : 'the model'} · ${area.tris.size.toLocaleString()} triangles · ${describeLook(l)}` : `${kindName(kindOf(base?.userData.mfNodeName, base?.userData.mfMatName))} · ${describeLook(l)}`;
      q('.mfp-sw').style.background = l.color || (l.finish && FINISHES[l.finish].color) || origHex;
      const sc = q('.mfp-scope'); sc.hidden = !!area;
      if (!area && base) {
        const opts = [['piece', 'This piece'], ['whole', 'Whole ' + niceName(base.userData.mfNodeName).toLowerCase()], ['alike', 'All alike'], ['alikeWhole', 'All alike, whole']];
        const seen = new Set(), btns = [];
        for (const [k, t] of opts) { const keys = this.scopeKeys(k), sig = keys.sort().join(); if (seen.has(sig)) continue; seen.add(sig); btns.push(`<button type="button" data-scope="${k}" class="${s.scope === k ? 'on' : ''}">${esc(t)}${keys.length > 1 ? ` (${keys.length})` : ''}</button>`); }
        sc.innerHTML = btns.length > 1 ? btns.join('') : ''; sc.hidden = btns.length < 2;
      }
      q('.mfp-area').hidden = !area; q('.mfp-more').classList.toggle('on', this.addMore);
      const sp = q('.mfp-spread'); sp.value = Math.round(this.spread * 100); sp.nextElementSibling.textContent = sp.value + '%';
      this.el.querySelectorAll('[data-fin]').forEach(b => b.classList.toggle('on', l.finish === b.dataset.fin));
      const r = resolveLook(baseOf(mat), l);
      q('.mfp-color').value = l.color || linearToHex(r.color);
      const set = (cls, v) => { const i = q(cls); i.value = v; i.nextElementSibling.textContent = Math.round(v) + '%'; };
      set('.mfp-op', Math.round((1 - r.opacity) * 100)); set('.mfp-tint', Math.round((l.tint ?? FINISHES[l.finish]?.tint ?? 0) * 100)); set('.mfp-gloss', Math.round((1 - r.rough) * 100)); set('.mfp-metal', Math.round(r.metal * 100));
      const textured = !!mat?.map; q('.mfp-keepwrap').hidden = !textured; q('.mfp-keep').checked = r.keepMap;
      q('.mfp-hide').textContent = l.hidden ? 'Show' : 'Hide'; q('.mfp-hide').classList.toggle('on', !!l.hidden);
      q('.mfp-describe').hidden = !!area || !window.mfCorrections?.open || !this.asset;
    }
    const ro = q('.mfp-ro'); ro.hidden = !(this.readOnly || !this.asset); ro.textContent = this.readOnly || 'You can try looks here, but this model cannot be saved from this page.';
    const vs = q('.mfp-versions'); vs.hidden = !this.asset || !!this.readOnly;
    vs.innerHTML = `<option value="">Saved looks…</option><option value="0">Original look${this.current === 0 ? ' (current)' : ''}</option>` + this.versions.slice().reverse().map(v => `<option value="${v.n}">Look ${v.n}: ${esc(v.note)}${v.n === this.current ? ' (current)' : ''} · ${new Date(v.created).toLocaleDateString()}</option>`).join('');
    vs.value = '';
    const ex = q('.mfp-export'); ex.hidden = !this.asset || !!this.readOnly || !this.current;
    if (this.asset && this.current) { const qs = `source=${encodeURIComponent(this.asset.source)}&modelId=${encodeURIComponent(this.asset.id)}`; ex.innerHTML = `For the game: <a href="/api/appearance/glb?${qs}" download>GLB with look ${this.current}</a> · <a href="/api/appearance/options?${qs}" target="_blank" rel="noopener">colour options (JSON)</a>`; }
    this.renderButtons(); this.renderList();
  }
  renderList() {
    const q = s => this.el.querySelector(s), f = q('.mfp-filter').value.trim().toLowerCase();
    const rows = this.meshes.map(m => ({ m, name: this.nameOf(m), key: m.userData.mfKey })).filter(r => !f || r.name.toLowerCase().includes(f));
    q('.mfp-list summary').textContent = `All parts (${this.meshes.length}${this.look.regions.length ? ` + ${this.look.regions.length} area${this.look.regions.length > 1 ? 's' : ''}` : ''})`;
    const selKeys = this.sel?.type === 'parts' ? this.sel.keys : [];
    q('.mfp-rows').innerHTML = this.look.regions.map(a => `<div class="mfp-r${this.sel?.id === a.id ? ' sel' : ''}"><button type="button" class="mfp-rn" data-pick="area:${esc(a.id)}"><span class="mfp-sw" style="background:${esc(a.look.color || FINISHES[a.look.finish]?.color || '#999')}"></span>${esc(a.label)}<small>${esc(describeLook(a.look))}</small></button></div>`).join('') +
      rows.map(r => { const l = this.look.parts[r.key] || {}, o = r.m.userData.mfOrig; return `<div class="mfp-r${selKeys.includes(r.key) ? ' sel' : ''}"><button type="button" class="mfp-rn" data-pick="part:${esc(r.key)}"><span class="mfp-sw" style="background:${esc(l.color || FINISHES[l.finish]?.color || (o?.color ? '#' + o.color.getHexString() : '#999'))}"></span>${esc(r.name)}${isEmptyLook(l) ? '' : `<small>${esc(describeLook(l))}</small>`}</button><button type="button" class="mfp-eye${l.hidden ? ' off' : ''}" data-eye="${esc(r.key)}" aria-label="${l.hidden ? 'Show' : 'Hide'} ${esc(r.name)}">${l.hidden ? 'Show' : 'Hide'}</button></div>`; }).join('');
  }
}

function kindName(k) { return { glass: 'glass', wheel: 'wheel', mirror: 'mirror', lamp: 'lamp', chrome: 'trim', paint: 'body panel', skin: 'surface', part: 'part' }[k] || 'part'; }
function baseOf(mat) {
  if (!mat) return { color: [0.5, 0.5, 0.5], opacity: 1, metal: 0, rough: 0.5, hasMap: false, clearcoat: 0, clearcoatRoughness: 0 };
  return { color: mat.color ? [mat.color.r, mat.color.g, mat.color.b] : [1, 1, 1], opacity: mat.opacity ?? 1, metal: mat.metalness ?? 0, rough: mat.roughness ?? 0.5, hasMap: !!mat.map, clearcoat: mat.clearcoat ?? 0, clearcoatRoughness: mat.clearcoatRoughness ?? 0 };
}
/* A clear coat is a physical-material property. MeshStandardMaterial drops it, which is why a wrap looked like flat paint. */
function shownMat(ud, prev, look) {
  const need = (FINISHES[look?.finish]?.clearcoat || 0) > 0 && ud.mfOrig?.isMeshStandardMaterial && !ud.mfOrig.isMeshPhysicalMaterial;
  if (need) {
    if (prev?.isMeshPhysicalMaterial) return prev;
    const p = new THREE.MeshPhysicalMaterial();
    THREE.MeshStandardMaterial.prototype.copy.call(p, ud.mfOrig);
    return p;
  }
  if (prev && !(prev.isMeshPhysicalMaterial && !ud.mfOrig.isMeshPhysicalMaterial)) return prev;
  return ud.mfOrig.clone();
}
/* Put a look onto a three.js material clone (orig stays untouched). */
function paint(mat, orig, look) {
  const r = resolveLook(baseOf(orig), look || {});
  if (mat.color) mat.color.setRGB(r.color[0], r.color[1], r.color[2]);
  if ('metalness' in mat) mat.metalness = r.metal;
  if ('roughness' in mat) mat.roughness = r.rough;
  const map = r.keepMap ? orig.map : null; if (mat.map !== map) { mat.map = map; mat.needsUpdate = true; }
  if ('metalnessMap' in mat) { const mm = r.metal > 0.5 && !look?.keepTexture ? null : orig.metalnessMap; if (mat.metalnessMap !== mm) { mat.metalnessMap = mm; mat.roughnessMap = mm ? orig.roughnessMap : null; mat.needsUpdate = true; } }
  if ('clearcoat' in mat) mat.clearcoat = r.clearcoat;
  if ('clearcoatRoughness' in mat) mat.clearcoatRoughness = r.clearcoatRoughness;
  if ('envMapIntensity' in mat) mat.envMapIntensity = 1; /* the natural-light preset supplies the reflections; do not scale them per part */
  const tr = r.transparent || orig.transparent; if (mat.transparent !== tr) { mat.transparent = tr; mat.needsUpdate = true; }
  mat.opacity = r.transparent ? r.opacity : orig.opacity; mat.depthWrite = r.transparent ? false : orig.depthWrite;
  if (r.transparent) mat.side = THREE.DoubleSide; else mat.side = orig.side;
  if ('transmission' in mat && r.transparent) mat.transmission = 0;
  mat.visible = !r.hidden;
}
/* Saved look (packed areas) <-> working look (areas as Sets) */
function fromSaved(j) { return { parts: clone(j.parts || {}), regions: (j.regions || []).map(a => ({ id: a.id, part: a.part, label: a.label, look: a.look || {}, tris: new Set(unpackTris(a.tris)), seed: [] })) }; }
function normal(l) { const parts = {}; for (const k of Object.keys(l.parts).sort()) if (!isEmptyLook(l.parts[k])) parts[k] = l.parts[k]; return { parts, regions: l.regions.filter(a => a.tris.size).map(a => ({ id: a.id, part: a.part, label: a.label, look: a.look, n: a.tris.size, h: [...a.tris].reduce((h, t) => (h * 31 + t) | 0, 7) })) }; }

/* ---------- areas: grow from a tapped triangle over neighbours of similar colour and smooth surface ---------- */
const TOPO = new WeakMap();
function topo(m) {
  let T = TOPO.get(m.geometry); if (T && T.src === m.userData.mfOrigIndex) return T;
  const g = m.geometry, P = g.attributes.position, idx = m.userData.mfOrigIndex, nt = (idx ? idx.length : P.count) / 3, v = (t, c) => idx ? idx[t * 3 + c] : t * 3 + c;
  g.computeBoundingBox(); const diag = g.boundingBox.getSize(new THREE.Vector3()).length() || 1, q = diag * 1e-5;
  const weld = new Map(), wid = new Int32Array(P.count);
  for (let i = 0; i < P.count; i++) { const k = Math.round(P.getX(i) / q) + ',' + Math.round(P.getY(i) / q) + ',' + Math.round(P.getZ(i) / q); let w = weld.get(k); if (w == null) weld.set(k, w = weld.size); wid[i] = w; }
  const N = new Float32Array(nt * 3), C = new Float32Array(nt * 3), edges = new Map(), a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  for (let t = 0; t < nt; t++) {
    a.fromBufferAttribute(P, v(t, 0)); b.fromBufferAttribute(P, v(t, 1)); c.fromBufferAttribute(P, v(t, 2));
    C[t * 3] = (a.x + b.x + c.x) / 3; C[t * 3 + 1] = (a.y + b.y + c.y) / 3; C[t * 3 + 2] = (a.z + b.z + c.z) / 3;
    const n = b.clone().sub(a).cross(c.clone().sub(a)).normalize(); N[t * 3] = n.x; N[t * 3 + 1] = n.y; N[t * 3 + 2] = n.z;
    for (let e = 0; e < 3; e++) { const x = wid[v(t, e)], y = wid[v(t, (e + 1) % 3)], k = x < y ? x * 4194304 + y : y * 4194304 + x; const l = edges.get(k); if (l) l.push(t); else edges.set(k, [t]); }
  }
  const nb = Array.from({ length: nt }, () => []); for (const l of edges.values()) if (l.length < 6) for (const s of l) for (const u of l) if (s !== u) nb[s].push(u);
  // colour of each triangle: vertex colours, else the texture under it, else none
  let col = null; const ca = g.attributes.color, uv = g.attributes.uv, img = m.userData.mfOrig?.map?.image;
  if (ca) { col = new Float32Array(nt * 3); for (let t = 0; t < nt; t++) for (let k = 0; k < 3; k++) col[t * 3 + k] = (ca.getComponent(v(t, 0), k) + ca.getComponent(v(t, 1), k) + ca.getComponent(v(t, 2), k)) / 3; }
  else if (uv && img && img.width) {
    try {
      const s = Math.min(1, 1024 / Math.max(img.width, img.height)), w = Math.max(1, Math.round(img.width * s)), h = Math.max(1, Math.round(img.height * s));
      const cv = document.createElement('canvas'); cv.width = w; cv.height = h; const x = cv.getContext('2d', { willReadFrequently: true }); x.drawImage(img, 0, 0, w, h); const px = x.getImageData(0, 0, w, h).data;
      col = new Float32Array(nt * 3); const flip = m.userData.mfOrig.map.flipY;
      for (let t = 0; t < nt; t++) { let uu = 0, vv = 0; for (let k = 0; k < 3; k++) { uu += uv.getX(v(t, k)); vv += uv.getY(v(t, k)); } uu = ((uu / 3) % 1 + 1) % 1; vv = ((vv / 3) % 1 + 1) % 1; if (flip) vv = 1 - vv;
        const i = (Math.min(h - 1, Math.floor(vv * h)) * w + Math.min(w - 1, Math.floor(uu * w))) * 4; col[t * 3] = px[i] / 255; col[t * 3 + 1] = px[i + 1] / 255; col[t * 3 + 2] = px[i + 2] / 255; }
    } catch { col = null; }
  }
  // separate pieces inside the one mesh (glasses, buttons, tusks): connected triangles
  const comp = new Int32Array(nt).fill(-1), compSize = []; for (let t0 = 0; t0 < nt; t0++) { if (comp[t0] >= 0) continue; const id = compSize.length, st = [t0]; comp[t0] = id; let n = 0; while (st.length) { const t = st.pop(); n++; for (const u of nb[t]) if (comp[u] < 0) { comp[u] = id; st.push(u); } } compSize.push(n); }
  T = { src: idx, nt, N, C, nb, col, diag, comp, compSize }; TOPO.set(g, T); return T;
}
export function growArea(m, seed, spread) {
  const T = topo(m); if (seed == null || seed < 0 || seed >= T.nt) return new Set();
  const tol = 0.05 + 0.4 * spread, cosA = Math.cos((15 + 65 * spread) * Math.PI / 180), rad2 = (T.diag * (0.05 + 0.8 * spread)) ** 2;
  // a small separate piece (a lens, a frame, a button) is taken whole: it is its own part in all but name
  const ci = T.comp[seed]; if (T.compSize[ci] < T.nt * 0.15 && spread >= 0.25) { const out = new Set(); for (let t = 0; t < T.nt; t++) if (T.comp[t] === ci) out.add(t); out.piece = true; return out; }
  const { N, C, nb, col } = T, out = new Set([seed]), stack = [seed], sc = col ? [col[seed * 3], col[seed * 3 + 1], col[seed * 3 + 2]] : null;
  while (stack.length) {
    const t = stack.pop();
    for (const u of nb[t]) {
      if (out.has(u)) continue;
      if (N[t * 3] * N[u * 3] + N[t * 3 + 1] * N[u * 3 + 1] + N[t * 3 + 2] * N[u * 3 + 2] < cosA) continue;
      if ((C[u * 3] - C[seed * 3]) ** 2 + (C[u * 3 + 1] - C[seed * 3 + 1]) ** 2 + (C[u * 3 + 2] - C[seed * 3 + 2]) ** 2 > rad2) continue;
      if (sc && Math.hypot(col[u * 3] - sc[0], col[u * 3 + 1] - sc[1], col[u * 3 + 2] - sc[2]) > tol) continue;
      out.add(u); stack.push(u);
    }
  }
  // close pinholes: a triangle with two or more neighbours inside joins (texture speckle leaves gaps)
  for (let pass = 0; pass < 2; pass++) { const add = []; for (const t of out) for (const u of nb[t]) if (!out.has(u) && nb[u].filter(x => out.has(x)).length >= 2) add.push(u); for (const u of add) out.add(u); }
  return out;
}
