/* ModelForge layered people (Edgar 2026-11-28: "The character Avatars should be made in layers so their hair and
   clothing and shoes can be changed").
   A layered avatar GLB has one mesh per layer, each node tagged in glTF extras:
     { mf_layer: 'body'|'hands'|'hair'|'top'|'bottoms'|'shoes', mf_option: 'photo'|..., mf_label: 'Grey hoodie', mf_default: true }
   Closet (Edgar 2026-11-29): every hairstyle, top, bottom and pair of shoes is its own GLB on the same rig, listed in a
   closet file { items: [{ layer, id, label, file, default }] }; an item is fetched the first time it is picked and its
   meshes are bound to the avatar's own skeleton by bone name. (Older avatars keep one wardrobe GLB with all extras.)
   Choices are saved as part of the model's look (appearance store, field "outfit"); geometry is never changed. */
import * as THREE from 'three';
import { Fitter, isHumanoid, splitLayers } from '/mf-dress.js?v=20261130b';

export const LAYERS = [
  ['hair', 'Hair'], ['top', 'Top'], ['bottoms', 'Bottoms'], ['shoes', 'Shoes'], ['acc', 'Accessories'],
];
const SWATCHES = {
  hair: ['#2a1d14', '#4a3222', '#7a5534', '#b48a56', '#d9c08a', '#8c2f1c', '#1c1c1c', '#9a9a9a'],
  top: ['#8f8f93', '#1d1d1f', '#f2f2ee', '#23407a', '#b3262e', '#2f6b3a', '#e0b030', '#6a3f8c'],
  bottoms: ['#141416', '#2d3e62', '#5a5f66', '#6b5a43', '#2f4a2f', '#9b2b2b', '#d8d2c4', '#20304f'],
  acc: ['#141414', '#2a2a2e', '#7a5534', '#c9a227', '#b3262e', '#23407a', '#f2f2ee', '#6a3f8c'],
  shoes: ['#101012', '#f2f2f2', '#5c3a22', '#9b2b2b', '#23407a', '#7a7a7a', '#2f6b3a', '#e0b030'],
};
/* Emoji on every closet button and ready-made outfits as emoji buttons (Edgar 2026-11-30: "more outfits ... clothing options as
   emojis"). Each outfit is a mix of this model's own pieces and colours; one only shows when the model has all its pieces. */
const EMOJI_ID = { own: '💇', bald: '🧑‍🦲', beanie: '🧶', buzz: '💈', cap: '🧢', longsleeve: '👚', tank: '🎽', tshirt: '👕', shorts: '🩳', trousers: '👖', boots: '🥾', hightops: '👟', none: '🚫', glasses: '👓', sunglasses: '🕶️' };
const EMOJI_WORD = [[/hoodie|jacket|coat|sweat/i, '🧥'], [/dress/i, '👗'], [/skirt/i, '👗'], [/short/i, '🩳'], [/trouser|jean|pant/i, '👖'], [/boot/i, '🥾'], [/sneaker|trainer|shoe/i, '👟'], [/sandal/i, '🩴'], [/hat|cap/i, '🧢'], [/beanie/i, '🧶'], [/sunglass/i, '🕶️'], [/glass/i, '👓'], [/tank|vest/i, '🎽'], [/shirt|top|tee/i, '👕'], [/hair/i, '💇'], [/bald/i, '🧑‍🦲']];
const EMOJI_LAYER = { hair: '💇', top: '👕', bottoms: '👖', shoes: '👟', acc: '✨' };
export async function photoForAI(file, max = 1024) {   /* a phone photo, made small enough to send: longest side 1024 px, JPEG */
  const img = await createImageBitmap(file); const k = Math.min(1, max / Math.max(img.width, img.height));
  const c = document.createElement('canvas'); c.width = Math.round(img.width * k); c.height = Math.round(img.height * k); c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
  return { mime: 'image/jpeg', data: c.toDataURL('image/jpeg', 0.85).split(',')[1] };
}
/* Hotfix 2026-11-30 11:35 PM (Edgar: the swapped tops look torn, skin and hoodie poke through, the neck stretches): a top or
   bottoms swapped in over the scanned hoodie and shorts is not offered until it truly replaces them. Their colours still
   change; hats, hair, glasses and shoes still swap. */
