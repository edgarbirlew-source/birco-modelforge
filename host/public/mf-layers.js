/* ModelForge layered people (Edgar 2026-11-28: "The character Avatars should be made in layers so their hair and
   clothing and shoes can be changed").
   A layered avatar GLB has one mesh per layer, each node tagged in glTF extras:
     { mf_layer: 'body'|'hands'|'hair'|'top'|'bottoms'|'shoes', mf_option: 'photo'|..., mf_label: 'Grey hoodie', mf_default: true }
   Closet (Edgar 2026-11-29): every hairstyle, top, bottom and pair of shoes is its own GLB on the same rig, listed in a
   closet file { items: [{ layer, id, label, file, default }] }; an item is fetched the first time it is picked and its
   meshes are bound to the avatar's own skeleton by bone name. (Older avatars keep one wardrobe GLB with all extras.)
   Choices are saved as part of the model's look (appearance store, field "outfit"); geometry is never changed. */
import * as THREE from 'three';

export const LAYERS = [
  ['hair', 'Hair'], ['top', 'Top'], ['bottoms', 'Bottoms'], ['shoes', 'Shoes'],
];
const SWATCHES = {
  hair: ['#2a1d14', '#4a3222', '#7a5534', '#b48a56', '#d9c08a', '#8c2f1c', '#1c1c1c', '#9a9a9a'],
  top: ['#8f8f93', '#1d1d1f', '#f2f2ee', '#23407a', '#b3262e', '#2f6b3a', '#e0b030', '#6a3f8c'],
  bottoms: ['#141416', '#2d3e62', '#5a5f66', '#6b5a43', '#2f4a2f', '#9b2b2b', '#d8d2c4', '#20304f'],
  shoes: ['#101012', '#f2f2f2', '#5c3a22', '#9b2b2b', '#23407a', '#7a7a7a', '#2f6b3a', '#e0b030'],
};
const toLin = c => c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
const hexLin = h => { const n = parseInt(h.slice(1), 16); return [toLin((n >> 16 & 255) / 255), toLin((n >> 8 & 255) / 255), toLin((n & 255) / 255)]; };

/* Every node in a layered model that carries mf_layer (three.js copies glTF node extras into userData). */
export function layerNodes(root) {
  const out = [];
  root?.traverse(o => { const u = o.userData || {}; if (u.mf_layer && u.mf_option) out.push(o); });
  return out;
}
export const isLayered = root => layerNodes(root).length > 0;

/* A grey copy of a photo texture, so one material can take any colour and keep its folds and shading. */
const grayCache = new Map();
/* Grey copy of a photo texture for recolouring, levelled per piece: the piece's average brightness becomes mid-grey and
   its shading keeps a capped contrast, so even near-black photo clothes (the shorts) take any colour. */
function grayMap(tex, meanLin = 0.5) {
  if (!tex?.image) return null;
  const mS = 255 * (meanLin <= 0.0031308 ? 12.92 * meanLin : 1.055 * Math.pow(meanLin, 1 / 2.4) - 0.055);
  const key = tex.uuid + ':' + Math.round(mS);
  if (grayCache.has(key)) return grayCache.get(key);
  const img = tex.image, w = img.width, h = img.height;
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const g = c.getContext('2d'); g.drawImage(img, 0, 0);
  const d = g.getImageData(0, 0, w, h), p = d.data, gain = Math.min(188 / Math.max(mS, 1), 1.6);
  for (let i = 0; i < p.length; i += 4) { const l = 0.2126 * p[i] + 0.7152 * p[i + 1] + 0.0722 * p[i + 2]; p[i] = p[i + 1] = p[i + 2] = Math.max(0, Math.min(255, 188 + (l - mS) * gain)); }
  g.putImageData(d, 0, 0);
  const t = new THREE.CanvasTexture(c); t.flipY = tex.flipY; t.colorSpace = tex.colorSpace; t.wrapS = tex.wrapS; t.wrapT = tex.wrapT; t.channel = tex.channel;
  grayCache.set(key, t); return t;
}
/* Mean brightness (linear) of a textured mesh, from its own texture under its own UVs. */
function meanLum(mesh, tex) {
  const uv = mesh.geometry.attributes.uv, img = tex?.image; if (!uv || !img) return 0.5;
  const c = document.createElement('canvas'), W = 256, H = 256; c.width = W; c.height = H;
  const g = c.getContext('2d'); g.drawImage(img, 0, 0, W, H); const p = g.getImageData(0, 0, W, H).data;
  let s = 0, n = 0; const step = Math.max(1, Math.floor(uv.count / 3000));
  for (let i = 0; i < uv.count; i += step) {
    const u = uv.getX(i), v = uv.getY(i), x = Math.min(W - 1, Math.max(0, Math.floor(u * W))), y = Math.min(H - 1, Math.max(0, Math.floor((tex.flipY ? 1 - v : v) * H)));
    const k = (y * W + x) * 4; s += toLin((0.2126 * p[k] + 0.7152 * p[k + 1] + 0.0722 * p[k + 2]) / 255); n++;
  }
  return n ? Math.max(0.02, s / n) : 0.5;
}

