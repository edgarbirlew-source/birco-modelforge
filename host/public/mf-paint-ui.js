/* ModelForge creature paint panel (Workbench). Kid-friendly: big part buttons, a big palette, ready-made looks, a
   Fade slider, spots and stripes, tap the animal to pick a part, live preview, undo, and saved looks that reapply to
   any animal. The maths lives in mf-paint.mjs (shared with the game). Geometry is never changed. */
import * as THREE from 'three';
import { PAINT_REGIONS, REGION_IDS, PALETTE, PRESETS, paintField, paintColors, regionAt, cleanPaint, isEmptyPaint, PAINT_GLSL } from '/mf-paint.mjs?v=20261129';

const STORE = 'mf.paint.saved.v1';
const toLin = c => c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
const copy = p => JSON.parse(JSON.stringify(p || { regions: {} }));

/* The skin of a creature: the textured body mesh (eyes, mouth, teeth, throat stay as they are). */
export function paintableMeshes(root) {
  const out = [];
  root?.traverse(o => { if (!o.isMesh || !o.geometry?.attributes?.position) return;
    const nm = (o.name + ' ' + (o.parent?.name || '') + ' ' + (o.material?.name || '')).toLowerCase();
    if (/eye|mouth|teeth|tooth|throat|tongue|gum|claw_hard|nail/.test(nm)) return;
    if (!o.material?.map && !/body|skin|hide|lip/.test(nm)) return;
    o.userData.mfPaintSkin = /lip/.test(nm); // lips are skin: they take the head's colour with the body
    out.push(o); });
  // biggest first; tiny loose bits are left alone
  out.sort((a, b) => b.geometry.attributes.position.count - a.geometry.attributes.position.count);
  return out.filter(m => m.userData.mfPaintSkin || m.geometry.attributes.position.count > Math.max(500, out[0]?.geometry.attributes.position.count * 0.05));
}
export const isCreature = (root, entry) => {
  if (entry && /creature|animal/i.test((entry.kind || '') + ' ' + (entry.category || ''))) return true;
  let skinned = false, rig = null; root?.traverse(o => { if (o.isSkinnedMesh) skinned = true; if (o.userData?.rig) rig = o.userData.rig; });
  return !!(skinned && rig && /quadruped|biped|flyer/.test(rig.type || ''));
};

/* region shares for one mesh, from its own skeleton in its bind pose */
export function fieldOf(mesh) {
  if (mesh.userData.mfPaintField) return mesh.userData.mfPaintField;
  const g = mesh.geometry, pos = g.attributes.position.array, nor = g.attributes.normal?.array || null;
  let joints = null, weights = null, bones = [];
  if (mesh.isSkinnedMesh && g.attributes.skinIndex && g.attributes.skinWeight) {
    joints = g.attributes.skinIndex.array; weights = g.attributes.skinWeight.array;
    const sk = mesh.skeleton, inv = new THREE.Matrix4(), m = new THREE.Matrix4(), v = new THREE.Vector3();
    bones = sk.bones.map((b, i) => { m.copy(sk.boneInverses[i]).invert(); inv.copy(mesh.bindMatrixInverse).multiply(m); v.set(0, 0, 0).applyMatrix4(inv);
      return { name: b.name, pos: [v.x, v.y, v.z], parent: sk.bones.indexOf(b.parent) }; });
  }
  const f = paintField({ pos: new Float32Array(pos), nrm: nor, joints, weights, bones });
  if (mesh.userData.mfPaintSkin) { const NR = REGION_IDS.length, h = REGION_IDS.indexOf('head'); f.w.fill(0); for (let i = 0; i < f.n; i++) f.w[i * NR + h] = 1; f._fade = null; f.present = ['head']; }
  mesh.userData.mfPaintField = f; return f;
}

