/* ModelForge style modes (Master Animal Asset Library, lane 5): one animal, one rig, five looks.

     Cinematic        physically based skin (sheen on fur and feathers, clear coat on wet skin and shells) and, where
                      the model carries a fur map (extras.mf_fur from recon/creatures_v2/species_skin.py), real shell
                      fur: 8 to 18 layers grown along the surface, combed by the fur flow, longer where the coat is
                      longer, darker at the roots like an undercoat.
     Realistic game   the model exactly as published (the default).
     Animated         semi-realistic feature-animation look: softer, warmer, more saturated colour, gentler surface
                      detail, smooth shading.
     Cartoon          flat cel shading in a few colour bands, an ink outline, posterised colours.
     Low-poly mobile  a few thousand flat-shaded faces, one colour per face, built on the fly from the same mesh.

   All five keep the same skeleton, skin weights and clips: the outline and fur layers are extra skinned meshes bound to
   the model's own skeleton, and the low-poly mesh keeps each kept point's own bone weights, so Idle, Walk, Roar and the
   rest play unchanged in every style. Switching back to Realistic game restores the original materials and geometry
   object for object. Nothing here changes the stored model.

   const styles = new StyleModes({ assign: (mesh, material) => {...} });   // how the host puts a material on a mesh
   await styles.attach(root, gltf);  await styles.set('cartoon');  styles.detach(); */
import * as THREE from 'three';

export const STYLE_MODES = [
  { id: 'cinematic', label: 'Cinematic', hint: 'Photoreal: sheen, wet clear coat and real fur layers' },
  { id: 'game', label: 'Game', hint: 'As published, game-ready (default)' },
  { id: 'animated', label: 'Animated', hint: 'Semi-realistic feature-animation look' },
  { id: 'cartoon', label: 'Cartoon', hint: 'Cel shading with an ink outline' },
  { id: 'lowpoly', label: 'Low-poly', hint: 'Few faces, flat colours, for phones' },
];
const IDS = STYLE_MODES.map(s => s.id);
const isPhone = () => typeof matchMedia === 'function' && matchMedia('(pointer: coarse)').matches;

/* ---------- small image helpers (all on a 512 px copy of the colour texture) ---------- */
function imgOf(tex) { return tex && (tex.image || tex.source?.data) || null; }
function pixels(tex, size = 512) {
  const im = imgOf(tex); if (!im) return null;
  const c = document.createElement('canvas'); c.width = c.height = size; const g = c.getContext('2d', { willReadFrequently: true });
  g.drawImage(im, 0, 0, size, size); return { c, g, d: g.getImageData(0, 0, size, size), size };
}
function blur(a, w, h, r) {   // separable box blur, 3 passes ~ gaussian; a = Float32Array(w*h*3)
  const t = new Float32Array(a.length), out = a.slice();
  for (let pass = 0; pass < 3; pass++) {
    for (let y = 0; y < h; y++) for (let ch = 0; ch < 3; ch++) { let s = 0; for (let x = -r; x <= r; x++) s += out[(y * w + Math.min(w - 1, Math.max(0, x))) * 3 + ch];
      for (let x = 0; x < w; x++) { t[(y * w + x) * 3 + ch] = s / (2 * r + 1); s += out[(y * w + Math.min(w - 1, x + r + 1)) * 3 + ch] - out[(y * w + Math.max(0, x - r)) * 3 + ch]; } }
    for (let x = 0; x < w; x++) for (let ch = 0; ch < 3; ch++) { let s = 0; for (let y = -r; y <= r; y++) s += t[(Math.min(h - 1, Math.max(0, y)) * w + x) * 3 + ch];
      for (let y = 0; y < h; y++) { out[(y * w + x) * 3 + ch] = s / (2 * r + 1); s += t[(Math.min(h - 1, y + r + 1) * w + x) * 3 + ch] - t[(Math.max(0, y - r) * w + x) * 3 + ch]; } }
  }
  return out;
}
function toFloat(d) { const n = d.width * d.height, a = new Float32Array(n * 3); for (let i = 0; i < n; i++) { a[i * 3] = d.data[i * 4] / 255; a[i * 3 + 1] = d.data[i * 4 + 1] / 255; a[i * 3 + 2] = d.data[i * 4 + 2] / 255; } return a; }
function texFrom(a, w, h, like) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d'); const d = g.createImageData(w, h);
  for (let i = 0; i < w * h; i++) { d.data[i * 4] = Math.max(0, Math.min(255, a[i * 3] * 255)); d.data[i * 4 + 1] = Math.max(0, Math.min(255, a[i * 3 + 1] * 255)); d.data[i * 4 + 2] = Math.max(0, Math.min(255, a[i * 3 + 2] * 255)); d.data[i * 4 + 3] = 255; }
  g.putImageData(d, 0, 0); const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.flipY = like ? like.flipY : false; t.wrapS = like?.wrapS ?? THREE.ClampToEdgeWrapping; t.wrapT = like?.wrapT ?? THREE.ClampToEdgeWrapping; t.anisotropy = 4; return t;
}
const satur = (a, k, lift) => { for (let i = 0; i < a.length; i += 3) { const l = .3 * a[i] + .59 * a[i + 1] + .11 * a[i + 2]; for (let c = 0; c < 3; c++) a[i + c] = (l + (a[i + c] - l) * k) * (1 - lift) + lift * Math.sqrt(Math.max(0, a[i + c])); } return a; };