export class OutfitPanel {
  constructor(el, { status, post, orig, assign, changed } = {}) { this.el = el; this.changed = changed || (() => {}); this.status = status || (() => {}); this.post = post; this.orig = orig || (m => m.material); this.assign = assign || ((m, mat) => { m.material = mat; }); this.root = null; this.choice = {}; this.colors = {}; this.options = {}; }
  detach() { this.root = null; this.scalp = null; this.options = {}; this.choice = {}; this.colors = {}; if (this.el) { this.el.hidden = true; this.el.textContent = ''; } }
  /* root: the loaded avatar scene; wardrobeUrl: optional GLB with more choices; asset: {source,id,sha256} for saving */
  async attach(root, { wardrobeUrl = null, closetUrl = null, loader = null, asset = null, saved = null } = {}) {
    this.detach(); if (!isLayered(root)) return false;
    this.root = root; this.asset = asset; this.loader = loader;
    for (const o of layerNodes(root)) this.add(o);
    if (closetUrl && loader) {
      try {
        const r = await fetch(closetUrl, { credentials: 'same-origin' }); if (!r.ok) throw new Error('closet list ' + r.status);
        const c = await r.json(); if (this.root !== root) return false;
        for (const it of c.items || []) {
          if (this.options[it.layer]?.some(o => o.id === it.id)) continue;
          (this.options[it.layer] = this.options[it.layer] || []).push({ id: it.id, label: it.label || it.id, def: !!it.default, node: null, meshes: [], file: new URL(it.file, new URL(closetUrl, location.href)).href });
        }
      } catch (e) { this.status('The closet could not be loaded: ' + e.message); }
    }
    if (wardrobeUrl && loader) {
      try {
        const w = await loader.loadAsync(wardrobeUrl);
        if (this.root !== root) return false;
        this.bindWardrobe(w.scene);
      } catch (e) { this.status('Extra outfit choices could not be loaded: ' + e.message); }
    }
    for (const [L, opts] of Object.entries(this.options)) { const d = opts.find(o => o.def) || opts[0]; this.show(L, d.id); }
    if (saved?.layers) for (const [L, id] of Object.entries(saved.layers)) if (this.options[L]?.some(o => o.id === id)) this.show(L, id);
    if (saved?.colors) for (const [L, hex] of Object.entries(saved.colors)) this.paint(L, hex);
    this.render(); return true;
  }
  add(o) {
    const u = o.userData, L = u.mf_layer;
    const meshes = []; o.traverse(m => { if (m.isMesh) meshes.push(m); });
    for (const m of meshes) { const mt = this.orig(m) || m.material; m.userData.mfLayerBase = m.userData.mfLayerBase || { color: mt.color.clone(), map: mt.map, name: mt.name || '' }; }
    for (const m of meshes) if (/^scalp/.test(m.userData.mfLayerBase.name)) (this.scalp = this.scalp || []).push(m);
    (this.options[L] = this.options[L] || []).push({ id: u.mf_option, label: u.mf_label || u.mf_option, def: u.mf_default !== false, node: o, meshes });
  }
  /* Wardrobe meshes were skinned to an identical copy of the rig: point them at this avatar's own bones by name. */
  bindWardrobe(wscene) { for (const o of this.bindScene(wscene)) this.add(o); }
  bindScene(wscene) {
    const bones = {}; let host = null, out = [];
    this.root.traverse(o => { if (o.isBone) bones[o.name] = o; if (o.isSkinnedMesh && !host) host = o; });
    const take = [];
    wscene.traverse(o => { if (o.userData?.mf_layer && o.userData?.mf_option) take.push(o); });
    for (const o of take) {
      const sk = []; o.traverse(m => { if (m.isSkinnedMesh) sk.push(m); });
      if (!sk.length || !host) continue;
      for (const m of sk) {
        /* Blender's exporter may add an unused "neutral_bone": stand in a still bone for it. */
        const bs = m.skeleton.bones.map(b => bones[b.name] || (/^neutral_bone/.test(b.name) ? (this.still = this.still || new THREE.Bone()) : null));
        if (bs.some(b => !b)) { this.status('An outfit piece uses a bone this avatar does not have, so it was left out.'); continue; }
        m.bind(new THREE.Skeleton(bs, m.skeleton.boneInverses), host.bindMatrix);
        m.frustumCulled = false;
      }
      o.removeFromParent(); o.position.set(0, 0, 0); o.quaternion.identity(); o.scale.set(1, 1, 1);
      if (o.isSkinnedMesh) o.bindMode = host.bindMode;
      host.parent.add(o); o.visible = false;
      out.push(o);
    }
    return out;
  }
  /* fetch a closet item the first time it is worn */
  load(opt) {
    if (opt.node || !opt.file || !this.loader) return Promise.resolve(opt);
    const root = this.root;
    return opt.loading = opt.loading || this.loader.loadAsync(opt.file).then(g => {
      if (this.root !== root) return opt;
      const got = this.bindScene(g.scene); const n = got.find(o => o.userData.mf_option === opt.id) || got[0];
      if (!n) throw new Error('no outfit piece in ' + opt.file);
      const meshes = []; n.traverse(m => { if (m.isMesh) meshes.push(m); });
      for (const m of meshes) { const mt = this.orig(m) || m.material; m.userData.mfLayerBase = { color: mt.color.clone(), map: mt.map, name: mt.name || '' }; }
      opt.node = n; opt.meshes = meshes; return opt;
    }).catch(e => { opt.loading = null; this.status('Could not load ' + opt.label + ': ' + e.message); return opt; });
  }
  show(L, id) {
    const want = (this.options[L] || []).find(o => o.id === id);
    if (want && !want.node && want.file) {
      this.choice[L] = id;
      this.load(want).then(() => { if (this.choice[L] === id && want.node) { this.choice[L] = null; this.show(L, id); } });
      return;
    }
    for (const opt of this.options[L] || []) { if (!opt.node) continue; const on = opt.id === id; opt.node.visible = on; for (const m of opt.meshes) m.visible = on; }
    if (this.choice[L] !== id) this.changed(L);   /* a piece picked for restyling may just have been taken off */
    this.choice[L] = id; if (this.colors[L]) this.paint(L, this.colors[L]);
  }
  paint(L, hex) {
    const opt = (this.options[L] || []).find(o => o.id === this.choice[L]); if (!opt) return;
    this.colors[L] = hex;
    if (L === 'hair') for (const m of this.scalp || []) {   /* the scalp under the hair follows the hair colour (no brown under grey hair) */
      if (!m.userData.mfLayerOwn) { const c = (this.orig(m) || m.material).clone(); m.userData.mfLayerOwn = c; this.assign(m, c); }
      const M = m.userData.mfLayerOwn, b = m.userData.mfLayerBase;
      if (hex) { const lin = hexLin(hex); M.color.setRGB(lin[0] * 0.55, lin[1] * 0.55, lin[2] * 0.55, THREE.LinearSRGBColorSpace); } else M.color.copy(b.color);
      M.needsUpdate = true;
    }
    for (const m of opt.meshes) {
      const base = m.userData.mfLayerBase;
      if (!m.userData.mfLayerOwn) { const c = (this.orig(m) || m.material).clone(); m.userData.mfLayerOwn = c; this.assign(m, c); }
      const M = m.userData.mfLayerOwn, lin = hex ? hexLin(hex) : null;
      if (!hex) { M.color.copy(base.color); M.map = base.map; M.needsUpdate = true; continue; }
      if (base.map) {   /* photo texture: grey copy x colour, scaled so the average comes out as the picked colour */
        const mean = m.userData.mfLum ?? (m.userData.mfLum = meanLum(m, base.map)), k = 1 / toLin(188 / 255);   /* levelled map averages mid-grey */
        M.map = grayMap(base.map, mean); M.color.setRGB(Math.min(4, lin[0] * k), Math.min(4, lin[1] * k), Math.min(4, lin[2] * k), THREE.LinearSRGBColorSpace);
      } else if (/sole/i.test(base.name)) continue;   /* soles keep their colour */
      else M.color.setRGB(lin[0], lin[1], lin[2], THREE.LinearSRGBColorSpace);
      M.needsUpdate = true;
    }
  }
  outfit() { const d = {}; for (const [L, opts] of Object.entries(this.options)) { const def = (opts.find(o => o.def) || opts[0]).id; if (this.choice[L] && this.choice[L] !== def) d[L] = this.choice[L]; }
    return { layers: d, colors: Object.fromEntries(Object.entries(this.colors).filter(([, v]) => v)) }; }
  render() {
    const el = this.el; if (!el) return; el.textContent = ''; el.hidden = false;
    const h = document.createElement('div'); h.className = 'outfit-head'; h.textContent = 'Outfit: swap or recolour each layer';
    el.appendChild(h);
    for (const [L, label] of LAYERS) {
      const opts = this.options[L]; if (!opts?.length) continue;
      const row = document.createElement('div'); row.className = 'outfit-row';
      const t = document.createElement('div'); t.className = 'outfit-label'; t.textContent = label; row.appendChild(t);
      const bs = document.createElement('div'); bs.className = 'outfit-opts';
      for (const o of opts) { const b = document.createElement('button'); b.type = 'button'; b.textContent = o.label; b.dataset.layer = L; b.dataset.option = o.id; b.classList.toggle('on', this.choice[L] === o.id);
        b.onclick = () => { this.show(L, o.id); this.render(); }; bs.appendChild(b); }
      row.appendChild(bs);
      const sw = document.createElement('div'); sw.className = 'outfit-sw';
      const orig = document.createElement('button'); orig.type = 'button'; orig.className = 'sw-orig'; orig.textContent = 'Original'; orig.title = 'Original colour';
      orig.onclick = () => { this.paint(L, null); delete this.colors[L]; this.render(); }; sw.appendChild(orig);
      for (const hex of SWATCHES[L] || []) { const b = document.createElement('button'); b.type = 'button'; b.className = 'sw'; b.style.background = hex; b.title = hex; b.dataset.color = hex; b.dataset.layer = L;
        b.classList.toggle('on', this.colors[L] === hex); b.onclick = () => { this.paint(L, hex); this.render(); }; sw.appendChild(b); }
      const pick = document.createElement('input'); pick.type = 'color'; pick.value = this.colors[L] || '#888888'; pick.title = 'Any colour';
      pick.oninput = () => this.paint(L, pick.value); pick.onchange = () => this.render(); sw.appendChild(pick);
      row.appendChild(sw); el.appendChild(row);
    }
    const act = document.createElement('div'); act.className = 'outfit-act';
    const save = document.createElement('button'); save.type = 'button'; save.textContent = 'Save outfit';
    save.disabled = !this.asset || !this.post;
    save.title = this.asset ? 'Keeps this outfit with the model (the model itself is not changed; earlier looks stay in Looks)' : 'Only saved library models keep an outfit';
    save.onclick = async () => { save.disabled = true; try { await this.post(this.asset, this.outfit()); this.status('Outfit saved.'); } catch (e) { this.status('Outfit not saved: ' + e.message); } save.disabled = false; };
    const reset = document.createElement('button'); reset.type = 'button'; reset.textContent = 'Original outfit';
    reset.onclick = () => { for (const [L, opts] of Object.entries(this.options)) { this.colors[L] = null; this.show(L, (opts.find(o => o.def) || opts[0]).id); this.paint(L, null); delete this.colors[L]; } this.render(); };
    act.appendChild(save); act.appendChild(reset); el.appendChild(act);
  }
}