export const SWAP_PAUSED = new Set(['top', 'bottoms']);
/* Edgar 2026-12-01 6:26 AM ("Put him in a tank top with shorts. Then you can see the issue"): the plain tank top and shorts
   are offered again, so his body, arms, legs and neck can be judged; the other swapped tops and bottoms stay paused */
export const SWAP_ALLOWED = new Set(['top:tank', 'bottoms:shorts']);
export function swapPaused(L, o) { return SWAP_PAUSED.has(L) && !!o && !o.def && !!(o.file || o.make || o.fit) && !SWAP_ALLOWED.has(L + ':' + o.id); }
export function emojiFor(L, o) { return EMOJI_ID[o.id] || (EMOJI_WORD.find(([re]) => re.test(o.label || '')) || [])[1] || EMOJI_LAYER[L] || '👕'; }
export const OUTFITS = [   /* his own hoodie and shorts, recoloured; hats, glasses and shoes swapped */
  { e: '🧥', name: 'His own clothes', layers: {}, colors: {} },
  { e: '🎽', name: 'Tank and shorts', layers: { top: 'tank', bottoms: 'shorts', acc: 'none' }, colors: { top: '#f2f2ee', bottoms: '#141416' } },
  { e: '🏀', name: 'Sporty', layers: { shoes: 'hightops', acc: 'none' }, colors: { top: '#b3262e', bottoms: '#141416', shoes: '#f2f2f2' } },
  { e: '☀️', name: 'Summer', layers: { hair: 'cap', acc: 'sunglasses', shoes: 'hightops' }, colors: { top: '#f2f2ee', bottoms: '#2d3e62', hair: '#23407a', shoes: '#f2f2f2' } },
  { e: '❄️', name: 'Winter', layers: { hair: 'beanie', shoes: 'boots', acc: 'none' }, colors: { top: '#23407a', bottoms: '#5a5f66', hair: '#b3262e', shoes: '#5c3a22' } },
  { e: '🤓', name: 'Smart', layers: { acc: 'glasses', shoes: 'boots' }, colors: { top: '#1d1d1f', bottoms: '#20304f', shoes: '#101012' } },
  { e: '🌃', name: 'Night out', layers: { acc: 'none' }, colors: { top: '#1d1d1f', bottoms: '#141416', shoes: '#101012' } },
  { e: '🏖️', name: 'Beach', layers: { acc: 'sunglasses' }, colors: { top: '#e0b030', bottoms: '#2f6b3a' } },
  { e: '🎒', name: 'School', layers: { shoes: 'hightops', acc: 'none' }, colors: { top: '#23407a', bottoms: '#2d3e62', shoes: '#f2f2f2' } },
  { e: '🥾', name: 'Hiking', layers: { hair: 'cap', shoes: 'boots', acc: 'sunglasses' }, colors: { top: '#2f6b3a', bottoms: '#6b5a43', hair: '#6b5a43', shoes: '#5c3a22' } },
  { e: '💈', name: 'Fresh cut', layers: { hair: 'buzz', acc: 'none' }, colors: { top: '#6a3f8c', bottoms: '#141416' } },
];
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
  detach() { this.root = null; this.scalp = null; this._skin = null; this.options = {}; this.choice = {}; this.colors = {}; if (this.el) { this.el.hidden = true; this.el.textContent = ''; } }
  /* Always show the Closet panel, even on animals and props, so the Workbench tools stay the same (Edgar 2026-11-30). */
  showClosed(msg) {
    const el = this.el; if (!el) return;
    el.textContent = ''; el.hidden = false;
    const h = document.createElement('div'); h.className = 'outfit-head'; h.textContent = 'Dress room';
    const p = document.createElement('p'); p.className = 'note'; p.textContent = msg;
    const b = document.createElement('button'); b.type = 'button'; b.textContent = 'Make it a character';
    b.title = 'Stand a four-legged animal up and rig it as a person so hair, clothes and glasses fit. Free, no GPU; saves a new version and keeps the original.';
    b.onclick = () => document.getElementById('standup')?.click();
    el.append(h, p, b);
  }
  /* root: the loaded avatar scene; wardrobeUrl: optional GLB with more choices; asset: {source,id,sha256} for saving */
  /* sharedUrl: the shared closet (Cohen's pieces, fitted to any humanoid) - see mf-dress.js */
  async attach(root, { wardrobeUrl = null, closetUrl = null, sharedUrl = null, loader = null, asset = null, saved = null } = {}) {
    this.detach(); this.fitter = null; this.mode = 'layers';
    if (!isLayered(root)) {
      if (!sharedUrl || !loader || !isHumanoid(root)) {
        this.root = root; this.asset = asset;
        this.showClosed('This model is not a person-shaped character yet, so clothes are not fitted. Use Make it a character (Model row) to stand it up and open the dress room. The original is kept.');
        return false;
      }
      this.mode = 'dress'; try { splitLayers(root); } catch (e) { this.status('This model could not be split into layers: ' + e.message); }
    }
    this.root = root; this.asset = asset; this.loader = loader;
    for (const o of layerNodes(root)) this.add(o);
    let shared = null;
    if (sharedUrl && isHumanoid(root)) {
      try { const r = await fetch(sharedUrl, { credentials: 'same-origin' }); if (!r.ok) throw new Error('HTTP ' + r.status); shared = await r.json(); if (this.root !== root) return false; }
      catch (e) { this.status('The dress room closet could not be loaded: ' + e.message); }
      if (shared?.ref) try { this.fitter = new Fitter(root, shared.ref); } catch (e) { this.fitter = null; this.status('This body could not be measured for the dress room: ' + e.message); }
    }
    if (this.mode === 'dress' && shared && this.fitter) {
      for (const it of shared.items || []) {
        const L = it.layer; if (!this.options[L]) this.options[L] = [{ id: 'none', label: 'Nothing added', def: true, node: null, meshes: [] }];
        if (this.options[L].some(o => o.id === it.id)) continue;
        this.options[L].push({ id: it.id, label: it.label || it.id, def: false, node: null, meshes: [], fit: true, file: new URL(it.file, new URL(sharedUrl, location.href)).href });
      }
    } else if (this.mode === 'dress') { this.detach(); return false; }
    if (this.fitter) {   /* glasses for everyone with a head; a bald option where a scalp is under the hair */
      this.options.acc = [{ id: 'none', label: 'None', def: true, node: null, meshes: [] }, { id: 'glasses', label: 'Glasses', make: 'glasses', node: null, meshes: [] }, { id: 'sunglasses', label: 'Sunglasses', make: 'sunglasses', node: null, meshes: [] }];
    }
    if (closetUrl && loader) {
      try {
        const r = await fetch(closetUrl, { credentials: 'same-origin' }); if (!r.ok) throw new Error('closet list ' + r.status);
        const c = await r.json(); if (this.root !== root) return false;
        for (const it of c.items || []) {
          const had = this.options[it.layer]?.findIndex(o => o.id === it.id) ?? -1;
          if (had >= 0 && !(it.file && this.options[it.layer][had].make)) continue;
          if (had >= 0) this.options[it.layer].splice(had, 1);   /* a piece made for this model (Cohen's own glasses) replaces the generic made-to-fit one */
          (this.options[it.layer] = this.options[it.layer] || []).push(it.none ? { id: it.id, label: it.label || it.id, def: !!it.default, node: null, meshes: [], cap: !!it.cap, skin: it.skin }   /* e.g. bald: nothing worn */
            : { id: it.id, label: it.label || it.id, def: !!it.default, node: null, meshes: [], fit: !!it.fit, cap: !!it.cap, skin: it.skin, file: new URL(it.file, new URL(closetUrl, location.href)).href });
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
    if (this.scalp?.length && this.options.hair && !this.options.hair.some(o => o.id === 'bald')) this.options.hair.push({ id: 'bald', label: 'Bald', def: false, node: null, meshes: [] });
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
    (this.options[L] = this.options[L] || []).push({ id: u.mf_option, label: u.mf_label || u.mf_option, def: u.mf_default !== false, node: o, meshes, keep: !!u.mf_keep });
  }
  /* Wardrobe meshes were skinned to an identical copy of the rig: point them at this avatar's own bones by name. */
  bindWardrobe(wscene) { for (const o of this.bindScene(wscene)) this.add(o); }
  bindScene(wscene, fit = false) {
    const bones = {}; let host = null, out = [];
    this.root.traverse(o => { if (o.isBone) bones[o.name] = o; if (o.isSkinnedMesh && !host) host = o; });
    const take = [];
    wscene.traverse(o => { if (o.userData?.mf_layer && o.userData?.mf_option) take.push(o); });
    for (const o of take) {
      const sk = []; o.traverse(m => { if (m.isSkinnedMesh) sk.push(m); });
      if (!sk.length || !host) continue;
      if (this.fitter && fit) {   /* dress room: refit the piece to this body (mf-dress.js) */
        if (!sk.every(m => this.fitter.fit(m, o.userData.mf_layer))) { this.status('An outfit piece could not be fitted to this body, so it was left out.'); continue; }
        o.removeFromParent(); o.position.set(0, 0, 0); o.quaternion.identity(); o.scale.set(1, 1, 1);
        this.fitter.host.parent.add(o); o.visible = false; out.push(o); continue;
      }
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
    if (!opt.node && opt.make && this.fitter) {   /* glasses and sunglasses are made to fit, here */
      const n = this.fitter.accessory(opt.make); this.fitter.host.parent.add(n); n.visible = false;
      const meshes = []; n.traverse(m => { if (m.isMesh) { meshes.push(m); m.userData.mfLayerBase = { color: m.material.color.clone(), map: null, name: m.material.name }; } });
      opt.node = n; opt.meshes = meshes; return Promise.resolve(opt);
    }
    if (opt.node || !opt.file || !this.loader) return Promise.resolve(opt);
    const root = this.root;
    return opt.loading = opt.loading || this.loader.loadAsync(opt.file).then(g => {
      if (this.root !== root) return opt;
      const got = this.bindScene(g.scene, !!opt.fit); const n = got.find(o => o.userData.mf_option === opt.id) || got[0];
      if (!n) throw new Error('no outfit piece in ' + opt.file);
      const meshes = []; n.traverse(m => { if (m.isMesh) meshes.push(m); });
      for (const m of meshes) { const mt = this.orig(m) || m.material; m.userData.mfLayerBase = { color: mt.color.clone(), map: mt.map, name: mt.name || '' }; }
      opt.node = n; opt.meshes = meshes; return opt;
    }).catch(e => { opt.loading = null; this.status('Could not load ' + opt.label + ': ' + e.message); return opt; });
  }
  show(L, id) {
    let want = (this.options[L] || []).find(o => o.id === id);
    if (swapPaused(L, want)) { want = (this.options[L] || []).find(o => o.def) || null; id = want ? want.id : id; }   /* paused swap (saved outfits too): his own piece */
    if (want && !want.node && (want.file || want.make)) {
      this.choice[L] = id;
      this.load(want).then(() => { if (this.choice[L] === id && want.node) { this.choice[L] = null; this.show(L, id); } });
      return;
    }
    for (const opt of this.options[L] || []) { if (!opt.node) continue; const on = opt.id === id || !!opt.keep; opt.node.visible = on; for (const m of opt.meshes) m.visible = on; }   /* split-off parts of a one-piece model stay on: pieces are worn over them */
    if (this.choice[L] !== id) this.changed(L);   /* a piece picked for restyling may just have been taken off */
    this.choice[L] = id; if (L === 'hair') this.baldCap(want?.cap ? want.skin : null);
    if (this.colors[L] || (L === 'hair' && (this.scalp?.length || this.colors.hair))) this.paint(L, this.colors[L] || null);
  }
  /* his own hair (part of the head mesh, marked by _BALD): keep its light and shade, change its colour */
  ownHair(hex) {
    this.root?.traverse(m => {
      const g = m.isMesh && m.geometry, B = g?.attributes?._bald, C = g?.attributes?.color; if (!B || !C) return;
      const u = m.userData; if (!u.mfCap) u.mfCap = { p: g.attributes.position.array.slice(), c: C.array.slice() };
      if (u.mfCap.on) return;   /* bald or a hairstyle on: the cap shows skin */
      const o = u.mfCap.c, n = C.itemSize, lin = hex ? hexLin(hex) : null; let L0 = u.mfCap.L0;
      if (lin && !L0) { let t = 0, k = 0; for (let i = 0; i < B.count; i++) if (B.getW(i)) { t += 0.2126 * o[i * n] + 0.7152 * o[i * n + 1] + 0.0722 * o[i * n + 2]; k++; } L0 = u.mfCap.L0 = Math.max(1e-4, t / Math.max(1, k)); }
      for (let i = 0; i < B.count; i++) {
        const w = B.getW(i); if (!w) continue;
        const l = lin ? (0.2126 * o[i * n] + 0.7152 * o[i * n + 1] + 0.0722 * o[i * n + 2]) / L0 * 0.55 : 0;
        for (let k = 0; k < 3; k++) C.array[i * n + k] = lin ? o[i * n + k] + (Math.min(1, lin[k] * l) - o[i * n + k]) * w : o[i * n + k];
      }
      C.needsUpdate = true;
    });
  }
  /* a layer painted in point colours (Cohen's own hair, its own node since 2026-11-30): new colour, same light and shade */
  vcTint(m, hex) {
    const C = m.geometry.attributes.color, n = C.itemSize, u = m.userData;
    if (!u.mfVC) { const o = C.array.slice(); let t = 0; for (let i = 0; i < C.count; i++) t += 0.2126 * o[i * n] + 0.7152 * o[i * n + 1] + 0.0722 * o[i * n + 2]; u.mfVC = { o, L0: Math.max(1e-4, t / Math.max(1, C.count)) }; }
    const { o, L0 } = u.mfVC, lin = hex ? hexLin(hex) : null;
    for (let i = 0; i < C.count; i++) {
      const l = lin ? Math.min(2.2, (0.2126 * o[i * n] + 0.7152 * o[i * n + 1] + 0.0722 * o[i * n + 2]) / L0) : 0;
      for (let k = 0; k < 3; k++) C.array[i * n + k] = lin ? Math.min(1, lin[k] * l) : o[i * n + k];
    }
    C.needsUpdate = true;
  }
  /* hair that is part of the head (cohen_talk_v1): the _BALD attribute pushes it onto the skull (xyz) and paints it skin (w) */
  baldCap(skin) {
    this.root?.traverse(m => {
      const g = m.isMesh && m.geometry, B = g?.attributes?._bald; if (!B) return;
      const P = g.attributes.position, C = g.attributes.color, u = m.userData;
      if (!u.mfCap) u.mfCap = { p: P.array.slice(), c: C ? C.array.slice() : null };
      const on = !!skin; if (u.mfCap.on === on) return; u.mfCap.on = on;
      for (let i = 0; i < B.count; i++) {
        const w = B.getW(i); if (!w) continue;
        for (let k = 0; k < 3; k++) P.array[i * 3 + k] = u.mfCap.p[i * 3 + k] + (on ? B.array[i * 4 + k] : 0);
        if (C) for (let k = 0; k < 3; k++) { const o = u.mfCap.c[i * C.itemSize + k]; C.array[i * C.itemSize + k] = on ? o + (skin[k] - o) * w : o; }
      }
      P.needsUpdate = true; if (C) C.needsUpdate = true; g.computeBoundingSphere();
    });
  }
  /* bald: the scalp takes the colour of the hands (their texture averaged), not the hair-brown it has under the hair */
  skinTone() {
    if (this._skin) return this._skin; let c = new THREE.Color(0.62, 0.42, 0.32);
    let hm = null; for (const re of [/hand/i, /body_skin|^skin/i]) { this.root?.traverse(m => { const mt = m.isMesh && (this.orig(m) || m.material); if (!hm && mt && re.test(mt.name || '')) hm = m; }); if (hm) break; }
    if (hm) { const mt = this.orig(hm) || hm.material, C = hm.geometry.attributes.color, img = mt.map?.image; c = mt.color.clone();
      let r = 0, g = 0, b = 0, n = 0;
      if (C) { for (let i = 0; i < C.count; i += 7) { r += C.getX(i); g += C.getY(i); b += C.getZ(i); n++; } }
      else if (img?.width) try { const cv = document.createElement('canvas'); cv.width = cv.height = 8; const x = cv.getContext('2d'); x.drawImage(img, 0, 0, 8, 8); const d = x.getImageData(0, 0, 8, 8).data; for (let i = 0; i < d.length; i += 4) { r += toLin(d[i] / 255); g += toLin(d[i + 1] / 255); b += toLin(d[i + 2] / 255); n++; } } catch (e) {}
      if (n) c.setRGB(c.r * r / n, c.g * g / n, c.b * b / n, THREE.LinearSRGBColorSpace);
      if (c.r + c.g + c.b > 2.6 || c.r + c.g + c.b < 0.05) c.setRGB(0.62, 0.42, 0.32, THREE.LinearSRGBColorSpace); }
    return this._skin = c;
  }
  paint(L, hex) {
    const opt = (this.options[L] || []).find(o => o.id === this.choice[L]); if (!opt) return;
    this.colors[L] = hex;
    if (L === 'hair' && !opt.file && !opt.make && !opt.cap) this.ownHair(hex);   /* hair that is part of the head (talking Cohen): tint it in place */
    if (L === 'hair') for (const m of this.scalp || []) {
      const hex2 = this.choice.hair === 'bald' ? null : hex;   /* bald: the scalp shows its own skin colour */   /* the scalp under the hair follows the hair colour (no brown under grey hair) */
      if (!m.userData.mfLayerOwn) { const c = (this.orig(m) || m.material).clone(); m.userData.mfLayerOwn = c; this.assign(m, c); }
      const M = m.userData.mfLayerOwn, b = m.userData.mfLayerBase;
      if (this.choice.hair === 'bald') { M.color.copy(this.skinTone()); M.map = null; M.needsUpdate = true; continue; }
      M.map = b.map;
      if (hex2) { const lin = hexLin(hex2); M.color.setRGB(lin[0] * 0.55, lin[1] * 0.55, lin[2] * 0.55, THREE.LinearSRGBColorSpace); } else M.color.copy(b.color);
      M.needsUpdate = true;
    }
    for (const m of opt.meshes) {
      if (m.userData.mf_vc_tint && m.geometry.attributes.color) { this.vcTint(m, hex); continue; }   /* hair in point colours (Cohen's own hair): tint it, keep its light and shade */
      const base = m.userData.mfLayerBase;
      if (!m.userData.mfLayerOwn) { const c = (this.orig(m) || m.material).clone(); m.userData.mfLayerOwn = c; this.assign(m, c); }
      const M = m.userData.mfLayerOwn, lin = hex ? hexLin(hex) : null;
      if (!hex) { M.color.copy(base.color); M.map = base.map; M.needsUpdate = true; continue; }
      if (base.map) {   /* photo texture: grey copy x colour, scaled so the average comes out as the picked colour */
        const mean = m.userData.mfLum ?? (m.userData.mfLum = meanLum(m, base.map)), k = 1 / toLin(188 / 255);   /* levelled map averages mid-grey */
        M.map = grayMap(base.map, mean); M.color.setRGB(Math.min(4, lin[0] * k), Math.min(4, lin[1] * k), Math.min(4, lin[2] * k), THREE.LinearSRGBColorSpace);
      } else if (/sole|^lens$|_under$|^pad$/i.test(base.name)) continue;   /* soles, dark lenses and the dark undersides of caps keep their colour */
      else M.color.setRGB(lin[0], lin[1], lin[2], THREE.LinearSRGBColorSpace);
      M.needsUpdate = true;
    }
  }
  outfitsFor() { return OUTFITS.filter(p => Object.entries(p.layers).every(([L, id]) => (this.options[L] || []).some(o => o.id === id && !swapPaused(L, o))) && Object.keys(p.colors).every(L => this.options[L])); }
  wear(p) {   /* a whole outfit at once: every layer not named goes back to the model's own piece */
    for (const [L, opts] of Object.entries(this.options)) {
      if (!LAYERS.some(([k]) => k === L)) continue;
      const id = p.layers[L] || (opts.find(o => o.def) || opts[0]).id, hex = p.colors[L] || null;
      this.colors[L] = hex; this.show(L, id); this.paint(L, hex); if (!hex) delete this.colors[L];
    }
    this.worn = p.name;
  }
  /* My wardrobe: outfits kept on this device for this model, one emoji button each */
  wardrobeKey() { return 'mfWardrobe:' + (this.asset || new URLSearchParams(location.search).get('model') || 'model'); }
  wardrobe() { try { return JSON.parse(localStorage.getItem(this.wardrobeKey()) || '[]'); } catch { return []; } }
  keepWardrobe(list) { try { localStorage.setItem(this.wardrobeKey(), JSON.stringify(list.slice(0, 40))); } catch {} }
  saveToWardrobe(name) {
    const layers = {}; for (const [L] of LAYERS) if (this.choice[L]) layers[L] = this.choice[L];
    const top = (this.options.top || []).find(o => o.id === layers.top), list = this.wardrobe();
    list.push({ e: top ? emojiFor('top', top) : '👕', name: name || 'Outfit ' + (list.length + 1), layers, colors: Object.fromEntries(Object.entries(this.colors).filter(([, v]) => v)) });
    this.keepWardrobe(list); return list.at(-1);
  }
  /* Wardrobe on command: a photo or a few words go to ModelForge's AI readers, which pick this model's matching pieces */
  async dressFrom({ picture, text, ai }) {
    const options = {}; for (const [L] of LAYERS) if (this.options[L]?.length) options[L] = this.options[L].filter(o => !swapPaused(L, o)).map(o => ({ id: o.id, label: o.label }));
    const r = await fetch('/api/wardrobe/dress', { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-MF': '1' }, body: JSON.stringify({ options, picture, text, ai }) });
    const j = await r.json().catch(() => ({ error: 'The wardrobe did not answer (' + r.status + ').' }));
    if (!r.ok || j.error) throw new Error(j.error || 'The wardrobe did not answer (' + r.status + ').');
    const p = { e: picture ? '📸' : '💬', name: picture ? 'From your photo' : 'As asked', layers: j.layers || {}, colors: j.colors || {} };
    this.wear(p); this.lastDressed = { ...p, name: j.understood || p.name, by: j.by }; return this.lastDressed;
  }
  outfit() { const d = {}; for (const [L, opts] of Object.entries(this.options)) { const def = (opts.find(o => o.def) || opts[0]).id; if (this.choice[L] && this.choice[L] !== def) d[L] = this.choice[L]; }
    return { layers: d, colors: Object.fromEntries(Object.entries(this.colors).filter(([, v]) => v)) }; }
  renderWardrobe(el) {
    const mk = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };
    const box = mk('div', 'outfit-row wardrobe'); box.appendChild(mk('div', 'outfit-label', 'Wardrobe on command'));
    const row = mk('div', 'outfit-opts');
    const file = document.createElement('input'); file.type = 'file'; file.accept = 'image/*'; file.setAttribute('capture', 'environment'); file.hidden = true; file.className = 'wardrobe-file';
    const snap = mk('button', 'outfit-emoji wardrobe-photo'); snap.type = 'button'; snap.innerHTML = '<span class="oe">📸</span><span class="on2">Wear from photo</span>'; snap.title = 'Take or pick a photo; the avatar wears what is in it';
    const pickAi = document.createElement('select'); pickAi.className = 'wardrobe-ai'; pickAi.title = 'Which AI reads the photo';
    for (const [v, t] of [['auto', 'Auto AI'], ['claude', 'Claude'], ['gemini', 'Gemini'], ['openai', 'OpenAI']]) { const o = document.createElement('option'); o.value = v; o.textContent = t; pickAi.appendChild(o); }
    pickAi.value = this.wardrobeAi || 'auto'; pickAi.onchange = () => { this.wardrobeAi = pickAi.value; };
    const say = document.createElement('input'); say.type = 'text'; say.className = 'wardrobe-text'; say.placeholder = 'or type: red hoodie, jeans and a cap'; say.maxLength = 400;
    const go = mk('button', 'wardrobe-go', '👗 Dress me'); go.type = 'button';
    const note = mk('div', 'wardrobe-note', this.lastDressed ? `${this.lastDressed.e} ${this.lastDressed.name}${this.lastDressed.by ? ' (read by ' + this.lastDressed.by + ')' : ''}` : '');
    const run = async (args, btn) => { btn.disabled = true; note.textContent = args.picture ? 'Reading your photo…' : 'Reading…';
      try { await this.dressFrom({ ...args, ai: this.wardrobeAi || 'auto' }); this.render(); this.status('Dressed: ' + this.lastDressed.name); }
      catch (e) { note.textContent = e.message; this.status(e.message); } btn.disabled = false; };
    snap.onclick = () => file.click();
    file.onchange = async () => { const f = file.files?.[0]; if (!f) return; let pic; try { pic = await photoForAI(f); } catch { note.textContent = 'Could not read that photo.'; return; } run({ picture: pic, text: say.value.trim() }, snap); };
    go.onclick = () => { if (!say.value.trim()) { say.focus(); note.textContent = 'Type what to wear, or use a photo.'; return; } run({ text: say.value.trim() }, go); };
    say.onkeydown = e => { if (e.key === 'Enter') go.click(); };
    row.append(snap, file, say, go, pickAi); box.append(row, note); el.appendChild(box);
    /* My wardrobe */
    const mine = this.wardrobe(), wr = mk('div', 'outfit-row my-wardrobe'); wr.appendChild(mk('div', 'outfit-label', `My wardrobe (${mine.length})`));
    const ws = mk('div', 'outfit-opts');
    mine.forEach((p, i) => { const b = mk('button', 'outfit-emoji'); b.type = 'button'; b.dataset.wardrobe = String(i); b.title = p.name; b.innerHTML = `<span class="oe"></span><span class="on2"></span>`; b.firstChild.textContent = p.e; b.lastChild.textContent = p.name;
      b.classList.toggle('on', this.worn === 'w:' + i); b.onclick = () => { this.wear(p); this.worn = 'w:' + i; this.render(); this.status('Wearing: ' + p.name); };
      const x = mk('button', 'wardrobe-del', '×'); x.type = 'button'; x.title = 'Remove ' + p.name; x.onclick = () => { const l = this.wardrobe(); l.splice(i, 1); this.keepWardrobe(l); this.worn = null; this.render(); };
      const g = mk('span', 'wardrobe-item'); g.append(b, x); ws.appendChild(g); });
    const keep = mk('button', 'wardrobe-keep', '⭐ Keep this outfit'); keep.type = 'button'; keep.title = 'Adds what he is wearing now to My wardrobe';
    keep.onclick = () => { const p = this.saveToWardrobe(); this.worn = 'w:' + (this.wardrobe().length - 1); this.render(); this.status('Kept in My wardrobe: ' + p.name); };
    ws.appendChild(keep); wr.appendChild(ws); el.appendChild(wr);
  }
  render() {
    const el = this.el; if (!el) return; el.textContent = ''; el.hidden = false;
    const h = document.createElement('div'); h.className = 'outfit-head'; h.textContent = this.mode === 'dress' ? 'Dress room: add hair, clothes and glasses fitted to this body, or recolour its own clothes' : 'Outfit: swap or recolour each layer';
    el.appendChild(h);
    const presets = this.outfitsFor();
    if (presets.length > 1) {   /* ready-made outfits, one emoji button each */
      const row = document.createElement('div'); row.className = 'outfit-row outfit-presets';
      const t = document.createElement('div'); t.className = 'outfit-label'; t.textContent = 'Outfits'; row.appendChild(t);
      const bs = document.createElement('div'); bs.className = 'outfit-opts';
      for (const p of presets) { const b = document.createElement('button'); b.type = 'button'; b.className = 'outfit-emoji'; b.dataset.outfit = p.name; b.title = p.name; b.setAttribute('aria-label', p.name);
        b.innerHTML = `<span class="oe">${p.e}</span><span class="on2">${p.name}</span>`; b.classList.toggle('on', this.worn === p.name);
        b.onclick = () => { this.wear(p); this.render(); this.status('Wearing: ' + p.name); }; bs.appendChild(b); }
      row.appendChild(bs); el.appendChild(row);
    }
    if (Object.keys(this.options).some(L => L !== 'body' && L !== 'hands')) this.renderWardrobe(el);
    for (const [L, label] of LAYERS) {
      const opts = this.options[L]; if (!opts?.length) continue;
      const row = document.createElement('div'); row.className = 'outfit-row';
      const t = document.createElement('div'); t.className = 'outfit-label'; t.textContent = label; row.appendChild(t);
      const bs = document.createElement('div'); bs.className = 'outfit-opts';
      for (const o of opts.filter(o => !swapPaused(L, o))) { const b = document.createElement('button'); b.type = 'button'; b.textContent = emojiFor(L, o) + ' ' + o.label; b.dataset.layer = L; b.dataset.option = o.id; b.classList.toggle('on', this.choice[L] === o.id);
        b.onclick = () => { this.worn = null; this.show(L, o.id); this.render(); }; bs.appendChild(b); }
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