/* animated: soft, warm, saturated */
export function animatedTexture(tex) {
  const p = pixels(tex, 512); if (!p) return null;
  const a = satur(blur(toFloat(p.d), 512, 512, 2), 1.28, .18); return texFrom(a, 512, 512, tex);
}
/* cartoon: smooth, then a few flat colour bands (k-means), then a majority filter so the bands have clean edges */
export function cartoonTexture(tex, k = 7) {
  const p = pixels(tex, 384); if (!p) return null; const S = 384, n = S * S;
  const a = satur(blur(toFloat(p.d), S, S, 3), 1.35, .12);
  const cen = []; for (let i = 0; i < k; i++) { const j = Math.floor((i + .5) / k * n) * 3; cen.push([a[j], a[j + 1], a[j + 2]]); }
  const lab = new Uint8Array(n);
  for (let it = 0; it < 8; it++) {
    const acc = cen.map(() => [0, 0, 0, 0]);
    for (let i = 0; i < n; i += (it < 7 ? 3 : 1)) { let b = 0, bd = 1e9; for (let c = 0; c < k; c++) { const d = (a[i * 3] - cen[c][0]) ** 2 + (a[i * 3 + 1] - cen[c][1]) ** 2 + (a[i * 3 + 2] - cen[c][2]) ** 2; if (d < bd) { bd = d; b = c; } } lab[i] = b; const s = acc[b]; s[0] += a[i * 3]; s[1] += a[i * 3 + 1]; s[2] += a[i * 3 + 2]; s[3]++; }
    for (let c = 0; c < k; c++) if (acc[c][3]) cen[c] = [acc[c][0] / acc[c][3], acc[c][1] / acc[c][3], acc[c][2] / acc[c][3]];
  }
  const lab2 = lab.slice(), cnt = new Uint16Array(k);
  for (let y = 1; y < S - 1; y++) for (let x = 1; x < S - 1; x++) { cnt.fill(0); let b = lab[y * S + x], bc = 0; for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const l = lab[(y + dy) * S + x + dx]; if (++cnt[l] > bc) { bc = cnt[l]; b = l; } } lab2[y * S + x] = b; }
  const o = new Float32Array(n * 3); for (let i = 0; i < n; i++) { const c = cen[lab2[i]]; o[i * 3] = c[0]; o[i * 3 + 1] = c[1]; o[i * 3 + 2] = c[2]; }
  const t = texFrom(o, S, S, tex); t.magFilter = THREE.NearestFilter; return t;
}
let _grad = null;
function toonGradient() {
  if (_grad) return _grad; const d = new Uint8Array([70, 70, 70, 255, 160, 160, 160, 255, 255, 255, 255, 255]);
  _grad = new THREE.DataTexture(d, 3, 1, THREE.RGBAFormat); _grad.minFilter = _grad.magFilter = THREE.NearestFilter; _grad.needsUpdate = true; return _grad;
}