/* Patch the mesh's material once so it reads the per-point paint. */
function texMeanLum(mat, g) {
  // what the shader sees before the paint: material colour x texture x vertex colour
  const lumOf = (r, gg, b) => 0.2126 * r + 0.7152 * gg + 0.0722 * b, c0 = mat.color ? lumOf(mat.color.r, mat.color.g, mat.color.b) : 1;
  let vc = 1; const col = mat.vertexColors && g.attributes.color;
  if (col) { let s = 0, n = 0; const step = Math.max(1, Math.floor(col.count / 4000)); for (let i = 0; i < col.count; i += step) { s += lumOf(col.getX(i), col.getY(i), col.getZ(i)); n++; } vc = n ? s / n : 1; }
  return Math.max(0.02, c0 * vc * mapMeanLum(mat.map, g.attributes.uv));
}
function mapMeanLum(tex, uv) {
  const img = tex?.image; if (!img || !uv) return 1;
  try {
    const c = document.createElement('canvas'), W = 256, H = 256; c.width = W; c.height = H;
    const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(img, 0, 0, W, H); const p = g.getImageData(0, 0, W, H).data;
    let s = 0, n = 0; const step = Math.max(1, Math.floor(uv.count / 4000));
    for (let i = 0; i < uv.count; i += step) { const x = Math.min(W - 1, Math.max(0, Math.floor(uv.getX(i) * W))), yy = tex.flipY ? 1 - uv.getY(i) : uv.getY(i), y = Math.min(H - 1, Math.max(0, Math.floor(yy * H)));
      const k = (y * W + x) * 4; s += 0.2126 * toLin(p[k] / 255) + 0.7152 * toLin(p[k + 1] / 255) + 0.0722 * toLin(p[k + 2] / 255); n++; }
    return n ? Math.max(0.02, s / n) : 1;
  } catch (e) { return 0.35; }
}
export function preparePaint(mesh, origMaterial = m => m.material) {
  const g = mesh.geometry, n = g.attributes.position.count;
  if (!g.attributes.mfPaint) g.setAttribute('mfPaint', new THREE.BufferAttribute(new Float32Array(n * 4), 4));
  const mat = origMaterial(mesh) || mesh.material;
  if (!mat.userData.mfPaintU) {
    const u = { mfMeanLum: { value: texMeanLum(mat, g) }, mfDetail: { value: 0.75 } };
    mat.userData.mfPaintU = u;
    const prev = mat.onBeforeCompile;
    mat.onBeforeCompile = (sh, r) => { prev?.call(mat, sh, r); Object.assign(sh.uniforms, u);
      sh.vertexShader = PAINT_GLSL.vertexHead + sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n' + PAINT_GLSL.vertexBody);
      sh.fragmentShader = PAINT_GLSL.fragmentHead + sh.fragmentShader.replace('#include <color_fragment>', '#include <color_fragment>\n' + PAINT_GLSL.fragmentBody); };
    const key = mat.customProgramCacheKey?.bind(mat); mat.customProgramCacheKey = () => (key ? key() : '') + '|mfPaint';
    mat.needsUpdate = true;
  }
  return mat.userData.mfPaintU;
}
export function applyPaint(mesh, paint, origMaterial) {
  const u = preparePaint(mesh, origMaterial), f = fieldOf(mesh), a = mesh.geometry.attributes.mfPaint;
  paintColors(f, paint, a.array); a.needsUpdate = true; u.mfDetail.value = paint?.detail == null ? 0.75 : +paint.detail;
}

