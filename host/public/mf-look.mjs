/* ModelForge shared part + look model (browser and server, no dependencies).
   One vocabulary for "which part" and "how it looks", used by:
   - the tap-to-select part panel (mf-parts.js) in the Models page and the Workbench,
   - the appearance store and GLB export on the server (appearance.mjs),
   - typed Edit with instructions (edit-plan.mjs: "make the mirror chrome").
   A look never changes geometry: only material values (MF-R002). */

import { cleanPaint, isEmptyPaint } from './mf-paint.mjs';
export const LOOK_FORMAT = 'modelforge-appearance/1';

/* Finishes a person can pick. Values are glTF metallic-roughness terms; colour is sRGB hex (null = keep the part's colour). */
export const FINISHES = {
  paint:  { label: 'Paint',  metal: 0,    rough: 0.38, clearcoat: 0.6 },
  gloss:  { label: 'Gloss',  metal: 0,    rough: 0.12, clearcoat: 1 },
  satin:  { label: 'Satin',  metal: 0,    rough: 0.5,  clearcoat: 0.2 },
  matte:  { label: 'Matte',  metal: 0,    rough: 0.88, clearcoat: 0 },
  chrome: { label: 'Chrome', metal: 1,    rough: 0.08, clearcoat: 0, color: '#f2f4f7', solid: true },
  /* Coloured mirror wrap. The vehicle viewer's metallic checkbox was metalness 0.65 and its shine
     slider at the top was roughness 0.05, clearcoat 1, clearcoat roughness 0.02 (gt40.html applyPaint).
     Colour is kept (a wrap, not the silver Chrome plate). Needs a natural-light environment to read. */
  wrap:   { label: 'Chrome wrap', metal: 0.65, rough: 0.05, clearcoat: 1, clearcoatRoughness: 0.02 },
  metal:  { label: 'Brushed metal', metal: 1, rough: 0.34, clearcoat: 0, color: '#b8bcc2', solid: true },
  glass:  { label: 'Clear glass', metal: 0, rough: 0.03, clearcoat: 0, opacity: 0.28, solid: true, color: '#dfe8ee' },
  film:   { label: 'Tinted film', metal: 0, rough: 0.05, clearcoat: 0, opacity: 0.78, tint: 0.7, solid: true },
  mirror: { label: 'Mirror lens', metal: 1, rough: 0.02, clearcoat: 0, opacity: 0.92, solid: true, color: '#9aa7b8' },
  rubber: { label: 'Rubber', metal: 0, rough: 0.95, clearcoat: 0, color: '#161616', solid: true },
  fur:    { label: 'Fur',    metal: 0, rough: 0.84, clearcoat: 0.08, clearcoatRoughness: 0.6 },
  skin:   { label: 'Skin',   metal: 0, rough: 0.46, clearcoat: 0.28, clearcoatRoughness: 0.35 },
};
/* Words that name a finish in a typed instruction ("make the mirror chrome", "rubber tyres", "brushed metal grille"). */
export const FINISH_WORDS = { 'chrome wrap': 'wrap', 'chrome wrapped': 'wrap', chrome: 'chrome', chromed: 'chrome', 'chrome plated': 'chrome', 'brushed metal': 'metal', 'bare metal': 'metal', 'brushed aluminium': 'metal', 'brushed aluminum': 'metal', 'polished metal': 'chrome',
  rubber: 'rubber', 'mirror tint': 'mirror', 'mirrored': 'mirror', 'tinted film': 'film', 'window film': 'film', 'clear glass': 'glass', satin: 'satin', fur: 'fur', furred: 'fur', skin: 'skin', 'bare skin': 'skin' };
export const FINISH_RE = new RegExp('\\b(' + Object.keys(FINISH_WORDS).sort((a, b) => b.length - a.length).map(w => w.replace(/ /g, '\\s+')).join('|') + ')\\b', 'i');
export const finishOf = text => { const m = String(text || '').match(FINISH_RE); return m ? FINISH_WORDS[m[1].toLowerCase().replace(/\s+/g, ' ')] : null; };