/* ---------- low-poly: vertex clustering that keeps each kept point's bone weights ---------- */
export function lowPolyGeometry(geo, cell, colorTex) {
  const P = geo.attributes.position, n = P.count, idx = geo.index ? geo.index.array : Array.from({ length: n }, (_, i) => i);
  const key = new Map(), rep = new Int32Array(n), sum = [];
  for (let i = 0; i < n; i++) {
    const k = Math.floor(P.getX(i) / cell) + ',' + Math.floor(P.getY(i) / cell) + ',' + Math.floor(P.getZ(i) / cell);
    let c = key.get(k); if (c === undefined) { c = sum.length; key.set(k, c); sum.push([0, 0, 0, 0, i]); }
    rep[i] = c; const s = sum[c]; s[0] += P.getX(i); s[1] += P.getY(i); s[2] += P.getZ(i); s[3]++;
  }
  // the kept point of each cluster: the original point nearest the cluster's mean (its bone weights stay true)
  const best = sum.map(() => [1e9, -1]);
  for (let i = 0; i < n; i++) { const s = sum[rep[i]]; const d = (P.getX(i) - s[0] / s[3]) ** 2 + (P.getY(i) - s[1] / s[3]) ** 2 + (P.getZ(i) - s[2] / s[3]) ** 2; const b = best[rep[i]]; if (d < b[0]) { b[0] = d; b[1] = i; } }
  const faces = [], seen = new Set();
  for (let f = 0; f < idx.length; f += 3) {
    const a = rep[idx[f]], b = rep[idx[f + 1]], c = rep[idx[f + 2]]; if (a === b || b === c || a === c) continue;
    const s = [a, b, c].sort((x, y) => x - y).join(','); if (seen.has(s)) continue; seen.add(s); faces.push([a, b, c, idx[f], idx[f + 1], idx[f + 2]]);
  }
  const m = faces.length * 3, pos = new Float32Array(m * 3), col = new Float32Array(m * 3);
  const SI = geo.attributes.skinIndex, SW = geo.attributes.skinWeight, UV = geo.attributes.uv;
  const si = SI ? new (SI.array.constructor)(m * 4) : null, sw = SW ? new Float32Array(m * 4) : null;
  const px = colorTex ? pixels(colorTex, 256) : null;
  const sample = (u, v) => { if (!px) return [.6, .58, .55]; const flip = colorTex.flipY; const x = Math.min(255, Math.max(0, Math.floor(u * 256))), y = Math.min(255, Math.max(0, Math.floor((flip ? 1 - v : v) * 256))); const o = (y * 256 + x) * 4; return [px.d.data[o] / 255, px.d.data[o + 1] / 255, px.d.data[o + 2] / 255]; };
  if (px) { const a = blur(toFloat(px.d), 256, 256, 4); for (let i = 0; i < 256 * 256; i++) { px.d.data[i * 4] = a[i * 3] * 255; px.d.data[i * 4 + 1] = a[i * 3 + 1] * 255; px.d.data[i * 4 + 2] = a[i * 3 + 2] * 255; } }
  const lin = c => c <= .04045 ? c / 12.92 : Math.pow((c + .055) / 1.055, 2.4);
  faces.forEach((F, fi) => {
    let u = 0, v = 0; if (UV) for (let k = 3; k < 6; k++) { u += UV.getX(F[k]) / 3; v += UV.getY(F[k]) / 3; }
    const c = sample(u, v).map(lin);
    for (let k = 0; k < 3; k++) {
      const s = sum[F[k]], o = fi * 3 + k, keep = best[F[k]][1];
      pos[o * 3] = s[0] / s[3]; pos[o * 3 + 1] = s[1] / s[3]; pos[o * 3 + 2] = s[2] / s[3];
      col[o * 3] = c[0]; col[o * 3 + 1] = c[1]; col[o * 3 + 2] = c[2];
      if (si) for (let j = 0; j < 4; j++) { si[o * 4 + j] = SI.getComponent(keep, j); sw[o * 4 + j] = SW.getComponent(keep, j); }
    }
  });
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('color', new THREE.BufferAttribute(col, 3));
  if (si) { g.setAttribute('skinIndex', new THREE.BufferAttribute(si, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(sw, 4)); }
  g.computeVertexNormals(); g.computeBoundingBox(); g.computeBoundingSphere(); g.userData.lowpoly = { faces: faces.length, from: idx.length / 3 };
  return g;
}

/* ---------- shader patches ---------- */
function outlineMaterial(width) {
  const m = new THREE.MeshBasicMaterial({ color: 0x15110e, side: THREE.BackSide });
  m.onBeforeCompile = s => { s.uniforms.uOutline = { value: width }; s.vertexShader = 'uniform float uOutline;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed += normalize(normal) * uOutline;'); };
  m.customProgramCacheKey = () => 'mf-outline'; return m;
}
const FUR_VS_HEAD = 'uniform float uH; uniform float uMaxLen; uniform float uComb; uniform sampler2D uFurLen;\nattribute vec3 _furdir;\nvarying vec3 vBase; varying float vFurLen;\n';
const FUR_VS = `#include <begin_vertex>
  float fl = texture2D(uFurLen, uv).r * uMaxLen;
  transformed += (normal * uH + _furdir * (uH * uH * uComb)) * fl;
  vBase = position; vFurLen = fl;`;