const CSS = `
.mfpaint{border:1px solid var(--line);border-radius:10px;padding:12px;display:grid;gap:12px;background:var(--panel)}
.mfpaint h3{margin:0;font-size:1.15rem}.mfpaint .mfpt-step{font-weight:700;font-size:.95rem;margin:0 0 6px}
.mfpaint .mfpt-row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.mfpaint .mfpt-part{min-height:56px;min-width:96px;padding:6px 12px;border-radius:14px;border:3px solid var(--line);font-size:1rem;font-weight:600;display:flex;align-items:center;gap:8px;background:var(--panel);color:inherit;touch-action:manipulation}
.mfpaint .mfpt-part.on{border-color:var(--accent,#2f6fed);box-shadow:0 0 0 3px color-mix(in srgb,var(--accent,#2f6fed) 35%,transparent)}
.mfpaint .mfpt-dot{width:26px;height:26px;border-radius:50%;border:2px solid rgba(0,0,0,.25);flex:none;background:conic-gradient(#9c8a6a 0 50%,#6f7d55 0)}
.mfpaint .mfpt-sw{width:52px;height:52px;min-width:52px;border-radius:50% !important;border:3px solid rgba(0,0,0,.18);padding:0;touch-action:manipulation}
.mfpaint .mfpt-sw.on{outline:4px solid var(--accent,#2f6fed);outline-offset:2px}
.mfpaint .mfpt-real{width:auto;border-radius:26px !important;padding:0 14px;font-weight:700;background:conic-gradient(#9c8a6a 0 25%,#6f7d55 0 50%,#9c8a6a 0 75%,#6f7d55 0);color:#fff;text-shadow:0 1px 2px #000}
.mfpaint .mfpt-look{min-height:48px;padding:6px 12px;border-radius:24px;border:2px solid var(--line);display:flex;gap:6px;align-items:center;font-weight:600;background:var(--panel);color:inherit;touch-action:manipulation}
.mfpaint .mfpt-look i{display:inline-block;width:14px;height:14px;border-radius:50%;margin-right:-4px;border:1px solid rgba(0,0,0,.2)}
.mfpaint .mfpt-big{min-height:52px;padding:6px 16px;border-radius:14px;font-weight:700;font-size:1rem;touch-action:manipulation}
.mfpaint .mfpt-save{background:#ffcf33;border:2px solid #c99a00;color:#2a2000}
.mfpaint input[type=range]{width:min(320px,100%);height:36px}
.mfpaint .mfpt-saved{display:flex;gap:8px;flex-wrap:wrap}
.mfpaint .mfpt-thumb{position:relative;width:88px;height:66px;border-radius:10px;border:2px solid var(--line);padding:0;overflow:hidden;background:#ddd center/cover}
.mfpaint .mfpt-thumb span{position:absolute;left:0;right:0;bottom:0;font-size:.7rem;background:rgba(0,0,0,.55);color:#fff;padding:1px 3px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mfpaint .mfpt-thumb b{position:absolute;top:2px;right:2px;width:22px;height:22px;border-radius:50%;background:rgba(0,0,0,.6);color:#fff;font-size:.8rem;line-height:22px;text-align:center}
.mfpaint .mfpt-hint{font-size:.85rem;color:var(--muted)}
.mfpaint .mfpt-custom{width:52px;height:52px;border:0;padding:0;background:none}
body.mfpaint-on{overflow:clip visible}  /* body's overflow-x:hidden would make it the (non-scrolling) sticky container */
body.mfpaint-on .mf-stage,body.mfpaint-on #view{position:sticky;top:var(--mf-shell-h,0px);z-index:6}
@media (max-width:900px){body.mfpaint-on #view{max-height:42vh}}
#mfpaint-open.on{outline:2px solid var(--accent,#2f6fed);font-weight:700}
`;