/* ---------- colour ---------- */
const toLin = c => c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
const toSrgb = c => c <= 0.0031308 ? c * 12.92 : 1.055 * Math.pow(c, 1 / 2.4) - 0.055;
export const hexToLinear = h => { const m = /^#?([0-9a-f]{6})$/i.exec(String(h || '')); if (!m) return null; return [0, 2, 4].map(i => toLin(parseInt(m[1].slice(i, i + 2), 16) / 255)); };
export const linearToHex = rgb => '#' + rgb.slice(0, 3).map(v => Math.round(Math.max(0, Math.min(1, toSrgb(v))) * 255).toString(16).padStart(2, '0')).join('');

/* ---------- part names in everyday words ---------- */
const SIDE = { l: 'left', r: 'right', fl: 'front left', fr: 'front right', rl: 'rear left', rr: 'rear right', lf: 'left front', rf: 'right front', lr: 'left rear' };
const KIND_RULES = [
  ['glass', /glass|window|windshield|windscreen|lens|visor|sunglass|goggle/i],
  ['wheel', /wheel|tyre|tire|rim\b|hub|spoke/i],
  ['mirror', /mirror/i],
  ['lamp', /lamp|light|led\b|beacon/i],
  ['chrome', /chrome|bumper|trim|grille|grill/i],
  ['paint', /paint|body|shell|panel|fender|hood|door|roof|cab/i],
  ['skin', /skin|face|head|body_?mesh|geometry_\d/i],
];
export function kindOf(name, matName = '') { const s = (name || '') + ' ' + (matName || ''); for (const [k, re] of KIND_RULES) if (re.test(s)) return k; return 'part'; }
export function niceName(raw) {
  let s = String(raw || '').replace(/\.\d{3}$/, '').replace(/_[0-9a-f]{6}$/i, '');
  const parts = s.split(/[_\-\s.]+/).filter(Boolean).map(w => SIDE[w.toLowerCase()] || w.toLowerCase());
  s = parts.join(' ').replace(/\bgeometry \d+\b/, 'whole model').replace(/\bmesh \d+\b/, 'piece').trim();
  return s ? s[0].toUpperCase() + s.slice(1) : 'Part';
}
/* "wheel_front_l" and "wheel_rear_r" are alike: same name once sides, positions and numbers are dropped. */
export function alikeKey(name) {
  return String(name || '').toLowerCase().replace(/\.\d{3}$/, '').split(/[_\-\s.]+/).filter(w => w && !/^\d+$/.test(w) && !/^(l|r|fl|fr|rl|rr|lf|rf|lr|left|right|front|rear|back|upper|lower|inner|outer|driver|passenger)$/.test(w)).join('_') || 'part';
}
export const partKey = (node, prim) => `n${node}.p${prim}`;
export const parseKey = k => { const m = /^n(\d+)\.p(\d+)$/.exec(k || ''); return m ? { node: +m[1], prim: +m[2] } : null; };

/* ---------- a look on top of a base material ---------- */
/* base: { color:[r,g,b] linear, opacity, metal, rough, hasMap, clearcoat }   look: { color, finish, opacity, tint, gloss, metal, hidden, keepTexture }
   returns the resolved values, in the same terms. */
export function resolveLook(base, look = {}) {
  const f = FINISHES[look.finish] || null;
  let color = (look.color && hexToLinear(look.color)) || (f?.color && hexToLinear(f.color)) || base.color.slice(0, 3);
  let opacity = look.opacity ?? f?.opacity ?? base.opacity ?? 1;
  let metal = look.metal ?? f?.metal ?? base.metal ?? 0;
  let rough = look.gloss != null ? 1 - look.gloss : f?.rough ?? base.rough ?? 0.5;
  const tint = look.tint ?? f?.tint ?? 0;
  if (tint > 0) color = color.map(v => v * (1 - 0.92 * tint));
  const keepMap = base.hasMap && (look.keepTexture ?? !(look.color || f?.solid));
  return { color, opacity: Math.max(0, Math.min(1, opacity)), metal: Math.max(0, Math.min(1, metal)), rough: Math.max(0.02, Math.min(1, rough)),
    clearcoat: f ? f.clearcoat : base.clearcoat ?? 0,
    clearcoatRoughness: f ? (f.clearcoatRoughness ?? (f.clearcoat > 0 ? 0.08 : 0)) : (base.clearcoatRoughness ?? 0),
    keepMap, hidden: !!look.hidden, transparent: opacity < 0.999 };
}
export const isEmptyLook = l => !l || !Object.entries(l).some(([k, v]) => v != null && v !== false && !(k === 'keepTexture'));

/* glTF material JSON -> base, and base+look -> a new glTF material JSON (the original is left alone) */
export function baseOfGltf(m = {}) {
  const p = m.pbrMetallicRoughness || {}, c = p.baseColorFactor || [1, 1, 1, 1];
  return { color: c.slice(0, 3), opacity: c[3] ?? 1, metal: p.metallicFactor ?? 1, rough: p.roughnessFactor ?? 1, hasMap: !!p.baseColorTexture, clearcoat: m.extensions?.KHR_materials_clearcoat?.clearcoatFactor ?? 0 };
}
export function gltfWithLook(m = {}, look = {}, name = '') {
  const r = resolveLook(baseOfGltf(m), look), out = JSON.parse(JSON.stringify(m || {}));
  const p = out.pbrMetallicRoughness = out.pbrMetallicRoughness || {};
  p.baseColorFactor = [...r.color.map(v => +v.toFixed(5)), +r.opacity.toFixed(4)];
  p.metallicFactor = +r.metal.toFixed(4); p.roughnessFactor = +r.rough.toFixed(4);
  if (!r.keepMap) delete p.baseColorTexture;
  if (r.metal > 0.5 && !look.keepTexture) delete p.metallicRoughnessTexture; // chrome/metal presets: flat values, not the old roughness map
  if (r.transparent) { out.alphaMode = 'BLEND'; out.doubleSided = true; } else if (out.alphaMode === 'BLEND') delete out.alphaMode;
  if (r.clearcoat > 0) out.extensions = { ...(out.extensions || {}), KHR_materials_clearcoat: { clearcoatFactor: r.clearcoat, clearcoatRoughnessFactor: r.clearcoatRoughness ?? 0.08 } };
  else if (out.extensions?.KHR_materials_clearcoat) { delete out.extensions.KHR_materials_clearcoat; if (!Object.keys(out.extensions).length) delete out.extensions; }
  out.name = (m.name || 'material') + (name ? '_' + name : '_look');
  out.extras = { ...(out.extras || {}), birco_look: look };
  return out;
}

/* A short plain description of a look ("chrome", "red, 60% see-through") */
export function describeLook(l = {}) {
  const bits = [];
  if (l.finish) bits.push(FINISHES[l.finish]?.label.toLowerCase() || l.finish);
  if (l.color) bits.push(l.color);
  if (l.opacity != null && l.opacity < 0.999) bits.push(Math.round((1 - l.opacity) * 100) + '% see-through');
  if (l.tint) bits.push(Math.round(l.tint * 100) + '% tint');
  if (l.gloss != null) bits.push(Math.round(l.gloss * 100) + '% shine');
  if (l.metal != null) bits.push(Math.round(l.metal * 100) + '% metal');
  if (l.hidden) bits.push('hidden');
  return bits.join(', ') || 'original';
}

/* ---------- areas of a one-piece model: triangle lists, packed small ---------- */
export function packTris(list) {
  const s = [...new Set(list)].sort((a, b) => a - b), bytes = []; let prev = -1;
  for (const t of s) { let d = t - prev - 1; prev = t; do { let b = d & 127; d >>>= 7; if (d) b |= 128; bytes.push(b); } while (d); }
  let bin = ''; for (const b of bytes) bin += String.fromCharCode(b);
  return btoa(bin);
}
export function unpackTris(s) {
  const bin = atob(String(s || '')), out = []; let prev = -1, d = 0, sh = 0;
  for (let i = 0; i < bin.length; i++) { const b = bin.charCodeAt(i); d |= (b & 127) << sh; if (b & 128) { sh += 7; continue; } prev = prev + d + 1; out.push(prev); d = 0; sh = 0; }
  return out;
}

/* Validate a look document from a client. Returns a clean copy or throws Error(message). */
const HEX = /^#[0-9a-f]{6}$/i;
function cleanOne(l) {
  if (!l || typeof l !== 'object') return {};
  const o = {};
  if (l.color != null) { if (!HEX.test(l.color)) throw new Error('A colour must look like #1a2b3c.'); o.color = l.color.toLowerCase(); }
  if (l.finish != null) { if (!FINISHES[l.finish]) throw new Error('Unknown finish.'); o.finish = l.finish; }
  for (const k of ['opacity', 'tint', 'gloss', 'metal']) if (l[k] != null) { const v = +l[k]; if (!Number.isFinite(v) || v < 0 || v > 1) throw new Error('Slider values run from 0 to 1.'); o[k] = +v.toFixed(3); }
  if (l.hidden) o.hidden = true;
  if (l.keepTexture != null) o.keepTexture = !!l.keepTexture;
  return o;
}
export function cleanLookDoc(d) {
  if (!d || typeof d !== 'object') throw new Error('Nothing to save.');
  const parts = {}, regions = [];
  for (const [k, v] of Object.entries(d.parts || {})) { if (!parseKey(k)) throw new Error('Unknown part.'); const c = cleanOne(v); if (!isEmptyLook(c)) parts[k] = c; }
  for (const r of (Array.isArray(d.regions) ? d.regions : []).slice(0, 64)) {
    if (!parseKey(r?.part) || typeof r.tris !== 'string' || r.tris.length > 400000 || !/^[A-Za-z0-9+/=]*$/.test(r.tris)) throw new Error('An area is damaged.');
    const n = unpackTris(r.tris).length; if (!n) continue;
    regions.push({ id: String(r.id || 'a' + (regions.length + 1)).replace(/[^\w-]/g, '').slice(0, 24) || 'a' + (regions.length + 1), part: r.part, tris: r.tris, count: n, label: String(r.label || 'Area ' + (regions.length + 1)).slice(0, 60), look: cleanOne(r.look) });
  }
  const out = { format: LOOK_FORMAT, parts, regions, names: Object.fromEntries(Object.entries(d.names || {}).filter(([k]) => parseKey(k)).map(([k, v]) => [k, String(v).slice(0, 80)])) };
  const fit = cleanOutfit(d.outfit); if (fit) out.outfit = fit;
  const paint = cleanPaint(d.paint); if (paint && !isEmptyPaint(paint)) out.paint = paint;   // creature paint (mf-paint.mjs): colours per body part, never geometry
  const ch = cleanCharacter(d.character); if (ch && !isPlainCharacter(ch)) out.character = ch;   // animal as a character (mf-character.js): stance, head size, dress-up pieces, never geometry
  return out;
}
/* Animal characters: { stance: 'four'|'up', head: 1..1.4, layers: { hat: 'tophat', eyes, neck, back }, colors: { hat: '#1d1d1f' } }.
   Same layer/colour shape as the people outfit. Unknown words are dropped, never stored. */
export function cleanCharacter(c) {
  if (!c || typeof c !== 'object') return null;
  const out = { stance: c.stance === 'up' ? 'up' : 'four', head: Math.round(Math.min(1.4, Math.max(1, Number(c.head) || 1)) * 100) / 100, layers: {}, colors: {} };
  for (const [k, v] of Object.entries(c.layers || {}).slice(0, 8)) if (WORD.test(k) && WORD.test(String(v)) && v !== 'none') out.layers[k] = String(v);
  for (const [k, v] of Object.entries(c.colors || {}).slice(0, 8)) if (WORD.test(k) && HEX.test(String(v))) out.colors[k] = String(v).toLowerCase();
  return out;
}
export const isPlainCharacter = c => !c || (c.stance !== 'up' && (c.head || 1) === 1 && !Object.keys(c.layers || {}).length);
/* Layered people: which option each layer shows and its colour ({layers:{hair:'buzz'}, colors:{top:'#23407a'}}). Never geometry. */
const WORD = /^[a-z][a-z0-9_]{0,31}$/;
export function cleanOutfit(o) {
  if (!o || typeof o !== 'object') return null;
  const layers = {}, colors = {};
  for (const [k, v] of Object.entries(o.layers || {}).slice(0, 16)) { if (!WORD.test(k) || !WORD.test(String(v))) throw new Error('Unknown outfit choice.'); layers[k] = String(v); }
  for (const [k, v] of Object.entries(o.colors || {}).slice(0, 16)) { if (!WORD.test(k) || !HEX.test(String(v))) throw new Error('A colour must look like #1a2b3c.'); colors[k] = String(v).toLowerCase(); }
  return Object.keys(layers).length || Object.keys(colors).length ? { layers, colors } : null;
}
