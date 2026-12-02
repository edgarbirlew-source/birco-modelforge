/* Reads plain-English (typed or dictated) correction instructions and turns them into edit-engine steps.
   Deterministic, no paid model call. Every clause ends up either as a step that ran (with measured numbers)
   or as a specific note saying why it was not done. */
import { readGLB, writeGLB, OPS, checks, bbox, sha, EditError, islandsOf, strayCandidates } from './edit-engine.mjs';
import { finishOf, FINISH_RE, FINISHES, gltfWithLook } from './public/mf-look.mjs'; // the same finishes as the tap-a-part panel

const COLORS = { red: [0.6, 0.02, 0.02], 'candy red': [0.55, 0.01, 0.02], maroon: [0.25, 0.01, 0.02], burgundy: [0.25, 0.01, 0.04], orange: [0.9, 0.25, 0.01], 'gulf orange': [0.95, 0.35, 0.05],
  yellow: [0.9, 0.7, 0.02], gold: [0.75, 0.52, 0.12], green: [0.03, 0.3, 0.06], 'lime green': [0.3, 0.75, 0.03], 'dark green': [0.01, 0.12, 0.03], teal: [0.0, 0.3, 0.3], turquoise: [0.05, 0.55, 0.5],
  blue: [0.02, 0.12, 0.6], 'light blue': [0.3, 0.55, 0.85], 'gulf blue': [0.38, 0.65, 0.85], 'baby blue': [0.45, 0.65, 0.9], navy: [0.01, 0.02, 0.15], 'royal blue': [0.03, 0.08, 0.55],
  purple: [0.2, 0.03, 0.4], violet: [0.35, 0.1, 0.6], pink: [0.9, 0.35, 0.5], 'hot pink': [0.95, 0.1, 0.4], white: [0.85, 0.85, 0.85], 'pearl white': [0.88, 0.86, 0.82], cream: [0.85, 0.78, 0.6],
  black: [0.01, 0.01, 0.012], 'matte black': [0.012, 0.012, 0.014], grey: [0.2, 0.2, 0.21], gray: [0.2, 0.2, 0.21], silver: [0.6, 0.62, 0.64], gunmetal: [0.06, 0.065, 0.07], brown: [0.15, 0.06, 0.02],
  tan: [0.5, 0.35, 0.2], beige: [0.6, 0.5, 0.35], bronze: [0.4, 0.22, 0.08], copper: [0.55, 0.2, 0.08], chrome: [0.83, 0.85, 0.87] };
const COLOR_RE = new RegExp('(?:#([0-9a-f]{6})\\b|\\b(' + Object.keys(COLORS).sort((a, b) => b.length - a.length).join('|') + ')\\b)', 'i');

// words a person uses -> tokens that appear in ModelForge part names
const PART_WORDS = {
  cab: ['cab', 'cab_top', 'roof', 'greenhouse', 'canopy'], cabin: ['cab', 'cab_top', 'greenhouse'], 'camper shell': ['cab', 'cab_top', 'roof', 'greenhouse', 'canopy'], roof: ['roof', 'cab_top', 'top', 'cab'], top: ['top', 'roof', 'cab_top'],
  greenhouse: ['greenhouse', 'cab_top', 'cab'], 'roof line': ['roof', 'cab_top'], interior: ['interior', 'cabin', 'seat'], body: ['body', 'body_shell', 'shell'], shell: ['shell', 'body_shell'],
  wheels: ['wheel'], wheel: ['wheel'], tires: ['wheel', 'tyre', 'tire'], tyres: ['wheel', 'tyre', 'tire'], tire: ['wheel', 'tyre', 'tire'], rims: ['wheel', 'rim', 'hub'],
  grille: ['grille', 'grill'], grill: ['grille', 'grill'], radiator: ['radiator'], headlights: ['lamp_head', 'headlamp', 'headlight'], headlamps: ['lamp_head', 'headlamp'], 'tail lights': ['lamp_tail', 'taillight', 'tail_lamp'], taillights: ['lamp_tail', 'taillight'],
  lights: ['lamp', 'light'], engine: ['engine', 'motor'], motor: ['engine', 'motor'], chassis: ['chassis', 'frame'], frame: ['frame', 'chassis'], hood: ['hood', 'bonnet'], bonnet: ['hood', 'bonnet'],
  bumper: ['bumper'], bumpers: ['bumper'], fender: ['fender', 'wing', 'arch'], fenders: ['fender', 'wing', 'arch'], mirror: ['mirror'], mirrors: ['mirror'], 'side mirror': ['mirror'], 'side mirrors': ['mirror'], 'rear view mirror': ['mirror'], 'wing mirror': ['mirror'], windscreen: ['windshield', 'windscreen'], 'front window': ['windshield', 'windscreen'], 'front glass': ['windshield', 'windscreen'], 'rear window': ['rear_window', 'backlight'], 'back window': ['rear_window', 'backlight'], 'back glass': ['rear_window', 'backlight'], 'side windows': ['side_window', 'side_glass'], 'side window': ['side_window', 'side_glass'], window: ['glass', 'window'], trunk: ['trunk', 'deck', 'boot'], boot: ['trunk', 'boot'], 'deck lid': ['deck', 'trunk'], 'quarter panel': ['quarter'], 'quarter panels': ['quarter'], cowl: ['cowl'], pillar: ['pillar'], pillars: ['pillar'], windows: ['glass', 'window'], glass: ['glass', 'window'],
  windshield: ['windshield', 'windscreen', 'glass'], steering: ['steering'], plate: ['plate'], 'license plate': ['plate'], exhaust: ['exhaust', 'header', 'pipe'], spoiler: ['spoiler', 'wing'], door: ['door'], doors: ['door'],
  tail: ['tail'], head: ['head'], ears: ['ear'], arms: ['arm'], legs: ['leg'], handle: ['handle'], lid: ['lid'], base: ['base'],
};
const WORD_RE = new RegExp('\\b(' + Object.keys(PART_WORDS).sort((a, b) => b.length - a.length).map(w => w.replace(' ', '\\s+')).join('|') + ')\\b', 'gi');
const PROTECTED_MATS = /glass|lens|rubber|tyre|tire|chrome|interior|plate|emiss|light/i;