const FUR_FS_HEAD = 'uniform float uH; uniform float uFreq; uniform float uUnder;\nvarying vec3 vBase; varying float vFurLen;\nfloat mfh(vec3 p){ return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }\n';
const FUR_FS = `#include <map_fragment>
  if (vFurLen < 0.0008) discard;
  vec3 q = vBase * uFreq; vec3 c = floor(q);
  float r1 = mfh(c), len = 0.45 + 0.55 * r1;
  vec3 sp = c + 0.5 + (vec3(mfh(c + 1.7), mfh(c + 3.1), mfh(c + 5.3)) - 0.5) * 0.5;
  float d = length(q - sp);
  if (uH > len || d > 0.48 * (1.0 - uH / len)) discard;
  diffuseColor.rgb *= mix(uUnder, 1.06, uH);`;
function furMaterial(base, h, o) {
  const m = new THREE.MeshStandardMaterial({ map: base.map || null, color: base.color ? base.color.clone() : new THREE.Color(1, 1, 1), roughness: .92, metalness: 0 });
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, { uH: { value: h }, uMaxLen: { value: o.maxLen }, uComb: { value: o.comb }, uFurLen: { value: o.lenTex }, uFreq: { value: o.freq }, uUnder: { value: o.under } });
    s.vertexShader = FUR_VS_HEAD + s.vertexShader.replace('#include <begin_vertex>', FUR_VS);
    s.fragmentShader = FUR_FS_HEAD + s.fragmentShader.replace('#include <map_fragment>', FUR_FS);
  };
  m.customProgramCacheKey = () => 'mf-fur'; return m;
}
function physicalFrom(o) {
  if (o.isMeshPhysicalMaterial) { const m = o.clone(); m.envMapIntensity = 1.25; return m; }
  const m = new THREE.MeshPhysicalMaterial();
  for (const k of ['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'aoMapIntensity', 'emissiveMap', 'alphaMap', 'roughness', 'metalness', 'transparent', 'opacity', 'side', 'alphaTest', 'vertexColors', 'flatShading', 'depthWrite', 'name'])
    if (o[k] !== undefined) m[k] = o[k];
  if (o.color) m.color.copy(o.color); if (o.emissive) m.emissive.copy(o.emissive); if (o.normalScale) m.normalScale.copy(o.normalScale);
  m.envMapIntensity = 1.25; m.userData = { ...o.userData }; return m;
}

/* ---------- the switcher ---------- */
export class StyleModes {
  constructor(opts = {}) { this.o = opts; this.root = null; this.cur = 'game'; this.extra = []; this.cacheTex = new Map(); this.low = new Map(); }

  /* root: the model's scene; gltf: the GLTFLoader result (for the fur maps in the material extras) */
  async attach(root, gltf = null) {
    this.detach(); this.root = root; this.meshes = []; this.cur = 'game';
    root.traverse(o => { if (o.isMesh && !o.userData.mfStyleExtra) this.meshes.push(o); });
    this.orig = new Map(this.meshes.map(m => [m, { mat: m.userData.mat || m.material, geo: m.geometry }]));
    const box = new THREE.Box3().setFromObject(root); this.size = Math.max(...box.getSize(new THREE.Vector3()).toArray()) || 1;
    // fur and surface info written by species_skin.py
    this.fur = new Map(); this.surface = null;
    const p = gltf?.parser;
    if (p) for (const m of this.meshes) {
      const a = p.associations.get(this.orig.get(m).mat); const mi = a?.materials; if (mi == null) continue;
      const ex = p.json.materials?.[mi]?.extras || {};
      if (ex.mf_surface) this.surface = ex.mf_surface;
      if (ex.mf_fur && m.geometry.attributes._furdir) {
        try { const lenTex = await p.getDependency('texture', ex.mf_fur.lengthTexture); lenTex.colorSpace = THREE.NoColorSpace; this.fur.set(m, { ...ex.mf_fur, lenTex }); } catch (e) { /* no fur layers then */ }
      }
    }
    return { surface: this.surface, fur: this.fur.size > 0 };
  }

  info() { return { style: this.cur, surface: this.surface, fur: this.fur ? this.fur.size > 0 : false }; }

  _clearExtra() { for (const e of this.extra) { e.parent?.remove(e); if (e.material?.dispose) e.material.dispose(); } this.extra = []; }

  _put(m, mat, geo) { if (geo && m.geometry !== geo) m.geometry = geo; (this.o.assign || ((mm, x) => { mm.material = x; }))(m, mat); }

  _tex(kind, t) {
    if (!t) return null; const k = kind + ':' + t.uuid;
    if (!this.cacheTex.has(k)) this.cacheTex.set(k, kind === 'animated' ? animatedTexture(t) : cartoonTexture(t));
    return this.cacheTex.get(k);
  }

  _hull(m, mat) {   // an extra mesh on the same skeleton (outline, fur layer)
    const e = m.isSkinnedMesh ? new THREE.SkinnedMesh(m.geometry, mat) : new THREE.Mesh(m.geometry, mat);
    if (m.isSkinnedMesh) { e.bind(m.skeleton, m.bindMatrix); e.bindMode = m.bindMode; }
    e.position.copy(m.position); e.quaternion.copy(m.quaternion); e.scale.copy(m.scale);
    if (m.morphTargetInfluences) { e.morphTargetInfluences = m.morphTargetInfluences; e.morphTargetDictionary = m.morphTargetDictionary; }
    e.frustumCulled = false; e.userData.mfStyleExtra = true; e.raycast = () => {}; m.parent.add(e); this.extra.push(e); return e;
  }

  async set(id) {
    if (!this.root || !IDS.includes(id)) return this.info();
    this._clearExtra();
    for (const m of this.meshes) {
      const { mat: o, geo } = this.orig.get(m); const big = (geo.index ? geo.index.count : geo.attributes.position.count) / 3 > 4000;
      if (id === 'game') { this._put(m, o, geo); continue; }
      if (id === 'cinematic') { this._put(m, physicalFrom(o), geo); continue; }
      if (id === 'animated') {
        const x = new THREE.MeshStandardMaterial({ map: this._tex('animated', o.map) || o.map || null, color: o.color ? o.color.clone() : undefined, normalMap: o.normalMap || null,
          aoMap: o.aoMap || null, roughness: Math.max(.55, o.roughness ?? .7), metalness: 0, transparent: o.transparent, opacity: o.opacity, side: o.side, envMapIntensity: 1.15 });
        if (o.normalMap) x.normalScale.set(.3, .3);
        if (o.color && !o.map) { const hsl = {}; x.color.getHSL(hsl); x.color.setHSL(hsl.h, Math.min(1, hsl.s * 1.25), Math.min(.92, hsl.l * 1.05 + .03)); }
        this._put(m, x, geo); continue;
      }
      if (id === 'cartoon') {
        const x = new THREE.MeshToonMaterial({ map: this._tex('cartoon', o.map) || null, color: o.color ? o.color.clone() : new THREE.Color(1, 1, 1), gradientMap: toonGradient(), transparent: o.transparent, opacity: o.opacity, side: o.side });
        if (o.color && !o.map) { const hsl = {}; x.color.getHSL(hsl); x.color.setHSL(hsl.h, Math.min(1, hsl.s * 1.3), hsl.l); }
        this._put(m, x, geo);
        if (big) this._hull(m, outlineMaterial(this.size * .0035));
        continue;
      }
      if (id === 'lowpoly') {
        if (!big) { const x = new THREE.MeshStandardMaterial({ color: o.color ? o.color.clone() : 0x999999, map: o.map || null, flatShading: true, roughness: .8, metalness: 0, side: o.side }); this._put(m, x, geo); continue; }
        if (!this.low.has(m)) this.low.set(m, lowPolyGeometry(geo, this.size / (isPhone() ? 38 : 48), o.map));
        const x = new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, roughness: .85, metalness: 0, side: THREE.DoubleSide });
        this._put(m, x, this.low.get(m));
      }
    }
    if (id === 'cinematic') for (const [m, f] of this.fur) {
      const N = isPhone() ? 8 : 16, freq = 1 / Math.min(.006, Math.max(.0012, f.maxLength_m * .06)), base = this.orig.get(m).mat;
      for (let i = 1; i <= N; i++) {
        const e = this._hull(m, furMaterial(base, i / N, { maxLen: f.maxLength_m, comb: f.comb ?? .5, lenTex: f.lenTex, freq, under: f.undercoat ?? .6 }));
        e.renderOrder = i;
      }
    }
    this.cur = id; this.o.changed?.(id); return this.info();
  }

  detach() {
    if (!this.root) return; this._clearExtra();
    for (const m of this.meshes || []) { const r = this.orig.get(m); if (r) this._put(m, r.mat, r.geo); }
    for (const g of this.low.values()) g.dispose(); this.low.clear();
    for (const t of this.cacheTex.values()) t?.dispose(); this.cacheTex.clear();
    this.root = null; this.cur = 'game';
  }
}