export class CreaturePaint {
  /* el: panel container; opts: { canvas, camera, status(text), origMaterial(mesh), wantMaterials(), save(paint) -> Promise, snapshot() -> dataURL } */
  constructor(el, opts = {}) {
    this.el = el; this.o = opts; this.meshes = []; this.paint = { regions: {}, fade: 0.6 }; this.part = 'back'; this.undo = []; this.open = false;
    if (!document.getElementById('mfpaint-css')) { const s = document.createElement('style'); s.id = 'mfpaint-css'; s.textContent = CSS; document.head.appendChild(s); }
    this.tapper();
  }
  say(t) { this.o.status?.(t); const h = this.el.querySelector('.mfpt-msg'); if (h) h.textContent = t; }
  detach() { this.meshes = []; this.root = null; this.serverPaint = null; this.el.hidden = true; this.el.textContent = ''; this.open = false; document.body.classList.remove('mfpaint-on'); this.o.button && (this.o.button.hidden = true, this.o.button.classList.remove('on')); }
  /* root: the loaded scene; entry: library row; asset: {source,id,sha256} for saving; saved: the model's saved paint */
  attach(root, { entry = null, asset = null, saved = null, title = '' } = {}) {
    this.detach();
    if (!isCreature(root, entry)) return false;
    const ms = paintableMeshes(root); if (!ms.length) return false;
    this.root = root; this.meshes = ms; this.asset = asset; this.title = title; this.serverPaint = saved && !isEmptyPaint(saved) ? saved : null;
    this.paint = { regions: {}, fade: 0.6 }; this.undo = [];
    for (const m of ms) { const a = m.geometry.attributes.mfPaint; if (a) { a.array.fill(0); a.needsUpdate = true; } } // a cached model opens in its real colours again
    this.present = [...new Set(ms.flatMap(m => fieldOf(m).present))];
    if (!this.present.includes(this.part)) this.part = this.present[0];
    if (this.o.button) { this.o.button.hidden = false; }
    return true;
  }
  toggle(on = !this.open) {
    if (!this.meshes.length) return; this.open = on; this.el.hidden = !on; this.o.button?.classList.toggle('on', on); document.body.classList.toggle('mfpaint-on', on);
    if (on) { this.o.wantMaterials?.(); for (const m of this.meshes) preparePaint(m, this.o.origMaterial); this.render(); this.apply(); this.say('Pick a part, then tap a colour. You can also tap the animal itself to pick a part.'); }
  }
  apply() { for (const m of this.meshes) applyPaint(m, this.paint, this.o.origMaterial); }
  change(fn, keep = true) { if (keep) { this.undo.push(copy(this.paint)); if (this.undo.length > 60) this.undo.shift(); } fn(this.paint); this.apply(); this.render(); }
  setColor(hex) {
    const r = this.part;
    this.change(p => { if (r === 'pattern') { p.pattern = { ...(p.pattern || { type: 'spots', size: 0.4 }), color: hex }; return; } if (r === 'all') { for (const x of this.present) if (hex) p.regions[x] = hex; else delete p.regions[x]; return; } if (hex) p.regions[r] = hex; else delete p.regions[r]; });
    const nm = r === 'all' ? 'The whole animal' : r === 'pattern' ? 'Spots and stripes' : PAINT_REGIONS.find(x => x.id === r)?.label;
    this.say(hex ? `${nm}: new colour. Try Fade to make the colours melt into each other more or less.` : `${nm}: back to its real colour.`);
  }
  /* taps on the animal pick a part (only while the panel is open; the parts panel's taps are held back) */
  tapper() {
    const cv = this.o.canvas; if (!cv) return; let down = null;
    const host = cv.parentElement || cv;
    host.addEventListener('pointerdown', e => { if (!this.open || e.target !== cv) return; down = { x: e.clientX, y: e.clientY, t: performance.now() }; }, true);
    host.addEventListener('pointerup', e => {
      if (!this.open || e.target !== cv) return; /* never stop this event: the camera controls need it to end a drag (stopping it froze the view, Edgar 2026-11-29); the parts panel skips taps while painting instead */
      const d = down; down = null; if (!d || Math.hypot(e.clientX - d.x, e.clientY - d.y) > 8 || performance.now() - d.t > 650) return;
      const r = cv.getBoundingClientRect(), ray = new THREE.Raycaster();
      ray.setFromCamera(new THREE.Vector2((e.clientX - r.left) / r.width * 2 - 1, -(e.clientY - r.top) / r.height * 2 + 1), this.o.camera);
      const h = ray.intersectObjects(this.meshes, false)[0]; if (!h?.face) return;
      const f = fieldOf(h.object), reg = regionAt(f, h.face.a);
      if (reg && this.present.includes(reg)) { this.part = reg; this.render(); this.say(`${PAINT_REGIONS.find(x => x.id === reg).label} picked. Now tap a colour.`); }
    }, true);
  }
  saved() { try { return JSON.parse(localStorage.getItem(STORE) || '[]'); } catch (e) { return []; } }
  storeSaved(list) { try { localStorage.setItem(STORE, JSON.stringify(list.slice(0, 24))); return true; } catch (e) { this.say('This device has no room to keep more looks. Remove one first.'); return false; } }
  saveMine() {
    if (isEmptyPaint(this.paint)) return this.say('Paint something first, then save it.');
    const list = this.saved(), n = list.length + 1, name = 'My look ' + n;
    let thumb = ''; try { thumb = this.o.snapshot?.() || ''; } catch (e) {}
    list.unshift({ id: Date.now().toString(36), name, paint: cleanPaint({ ...this.paint, name }), thumb, from: this.title });
    if (this.storeSaved(list)) { this.render(); this.say(`Saved as "${name}". Open any other animal and tap it under My looks to paint that one the same way.`); }
  }
  async saveModel() {
    if (!this.asset) return this.say('This model is not a saved library model, so the look can be kept on this device (Save my look) but not on the model.');
    if (isEmptyPaint(this.paint)) return this.say('Paint something first.');
    try { const j = await this.o.save(cleanPaint({ ...this.paint, name: this.paint.name || 'Painted' })); this.serverPaint = copy(this.paint); this.render(); this.say(`Saved on ${this.title} as look ${j.version || j.current || ''}. The original colours stay the default; the game only gets painted looks after Edgar approves.`); }
    catch (e) { this.say('Could not save: ' + e.message); }
  }
  render() {
    const el = this.el; if (!this.open) return; el.textContent = '';
    const P = this.paint, mk = (tag, cls, txt) => { const x = document.createElement(tag); if (cls) x.className = cls; if (txt != null) x.textContent = txt; return x; };
    const head = mk('div', 'mfpt-row'); head.appendChild(mk('h3', '', '🎨 Paint your animal')); el.appendChild(head);
    // ready-made looks
    const looks = mk('div'); looks.appendChild(mk('p', 'mfpt-step', 'Ready-made looks')); const lr = mk('div', 'mfpt-row');
    for (const pr of PRESETS) { const b = mk('button', 'mfpt-look'); b.type = 'button'; const dots = mk('span'); for (const c of [...new Set(Object.values(pr.paint.regions))].slice(0, 4)) { const i = mk('i'); i.style.background = c; dots.appendChild(i); } if (pr.id === 'real') { const i = mk('i'); i.style.background = 'conic-gradient(#9c8a6a 0 50%,#6f7d55 0)'; dots.appendChild(i); }
      b.append(dots, document.createTextNode(' ' + pr.label)); b.onclick = () => { this.change(p => { Object.assign(p, { regions: {}, fade: 0.6 }, copy(pr.paint)); if (!pr.paint.pattern) delete p.pattern; }); this.say(pr.id === 'real' ? 'Back to the real colours.' : `${pr.label}! Now change any part you like.`); }; lr.appendChild(b); }
    looks.appendChild(lr); el.appendChild(looks);
    // 1. parts
    const parts = mk('div'); parts.appendChild(mk('p', 'mfpt-step', '1. Pick a part (or tap the animal)')); const pr = mk('div', 'mfpt-row');
    const partBtn = (id, label, emoji, color) => { const b = mk('button', 'mfpt-part' + (this.part === id ? ' on' : '')); b.type = 'button'; const d = mk('span', 'mfpt-dot'); if (color) d.style.background = color; b.append(d, document.createTextNode((emoji ? emoji + ' ' : '') + label)); b.onclick = () => { this.part = id; this.render(); }; return b; };
    pr.appendChild(partBtn('all', 'Everything', '✨', null));
    for (const r of PAINT_REGIONS) if (this.present.includes(r.id)) pr.appendChild(partBtn(r.id, r.label, r.emoji, P.regions[r.id]));
    if (P.pattern) pr.appendChild(partBtn('pattern', P.pattern.type === 'spots' ? 'Spots' : 'Stripes', '🔵', P.pattern.color));
    parts.appendChild(pr); el.appendChild(parts);
    // 2. colours
    const cols = mk('div'); cols.appendChild(mk('p', 'mfpt-step', '2. Tap a colour')); const cr = mk('div', 'mfpt-row');
    const cur = this.part === 'pattern' ? P.pattern?.color : this.part === 'all' ? null : P.regions[this.part];
    if (this.part !== 'pattern') { const real = mk('button', 'mfpt-sw mfpt-real' + (this.part !== 'all' && !cur ? ' on' : ''), 'Real'); real.type = 'button'; real.title = 'The real colour'; real.onclick = () => this.setColor(null); cr.appendChild(real); }
    for (const c of PALETTE) { const b = mk('button', 'mfpt-sw' + (cur === c ? ' on' : '')); b.type = 'button'; b.style.background = c; b.setAttribute('aria-label', 'Colour ' + c); b.onclick = () => this.setColor(c); cr.appendChild(b); }
    const custom = mk('input', 'mfpt-custom'); custom.type = 'color'; custom.value = cur || '#ff6fb5'; custom.title = 'Any colour'; custom.oninput = () => { /* live while dragging, one undo step */ if (!this._cust) { this.undo.push(copy(this.paint)); this._cust = true; } const r = this.part, hex = custom.value; if (r === 'pattern') P.pattern.color = hex; else if (r === 'all') for (const x of this.present) P.regions[x] = hex; else P.regions[r] = hex; this.apply(); };
    custom.onchange = () => { this._cust = false; this.render(); }; cr.appendChild(custom);
    cols.appendChild(cr); el.appendChild(cols);
    // fade
    const fd = mk('div'); fd.appendChild(mk('p', 'mfpt-step', '3. Fade between colours')); const fr = mk('div', 'mfpt-row');
    const fi = mk('input'); fi.type = 'range'; fi.min = 0; fi.max = 100; fi.value = Math.round((P.fade ?? 0.6) * 100); fi.setAttribute('aria-label', 'Fade');
    let raf = 0; fi.oninput = () => { if (!this._fad) { this.undo.push(copy(this.paint)); this._fad = true; } P.fade = +fi.value / 100; cancelAnimationFrame(raf); raf = requestAnimationFrame(() => this.apply()); };
    fi.onchange = () => { this._fad = false; };
    fr.append(mk('span', '', 'Sharp'), fi, mk('span', '', 'Soft')); fd.appendChild(fr); el.appendChild(fd);
    // pattern
    const pt = mk('div'); pt.appendChild(mk('p', 'mfpt-step', '4. Spots or stripes?')); const ptr = mk('div', 'mfpt-row');
    for (const [t, lab] of [['none', 'None'], ['spots', '🔵 Spots'], ['stripes', '🦓 Stripes']]) { const b = mk('button', 'mfpt-big' + (((P.pattern?.type) || 'none') === t ? ' on' : ''), lab); b.type = 'button'; if (((P.pattern?.type) || 'none') === t) b.style.outline = '3px solid var(--accent,#2f6fed)';
      b.onclick = () => { this.change(p => { if (t === 'none') delete p.pattern; else p.pattern = { type: t, color: p.pattern?.color || '#1c1c24', size: p.pattern?.size || 0.4 }; }); if (t !== 'none') { this.part = 'pattern'; this.render(); this.say(`${t === 'spots' ? 'Spots' : 'Stripes'} on! Tap a colour to colour them.`); } }; ptr.appendChild(b); }
    if (P.pattern) { const si = mk('input'); si.type = 'range'; si.min = 10; si.max = 100; si.value = Math.round(P.pattern.size * 100); si.setAttribute('aria-label', 'Pattern size'); si.oninput = () => { P.pattern.size = +si.value / 100; cancelAnimationFrame(raf); raf = requestAnimationFrame(() => this.apply()); }; ptr.append(mk('span', '', 'Small'), si, mk('span', '', 'Big')); }
    pt.appendChild(ptr); el.appendChild(pt);
    // actions
    const ac = mk('div', 'mfpt-row');
    const un = mk('button', 'mfpt-big', '↩️ Undo'); un.type = 'button'; un.disabled = !this.undo.length; un.onclick = () => { if (!this.undo.length) return; this.paint = this.undo.pop(); this.apply(); this.render(); this.say('Undone.'); };
    const sv = mk('button', 'mfpt-big mfpt-save', '⭐ Save my look'); sv.type = 'button'; sv.onclick = () => this.saveMine();
    const sm = mk('button', 'mfpt-big', 'Save on this model'); sm.type = 'button'; sm.title = 'Keep this look as a new look version of the model (appearance store). The real colours stay the default, and nothing goes to the game until Edgar approves.'; sm.hidden = !this.asset; sm.onclick = () => this.saveModel();
    ac.append(un, sv, sm); el.appendChild(ac);
    // my looks
    const list = this.saved(), extra = this.serverPaint ? [{ id: '_model', name: 'Saved on this model', paint: this.serverPaint, thumb: '' }] : [];
    if (list.length || extra.length) {
      const ml = mk('div'); ml.appendChild(mk('p', 'mfpt-step', 'My looks (tap to paint this animal the same way)')); const row = mk('div', 'mfpt-saved');
      for (const s of [...extra, ...list]) { const b = mk('button', 'mfpt-thumb'); b.type = 'button'; if (s.thumb) b.style.backgroundImage = `url(${s.thumb})`; else { const cs = Object.values(s.paint.regions || {}); b.style.background = cs.length ? `linear-gradient(135deg,${cs.slice(0, 3).join(',')})` : '#999'; }
        b.appendChild(mk('span', '', s.name)); b.title = s.from ? `${s.name} (made on ${s.from})` : s.name;
        if (s.id !== '_model') { const x = mk('b', '', '✕'); x.title = 'Remove'; x.onclick = ev => { ev.stopPropagation(); this.storeSaved(this.saved().filter(q => q.id !== s.id)); this.render(); this.say(`${s.name} removed.`); }; b.appendChild(x); }
        b.onclick = () => { this.change(p => { for (const k of Object.keys(p)) delete p[k]; Object.assign(p, { regions: {}, fade: 0.6 }, copy(s.paint)); }); this.say(`${s.name} painted on.`); }; row.appendChild(b); }
      ml.appendChild(row); el.appendChild(ml);
    }
    el.appendChild(mk('p', 'mfpt-hint mfpt-msg', ''));
  }
}