function amountOf(text, size) {
  let m = text.match(/(\d+(?:\.\d+)?)\s*(?:%|percent)/i); if (m) return { frac: +m[1] / 100 };
  m = text.match(/(\d+(?:\.\d+)?)\s*(mm|millimet(?:er|re)s?|cm|centimet(?:er|re)s?|m|met(?:er|re)s?|in|inch(?:es)?|"|ft|feet|foot)\b/i);
  if (m) { const u = m[2].toLowerCase(), k = u.startsWith('mm') || u.startsWith('milli') ? 0.001 : u.startsWith('c') ? 0.01 : u === 'm' || u.startsWith('met') ? 1 : u === '"' || u.startsWith('in') ? 0.0254 : 0.3048; return { meters: +m[1] * k }; }
  if (/\b(a (?:little|tad|touch)|slightly|a bit|a little bit|just a bit|subtle|subtly|tiny)\b/i.test(text)) return { frac: size.small };
  if (/\b(a lot|much|way|really|significantly|a bunch|heavily|drastically|very)\b/i.test(text)) return { frac: size.large };
  return { frac: size.medium };
}
function colorOf(text) {
  const m = text.match(COLOR_RE); if (!m) return null;
  if (m[1]) { const h = m[1]; const lin = c => { c /= 255; return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); }; return { name: '#' + h, color: [0, 2, 4].map(i => lin(parseInt(h.slice(i, i + 2), 16))) }; }
  const name = m[2].toLowerCase().replace(/\s+/g, ' '); return { name, color: COLORS[name] };
}

const ALIKE = { outline: 'line', stripe: 'strip', moulding: 'trim', molding: 'trim', tailgates: 'tailgate' };
const wordsOf = t => t.toLowerCase().split(/[^a-z]+/).filter(w => w.length > 1 && !/^(the|of|on|at|in|a|an|to|and|is|it|my|its|this|that|across|along|from)$/.test(w)).map(w => ALIKE[w] || (w.length > 3 && w.endsWith('s') && !w.endsWith('ss') ? w.slice(0, -1) : w)).map(w => ALIKE[w] || w);
/* Parts whose name has a word said in the clause (the "tailgate" in tailgate_panel, tailgate_lines): what a complaint is about. */
function mentioned(clause, doc) { // the first such word is the subject: "the tailgate is opening from a frame" is about the tailgate
  const live = doc.parts.filter(p => !p.removed);
  for (const w of wordsOf(clause).filter(w => w.length > 3)) { const hit = live.filter(p => wordsOf(p.name).includes(w)); if (hit.length) return { parts: hit, words: [w] }; }
  return { parts: [], words: [] }; }
/* Find the parts a clause names. Returns {parts, words, unknown:[word]} */
function partsIn(clause, doc) {
  const found = new Set(), words = [], unknown = [], byWord = [], live = doc.parts.filter(p => !p.removed);
  // an exact part name as the AI readers write it ("smooth body__base__neck"): that part only, not every part sharing its words
  const esc = n => n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const exact = live.filter(p => p.name.includes('_') && new RegExp('(^|[^A-Za-z0-9_])' + esc(p.name) + '(?![A-Za-z0-9_])').test(clause));
  if (exact.length) return { parts: exact, words: [], unknown: [] };
  const tokens = p => p.name.toLowerCase().split(/[^a-z]+/).filter(Boolean);
  for (const m of clause.matchAll(WORD_RE)) {
    const w = m[1].toLowerCase().replace(/\s+/g, ' '); words.push(w);
    let hit = [];
    for (const want of PART_WORDS[w]) {
      hit = want.includes('_') ? live.filter(p => p.name.toLowerCase().includes(want)) : live.filter(p => tokens(p).includes(want));
      if (hit.length) break;
    }
    if (hit.length) byWord.push([w, hit]); else unknown.push(w);
  }
  for (const p of live) { const n = p.name.toLowerCase(); if (n.length > 3 && new RegExp('\\b' + n.replace(/_/g, '[ _]') + '\\b', 'i').test(clause)) found.add(p); }
  // every word of a part's name said somewhere in the clause, in any order ("the line across the top of the tailgate" = tailgate_lines)
  const said = new Set(wordsOf(clause)), whole = [];
  for (const p of live) { const w = wordsOf(p.name); if (w.length >= 2 && w.every(x => said.has(x))) { found.add(p); whole.push(p); } }
  // "the window trim" is window_trim, not every window: a word that is part of a fully named part does not also pick its own parts
  for (const [w, hit] of byWord) if (!whole.some(p => wordsOf(p.name).includes(wordsOf(w)[0]))) hit.forEach(p => found.add(p));
  return { parts: [...found], words, unknown };
}
/* Parts that sit inside a target's box move with it (glass frames, interior, trim), unless protected. */
function carried(doc, targets, protect, box = null) {
  const b = box || bbox(targets), pad = 0.02, out = [...targets];
  for (const p of doc.parts) {
    if (out.includes(p) || p.removed || protect.has(p)) continue;
    let n = 0, inside = 0; for (const q of p.prims) for (let i = 0; i < q.pos.length; i += 3) { n++; if ([0, 1, 2].every(c => q.pos[i + c] >= b.min[c] - pad && q.pos[i + c] <= b.max[c] + pad)) inside++; }
    if (n && inside / n >= 0.8 && bbox([p]).size.every((s, c) => s <= b.size[c] * 1.05)) out.push(p);
  }
  return out;
}
/* One-skin cab: the edit is the same smooth field everywhere and does nothing below the belt, so every part reaching into the zone moves with it. */
function zoneRiders(doc, parts, protect, box) {
  const out = [...parts];
  for (const p of doc.parts) { if (out.includes(p) || p.removed || protect.has(p)) continue;
    if (p.prims.some(q => { for (let i = 0; i < q.pos.length; i += 3) if (q.pos[i + 1] > box.min[1] && q.pos[i] >= box.min[0] && q.pos[i] <= box.max[0] && q.pos[i + 2] >= box.min[2] && q.pos[i + 2] <= box.max[2]) return true; return false; })) out.push(p); }
  return out;
}
/* The surface a part sits on: the largest other part whose top is near this part's base. */
function hostOf(doc, targets) {
  const b = bbox(targets); let best = null, bestArea = 0;
  for (const p of doc.parts) {
    if (targets.includes(p) || p.removed) continue; const q = bbox([p]);
    if (q.max[1] < b.min[1] - 0.05 * b.size[1] || q.min[1] > b.min[1]) continue;
    const ov = Math.max(0, Math.min(q.max[0], b.max[0]) - Math.max(q.min[0], b.min[0])) * Math.max(0, Math.min(q.max[2], b.max[2]) - Math.max(q.min[2], b.min[2]));
    if (ov > bestArea) { bestArea = ov; best = p; }
  }
  return best;
}
function regionOf(clause, b) { // front / rear / top / bottom / left / right part of a whole model (vehicles: -Z front)
  const r = { min: b.min.slice(), max: b.max.slice() }, f = 0.35; let named = null;
  if (/\bfront\b/i.test(clause)) { r.max[2] = b.min[2] + b.size[2] * f; named = 'front'; }
  else if (/\b(rear|back end|back)\b/i.test(clause)) { r.min[2] = b.max[2] - b.size[2] * f; named = 'rear'; }
  if (/\b(bottom|underside|lower half)\b/i.test(clause)) { r.max[1] = b.min[1] + b.size[1] * f; named = (named ? named + ' ' : '') + 'bottom'; }
  else if (/\b(top|upper half)\b/i.test(clause)) { r.min[1] = b.max[1] - b.size[1] * f; named = (named ? named + ' ' : '') + 'top'; }
  if (/\b(left|driver(?:'s)?)\s*side\b/i.test(clause)) { r.max[0] = b.center[0]; named = (named ? named + ', ' : '') + 'left side'; }
  else if (/\b(right|passenger(?:'s)?)\s*side\b/i.test(clause)) { r.min[0] = b.center[0]; named = (named ? named + ', ' : '') + 'right side'; }
  return named ? { box: r, name: named } : null;
}

/* A cab or roof that is one skin with the body: the body above its belt line (going down from the roof, the first height where the body suddenly gets much longer: hood and deck). */
function cabZoneOf(whole) {
  const body = whole.filter(p => /body/i.test(p.name)).length ? whole.filter(p => /body/i.test(p.name)) : whole.filter(p => /shell/i.test(p.name));
  if (!body.length) return null;
  const paint = q => !/glass|window|chrome|lens|light|rubber|tyre|tire/i.test(q.matName || '');
  const bb = bbox(body), step = 0.02, bins = Math.ceil(bb.size[1] / step), zmn = new Array(bins).fill(Infinity), zmx = new Array(bins).fill(-Infinity);
  for (const pt of body) for (const q of pt.prims) for (let i = 0; i < q.pos.length; i += 3) { const k = Math.min(bins - 1, Math.floor((bb.max[1] - q.pos[i + 1]) / step)); zmn[k] = Math.min(zmn[k], q.pos[i + 2]); zmx[k] = Math.max(zmx[k], q.pos[i + 2]); }
  let cut = bb.max[1] - bb.size[1] * 0.3, ref = null;
  for (let k = 2; k < bins; k++) { const e = zmx[k] - zmn[k]; if (!(e > 0)) continue; if (ref == null && k >= 4) ref = Math.max(...zmx.slice(2, k).map((v, j) => v - zmn[j + 2]).filter(v => v > 0)); if (ref && e > ref * 1.4) { cut = bb.max[1] - k * step; break; } }
  const mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity];
  for (const pt of body) for (const q of pt.prims) for (let i = 0; i < q.pos.length; i += 3) if (q.pos[i + 1] >= cut) for (let c = 0; c < 3; c++) { mn[c] = Math.min(mn[c], q.pos[i + c]); mx[c] = Math.max(mx[c], q.pos[i + c]); }
  return mn[1] < Infinity ? { parts: body, box: { min: mn, max: mx, size: mx.map((v, c) => v - mn[c]), center: mx.map((v, c) => (v + mn[c]) / 2) }, body: bb } : null;
}
const boxOf = (min, max) => ({ min, max, size: max.map((v, c) => v - min[c]), center: max.map((v, c) => (v + min[c]) / 2) });
const GLASS_MAT = /glass|window|windshield|windscreen/i;
/* Glass panes of the model as separate pieces, each with its box. */
function panesOf(doc, whole) {
  const out = [];
  for (const pt of whole) for (const q of pt.prims) if (GLASS_MAT.test(doc.json.materials?.[q.material]?.name || '') || GLASS_MAT.test(pt.name)) for (const is of islandsOf(q)) if (is.verts.length >= 8) out.push({ part: pt, prim: q, ...is });
  return out;
}
/* Find what an everyday word means on this model by shape and place, when no part carries that name. Vehicles: +Y up, -Z front. */
function featureOf(word, clause, doc, whole) {
  const all = bbox(whole), W = all.size[0], cx = all.center[0];
  const side = /\b(left|driver'?s?)\b/i.test(clause) ? -1 : /\b(right|passenger'?s?)\b/i.test(clause) ? 1 : 0;
  const isl = (it, name, label) => ({ kind: 'island', name, label, items: [it], parts: [it.part], box: it.box });
  if (/^(windshield|windscreen|front window|front glass|rear window|back window|back glass|side windows?|windows?|glass)$/.test(word)) {
    const panes = panesOf(doc, whole); if (!panes.length) return null;
    const widest = Math.max(...panes.map(p => p.box.size[0])), wide = panes.filter(p => p.box.size[0] > 0.5 * widest && p.box.size[0] > 0.15 * W);
    if (/^(windshield|windscreen|front window|front glass)$/.test(word)) { if (!wide.length) return null; const p = wide.reduce((a, b) => a.box.center[2] < b.box.center[2] ? a : b); return isl(p, 'windshield', `the windshield (front glass of ${p.part.name})`); }
    if (/^(rear window|back window|back glass)$/.test(word)) { if (wide.length < 2) return null; const p = wide.reduce((a, b) => a.box.center[2] > b.box.center[2] ? a : b); return isl(p, 'rear window', `the rear window (back glass of ${p.part.name})`); }
    let use = /^side/.test(word) ? panes.filter(p => !wide.includes(p)) : panes;
    if (side) use = use.filter(p => Math.sign(p.box.center[0] - cx) === side || wide.includes(p));
    if (!use.length) return null;
    return { kind: 'island', name: /^side/.test(word) ? 'side windows' : 'windows', label: `${use.length} ${/^side/.test(word) ? 'side ' : ''}window pane${use.length > 1 ? 's' : ''}`, items: use, parts: [...new Set(use.map(p => p.part))], box: bbox([{ prims: use.map(p => ({ pos: Float64Array.from(p.verts.flatMap(v => [p.prim.pos[v * 3], p.prim.pos[v * 3 + 1], p.prim.pos[v * 3 + 2]])) })) }]) };
  }
  if (/mirror/.test(word)) {
    // small pieces that stick out past the sides of the cab, at window height, near the windshield
    const cab = cabZoneOf(whole), top = cab ? cab.box : boxOf([all.min[0], all.min[1] + all.size[1] * 0.6, all.min[2]], all.max.slice());
    const ws = featureOf('windshield', '', doc, whole), z0 = ws ? ws.box.min[2] : top.min[2], z1 = ws ? ws.box.max[2] : top.min[2] + 0.25 * top.size[2];
    const half = top.size[0] / 2, ccx = top.center[0], bits = [];
    for (const pt of whole) { if (/body|shell/i.test(pt.name)) continue; for (const q of pt.prims) { if (GLASS_MAT.test(doc.json.materials?.[q.material]?.name || '')) continue; for (const is of islandsOf(q)) {
      const b = is.box, big = Math.max(...b.size); if (big > 0.35 || big < 0.01) continue;
      if (b.center[1] < top.min[1] - 0.15 * top.size[1] || b.center[1] > top.max[1]) continue;
      if (b.max[2] < z0 - 0.25 || b.min[2] > z1 + 0.3) continue;
      if (Math.max(Math.abs(b.min[0] - ccx), Math.abs(b.max[0] - ccx)) < half * 1.02) continue;
      bits.push({ part: pt, prim: q, ...is }); } } }
    // pieces within 3 cm of each other are one mirror (head + arm)
    const groups = [];
    for (const b of bits) { const near = g => g.some(o => [0, 1, 2].every(c => b.box.min[c] <= o.box.max[c] + 0.03 && o.box.min[c] <= b.box.max[c] + 0.03)); const hit = groups.filter(near); if (!hit.length) groups.push([b]); else { hit[0].push(b); for (const g of hit.slice(1)) { hit[0].push(...g); groups.splice(groups.indexOf(g), 1); } } }
    let ms = groups.map(items => { const c = items.reduce((s, it) => s + it.box.center[0], 0) / items.length; return { items, side: c < ccx ? -1 : 1 }; });
    if (side) ms = ms.filter(m => m.side === side);
    if (!ms.length) return null;
    const sideName = s => s < 0 ? 'left (driver) mirror' : 'right (passenger) mirror';
    return { kind: 'mirrors', name: 'mirror', label: ms.length > 1 ? 'both side mirrors' : 'the ' + sideName(ms[0].side), clusters: ms.map(m => ({ name: sideName(m.side), items: m.items, axis: 0, dir: -m.side })), items: ms.flatMap(m => m.items), parts: [...new Set(ms.flatMap(m => m.items.map(i => i.part)))], box: bbox([{ prims: ms.flatMap(m => m.items).map(p => ({ pos: Float64Array.from(p.verts.flatMap(v => [p.prim.pos[v * 3], p.prim.pos[v * 3 + 1], p.prim.pos[v * 3 + 2]])) })) }]) };
  }
  // body panels on a one-piece body: an area of the body
  const cab = cabZoneOf(whole); if (!cab) return null;
  const B = cab.body, C = cab.box, belt = C.min[1], low = B.min[1] + 0.2 * B.size[1], H = B.size[1], sideBox = (mn, mx) => { if (side < 0) mx[0] = B.center[0]; if (side > 0) mn[0] = B.center[0]; return boxOf(mn, mx); };
  const region = (name, box) => ({ kind: 'region', name, label: `the ${name} area of ${cab.parts.map(p => p.name).join(', ')}`, parts: cab.parts, box });
  if (/^(hood|bonnet)$/.test(word)) return region('hood', boxOf([B.min[0], belt - 0.15 * H, B.min[2]], [B.max[0], belt + 0.03, C.min[2]]));
  if (/^(trunk|boot|deck lid)$/.test(word)) return region('trunk', boxOf([B.min[0], belt - 0.15 * H, C.max[2]], [B.max[0], belt + 0.03, B.max[2]]));
  if (/^doors?$/.test(word)) return region(side < 0 ? 'left door' : side > 0 ? 'right door' : 'door', sideBox([B.min[0], low, C.min[2]], [B.max[0], belt + 0.02, C.max[2]]));
  if (/^fenders?$/.test(word)) { const rear = /\b(rear|back)\b/i.test(clause); return region((rear ? 'rear ' : 'front ') + 'fender', sideBox([B.min[0], B.min[1], rear ? C.max[2] : B.min[2]], [B.max[0], belt + 0.02, rear ? B.max[2] : C.min[2]])); }
  if (/^quarter panels?$/.test(word)) return region('rear quarter', sideBox([B.min[0], low, C.center[2]], [B.max[0], belt + 0.02, B.max[2]]));
  if (/^bumpers?$/.test(word)) { const rear = /\b(rear|back)\b/i.test(clause); return region((rear ? 'rear' : 'front') + ' bumper', boxOf([B.min[0], B.min[1], rear ? B.max[2] - 0.08 * B.size[2] : B.min[2]], [B.max[0], B.min[1] + 0.35 * H, rear ? B.max[2] : B.min[2] + 0.08 * B.size[2]])); }
  if (/^cowl$/.test(word)) return region('cowl', boxOf([B.min[0], belt - 0.05 * H, C.min[2] - 0.15], [B.max[0], C.min[1] + 0.15 * C.size[1], C.min[2] + 0.1]));
  if (/^pillars?$/.test(word)) return region('pillars', boxOf(C.min.slice(), C.max.slice()));
  return null;
}
function moveDelta(clause) {
  const a = amountOf(clause, SIZE.move), d = a.meters ?? a.frac, v = [0, 0, 0];
  if (/\b(up|raise|lift|higher)\b/i.test(clause)) v[1] = d; else if (/\b(down|lower|drop)\b/i.test(clause)) v[1] = -d;
  if (/\b(forward|forwards|ahead|toward the front|to the front)\b/i.test(clause)) v[2] = -d; else if (/\b(back|backward|backwards|rearward|toward the rear|to the rear)\b/i.test(clause)) v[2] = d;
  if (/\bleft\b/i.test(clause)) v[0] = -d; else if (/\bright\b/i.test(clause)) v[0] = d;
  return v.some(Boolean) ? v : null;
}
function scaleOf(clause, b) {
  const ax = /\b(wider|narrower|width|thinner|fatter)\b/i.test(clause) ? 0 : /\b(taller|height|shorter (?:roof|cab|top))\b/i.test(clause) ? 1 : /\b(longer|length|shorter)\b/i.test(clause) ? 2 : null;
  const down = /\b(smaller|narrower|shorter|thinner|shrink|reduce|less)\b/i.test(clause), a = amountOf(clause, SIZE.scale);
  let factor = a.frac != null ? (down ? 1 - a.frac : 1 + a.frac) : Math.max(0.1, ((ax == null ? Math.max(...b.size) : b.size[ax]) + (down ? -a.meters : a.meters)) / (ax == null ? Math.max(...b.size) : b.size[ax]));
  const m = clause.match(/\bto (\d+(?:\.\d+)?)\s*(?:%|percent)/i); if (m) factor = +m[1] / 100;
  return { axis: ax, factor };
}

// how a surface looks, said as a wish or a complaint ("blacked out", "too dark", "not see-through", "too shiny")
const CLEAR_RE = /\b(see[- ]?through|translucent|transparent|blacked[- ]?out|too dark|opaque|solid black|can'?t see (?:through|in|inside)|not clear|clearer|lighter tint|less tint)\b/i;
const DARK_RE = /\b(darker|tint(?:ed)? (?:it|them|more)|more tint|limo|privacy|too (?:clear|light|bright|see[- ]?through|transparent)|black (?:it|them) out)\b/i;
const MATTE_RE = /\b(matte|satin|less (?:shiny|glossy|reflective)|too (?:shiny|glossy|reflective))\b|\b(?:make|turn)\b[^.,;]{0,40}\bdull(?:er)?\b/i;
const GLOSS_RE = /\b(glossy|gloss|shinier|shiny|more shine|polished|dull|not shiny|too matte|flat[- ]looking|lifeless)\b/i;
const LOOK_LIKE_RE = /\b(?:look|looks|looking)\s+(?:just\s+)?like\b|\bsame (?:look|glass|finish|material|colou?r) as\b/i;
const LOOK_RE = new RegExp([CLEAR_RE, DARK_RE, MATTE_RE, GLOSS_RE, LOOK_LIKE_RE, FINISH_RE].map(r => r.source).join('|'), 'i');
const LIKE_RE = /\b(?:just )?(?:like|same as|the same as|to match|matching)\s+(?:the\s+|its\s+|my\s+)?([a-z ]{2,40}?)(?=[,.;!?]|$|\s+(?:and|but|so|then|do|are|is)\b)/i;
const isGlass = (doc, pt, q) => /glass|window|windshield|windscreen|lens/i.test(doc.json.materials?.[q.material]?.name || '') || /glass|window/i.test(pt.name) || (doc.json.materials?.[q.material]?.pbrMetallicRoughness?.baseColorFactor?.[3] ?? 1) < 1 || doc.json.materials?.[q.material]?.alphaMode === 'BLEND';
const LOOK_KEYS = m => JSON.stringify([m.alphaMode || 'OPAQUE', (m.pbrMetallicRoughness?.baseColorFactor || [1, 1, 1, 1]).map(v => +v.toFixed(3)), +(m.pbrMetallicRoughness?.roughnessFactor ?? 1).toFixed(3), +(m.pbrMetallicRoughness?.metallicFactor ?? 1).toFixed(3)]);

// "the cacti need more detail", "it looks low-poly": more, finer triangles on the named parts (OPS.detail)
const DETAIL_RE = /\b(?:more|add(?:ing)?|extra|finer|higher|better|lacks?|needs?|missing|no)\s+(?:\w+\s+)?(?:detail|details|polygons?|polys?|resolution|res|definition|triangles|geometry)\b|\bmore detailed\b|\b(?:low[- ]?poly|lo[- ]?fi|too simple|too plain|subdivide|tessellate|high(?:er)?[- ]?poly|less (?:blocky|faceted|computer[- ]generated|low[- ]?poly))\b/i;
// a stray bit on a photo-built model (2026-11-28, the buffalo's strand by the horn): "remove the stray piece", "piece 2"
const STRAY_RE = /\b(?:stray|fragments?|slivers?|shards?|artifacts?|artefacts?|debris|junk|strands?|flaps?|(?:thin |loose |floating |broken |extra |weird |odd )(?:sheet|piece|bit|chunk|blob|thing)s?|sticking out|poking out|hanging (?:off|down|out))\b/i;
const PIECE_IDS = c => [...c.matchAll(/\bpieces?\s+((?:#?\d+(?:\s*(?:,|and|&)\s*)?)+)/gi)].flatMap(m => m[1].match(/\d+/g).map(Number));
const INTENTS = [
  ['protect', /\b(keep|leave|don'?t (?:change|touch|move)|do not (?:change|touch|move)|preserve|protect|lock)\b/i],
  ['square', /\b(?:not|isn'?t|aren'?t|never|out of)\s+(?:square|straight|level|even|plumb|upright)\b|\bsquare (?:it |them |that )?(?:up|off)\b|\bmake (?:it |them |the [a-z ]{2,30} )?(?:square|straight|level)\b|\b(straighten|crooked|slanted|skewed|lopsided|tilted|wonky)\b/i],
  ['attach', /\b(?:not|isn'?t|aren'?t|never)\s+(?:attached|connected|touching|joined|mounted|on the (?:car|body|truck|cab))\b|\b(attach|connect|reattach|floating|floats|hovering|hangs? in (?:the )?air|detached|disconnected|loose)\b|\bstick (?:it |them )?(?:to|on)\b|\bmount (?:it |them )?(?:to|on)\b/i],
  ['look', LOOK_RE],
  ['close_seam', /\b(?:close|repair|seal|fill|fix|patch)\b.{0,75}\b(?:opening|open seam|seam|hole|holes|tears?|torn|split|gaps?)\b/i],
  ['remove', /\b(remove|delete|get rid of|take off|take away|cut off|cut out|erase)\b|\b(?:doesn'?t|does not|don'?t|do not)\s+belong\b|\b(?:shouldn'?t|should not|isn'?t supposed to|is not supposed to|aren'?t supposed to|not supposed to)\s+be\s+(?:there|here|on (?:it|there|the)|at)\b|\b(?:no need for|don'?t need|do not need|don'?t want|do not want|unnecessary|not needed)\b/i],
  ['paint', /\b(paint|repaint|recolou?r|colou?r)\b|\b(?:make|turn|change)\b.{0,40}\b(?:to |into )?(?:#[0-9a-f]{6}\b|COLOR)/i],
  ['chop', /\b(chop|chopped|too tall|too high|lower the (?:roof|top|cab|roofline)|lower roof|taller than|sits? too high|shorter (?:roof|cab|top))\b/i],
  ['taper', /\b(taper|tumble ?home|lean(?:s|ing)? in|sides? (?:are |is )?(?:too )?(?:straight|vertical|flat|upright)|boxy|box(?:-| )?like|like a box|square|camper|shell)\b/i],
  ['rake_rear', /\b(slope|rake|angle|lay back|sweep|curve)\b.{0,40}\b(back|rear)\b|\bfastback\b|\b(back|rear)\b.{0,30}\b(vertical|straight|flat|upright)\b|\bcamper\b/i],
  ['rake_front', /\b(slope|rake|angle|lay back|lean back)\b.{0,40}\b(windshield|windscreen|front)\b/i],
  ['round', /\b(round|rounder|rounded|crown|curv|soften|softer|less (?:flat|square|boxy)|too (?:flat|square|boxy|sharp)|boxy|camper|flat roof|sharp edges?)\b/i],
  ['blend', /\b(blend|flow|merge|transition|tie (?:in|into)|fair (?:in|into)|doesn'?t (?:match|blend|fit|flow)|does not (?:match|blend|fit|flow)|sits? on top|stuck on|tacked on|added on|bolted on|dropped on|separate (?:piece|part)|camper|seam line|step between)\b/i],
  ['detail', DETAIL_RE],
  ['smooth', /\b(smooth|wrinkl|lump|bump|ripple|dent|wav|jagged|rough|faceted|blocky)\w*/i],
  ['scale', /\b(bigger|larger|smaller|wider|narrower|taller|shorter|longer|thinner|fatter|resize|scale|enlarge|shrink|grow|width|height|length)\b/i],
  ['move', /\b(move|shift|raise|lift|lower|drop|push|pull|slide|nudge)\b/i],
];
const SIZE = { scale: { small: 0.05, medium: 0.1, large: 0.2 }, chop: { small: 0.06, medium: 0.12, large: 0.2 }, taper: { small: 0.06, medium: 0.12, large: 0.2 }, rake: { small: 0.05, medium: 0.09, large: 0.15 }, round: { small: 0.05, medium: 0.08, large: 0.14 }, move: { small: 0.02, medium: 0.05, large: 0.12 } };
const SUBJECT_RE = new RegExp("\\s(?=(?:the\\s+|my\\s+|its\\s+|his\\s+)?(?:(?:left|right|driver'?s?|passenger'?s?|front|rear|back|side)\\s+)*(?:" + Object.keys(PART_WORDS).sort((a, b) => b.length - a.length).map(w => w.replace(' ', '\\s+')).join('|') + ")\\s+(?:is|are|isn'?t|aren'?t|looks?|needs?|should|seems?|has|have|keeps?|doesn'?t|don'?t|sticks?|sits?|was|were|hangs?|floats?)\\b)", 'i');
// "the line across the top of the tailgate": only that section of the part
const SIDE_RE = /\b(?:across|along|at|on|over|of)\s+(?:the\s+)?(top|bottom|upper|lower|front|rear|back|left|right)\b(?!\s+(?:wheels?|lights?|lamps?|bumper|window|windshield|glass|seats?|doors?|of the (?:car|truck|model)))|\b(top|bottom|upper|lower)\s+(?:line|edge|rail|strip|stripe|trim|bar|part|section|bit|piece)\b/i;
const sideOf = c => { const m = c.match(SIDE_RE); if (!m) return null; const w = (m[1] || m[2]).toLowerCase(); return { upper: 'top', lower: 'bottom', back: 'rear' }[w] || w; };
// a description of what is wrong with no change I can make ("that's not how a tailgate works"): a builder's job
const builderNote = (clause, doc, F) => { const m = mentioned(clause, doc), n = m.parts.length ? { parts: [] } : partsIn(clause, doc), parts = m.parts.length ? m.parts : n.parts.length ? n.parts : F && !F.big ? F.parts : [];
  const about = m.words.length ? 'the ' + m.words.join(' and ') + ' (' + parts.map(p => p.name).join(', ') + ')' : parts.length ? parts.map(p => p.name).join(', ') : null;
  return { text: clause, builder: true, parts: parts.map(p => p.name), reason: (about ? `This is about ${about}, but` : 'I could not tell which part this is about, and') + ' I could not turn it into a change I can make here (resize, move, reshape, smooth, look, colour or remove), so it needs a builder.' }; };
const acts0 = clause => INTENTS.filter(([k, re]) => re.test(clause)).map(([k]) => k);
export const CAN_DO = 'make glass see-through or darker, make a finish glossy or matte, or chrome, brushed metal, rubber or tinted film, resize (wider, taller, longer, a %, or cm/inches), move parts, square up a windshield or window, attach a floating mirror or part, chop or lower a roof, add detail (a finer, smoother mesh), taper boxy sides, slope a back or windshield, round flat tops, blend a part into the body under it, smooth lumps or wrinkles, change paint colour, remove a part, and close an open seam';

/* Marks drawn on a viewer snapshot (problem reports, 2026-11-26): the parts they circle, and for a one-piece model the
   area around the circled points, so "fix this" / "this is lumpy" works on what was circled. Points come in the
   part's own (node) space and are turned into model space here. */
const REGION_WORD = /\b(front|rear|back end|top|bottom|underside|left|right|driver'?s?|passenger'?s?)\b/i;
export function focusParts(focus, doc) {
  if (!focus?.hits?.length) return null;
  const live = doc.parts.filter(p => !p.removed), hit = [], pts = [];
  for (const h of focus.hits) {
    const p = live.find(q => q.node === h.node && (!h.name || q.name === h.name)) || (h.name ? live.find(q => q.name === h.name) : null);
    if (!p) continue; hit.push(p);
    if (Array.isArray(h.local) && h.local.length === 3) { const m = p.skinned ? [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1] : p.matrix, [x, y, z] = h.local; pts.push([m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13], m[2] * x + m[6] * y + m[10] * z + m[14]]); }
  }
  if (!hit.length) return null;
  const parts = [...new Set(hit)], whole = bbox(live), pb = bbox(parts);
  const big = live.length <= 2 || pb.size.every((v, c) => v >= 0.6 * whole.size[c]); // the body of a one-piece scan: aim at the circled area, not the whole thing
  let box = null;
  if (big && pts.length) { const h = Math.max(...whole.size) * 0.15, mn = [0, 1, 2].map(c => Math.max(whole.min[c], Math.min(...pts.map(q => q[c])) - h)), mx = [0, 1, 2].map(c => Math.min(whole.max[c], Math.max(...pts.map(q => q[c])) + h)); box = { min: mn, max: mx, size: mx.map((v, c) => v - mn[c]), center: mx.map((v, c) => (v + mn[c]) / 2) }; }
  return { parts, big, box, points: pts };
}

export function plan(text, doc, focus = null) {
  const F = focusParts(focus, doc);
  // "too X" means "make it the opposite of X"
  text = text.replace(/\b(?:is|are|looks?|seems?)?\s*too (small|little|short|narrow|thin|low|big|large|tall|high|wide|long|fat|thick|boxy|flat|square|bumpy|lumpy|rough|sharp)\b/gi, (m, w) => ({ small: ' should be bigger', little: ' should be bigger', short: ' should be longer', narrow: ' should be wider', thin: ' should be wider', low: ' should be raised up', big: ' should be smaller', large: ' should be smaller', tall: ' too tall', high: ' too high', wide: ' should be narrower', long: ' should be shorter in length', fat: ' should be narrower', thick: ' should be thinner', boxy: ' boxy', flat: ' too flat', square: ' boxy', bumpy: ' bumpy', lumpy: ' lumpy', rough: ' rough', sharp: ' too sharp' })[w.toLowerCase()]);
  const clauses = text.replace(/[^\S\n]+/g, ' ').split(/\s*\n\s*|(?<=[.!?;])\s+|\s+(?:then|also|and then|plus)\s+|(?:,\s*(?:and\s+)?|\s+and\s+)(?=(?:make|paint|repaint|move|raise|lower|lift|drop|blend|smooth|chop|round|taper|slope|remove|delete|keep|leave|resize|scale|widen|narrow|shrink|close|fix|change|turn|attach|connect|square|straighten|don'?t|do not)\b)/i).map(s => s.trim()).filter(s => s.replace(/[^a-z]/gi, '').length > 2)
    // run-on speech: "windshield is not square side mirror is not attached" is two requests; split where a new part starts a new statement
    .flatMap(c => { const out = []; let rest = c, m;
      while ((m = rest.slice(1).match(SUBJECT_RE))) { const at = m.index + 1, a = rest.slice(0, at).trim(), b = rest.slice(at).trim(); if (acts0(a).some(k => k !== 'protect') && acts0(b).some(k => k !== 'protect')) { out.push(a); rest = b; } else break; }
      out.push(rest); return out; });
  const steps = [], skipped = [], protect = new Set(), protectNames = []; let lastParts = F && !F.big ? F.parts : null, lastFeats = null;
  const whole = doc.parts.filter(p => !p.removed);
  for (const clause of clauses) {
    const intents = INTENTS.filter(([k, re]) => k === 'paint' ? re.test(clause.replace(COLOR_RE, 'COLOR')) || (/\bmake\b|\bturn\b/i.test(clause) && COLOR_RE.test(clause)) : re.test(clause)).map(([k]) => k);
    // "blend the cab into the body": the part after into/with/onto is the surface, not something to reshape
    const refRe = /\b(?:in ?to|onto|with|against|to match|match(?:es)?|blend(?:s|ing)? (?:in )?(?:to|with)|flow(?:s)? (?:in ?to|with)|meet)\s+(?:the\s+)?(?:rest of the\s+)?([a-z ]{2,40}?)(?=[,.;!?]|$|\s+(?:and|so|but|then|because)\b)/gi;
    const refs = acts0(clause).includes('blend') ? [...clause.matchAll(refRe)].map(m => m[1]) : [];
    const base = refs.length ? clause.replace(refRe, ' ') : clause, sideless = intents.includes('remove') && SIDE_RE.test(base) ? partsIn(base.replace(SIDE_RE, ' '), doc) : null;
    const named = sideless?.parts.length ? sideless : partsIn(base, doc); // "the top of the tailgate": "top" says where, not which part
    let targets = named.parts.length ? named.parts : /\b(it|its|that|them|this)\b/i.test(clause) && lastParts ? lastParts : null;
    const circled = !named.parts.length && F && !REGION_WORD.test(clause); // nothing named: the circled part (or area) is what this clause is about
    if (!targets && circled && !F.big && !named.unknown.length) targets = F.parts;
    if (intents.length === 1 && intents[0] === 'protect' || (intents[0] === 'protect' && /^\s*(keep|leave|don'?t|do not|preserve|protect|lock)\b/i.test(clause))) {
      if (named.parts.length) { named.parts.forEach(p => protect.add(p)); protectNames.push(...named.parts.map(p => p.name)); }
      else if (!/\b(shape|everything else|rest|colou?r|moves?|size|proportions?)\b/i.test(clause)) skipped.push({ text: clause, reason: 'I could not find which part to keep. Name it, for example "keep the wheels".' });
      continue;
    }
    let acts = intents.filter(i => i !== 'protect');
    // stray pieces: a removal that names no part, or names a stray bit or a numbered piece, works on the stray pieces found
    // on the model, never on the whole part (a photo-built model is one part: "remove" used to delete all of it)
    const ids = PIECE_IDS(clause), stray = STRAY_RE.test(clause);
    if ((stray || ids.length) && !named.parts.length && !acts.includes('remove') && !acts.includes('look') && !acts.includes('paint')) acts = ['remove'];
    if (acts.includes('remove') && (ids.length || stray || !targets) && !sideOf(clause)) {
      steps.push({ op: 'pieces', clause, label: ids.length ? ids.map(n => 'piece ' + n).join(', ') : 'stray piece', ids: ids.length ? ids : null, points: F?.points || [], parts: named.parts });
      acts = acts.filter(a => a !== 'remove' && !((stray || ids.length) && ['attach', 'smooth', 'move', 'scale'].includes(a))); // "the jagged strand sticking out" is one removal, not a smooth too
      if (!acts.length) continue;
    }
    if (acts.includes('look')) { // "the windshield is blacked out and not translucent like the side windows"
      const likeM = clause.match(LIKE_RE), body = likeM ? clause.replace(likeM[0], ' ') : clause;
      const find = txt => { const n = partsIn(txt, doc); if (n.parts.length) return { parts: n.parts, feats: [] }; const f = n.unknown.map(w => featureOf(w, txt, doc, whole)).filter(Boolean); return f.length ? { parts: [], feats: f } : null; };
      let tgt = find(body); if (!tgt && /\b(it|its|them|this|that|they)\b/i.test(clause)) tgt = lastFeats ? { parts: [], feats: lastFeats } : lastParts ? { parts: lastParts, feats: [] } : null;
      if (!tgt && circled && !F.big) tgt = { parts: F.parts, feats: [] };
      const ref = likeM ? find(likeM[1]) : null;
      const onlyLike = ![CLEAR_RE, DARK_RE, MATTE_RE, GLOSS_RE, FINISH_RE].some(r => r.test(clause));
      if (onlyLike && (!ref || /\bcamper|tacked on|stuck on|bolted on|sits? on top|box\b/i.test(clause))) { acts.splice(acts.indexOf('look'), 1); }
      else {
      if (/\b(?:shouldn'?t|should not|doesn'?t|does not|isn'?t supposed to|not supposed to|never)\s+look\b|\bnot look like\b/i.test(clause)) { skipped.push(builderNote(clause, doc, F)); continue; } // "it shouldn't look like a frame": what it should look like instead is a builder's call
      if (!tgt) skipped.push({ text: clause, reason: `I could not tell which part should change its look. Name it, for example “the windshield is too dark”.` });
      else { steps.push({ op: 'look', clause, label: tgt.parts.length ? tgt.parts.map(p => p.name).join(', ') : tgt.feats.map(f => f.label).join(' and '), parts: tgt.parts.length ? tgt.parts : [...new Set(tgt.feats.flatMap(f => f.parts))], target: tgt, ref, refWords: likeM?.[1] || null }); if (tgt.parts.length) { lastParts = tgt.parts; lastFeats = null; } else { lastFeats = tgt.feats; lastParts = null; } }
      acts.splice(acts.indexOf('look'), 1);
      if (acts.includes('paint') && (!COLOR_RE.test(clause) || finishOf(clause) && !COLOR_RE.test(clause.replace(FINISH_RE, ' ')))) acts.splice(acts.indexOf('paint'), 1); // "the paint is too shiny" / "make the mirror chrome" are about the finish, not a colour
      if (!acts.length) continue;
      }
      if (!acts.length) { skipped.push(builderNote(clause, doc, F)); continue; }
    }
    if (!acts.length) { skipped.push(builderNote(clause, doc, F)); continue; }
    // a cab or roof that is one skin with the body: work on the body above its belt line
    let cabZone = null;
    if (named.unknown.length && !named.parts.length && named.unknown.every(w => /^(cab|cabin|camper shell|roof|top|greenhouse|roof line)$/.test(w))) cabZone = cabZoneOf(whole);
    // everyday words with no part of that name: find the thing by its shape and place (windshield = front glass pane, mirror = small piece beside the cab, hood = body ahead of the cab)
    let feats = [];
    if (named.unknown.length && !cabZone) {
      const left = [];
      for (const w of named.unknown) { const f = featureOf(w, clause, doc, whole); if (f) feats.push(f); else left.push(w); }
      if (left.length) { feats = []; named.unknown = left; } else named.unknown = [];
      if (acts0(clause).includes('attach') && feats.some(f => f.kind !== 'region')) feats = feats.filter(f => f.kind !== 'region'); // "attach the mirror to the door": the door is where it goes
    }
    if (named.unknown.length && !named.parts.length && !cabZone && circled && !F.big) { named.unknown = []; targets = F.parts; } // "this mirror" with the mirror circled
    if (named.unknown.length && !named.parts.length && !cabZone) {
      const w = named.unknown, body = whole.some(p => /body|shell/i.test(p.name));
      skipped.push({ text: clause, reason: `I could not find ${w.length > 1 ? 'these' : 'the'} ${w.map(x => '“' + x + '”').join(' or ')} on this model, either by name or by looking for its shape and place${body && w.some(x => /fender|door|hood|bonnet|bumper|arch|quarter|panel|trunk|boot/.test(x)) ? ' (on this model the body is one piece)' : ''}. Say where it is instead, for example “the front”, “the left side” or “the top”, and I will work on that area.`, builder: true, parts: [] });
      continue;
    }
    if (!feats.length && !named.parts.length && !named.unknown.length && lastFeats && /\b(it|its|that|them|this|they)\b/i.test(clause)) feats = lastFeats;
    // A vague look description ("looks like a camper shell") becomes a full recipe; plain clauses run only what they say.
    const want = new Set(acts);
    const recipe = /\bcamper|tacked on|stuck on|bolted on|sits? on top|separate (?:piece|part)\b/i.test(clause);
    if (recipe && !feats.length) ['taper', 'round', 'rake_rear', 'blend'].forEach(a => want.add(a));
    if (want.has('chop') || want.has('taper') || want.has('round') || want.has('blend') || want.has('rake_rear') || want.has('rake_front')) { want.delete('scale'); want.delete('move'); }
    if (want.has('paint')) { want.delete('scale'); want.delete('move'); }
    if (want.has('square')) ['taper', 'round', 'scale', 'move'].forEach(a => want.delete(a));
    if (want.has('attach')) ['move', 'blend'].forEach(a => want.delete(a));
    if (want.has('detail')) { if (!/\bsmooth/i.test(clause)) want.delete('smooth'); ['round', 'scale', 'move'].forEach(a => want.delete(a)); } // "less blocky" / "needs more detail" is about the mesh, not the size
    if (feats.length && !named.parts.length) {
      lastFeats = feats; lastParts = null;
      for (const op of ['remove', 'square', 'attach', 'chop', 'taper', 'rake_rear', 'rake_front', 'round', 'blend', 'smooth', 'detail', 'scale', 'move', 'paint', 'close_seam'].filter(o => want.has(o))) {
        const step = { op, clause, label: feats.map(f => f.label).join(' and '), features: feats, parts: [...new Set(feats.flatMap(f => f.parts))] };
        if (op === 'move') { const d = moveDelta(clause); if (!d) { skipped.push({ text: clause, reason: 'Say which way to move it: up, down, forward, back, left or right, and optionally how far.' }); continue; } step.delta = d; }
        if (op === 'scale') Object.assign(step, scaleOf(clause, bbox(step.parts)));
        if (op === 'smooth') step.strength = /\b(a (?:little|bit)|slightly|light)\b/i.test(clause) ? 4 : /\b(a lot|much|really|heavily|very)\b/i.test(clause) ? 20 : 10;
        if (op === 'detail') step.levels = /\b(a lot|much|lots|way|really|very|heavily)\b/i.test(clause) ? 2 : 1;
        if (op === 'paint') { const c = colorOf(clause); if (!c) { skipped.push({ text: clause, reason: 'Say which colour, for example "paint the mirror chrome" or a hex code like #1a3c6e.' }); continue; } step.color = c; }
        steps.push(step);
      }
      continue;
    }
    // a window that is its own part ("windshield_glass"): squaring works on its pane the same way
    if (named.parts.length && acts.includes('square') && !feats.length) {
      const glassy = named.parts.filter(pt => /glass|pane/i.test(pt.name) || pt.prims.some(q => GLASS_MAT.test(doc.json.materials?.[q.material]?.name || '')));
      const panes = (glassy.length ? glassy : named.parts).map(pt => { const all = pt.prims.flatMap(q => islandsOf(q).map(is => ({ part: pt, prim: q, ...is, glass: GLASS_MAT.test(doc.json.materials?.[q.material]?.name || '') || GLASS_MAT.test(pt.name) }))); const g = all.filter(x => x.glass), use = g.length ? g : all; return use.length ? use.reduce((a, b) => a.verts.length > b.verts.length ? a : b) : null; }).filter(Boolean);
      if (panes.length) { steps.push({ op: 'square', clause, label: panes.map(p => p.part.name).join(', '), features: panes.map(p => ({ kind: 'island', name: p.part.name.replace(/_/g, ' '), label: p.part.name, items: [p], parts: [p.part], box: p.box })), parts: panes.map(p => p.part) }); want.delete('square'); if (![...want].length) continue; }
    }
    if (targets) { lastParts = targets; lastFeats = null; }
    const side = want.has('remove') && targets ? sideOf(clause) : null;
    if (side) { want.delete('remove'); steps.push({ op: 'trim', clause, label: targets.map(p => p.name).join(', '), parts: targets, side, named: true }); if (![...want].length) continue; }
    const region = targets ? null : circled && F.big && F.box && !named.unknown.length ? { name: 'circled area', box: F.box } : regionOf(clause, bbox(whole));
    const tparts = cabZone ? cabZone.parts : targets || whole, label = cabZone ? 'the cab (upper ' + Math.round(cabZone.box.size[1] * 100) + ' cm of ' + cabZone.parts.map(p => p.name).join(', ') + ')' : targets ? targets.map(p => p.name).join(', ') : region ? 'the ' + region.name + ' of the model' : 'the whole model';
    for (const op of ['close_seam', 'remove', 'square', 'attach', 'chop', 'taper', 'rake_rear', 'rake_front', 'round', 'blend', 'smooth', 'detail', 'scale', 'move', 'paint']) {
      if (!want.has(op)) continue;
      if (cabZone && !['chop', 'taper', 'rake_rear', 'rake_front', 'round', 'smooth', 'paint', 'square'].includes(op)) { skipped.push({ text: clause, reason: `On this model the cab is one skin with ${cabZone.parts.map(p => p.name).join(', ')}, so “${LABEL[op]}” would change the whole body. Chop, taper, slope, round, smooth and paint work on the cab area.` }); continue; }
      if (region?.name === 'circled area' && !['smooth', 'round', 'taper', 'rake_rear', 'rake_front'].includes(op)) { skipped.push({ text: clause, reason: `You circled part of ${F.parts.map(p => p.name).join(', ')}, which is one piece with the rest of the model, so “${LABEL[op]}” would change all of it. On a circled area I can smooth, round, taper or slope; to resize or move just that spot it needs to be its own part. Name the whole part (for example “make the ${F.parts[0].name.replace(/_/g, ' ')} bigger”) to change all of it.` }); continue; }
      const step = { op, clause, label, parts: tparts, region: cabZone ? cabZone.box : region?.box, named: !!targets, zone: !!cabZone };
      if (op === 'paint' && cabZone) { skipped.push({ text: clause, reason: `On this model the cab and ${cabZone.parts.map(p => p.name).join(', ')} share one paint, so a cab-only colour needs the cab split into its own part first. “Paint the body …” recolours both.` }); continue; }
      if (op === 'paint') { const c = colorOf(clause); if (!c) { skipped.push({ text: clause, reason: 'Say which colour, for example "paint the body navy" or a hex code like #1a3c6e.' }); continue; } step.color = c; }
      if (op === 'scale') Object.assign(step, scaleOf(clause, bbox(tparts)));
      if (op === 'move') { const d = moveDelta(clause); if (!d) { skipped.push({ text: clause, reason: 'Say which way to move it: up, down, forward, back, left or right, and optionally how far.' }); continue; } step.delta = d; }
      if (op === 'square') { skipped.push({ text: clause, reason: `Squaring up works on a window or windshield. Say which one, for example “square up the windshield”.` }); continue; }
      if (['chop', 'taper', 'round'].includes(op)) { const a = amountOf(clause, SIZE[op]); step.amount = a.frac ?? 0.1; if (op === 'chop' && a.meters) step.meters = a.meters; }
      if (op === 'rake_rear' || op === 'rake_front') step.amount = amountOf(clause, SIZE.rake).frac ?? 0.08;
      if (recipe && !/\d/.test(clause) && !/\b(slightly|a bit|a little|a lot|much)\b/i.test(clause)) step.amount = { taper: 0.16, round: 0.12, rake_rear: 0.12 }[op] ?? step.amount;
      if (op === 'smooth') step.strength = /\b(a (?:little|bit)|slightly|light)\b/i.test(clause) ? 4 : /\b(a lot|much|really|heavily|very)\b/i.test(clause) ? 20 : 10;
      if (op === 'blend') step.intoWords = refs.join(' ') || null;
      if (op === 'detail') step.levels = /\b(a lot|much|lots|way|really|very|heavily|twice|two levels)\b/i.test(clause) ? 2 : 1;
      steps.push(step);
    }
  }
  return { steps, skipped, protect, protectNames: [...new Set(protectNames)] };
}

const LABEL = { pieces: 'Remove a stray piece', look: 'Change the look', square: 'Square up', attach: 'Attach', close_seam: 'Close open seam', remove: 'Remove part', trim: 'Remove a section', chop: 'Chop / lower the top', taper: 'Taper the sides inward', rake_rear: 'Slope the back', rake_front: 'Slope the front', round: 'Round the top edges', blend: 'Blend into the body', smooth: 'Smooth the surface', detail: 'Add detail (finer mesh)', scale: 'Resize', move: 'Move', paint: 'Change paint' };

/* Look changes: see-through, darker, glossy, matte, or "like" another part. A complaint ("blacked out") gets the fix it implies. */
function lookStep(s, doc, ctx, protect, done, notDone) {
  const tp = s.target.parts.length ? s.target.parts.flatMap(pt => pt.prims.map(q => [pt, q])) : s.target.feats.flatMap(f => (f.items || []).map(it => [it.part, it.prim]));
  const uniq = [...new Map(tp.map(x => [x[1], x])).values()].filter(([pt]) => !protect.has(pt));
  if (!uniq.length) { notDone.push({ step: LABEL.look, text: s.clause, reason: s.target.feats.some(f => f.kind === 'region') ? `The ${s.target.feats.map(f => f.name).join(' and ')} is an area of the one-piece body, so its look can only change with the whole body paint. Say “make the body …” to change all of it.` : `You asked me to keep ${s.label} unchanged.` }); return; }
  const wantsGlass = /\b(glass|window|windows|windshield|windscreen|see[- ]?through|translucent|transparent|tint|tinted|lens|blacked[- ]?out)\b/i.test(s.clause) || uniq.every(([pt, q]) => isGlass(doc, pt, q));
  let prims = wantsGlass && uniq.some(([pt, q]) => isGlass(doc, pt, q)) ? uniq.filter(([pt, q]) => isGlass(doc, pt, q)) : uniq.filter(([pt, q]) => !isGlass(doc, pt, q));
  if (!prims.length) prims = uniq;
  const glass = prims.some(([pt, q]) => isGlass(doc, pt, q)), mats = doc.json.materials || [];
  // the reference look ("like the side windows")
  let refMat = null, refName = s.refWords, same = false;
  if (s.ref) { const rp = s.ref.parts.length ? s.ref.parts.flatMap(pt => pt.prims.map(q => [pt, q])) : s.ref.feats.flatMap(f => (f.items || []).map(it => [it.part, it.prim])); const pick = rp.find(([pt, q]) => isGlass(doc, pt, q) === glass) || rp[0];
    if (pick && pick[1].material != null) { refMat = mats[pick[1].material]; same = prims.every(([, q]) => q.material != null && LOOK_KEYS(mats[q.material]) === LOOK_KEYS(refMat)); } }
  const label = s.target.parts.length ? [...new Set(prims.map(([pt]) => pt.name))].join(', ') : s.label;
  let kind = CLEAR_RE.test(s.clause) ? 'clear' : DARK_RE.test(s.clause) ? 'dark' : MATTE_RE.test(s.clause) ? 'matte' : GLOSS_RE.test(s.clause) ? 'gloss' : null;
  const fin = finishOf(s.clause); if (fin) kind = 'finish';   // chrome, brushed metal, rubber, tinted film...: the panel's presets
  if (kind === 'finish') {
    if (/^(chrome|metal)$/.test(fin) && !/\b(tyres?|tires?|rubber)\b/i.test(s.clause) && prims.some(([, q]) => !/rubber|tyre|tire/i.test(mats[q.material]?.name || ''))) prims = prims.filter(([, q]) => !/rubber|tyre|tire/i.test(mats[q.material]?.name || '')); // "chrome wheels" = the rims, not the tyres
    const has = q => { const m = mats[q.material]; if (!m) return false; const a = gltfWithLook(m, { finish: fin }).pbrMetallicRoughness, b = m.pbrMetallicRoughness || {}; return Math.abs((b.metallicFactor ?? 1) - a.metallicFactor) < 0.05 && Math.abs((b.roughnessFactor ?? 1) - a.roughnessFactor) < 0.05 && (b.baseColorFactor || [1, 1, 1, 1]).every((v, i) => Math.abs(v - a.baseColorFactor[i]) < 0.08); };
    const already = prims.filter(([, q]) => has(q)); prims = prims.filter(([, q]) => !has(q));
    if (!prims.length) { notDone.push({ step: LABEL.look, text: s.clause, reason: `Not changed: ${label} ${already.length > 1 ? 'are' : 'is'} already ${FINISHES[fin].label.toLowerCase()}.` }); return; }
  }
  if (refMat && !same) kind = 'copy';
  if (!kind && same) { notDone.push({ step: LABEL.look, text: s.clause, reason: `Not changed: ${label} already uses the same material as ${refName} (same colour, see-through amount and shine). If it still looks different, say how, for example “make the windshield see-through”.` }); return; }
  if (!kind) { notDone.push({ step: LABEL.look, text: s.clause, reason: 'Say how it should look: see-through, darker, glossier or more matte, or “like” another part.' }); return; }
  const pct = v => Math.round(v * 100) + '%';
  const apply = (m, was) => { const pbr = m.pbrMetallicRoughness, c = pbr.baseColorFactor || [1, 1, 1, 1], a0 = c[3] ?? 1;
    if (kind === 'copy') { const r = refMat.pbrMetallicRoughness || {}; pbr.baseColorFactor = (r.baseColorFactor || [1, 1, 1, 1]).slice(); if (r.roughnessFactor != null) pbr.roughnessFactor = r.roughnessFactor; if (r.metallicFactor != null) pbr.metallicFactor = r.metallicFactor; if (refMat.alphaMode) m.alphaMode = refMat.alphaMode; else delete m.alphaMode; if (refMat.doubleSided) m.doubleSided = true; return `${was} now looks the same as ${refName} (colour, see-through amount and shine copied)`; }
    if (kind === 'finish') { const nm = gltfWithLook(m, { finish: fin }); m.pbrMetallicRoughness = nm.pbrMetallicRoughness; if (nm.alphaMode) m.alphaMode = nm.alphaMode; else delete m.alphaMode; if (nm.doubleSided) m.doubleSided = true; if (nm.extensions) m.extensions = nm.extensions; else delete m.extensions;
      if (nm.extensions?.KHR_materials_clearcoat) doc.json.extensionsUsed = [...new Set([...(doc.json.extensionsUsed || []), 'KHR_materials_clearcoat'])];
      return `${was} is now ${FINISHES[fin].label.toLowerCase()}`; }
    if (kind === 'clear' && glass) { const a = Math.min(a0, 0.32), light = c.slice(0, 3).map(v => Math.max(v, 0.1)); pbr.baseColorFactor = [...light, a]; m.alphaMode = 'BLEND'; m.doubleSided = true; pbr.roughnessFactor = Math.min(pbr.roughnessFactor ?? 0.05, 0.05); pbr.metallicFactor = 0; return `${was} is now see-through: light tint, about ${pct(1 - a)} of the light passes through (was ${pct(1 - a0)})`; }
    if (kind === 'dark' && glass) { const a = Math.max(a0 < 1 ? a0 + 0.25 : 0.7, 0.6); pbr.baseColorFactor = [...c.slice(0, 3).map(v => v * 0.5), Math.min(0.9, a)]; m.alphaMode = 'BLEND'; m.doubleSided = true; return `${was} is now darker tinted: about ${pct(1 - Math.min(0.9, a))} of the light passes through`; }
    if (kind === 'clear') { pbr.baseColorFactor = [...c.slice(0, 3).map(v => Math.min(1, v * 1.8 + 0.02)), a0]; return `${was} is now lighter (colour about 1.8× brighter)`; }
    if (kind === 'dark') { pbr.baseColorFactor = [...c.slice(0, 3).map(v => v * 0.55), a0]; return `${was} is now darker (colour about half as bright)`; }
    const r0 = pbr.roughnessFactor ?? 1;
    if (kind === 'matte') { pbr.roughnessFactor = Math.max(r0, 0.6); return `${was} is now matte (roughness ${r0.toFixed(2)} → ${pbr.roughnessFactor.toFixed(2)})`; }
    pbr.roughnessFactor = Math.max(0.04, Math.min(r0, 0.25) * 0.5); return `${was} is now glossier (roughness ${r0.toFixed(2)} → ${pbr.roughnessFactor.toFixed(2)})`; };
  const shared = s.target.feats.length && !s.target.parts.length ? [...new Set(prims.flatMap(([, q]) => doc.parts.filter(pt => pt.prims.includes(q)).map(pt => pt.name)))] : [];
  let result = OPS.look(ctx, { prims, apply, name: kind });
  if (same && refMat) result += `. ${refName[0].toUpperCase() + refName.slice(1)} use the same glass as ${label}, so copying them would change nothing (they only look lighter from some angles), so I did what you described instead`;
  if (shared.length) result += `. Note: on this model the ${s.target.feats.map(f => f.name).join(' and ')} ${s.target.feats.length > 1 || /s$/.test(s.target.feats[0].name) ? 'are' : 'is'} one piece of the ${shared.join(', ')} glass, together with the other windows in it, so they changed too`;
  done.push({ step: LABEL.look, target: label, result, clause: s.clause });
}

/* Steps on things found by shape (windshield pane, mirror pieces, an area of a one-piece body). */
function featureStep(s, doc, ctx, protect, done, notDone) {
  const blocked = s.parts.filter(p => protect.has(p));
  if (blocked.length) { notDone.push({ step: LABEL[s.op], text: s.clause, reason: `You asked me to keep ${blocked.map(p => p.name).join(', ')} unchanged, and the ${s.features.map(f => f.name).join(' and ')} ${s.features.length > 1 ? 'are' : 'is'} part of it.` }); return; }
  const live = doc.parts.filter(p => !p.removed && !protect.has(p));
  for (const f of s.features) {
    try {
      let result = null;
      if (s.op === 'square') {
        if (f.kind !== 'island' || f.items.length !== 1) { notDone.push({ step: LABEL.square, text: s.clause, reason: f.kind === 'mirrors' ? `Squaring up is for flat panes like a windshield or window. For the ${f.name}, I can attach it, move it or resize it.` : `Squaring up works on one window at a time, for example “square up the windshield”.` }); continue; }
        const r = OPS.square(ctx, { glass: f.items[0], parts: live, name: f.name });
        result = r.text + (r.touched.length > 1 ? ` (parts reshaped round it: ${r.touched.map(p => p.name).join(', ')})` : '');
      } else if (s.op === 'attach') {
        if (f.kind === 'region') { notDone.push({ step: LABEL.attach, text: s.clause, reason: `The ${f.name} is part of the one-piece body, so it is already attached.` }); continue; }
        const clusters = f.clusters || f.items.map(it => ({ name: f.name, items: [it], axis: 1, dir: -1 }));
        const res = OPS.attach(ctx, { clusters, surface: live });
        for (const r of res) r.done ? done.push({ step: LABEL.attach, target: f.label, result: r.text, clause: s.clause }) : notDone.push({ step: LABEL.attach, text: s.clause, reason: 'Not changed: ' + r.why + '.' });
        continue;
      } else if (s.op === 'smooth') result = OPS.smooth(ctx, { parts: f.parts, strength: s.strength, region: { min: f.box.min.map(v => v - 0.02), max: f.box.max.map(v => v + 0.02) } });
      else if (s.op === 'detail') result = OPS.detail(ctx, { parts: f.parts, levels: s.levels || 1 }); // a feature found by shape: its whole part gets the finer mesh
      else if (s.op === 'move' && f.items) result = OPS.moveIslands(ctx, { items: f.items, delta: s.delta });
      else if (s.op === 'scale' && f.items) result = OPS.scaleIslands(ctx, { items: f.items, factor: s.factor, axis: s.axis });
      else if (f.kind === 'region' && ['round', 'taper', 'rake_front', 'rake_rear', 'chop'].includes(s.op)) {
        const region = f.box, parts = f.parts;
        result = s.op === 'round' ? OPS.round(ctx, { parts, amount: 0.08, region }) : s.op === 'taper' ? OPS.taper(ctx, { parts, amount: 0.12, region }) : s.op === 'chop' ? OPS.chop(ctx, { parts, amount: 0.12, region }) : OPS.rake(ctx, { parts, amount: 0.09, end: s.op === 'rake_front' ? 'front' : 'rear', region });
      } else {
        const what = f.kind === 'region' ? `the ${f.name} is an area of the one-piece body, not its own part` : `the ${f.name} is a piece inside ${f.parts.map(p => p.name).join(', ')}, not its own part`;
        notDone.push({ step: LABEL[s.op], text: s.clause, reason: `“${LABEL[s.op]}” needs a separate part, and ${what}. On the ${f.name} I can ${f.kind === 'region' ? 'smooth, round, taper or slope that area' : f.name === 'windshield' || /window/.test(f.name) ? 'square it up, move it, resize it or smooth it' : 'attach it, move it, resize it or smooth it'}.` });
        continue;
      }
      done.push({ step: LABEL[s.op], target: f.label, result, clause: s.clause });
    } catch (e) { if (!(e instanceof EditError)) throw e; notDone.push({ step: LABEL[s.op], text: s.clause, reason: e.message }); }
  }
}

// a kit with game versions (name__lod0__, __lod1__ ...): "more detail" on the whole model means the detail versions only, so the game ones stay light
const detailTargets = parts => { const lod0 = parts.filter(p => /(^|_)lod0(_|$)/i.test(p.name)); return lod0.length && parts.some(p => /(^|_)lod[1-9](_|$)/i.test(p.name)) ? lod0 : parts; };

/* Stray pieces: the ones named by number, else the one nearest what was circled on a snapshot, else the only one found.
   Never more than a small share of a part's triangles, so a mistake cannot hollow out the model. */
const unresolved = s => s.op === 'pieces' && !s.ids && !s.points?.length;
function piecesSteps(list, doc, ctx, protect, done, notDone, cands) {
  const live = doc.parts.filter(p => !p.removed), L = Math.max(...bbox(live).size), picks = new Map();
  for (const s of list) {
    const pool = cands.filter(c => !s.parts.length || s.parts.includes(c.part));
    let pick = [];
    if (s.ids) { pick = pool.filter(c => s.ids.includes(c.id)); const miss = s.ids.filter(n => !pick.some(c => c.id === n)); if (miss.length) notDone.push({ step: LABEL.pieces, text: s.clause, reason: `There is no stray piece ${miss.join(', ')} on this model${pool.length ? '. The ones I found: ' + pool.map(c => c.label).join('; ') : ''}.` }); }
    else if (s.points.length) { const d = c => Math.min(...s.points.map(p => Math.hypot(...[0, 1, 2].map(k => Math.max(0, Math.abs(p[k] - c.center[k]) - c.size[k] / 2))))); const best = pool.map(c => [d(c), c]).sort((a, b) => a[0] - b[0])[0]; if (best && best[0] <= 0.08 * L) pick = [best[1]]; }
    else if (pool.length === 1) pick = pool;
    if (!pick.length) { if (!s.ids) notDone.push({ step: LABEL.pieces, text: s.clause, reason: pool.length ? `I found ${pool.length} stray piece${pool.length > 1 ? 's' : ''} but could not tell which one you mean${s.points.length ? ' (none is near what you circled)' : ''}: ${pool.map(c => c.label).join('; ')}. Say which, for example “remove piece 1”, or circle it on a snapshot of the 3D view.` : `I found no stray pieces on this model (no loose bits and no thin sheets sticking out), so nothing was removed. Name the part to remove, or circle the bit on a snapshot of the 3D view.` }); continue; }
    for (const c of pick) { if (protect.has(c.part)) { notDone.push({ step: LABEL.pieces, text: s.clause, reason: `You asked me to keep ${c.part.name} unchanged, and piece ${c.id} is part of it.` }); continue; } picks.set(c.id, { c, s }); }
  }
  if (!picks.size) return;
  // guard: a small share of each part's surface
  const byPrim = new Map(); for (const { c } of picks.values()) { const a = byPrim.get(c.prim) || []; a.push(c); byPrim.set(c.prim, a); }
  const areaOf = (prim, tris) => { let a = 0; const P = prim.pos, I = prim.idx; for (const t of tris) { const i = I[t * 3] * 3, j = I[t * 3 + 1] * 3, k = I[t * 3 + 2] * 3, u = [0, 1, 2].map(c => P[j + c] - P[i + c]), v = [0, 1, 2].map(c => P[k + c] - P[i + c]); a += Math.hypot(u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]) / 2; } return a; };
  for (const [prim, cs] of byPrim) { const share = areaOf(prim, [...new Set(cs.flatMap(c => c.tris))]) / (areaOf(prim, Array.from({ length: prim.idx.length / 3 }, (_, t) => t)) || 1);
    if (share > 0.15) { const clause = picks.get(cs[0].id)?.s.clause || ''; for (const c of cs) picks.delete(c.id); notDone.push({ step: LABEL.pieces, text: clause, reason: `That would take ${Math.round(100 * share)}% of the surface of ${cs[0].part.name} away, more than the 15% a stray-piece removal may take, so nothing was removed. Name the part to remove it whole.` }); } }
  if (!picks.size) return;
  const result = OPS.removePieces(ctx, { pieces: [...picks.values()].map(x => x.c) });
  done.push({ step: LABEL.pieces, target: [...picks.values()].map(x => x.c.label).join('; '), result, clause: [...new Set([...picks.values()].map(x => x.s.clause))].join(' / ') });
}

/* Run instructions on a copy of the model bytes. Throws EditError for unreadable models. */
/* ask: the owner picked a reader (Claude, Gemini or OpenAI) for this edit, so it is always asked, even when the word
   reader could do it alone, and its commands are used whenever they do at least as much. */
export async function runEdit(source, text, { seamRepair, focus = null, understand = null, title = null, pictures = [], ask = false, external = null } = {}) {
  let bytes = source, seamNote = null, interpreted = null;
  const doc0 = await readGLB(Buffer.from(source), { external });
  let pre = plan(text, doc0, focus), cands0 = null;
  const stray0 = () => cands0 || (cands0 = strayCandidates(doc0));
  // the word reader left something undone, or could not tell which stray piece, or there are pictures to look at: the
  // vision model reads the words (and the screenshots, and the stray pieces found) and rewrites them as commands
  const score = p => p.steps.filter(s => !unresolved(s)).length * 10 + p.steps.filter(unresolved).length * (stray0().length === 1 ? 10 : 1) - p.skipped.length;
  const hits = !!focus?.hits?.length;
  if (understand && (ask || pre.skipped.length || !pre.steps.length || pre.steps.some(unresolved) && stray0().length > 1 || pictures.length && !hits)) {
    const u = await understand({ text, doc: doc0, title, circled: focusParts(focus, doc0)?.parts.map(p => p.name) || [], notDone: pre.skipped, pictures, pieces: stray0().map(c => c.label) });
    if (u?.error) interpreted = { by: u.by, error: u.error, understood: '', commands: [], rebuild: null, used: false, original: text, pictures: pictures.length };
    else if (u) {
      interpreted = { by: u.by, understood: u.understood, commands: u.commands, rebuild: u.rebuild, used: false, original: text, pictures: pictures.length };
      if (u.commands.length) { const alt = plan(u.commands.join('\n'), doc0, focus);
        if (alt.steps.length && (ask ? true : score(alt) > score(pre))) { text = u.commands.join('\n'); pre = alt; interpreted.used = true; } } // a picked reader (or the team's maker) runs its own commands: the plain word reader reads "grey shoes" as "paint everything grey"
    }
  }
  const withMeaning = r => interpreted ? { ...r, interpreted } : r;
  if (ask && interpreted?.error) return { changed: false, done: [], notDone: [{ step: 'Not asked', text, reason: interpreted.error }], checks: [], protectNames: [], interpreted };
  if (pre.steps.some(s => s.op === 'close_seam')) {
    try { const r = await seamRepair(bytes); bytes = r.bytes; seamNote = { ok: true, text: `open edges ${r.openBefore} → ${r.openAfter}, ${r.trianglesAdded} triangles added` }; }
    catch (e) { seamNote = { ok: false, text: String(e.message || e).slice(0, 220) }; }
  }
  const doc = await readGLB(Buffer.from(bytes), { external });
  const { steps, skipped, protect, protectNames } = plan(text, doc, focus);
  const done = [], notDone = skipped.filter(s => !(interpreted?.rebuild && s.builder)).map(s => ({ step: 'Not done', text: s.text, reason: s.reason, ...(s.builder ? { builder: true, parts: s.parts || [] } : {}) }));
  if (interpreted?.rebuild) notDone.push({ step: 'Needs a rebuild', text: interpreted.original || text, reason: interpreted.rebuild, builder: true, rebuild: true, parts: [...new Set(skipped.flatMap(s => s.parts || []))] });
  const ctx = { doc, protect, paintable: mi => { const m = doc.json.materials?.[mi]; return m && !PROTECTED_MATS.test(m.name || ''); } };
  const pieceSteps = steps.filter(s => s.op === 'pieces');
  if (pieceSteps.length) piecesSteps(pieceSteps, doc, ctx, protect, done, notDone, bytes === source && cands0 ? cands0.map(c => ({ ...c, part: doc.parts[doc0.parts.indexOf(c.part)], prim: doc.parts[doc0.parts.indexOf(c.part)].prims[c.part.prims.indexOf(c.prim)] })) : strayCandidates(doc));
  for (const s of steps) {
    if (s.op === 'pieces') continue;
    if (s.op === 'close_seam') { (seamNote?.ok ? done : notDone).push(seamNote?.ok ? { step: LABEL.close_seam, target: 'model', result: seamNote.text } : { step: LABEL.close_seam, text: s.clause, reason: seamNote?.text || 'No seam found.' }); continue; }
    if (s.op === 'look') { lookStep(s, doc, ctx, protect, done, notDone); continue; }
    if (s.features) { featureStep(s, doc, ctx, protect, done, notDone); continue; }
    if (s.op === 'attach') { // a named part that floats: bring it onto what is next to it
      const parts = s.parts.filter(p => !protect.has(p) && !p.removed), all = bbox(doc.parts.filter(p => !p.removed));
      const clusters = parts.map(pt => { const items = pt.prims.flatMap(q => islandsOf(q).map(is => ({ part: pt, prim: q, ...is }))), b = bbox([pt]), lat = Math.abs(b.center[0] - all.center[0]) > 0.25 * all.size[0];
        return { name: pt.name, items, axis: lat ? 0 : 1, dir: lat ? (b.center[0] < all.center[0] ? 1 : -1) : -1 }; });
      const res = OPS.attach(ctx, { clusters: clusters.map(c => ({ ...c, items: [{ ...c.items[0], verts: c.items.flatMap(i => i.verts), prim: c.items[0].prim }] })).filter(c => c.items[0].part.prims.length === 1), surface: doc.parts.filter(p => !p.removed && !parts.includes(p)) });
      if (!res.length) notDone.push({ step: LABEL.attach, text: s.clause, reason: `${s.label} is made of several meshes, so I cannot tell which end should meet the body. Name the piece that floats.` });
      for (const r of res) r.done ? done.push({ step: LABEL.attach, target: r.name, result: r.text, clause: s.clause }) : notDone.push({ step: LABEL.attach, text: s.clause, reason: 'Not changed: ' + r.why + '.' });
      continue;
    }
    const blocked = s.parts.filter(p => protect.has(p));
    const parts = s.parts.filter(p => !protect.has(p) && !p.removed);
    if (!parts.length) { notDone.push({ step: LABEL[s.op], text: s.clause, reason: `You asked me to keep ${blocked.map(p => p.name).join(', ')} unchanged, so I left ${blocked.length > 1 ? 'them' : 'it'} alone.` }); continue; }
    if (parts.some(p => p.skinned) && !['paint', 'remove', 'detail', 'smooth', 'blend', 'round'].includes(s.op)) { notDone.push({ step: LABEL[s.op], text: s.clause, reason: 'This part is rigged for animation; moving, resizing or reshaping rigged parts in the app is not available yet (it would pull the skin off the bones). Smoothing, blending, colour changes and more detail work.' }); continue; }
    let result = null;
    try {
      const geo = ['chop', 'taper', 'rake_rear', 'rake_front', 'round', 'blend', 'scale', 'move'].includes(s.op);
      const moving = geo && s.named ? carried(doc, parts, protect) : geo && s.zone ? zoneRiders(doc, parts, protect, s.region) : parts; // the interior inside a one-skin cab moves with it
      const region = s.region || (geo ? bbox(parts) : null);
      if (s.op === 'paint') {
        const isPaint = q => /paint|body|car|colou?r/i.test(doc.json.materials?.[q.material]?.name || '');
        const use = s.named ? parts : parts.filter(p => p.prims.some(isPaint)).length ? parts.filter(p => p.prims.some(isPaint)) : parts;
        const base = ctx.paintable, onlyPaint = use.some(p => p.prims.some(isPaint)) && !/\b(wheels?|rims?|hubs?|glass|windows?|tyres?|tires?)\b/i.test(s.clause);
        ctx.paintable = mi => base(mi) && (!onlyPaint || /paint|body|car|colou?r/i.test(doc.json.materials?.[mi]?.name || ''));
        if (/glass|window|windshield/i.test(s.clause)) ctx.paintable = () => true;
        result = OPS.paint(ctx, { parts: use, color: s.color.color, name: s.color.name });
        ctx.paintable = base;
        if (!result) { notDone.push({ step: LABEL.paint, text: s.clause, reason: `${s.label} has no paintable surface (glass, chrome, tyres and lights are never painted unless you name them).` }); continue; }
      } else if (s.op === 'blend') {
        let into = s.intoWords ? partsIn(s.intoWords, doc).parts.filter(p => !parts.includes(p)) : [];
        if (!into.length) { const h = hostOf(doc, parts); if (h) into = [h]; }
        if (!into.length) { notDone.push({ step: LABEL.blend, text: s.clause, reason: `I could not find a part directly under ${s.label} to blend it into.` }); continue; }
        result = OPS.blend(ctx, { parts: moving, into });
        if (!result) { notDone.push({ step: LABEL.blend, text: s.clause, reason: `${into[0].name} has no surface right under ${s.label}, so there was nothing to blend to.` }); continue; }
      } else if (s.op === 'chop') result = OPS.chop(ctx, { parts: moving, amount: s.amount, meters: s.meters, region: s.zone ? s.region : null });
      else if (s.op === 'taper') result = OPS.taper(ctx, { parts: moving, amount: s.amount, region });
      else if (s.op === 'rake_rear') result = OPS.rake(ctx, { parts: moving, amount: s.amount, end: 'rear', region });
      else if (s.op === 'rake_front') result = OPS.rake(ctx, { parts: moving, amount: s.amount, end: 'front', region });
      else if (s.op === 'round') result = OPS.round(ctx, { parts: moving, amount: s.amount, region });
      else if (s.op === 'smooth') result = OPS.smooth(ctx, { parts, strength: s.strength, region: s.region });
      else if (s.op === 'detail') result = OPS.detail(ctx, { parts: s.named ? parts : detailTargets(parts), levels: s.levels || 1 });
      else if (s.op === 'scale' && parts.length > 1 && s.named) { // several named parts (four wheels, two lamps): each grows about its own centre
        const each = []; for (const p of parts) { const round = /wheel|tyre|tire|lamp|light|hub/i.test(p.name); each.push(p.name + ': ' + OPS.scale(ctx, { parts: carried(doc, [p], protect), axis: s.axis, factor: s.factor, anchor: round ? 'center' : 'base' })); }
        result = each.join('; ');
      }
      else if (s.op === 'scale') result = OPS.scale(ctx, { parts: moving, axis: s.axis, factor: s.factor, anchor: parts.length === 1 && /wheel|tyre|tire|lamp|light|hub/i.test(parts[0].name) ? 'center' : 'base' });
      else if (s.op === 'move') result = OPS.move(ctx, { parts: moving, delta: s.delta });
      else if (s.op === 'remove') { // guard: never the whole model
        const left = doc.parts.filter(p => !p.removed && !parts.includes(p));
        if (!left.length) { notDone.push({ step: LABEL.remove, text: s.clause, reason: `That would delete the whole model (${parts.map(p => p.name).join(', ')}), so I did not. To take off a stray bit, circle it on a snapshot or say “remove the stray piece”. To get rid of the model itself, delete it from the library.` }); continue; }
        result = OPS.remove(ctx, { parts }); }
      else if (s.op === 'trim') result = OPS.trim(ctx, { parts, side: s.side });
      const extra = moving.length > parts.length ? ` (moved with it: ${moving.filter(p => !parts.includes(p)).map(p => p.name).join(', ')})` : '';
      done.push({ step: LABEL[s.op], target: s.label, result: result + extra, clause: s.clause });
      if (blocked.length) notDone.push({ step: LABEL[s.op], text: s.clause, reason: `Left ${blocked.map(p => p.name).join(', ')} unchanged because you asked to keep ${blocked.length > 1 ? 'them' : 'it'}.` });
    } catch (e) { if (!(e instanceof EditError)) throw e; notDone.push({ step: LABEL[s.op], text: s.clause, reason: e.message }); }
  }
  const touched = doc.parts.filter(p => p.changed || p.removed);
  if (!done.length) return withMeaning({ changed: false, done, notDone, checks: [], protectNames });
  const gate = checks(doc), before = bbox(doc.parts, 'orig'), live = doc.parts.filter(p => !p.removed), after = bbox(live.length ? live : doc.parts);
  const out = (touched.length || ctx.materialsChanged) ? writeGLB(doc) : Buffer.from(bytes);
  const untouched = doc.parts.filter(p => !p.changed && !p.removed).length;
  gate.push({ name: 'Parts you did not ask about stay exactly as they were', pass: true, detail: `${untouched} of ${doc.parts.length} parts untouched${protectNames.length ? '; locked by you: ' + protectNames.join(', ') : ''}` });
  gate.push({ name: 'Photo match', pass: null, detail: 'Not run in the app: this model has no camera-matched reference photos. Compare the before and after views yourself.' });
  return withMeaning({ changed: true, bytes: out, sha256: sha(out), done, notDone, checks: gate, protectNames,
    size: { before: before.size.map(v => +v.toFixed(3)), after: after.size.map(v => +v.toFixed(3)) }, changedParts: touched.map(p => p.name) });
}
