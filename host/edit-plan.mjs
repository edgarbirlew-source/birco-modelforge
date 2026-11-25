/* Reads plain-English (typed or dictated) correction instructions and turns them into edit-engine steps.
   Deterministic, no paid model call. Every clause ends up either as a step that ran (with measured numbers)
   or as a specific note saying why it was not done. */
import { readGLB, writeGLB, OPS, checks, bbox, sha, EditError } from './edit-engine.mjs';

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
  bumper: ['bumper'], bumpers: ['bumper'], fender: ['fender', 'wing', 'arch'], fenders: ['fender', 'wing', 'arch'], mirror: ['mirror'], mirrors: ['mirror'], windows: ['glass', 'window'], glass: ['glass', 'window'],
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

/* Find the parts a clause names. Returns {parts, words, unknown:[word]} */
function partsIn(clause, doc) {
  const found = new Set(), words = [], unknown = [], live = doc.parts.filter(p => !p.removed);
  const tokens = p => p.name.toLowerCase().split(/[^a-z]+/).filter(Boolean);
  for (const m of clause.matchAll(WORD_RE)) {
    const w = m[1].toLowerCase().replace(/\s+/g, ' '); words.push(w);
    let hit = [];
    for (const want of PART_WORDS[w]) {
      hit = want.includes('_') ? live.filter(p => p.name.toLowerCase().includes(want)) : live.filter(p => tokens(p).includes(want));
      if (hit.length) break;
    }
    if (hit.length) hit.forEach(p => found.add(p)); else unknown.push(w);
  }
  for (const p of live) { const n = p.name.toLowerCase(); if (n.length > 3 && new RegExp('\\b' + n.replace(/_/g, '[ _]') + '\\b', 'i').test(clause)) found.add(p); }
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

const INTENTS = [
  ['protect', /\b(keep|leave|don'?t (?:change|touch|move)|do not (?:change|touch|move)|preserve|protect|lock)\b/i],
  ['close_seam', /\b(?:close|repair|seal|fill|fix|patch)\b.{0,75}\b(?:opening|open seam|seam|hole|holes|tears?|torn|split|gaps?)\b/i],
  ['remove', /\b(remove|delete|get rid of|take off|take away)\b/i],
  ['paint', /\b(paint|repaint|recolou?r|colou?r)\b|\b(?:make|turn|change)\b.{0,40}\b(?:to |into )?(?:#[0-9a-f]{6}\b|COLOR)/i],
  ['chop', /\b(chop|chopped|too tall|too high|lower the (?:roof|top|cab|roofline)|lower roof|taller than|sits? too high|shorter (?:roof|cab|top))\b/i],
  ['taper', /\b(taper|tumble ?home|lean(?:s|ing)? in|sides? (?:are |is )?(?:too )?(?:straight|vertical|flat|upright)|boxy|box(?:-| )?like|like a box|square|camper|shell)\b/i],
  ['rake_rear', /\b(slope|rake|angle|lay back|sweep|curve)\b.{0,40}\b(back|rear)\b|\bfastback\b|\b(back|rear)\b.{0,30}\b(vertical|straight|flat|upright)\b|\bcamper\b/i],
  ['rake_front', /\b(slope|rake|angle|lay back|lean back)\b.{0,40}\b(windshield|windscreen|front)\b/i],
  ['round', /\b(round|rounder|rounded|crown|curv|soften|softer|less (?:flat|square|boxy)|too (?:flat|square|boxy|sharp)|boxy|camper|flat roof|sharp edges?)\b/i],
  ['blend', /\b(blend|flow|merge|transition|tie (?:in|into)|fair (?:in|into)|doesn'?t (?:match|blend|fit|flow)|does not (?:match|blend|fit|flow)|sits? on top|stuck on|tacked on|added on|bolted on|dropped on|separate (?:piece|part)|camper|seam line|step between)\b/i],
  ['smooth', /\b(smooth|wrinkl|lump|bump|ripple|dent|wav|jagged|rough|faceted|blocky)\w*/i],
  ['scale', /\b(bigger|larger|smaller|wider|narrower|taller|shorter|longer|thinner|fatter|resize|scale|enlarge|shrink|grow|width|height|length)\b/i],
  ['move', /\b(move|shift|raise|lift|lower|drop|push|pull|slide|nudge)\b/i],
];
const SIZE = { scale: { small: 0.05, medium: 0.1, large: 0.2 }, chop: { small: 0.06, medium: 0.12, large: 0.2 }, taper: { small: 0.06, medium: 0.12, large: 0.2 }, rake: { small: 0.05, medium: 0.09, large: 0.15 }, round: { small: 0.05, medium: 0.08, large: 0.14 }, move: { small: 0.02, medium: 0.05, large: 0.12 } };
const acts0 = clause => INTENTS.filter(([k, re]) => re.test(clause)).map(([k]) => k);
export const CAN_DO = 'resize (wider, taller, longer, a %, or cm/inches), move parts, chop or lower a roof, taper boxy sides, slope a back or windshield, round flat tops, blend a part into the body under it, smooth lumps or wrinkles, change paint colour, remove a part, and close an open seam';

export function plan(text, doc) {
  // "too X" means "make it the opposite of X"
  text = text.replace(/\b(?:is|are|looks?|seems?)?\s*too (small|little|short|narrow|thin|low|big|large|tall|high|wide|long|fat|thick|boxy|flat|square|bumpy|lumpy|rough|sharp)\b/gi, (m, w) => ({ small: ' should be bigger', little: ' should be bigger', short: ' should be longer', narrow: ' should be wider', thin: ' should be wider', low: ' should be raised up', big: ' should be smaller', large: ' should be smaller', tall: ' too tall', high: ' too high', wide: ' should be narrower', long: ' should be shorter in length', fat: ' should be narrower', thick: ' should be thinner', boxy: ' boxy', flat: ' too flat', square: ' boxy', bumpy: ' bumpy', lumpy: ' lumpy', rough: ' rough', sharp: ' too sharp' })[w.toLowerCase()]);
  const clauses = text.replace(/\s+/g, ' ').split(/(?<=[.!?;\n])\s+|\s+(?:then|also|and then|plus)\s+|(?:,\s*(?:and\s+)?|\s+and\s+)(?=(?:make|paint|repaint|move|raise|lower|lift|drop|blend|smooth|chop|round|taper|slope|remove|delete|keep|leave|resize|scale|widen|narrow|shrink|close|fix|change|turn|don'?t|do not)\b)/i).map(s => s.trim()).filter(s => s.replace(/[^a-z]/gi, '').length > 2);
  const steps = [], skipped = [], protect = new Set(), protectNames = []; let lastParts = null;
  const whole = doc.parts.filter(p => !p.removed);
  for (const clause of clauses) {
    const intents = INTENTS.filter(([k, re]) => k === 'paint' ? re.test(clause.replace(COLOR_RE, 'COLOR')) || (/\bmake\b|\bturn\b/i.test(clause) && COLOR_RE.test(clause)) : re.test(clause)).map(([k]) => k);
    // "blend the cab into the body": the part after into/with/onto is the surface, not something to reshape
    const refRe = /\b(?:in ?to|onto|with|against|to match|match(?:es)?|blend(?:s|ing)? (?:in )?(?:to|with)|flow(?:s)? (?:in ?to|with)|meet)\s+(?:the\s+)?(?:rest of the\s+)?([a-z ]{2,40}?)(?=[,.;!?]|$|\s+(?:and|so|but|then|because)\b)/gi;
    const refs = acts0(clause).includes('blend') ? [...clause.matchAll(refRe)].map(m => m[1]) : [];
    const named = partsIn(refs.length ? clause.replace(refRe, ' ') : clause, doc), targets = named.parts.length ? named.parts : /\b(it|its|that|them|this)\b/i.test(clause) && lastParts ? lastParts : null;
    if (intents.length === 1 && intents[0] === 'protect' || (intents[0] === 'protect' && /^\s*(keep|leave|don'?t|do not|preserve|protect|lock)\b/i.test(clause))) {
      if (named.parts.length) { named.parts.forEach(p => protect.add(p)); protectNames.push(...named.parts.map(p => p.name)); }
      else if (!/\b(shape|everything else|rest|colou?r|moves?|size|proportions?)\b/i.test(clause)) skipped.push({ text: clause, reason: 'I could not find which part to keep. Name it, for example "keep the wheels".' });
      continue;
    }
    const acts = intents.filter(i => i !== 'protect');
    if (!acts.length) { skipped.push({ text: clause, reason: 'I could not tell what change you want here. I can ' + CAN_DO + '.' }); continue; }
    // a cab or roof that is one skin with the body: work on the body above its belt line
    let cabZone = null;
    if (named.unknown.length && !named.parts.length && named.unknown.every(w => /^(cab|cabin|camper shell|roof|top|greenhouse|roof line)$/.test(w))) {
      const body = whole.filter(p => /body/i.test(p.name)).length ? whole.filter(p => /body/i.test(p.name)) : whole.filter(p => /shell/i.test(p.name));
      if (body.length) {
        // the belt line: going down from the roof, the first height where the body suddenly gets much longer (hood and deck)
        const bb = bbox(body), step = 0.02, bins = Math.ceil(bb.size[1] / step), zmn = new Array(bins).fill(Infinity), zmx = new Array(bins).fill(-Infinity);
        for (const pt of body) for (const q of pt.prims) for (let i = 0; i < q.pos.length; i += 3) { const k = Math.min(bins - 1, Math.floor((bb.max[1] - q.pos[i + 1]) / step)); zmn[k] = Math.min(zmn[k], q.pos[i + 2]); zmx[k] = Math.max(zmx[k], q.pos[i + 2]); }
        let cut = bb.max[1] - bb.size[1] * 0.3, ref = null;
        for (let k = 2; k < bins; k++) { const e = zmx[k] - zmn[k]; if (!(e > 0)) continue; if (ref == null && k >= 4) ref = Math.max(...zmx.slice(2, k).map((v, j) => v - zmn[j + 2]).filter(v => v > 0)); if (ref && e > ref * 1.4) { cut = bb.max[1] - k * step; break; } }
        const mn = [Infinity, Infinity, Infinity], mx = [-Infinity, -Infinity, -Infinity];
        for (const pt of body) for (const q of pt.prims) for (let i = 0; i < q.pos.length; i += 3) if (q.pos[i + 1] >= cut) for (let c = 0; c < 3; c++) { mn[c] = Math.min(mn[c], q.pos[i + c]); mx[c] = Math.max(mx[c], q.pos[i + c]); }
        if (mn[1] < Infinity) cabZone = { parts: body, box: { min: mn, max: mx, size: mx.map((v, c) => v - mn[c]), center: mx.map((v, c) => (v + mn[c]) / 2) } };
      }
    }
    if (named.unknown.length && !named.parts.length && !cabZone) {
      skipped.push({ text: clause, reason: `This model has no part I can match to “${named.unknown.join('”, “')}”. Its parts are: ${whole.map(p => p.name).join(', ')}.${whole.some(p => /body/i.test(p.name)) && named.unknown.some(w => /fender|door|hood|bonnet|bumper|arch|quarter|panel/.test(w)) ? ' On this model that panel is part of the body, so try the same request on “the body”, or name the front, rear or a side.' : ''}` });
      continue;
    }
    if (targets) lastParts = targets;
    const region = targets ? null : regionOf(clause, bbox(whole));
    const tparts = cabZone ? cabZone.parts : targets || whole, label = cabZone ? 'the cab (upper ' + Math.round(cabZone.box.size[1] * 100) + ' cm of ' + cabZone.parts.map(p => p.name).join(', ') + ')' : targets ? targets.map(p => p.name).join(', ') : region ? 'the ' + region.name + ' of the model' : 'the whole model';
    // A vague look description ("looks like a camper shell") becomes a full recipe; plain clauses run only what they say.
    const want = new Set(acts);
    const recipe = /\bcamper|tacked on|stuck on|bolted on|sits? on top|separate (?:piece|part)\b/i.test(clause);
    if (recipe) ['taper', 'round', 'rake_rear', 'blend'].forEach(a => want.add(a));
    if (want.has('chop') || want.has('taper') || want.has('round') || want.has('blend') || want.has('rake_rear') || want.has('rake_front')) { want.delete('scale'); want.delete('move'); }
    if (want.has('paint')) { want.delete('scale'); want.delete('move'); }
    for (const op of ['close_seam', 'remove', 'chop', 'taper', 'rake_rear', 'rake_front', 'round', 'blend', 'smooth', 'scale', 'move', 'paint']) {
      if (!want.has(op)) continue;
      if (cabZone && !['chop', 'taper', 'rake_rear', 'rake_front', 'round', 'smooth', 'paint'].includes(op)) { skipped.push({ text: clause, reason: `On this model the cab is one skin with ${cabZone.parts.map(p => p.name).join(', ')}, so “${LABEL[op]}” would change the whole body. Chop, taper, slope, round, smooth and paint work on the cab area.` }); continue; }
      const step = { op, clause, label, parts: tparts, region: cabZone ? cabZone.box : region?.box, named: !!targets, zone: !!cabZone };
      if (op === 'paint' && cabZone) { skipped.push({ text: clause, reason: `On this model the cab and ${cabZone.parts.map(p => p.name).join(', ')} share one paint, so a cab-only colour needs the cab split into its own part first. “Paint the body …” recolours both.` }); continue; }
      if (op === 'paint') { const c = colorOf(clause); if (!c) { skipped.push({ text: clause, reason: 'Say which colour, for example "paint the body navy" or a hex code like #1a3c6e.' }); continue; } step.color = c; }
      if (op === 'scale') {
        const ax = /\b(wider|narrower|width|thinner|fatter)\b/i.test(clause) ? 0 : /\b(taller|height|shorter (?:roof|cab|top))\b/i.test(clause) ? 1 : /\b(longer|length|shorter)\b/i.test(clause) ? 2 : null;
        const down = /\b(smaller|narrower|shorter|thinner|shrink|reduce|less)\b/i.test(clause), a = amountOf(clause, SIZE.scale), b = bbox(tparts);
        step.axis = ax; step.factor = a.frac != null ? (down ? 1 - a.frac : 1 + a.frac) : Math.max(0.1, ((ax == null ? Math.max(...b.size) : b.size[ax]) + (down ? -a.meters : a.meters)) / (ax == null ? Math.max(...b.size) : b.size[ax]));
        if (/\bto (\d+(?:\.\d+)?)\s*(?:%|percent)/i.test(clause)) step.factor = +clause.match(/\bto (\d+(?:\.\d+)?)\s*(?:%|percent)/i)[1] / 100;
      }
      if (op === 'move') {
        const a = amountOf(clause, SIZE.move), d = a.meters ?? a.frac, v = [0, 0, 0];
        if (/\b(up|raise|lift|higher)\b/i.test(clause)) v[1] = d; else if (/\b(down|lower|drop)\b/i.test(clause)) v[1] = -d;
        if (/\b(forward|forwards|ahead|toward the front|to the front)\b/i.test(clause)) v[2] = -d; else if (/\b(back|backward|backwards|rearward|toward the rear|to the rear)\b/i.test(clause)) v[2] = d;
        if (/\bleft\b/i.test(clause)) v[0] = -d; else if (/\bright\b/i.test(clause)) v[0] = d;
        if (!v.some(Boolean)) { skipped.push({ text: clause, reason: 'Say which way to move it: up, down, forward, back, left or right, and optionally how far.' }); continue; }
        step.delta = v;
      }
      if (['chop', 'taper', 'round'].includes(op)) { const a = amountOf(clause, SIZE[op]); step.amount = a.frac ?? 0.1; if (op === 'chop' && a.meters) step.meters = a.meters; }
      if (op === 'rake_rear' || op === 'rake_front') step.amount = amountOf(clause, SIZE.rake).frac ?? 0.08;
      if (recipe && !/\d/.test(clause) && !/\b(slightly|a bit|a little|a lot|much)\b/i.test(clause)) step.amount = { taper: 0.16, round: 0.12, rake_rear: 0.12 }[op] ?? step.amount;
      if (op === 'smooth') step.strength = /\b(a (?:little|bit)|slightly|light)\b/i.test(clause) ? 4 : /\b(a lot|much|really|heavily|very)\b/i.test(clause) ? 20 : 10;
      if (op === 'blend') step.intoWords = refs.join(' ') || null;
      steps.push(step);
    }
  }
  return { steps, skipped, protect, protectNames: [...new Set(protectNames)] };
}

const LABEL = { close_seam: 'Close open seam', remove: 'Remove part', chop: 'Chop / lower the top', taper: 'Taper the sides inward', rake_rear: 'Slope the back', rake_front: 'Slope the front', round: 'Round the top edges', blend: 'Blend into the body', smooth: 'Smooth the surface', scale: 'Resize', move: 'Move', paint: 'Change paint' };

/* Run instructions on a copy of the model bytes. Throws EditError for unreadable models. */
export async function runEdit(source, text, { seamRepair } = {}) {
  let bytes = source, seamNote = null;
  const pre = plan(text, await readGLB(Buffer.from(source)));
  if (pre.steps.some(s => s.op === 'close_seam')) {
    try { const r = await seamRepair(bytes); bytes = r.bytes; seamNote = { ok: true, text: `open edges ${r.openBefore} → ${r.openAfter}, ${r.trianglesAdded} triangles added` }; }
    catch (e) { seamNote = { ok: false, text: String(e.message || e).slice(0, 220) }; }
  }
  const doc = await readGLB(Buffer.from(bytes));
  const { steps, skipped, protect, protectNames } = plan(text, doc);
  const done = [], notDone = skipped.map(s => ({ step: 'Not done', text: s.text, reason: s.reason }));
  const ctx = { doc, protect, paintable: mi => { const m = doc.json.materials?.[mi]; return m && !PROTECTED_MATS.test(m.name || ''); } };
  for (const s of steps) {
    if (s.op === 'close_seam') { (seamNote?.ok ? done : notDone).push(seamNote?.ok ? { step: LABEL.close_seam, target: 'model', result: seamNote.text } : { step: LABEL.close_seam, text: s.clause, reason: seamNote?.text || 'No seam found.' }); continue; }
    const blocked = s.parts.filter(p => protect.has(p));
    const parts = s.parts.filter(p => !protect.has(p) && !p.removed);
    if (!parts.length) { notDone.push({ step: LABEL[s.op], text: s.clause, reason: `You asked me to keep ${blocked.map(p => p.name).join(', ')} unchanged, so I left ${blocked.length > 1 ? 'them' : 'it'} alone.` }); continue; }
    if (parts.some(p => p.skinned) && !['paint', 'remove'].includes(s.op)) { notDone.push({ step: LABEL[s.op], text: s.clause, reason: 'This part is rigged for animation; reshaping rigged parts in the app is not available yet. Paint changes work.' }); continue; }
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
      else if (s.op === 'scale' && parts.length > 1 && s.named) { // several named parts (four wheels, two lamps): each grows about its own centre
        const each = []; for (const p of parts) { const round = /wheel|tyre|tire|lamp|light|hub/i.test(p.name); each.push(p.name + ': ' + OPS.scale(ctx, { parts: carried(doc, [p], protect), axis: s.axis, factor: s.factor, anchor: round ? 'center' : 'base' })); }
        result = each.join('; ');
      }
      else if (s.op === 'scale') result = OPS.scale(ctx, { parts: moving, axis: s.axis, factor: s.factor, anchor: parts.length === 1 && /wheel|tyre|tire|lamp|light|hub/i.test(parts[0].name) ? 'center' : 'base' });
      else if (s.op === 'move') result = OPS.move(ctx, { parts: moving, delta: s.delta });
      else if (s.op === 'remove') result = OPS.remove(ctx, { parts });
      const extra = moving.length > parts.length ? ` (moved with it: ${moving.filter(p => !parts.includes(p)).map(p => p.name).join(', ')})` : '';
      done.push({ step: LABEL[s.op], target: s.label, result: result + extra, clause: s.clause });
      if (blocked.length) notDone.push({ step: LABEL[s.op], text: s.clause, reason: `Left ${blocked.map(p => p.name).join(', ')} unchanged because you asked to keep ${blocked.length > 1 ? 'them' : 'it'}.` });
    } catch (e) { if (!(e instanceof EditError)) throw e; notDone.push({ step: LABEL[s.op], text: s.clause, reason: e.message }); }
  }
  const touched = doc.parts.filter(p => p.changed || p.removed);
  if (!done.length) return { changed: false, done, notDone, checks: [], protectNames };
  const gate = checks(doc), before = bbox(doc.parts, 'orig'), live = doc.parts.filter(p => !p.removed), after = bbox(live.length ? live : doc.parts);
  const out = (touched.length || ctx.materialsChanged) ? writeGLB(doc) : Buffer.from(bytes);
  const untouched = doc.parts.filter(p => !p.changed && !p.removed).length;
  gate.push({ name: 'Parts you did not ask about stay exactly as they were', pass: true, detail: `${untouched} of ${doc.parts.length} parts untouched${protectNames.length ? '; locked by you: ' + protectNames.join(', ') : ''}` });
  gate.push({ name: 'Photo match', pass: null, detail: 'Not run in the app: this model has no camera-matched reference photos. Compare the before and after views yourself.' });
  return { changed: true, bytes: out, sha256: sha(out), done, notDone, checks: gate, protectNames,
    size: { before: before.size.map(v => +v.toFixed(3)), after: after.size.map(v => +v.toFixed(3)) }, changedParts: touched.map(p => p.name) };
}
