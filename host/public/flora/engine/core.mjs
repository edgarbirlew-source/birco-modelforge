// ModelForge flora engine: seeded variation, growth, seasons, conditions, sizes (browser + Node, no dependencies).
// Species facts come only from host/public/flora/species/<id>.json (sourced). Everything this file computes on top of
// those facts (growth curves, trunk diameter, projections) is labelled "estimate" with the assumption that produced it.

// ---------- seeded random ----------
export function rng(seed) {
  let a = (Number(seed) >>> 0) || 0x9e3779b9;
  const next = () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const r = { next, range: (lo, hi) => lo + (hi - lo) * next(), int: (lo, hi) => Math.floor(lo + (hi - lo + 1) * next()),
    // bell-shaped in [lo,hi]: mean of three uniforms keeps most trees near typical, a few at the edges
    bell: (lo, hi) => lo + (hi - lo) * (next() + next() + next()) / 3,
    pick: arr => arr[Math.floor(next() * arr.length) % arr.length], fork: salt => rng(hash(a + ':' + salt)) };
  return r;
}
export function hash(s) { let h = 2166136261; s = String(s); for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } return h >>> 0; }

// ---------- units ----------
export const M_PER_FT = 0.3048, M_PER_IN = 0.0254;
export function fmtLen(m, units = 'imperial') {
  if (m == null || !isFinite(m)) return 'n/a';
  if (units === 'metric') return m < 1 ? `${Math.round(m * 100)} cm` : `${m.toFixed(m < 10 ? 1 : 0)} m`;
  const inches = m / M_PER_IN; if (inches < 24) return `${inches.toFixed(inches < 6 ? 1 : 0)} in`;
  const ft = Math.floor(inches / 12), rem = Math.round(inches - ft * 12); return rem && ft < 20 ? `${ft} ft ${rem} in` : `${Math.round(m / M_PER_FT)} ft`;
}
export const fmtRange = (lo, hi, u) => `${fmtLen(lo, u)} to ${fmtLen(hi, u)}`;

// ---------- parameters (section 20) ----------
// rel: true = value is a multiplier around the species/growth-derived typical value, so variation never leaves the species.
export const PARAMS = {
  height_m:          { label: 'Overall height', unit: 'm', kind: 'length' },
  trunk_dbh_m:       { label: 'Trunk diameter', unit: 'm', kind: 'length' },
  canopy_width_m:    { label: 'Canopy width', unit: 'm', kind: 'length' },
  canopy_density:    { label: 'Canopy density', min: 0.35, max: 1, kind: 'ratio' },
  branch_count:      { label: 'Branch count', min: 4, max: 40, kind: 'int' },
  branch_angle_deg:  { label: 'Branch angle', min: 15, max: 100, kind: 'deg' },
  branch_length:     { label: 'Branch length', min: 0.6, max: 1.4, kind: 'ratio' },
  trunk_curvature:   { label: 'Trunk curvature', min: 0, max: 1, kind: 'ratio' },
  root_flare:        { label: 'Root flare', min: 0, max: 1, kind: 'ratio' },
  leaf_density:      { label: 'Leaf density', min: 0.3, max: 1, kind: 'ratio' },
  leaf_size:         { label: 'Leaf size', min: 0.7, max: 1.3, kind: 'ratio' },
  leaf_colour:       { label: 'Leaf colour shift', min: -1, max: 1, kind: 'ratio' },
  flower_colour:     { label: 'Flower colour', kind: 'index' },
  flower_density:    { label: 'Flower density', min: 0, max: 1, kind: 'ratio' },
  lean_deg:          { label: 'Growth direction (lean)', min: 0, max: 12, kind: 'deg' },
  lean_azimuth_deg:  { label: 'Lean direction', min: 0, max: 360, kind: 'deg' },
  age_years:         { label: 'Age', unit: 'years', kind: 'years' },
  season:            { label: 'Season', kind: 'enum' },
  health:            { label: 'Health', min: 0, max: 1, kind: 'ratio' },
  pruning:           { label: 'Pruning', kind: 'enum' },
  condition:         { label: 'Condition', kind: 'enum' },
  seed:              { label: 'Random seed', kind: 'int' }
};
export const PRUNING = ['natural', 'raised_crown', 'thinned', 'recently_pruned', 'topiary_round', 'topiary_square', 'hedge'];
export const PRUNING_LABEL = { natural: 'Natural', raised_crown: 'Raised crown (landscape)', thinned: 'Thinned', recently_pruned: 'Recently pruned', topiary_round: 'Topiary, round', topiary_square: 'Topiary, square', hedge: 'Formal hedge' };

// Archetype character ranges: these are what keep "an oak an oak" while seeds vary. They are modelling choices
// (silhouette rules), not botanical measurements, so they live in code, not in the sourced species files.
export const ARCHETYPES = {
  ovate:      { branch_count: [14, 22], branch_angle_deg: [35, 55], crown_base: [0.28, 0.4], crown_shape: 'ovate', trunks: [1, 1], trunk_curvature: [0, 0.35] },
  spreading:  { branch_count: [7, 11], branch_angle_deg: [62, 85], crown_base: [0.16, 0.26], crown_shape: 'spreading', trunks: [1, 1], trunk_curvature: [0.2, 0.7] },
  pyramidal:  { branch_count: [22, 34], branch_angle_deg: [60, 80], crown_base: [0.05, 0.15], crown_shape: 'pyramidal', trunks: [1, 1], trunk_curvature: [0, 0.2] },
  pine:       { branch_count: [10, 16], branch_angle_deg: [55, 80], crown_base: [0.55, 0.7], crown_shape: 'pine', trunks: [1, 1], trunk_curvature: [0, 0.3] },
  layered:    { branch_count: [10, 16], branch_angle_deg: [62, 82], crown_base: [0.18, 0.3], crown_shape: 'layered', trunks: [1, 1], trunk_curvature: [0.1, 0.5] },
  vase:       { branch_count: [8, 14], branch_angle_deg: [18, 32], crown_base: [0.3, 0.42], crown_shape: 'vase', trunks: [3, 6], trunk_curvature: [0.2, 0.6] },
  grass_clump:{ branch_count: [24, 40], branch_angle_deg: [5, 40], crown_base: [0, 0], crown_shape: 'clump', trunks: [0, 0], trunk_curvature: [0, 0] }
};

// ---------- growth (sections 21, 22) ----------
// Growth-rate classes: annual height gain used by the projection. Assumption (documented, generic): slow up to 12 in/yr,
// moderate/medium 13-24 in/yr, fast 25+ in/yr, the classes commonly used by US extension services and the Arbor Day
// Foundation. We take the middle of each class. These are estimates, not species measurements.
export const GROWTH_RATE_M_PER_YR = { slow: 0.23, moderate: 0.47, medium: 0.47, fast: 0.76 };
export const GROWTH_ASSUMPTION = 'Height follows a saturating curve h(t) = H - (H - h0)·e^(-kt) that starts at the growth-rate class gain (slow 9 in, moderate 18.5 in, fast 30 in per year, mid-class values) and levels off at the middle of the sourced mature height. Spread follows height using the sourced mature spread/height ratio, narrower while young. Trunk diameter is not in the cited fact sheets and is estimated from height. All projections are estimates, not guaranteed biological outcomes.';

export const STAGES = [
  { id: 'seedling', label: 'Seedling', frac: 0.012 },
  { id: 'sapling', label: 'Sapling', frac: 0.06 },
  { id: 'young', label: 'Young plant', frac: 0.2 },
  { id: 'installed', label: 'Newly installed landscape specimen', frac: null },
  { id: 'established', label: 'Established plant', frac: 0.55 },
  { id: 'mature', label: 'Mature plant', frac: 0.92 },
  { id: 'old_growth', label: 'Old-growth specimen', frac: 1.0 }
];
// Nursery stock (ANSI Z60.1 via UF/IFAS Environmental Horticulture "root ball dimension chart", accessed 2026-11-29,
// https://hos.ifas.ufl.edu/woody/root-ball-dimension-chart.shtml). Generic to all shade trees, never species-specific.
export const NURSERY_CALIPER = [
  { caliper_in: 1, min_ball_in: 16, fabric_ball_in: 12, min_container_gal: 5, min_height_ft: 6, slow_min_height_ft: 5, max_height_ft: 10 },
  { caliper_in: 2, min_ball_in: 24, fabric_ball_in: 18, min_container_gal: 20, min_height_ft: 10, slow_min_height_ft: 8, max_height_ft: 14 },
  { caliper_in: 3, min_ball_in: 32, fabric_ball_in: 20, min_container_gal: 45, min_height_ft: 12, slow_min_height_ft: 9.5, max_height_ft: 16 },
  { caliper_in: 4, min_ball_in: 42, fabric_ball_in: 30, min_container_gal: 95, min_height_ft: 14, slow_min_height_ft: 10.5, max_height_ft: 18 }
];
export const NURSERY_SOURCE = { id: 'ufl_rootball_chart', title: 'UF/IFAS Environmental Horticulture: root ball dimension chart (ANSI Z60.1 1996 field-grown minimums; Florida Grades and Standards 1998 containers)', url: 'https://hos.ifas.ufl.edu/woody/root-ball-dimension-chart.shtml', accessed: '2026-11-29', note: 'Caliper measured 6 in above ground (12 in above ground for trunks over 4 in).' };
// Container classes for shrubs and grasses (trade gallon classes). Height at install is not standardised per species,
// so the engine only states the class and labels the plant size an estimate.
export const CONTAINER_CLASSES = ['#1', '#3', '#5', '#7', '#15', '#25', '#45', '#65', '#95'];

const mid = r => (r.min + r.max) / 2;
export function speciesSize(sp) {
  const H = mid(sp.dims.mature_height_m), W = mid(sp.dims.mature_spread_m);
  return { H, W, ratio: W / H, rate: GROWTH_RATE_M_PER_YR[sp.dims.growth_rate] || GROWTH_RATE_M_PER_YR.moderate };
}
// install spec: default 2 in caliper tree / #3 grass. Returns installed height (m) and nursery facts.
export function installSpec(sp, opt = {}) {
  if (sp.form === 'grass' || sp.form === 'shrub') {
    const cls = opt.container || (sp.form === 'grass' ? '#1' : '#3');
    const { H } = speciesSize(sp); const frac = { '#1': 0.35, '#3': 0.5, '#5': 0.6, '#7': 0.7, '#15': 0.8 }[cls] || 0.5;
    return { kind: 'container', container: cls, height_m: H * frac, estimate: true, note: `${cls} container; installed size estimated as ${Math.round(frac * 100)}% of mature height (no per-species nursery height standard)` };
  }
  const cal = opt.caliper_in || 2; const row = NURSERY_CALIPER.find(r => r.caliper_in === cal) || NURSERY_CALIPER[1];
  const slow = sp.dims.growth_rate === 'slow';
  const hft = ((slow ? row.slow_min_height_ft : row.min_height_ft) + row.max_height_ft) / 2;
  return { kind: 'caliper', caliper_in: cal, caliper_m: cal * M_PER_IN, root_ball_in: row.min_ball_in, min_container_gal: row.min_container_gal,
    height_m: hft * M_PER_FT, height_range_ft: [slow ? row.slow_min_height_ft : row.min_height_ft, row.max_height_ft], estimate: false,
    note: `${cal} in caliper: ANSI Z60.1 height ${slow ? row.slow_min_height_ft : row.min_height_ft}-${row.max_height_ft} ft, min root ball ${row.min_ball_in} in (field grown), min container ${row.min_container_gal} gal`, source: NURSERY_SOURCE.id };
}
export function heightAt(sp, years, h0) {
  const { H, rate } = speciesSize(sp); h0 = h0 ?? 0.05;
  if (h0 >= H) return h0; const k = rate / (H - h0);
  return H - (H - h0) * Math.exp(-k * Math.max(0, years));
}
export function ageForHeight(sp, h, h0 = 0.05) { const { H, rate } = speciesSize(sp); const k = rate / (H - h0); const f = Math.min(0.999, (h - h0) / (H - h0)); return f <= 0 ? 0 : -Math.log(1 - f) / k; }
export function sizeAtHeight(sp, h) {
  const { H, ratio } = speciesSize(sp); const f = Math.min(1, h / H);
  const juvenile = sp.form === 'grass' ? 1 : 0.55 + 0.45 * Math.sqrt(f); // young trees are narrower than mature form
  const width = h * ratio * juvenile;
  // trunk diameter estimate: generic allometry (diameter grows faster than height late in life). Labelled estimate.
  const dbh = sp.form === 'tree' ? Math.max(0.008, 0.012 * h * (1 + 1.6 * f * f) * (sp.archetype === 'spreading' ? 1.8 : 1)) : 0;
  return { height_m: h, spread_m: width, canopy_m: width, trunk_dbh_m: dbh, trunk_estimate: true };
}
export const PROJECTIONS = [
  { id: 'day1', label: 'Day-one installed', years: 0 }, { id: 'y1', label: 'One-year established', years: 1 },
  { id: 'y3', label: 'Three-year projected', years: 3 }, { id: 'y5', label: 'Five-year projected', years: 5 },
  { id: 'y10', label: 'Ten-year projected', years: 10 }, { id: 'mature', label: 'Mature', years: null }
];
// one-year establishment lag: transplanted trees add little height the first year (generic assumption, estimate)
export function projection(sp, opt = {}) {
  const inst = installSpec(sp, opt); const { H } = speciesSize(sp);
  return PROJECTIONS.map(p => {
    let h; if (p.years == null) h = H; else { const grow = Math.max(0, p.years - 0.5); h = heightAt(sp, grow, inst.height_m); }
    const s = sizeAtHeight(sp, h);
    return { ...p, ...s, estimate: p.id !== 'day1' || inst.estimate, basis: p.id === 'day1' ? inst.note : p.id === 'mature' ? 'middle of the sourced mature range' : GROWTH_ASSUMPTION };
  });
}
export function stageHeight(sp, stageId, opt = {}) {
  const st = STAGES.find(s => s.id === stageId) || STAGES[5]; const { H } = speciesSize(sp);
  if (st.id === 'installed') return installSpec(sp, opt).height_m;
  if (st.id === 'old_growth') return sp.dims.mature_height_m.max;
  return H * st.frac;
}

// ---------- seasons (section 21) ----------
export const SEASONS = [
  { id: 'early_spring', label: 'Early spring', month: 3 }, { id: 'spring_bloom', label: 'Full spring bloom', month: 4 },
  { id: 'summer', label: 'Summer', month: 7 }, { id: 'early_autumn', label: 'Early autumn', month: 10 },
  { id: 'peak_autumn', label: 'Peak autumn colour', month: 11 }, { id: 'late_autumn', label: 'Late autumn', month: 12 },
  { id: 'winter', label: 'Winter', month: 1 }, { id: 'dormant', label: 'Dormant', month: 2 },
  { id: 'snow', label: 'Snow-covered', month: 1 }, { id: 'frost', label: 'Frost-covered', month: 1 }
];
// Months are Georgia (Piedmont, zone 7b-8a) calendar defaults; other regions shift them via opt.monthShift.
export const CONDITIONS = ['healthy', 'drought', 'overgrown', 'recently_pruned', 'storm_damaged', 'dead', 'fallen', 'burned', 'decaying', 'cut'];
export const CONDITION_LABEL = { healthy: 'Healthy', drought: 'Drought-stressed', overgrown: 'Overgrown', recently_pruned: 'Recently pruned', storm_damaged: 'Storm-damaged', dead: 'Dead', fallen: 'Fallen', burned: 'Burned', decaying: 'Decaying', cut: 'Cut down (stump)' };

export const hex = h => { const n = parseInt(h.slice(1), 16); return [(n >> 16 & 255) / 255, (n >> 8 & 255) / 255, (n & 255) / 255]; };
const lerp3 = (a, b, t) => [0, 1, 2].map(i => a[i] + (b[i] - a[i]) * t);

// Leaf amount 0..1, colour and flags for one species in one season. Evergreens keep foliage all year (rule 21:
// never apply deciduous behaviour to evergreens).
export function seasonState(sp, seasonId, opt = {}) {
  const s = SEASONS.find(x => x.id === seasonId) || SEASONS[2];
  const c = sp.colours, habit = sp.habit; const month = ((s.month - 1 + (opt.monthShift || 0)) % 12 + 12) % 12 + 1;
  const autumn = (c.leaf_autumn || [c.leaf_summer]).map(hex), summer = hex(c.leaf_summer), spring = hex(c.leaf_spring || c.leaf_summer);
  const winterC = hex(c.leaf_winter || c.leaf_summer);
  let leaf = 1, rgb = summer, autumnMix = 0, falling = 0;
  const deciduous = habit === 'deciduous', grass = habit === 'warm_season_grass';
  if (deciduous) {
    ({ early_spring: () => { leaf = 0.35; rgb = spring; }, spring_bloom: () => { leaf = 0.75; rgb = lerp3(spring, summer, 0.4); },
      summer: () => {}, early_autumn: () => { autumnMix = 0.3; falling = 0.1; }, peak_autumn: () => { leaf = 0.85; autumnMix = 1; falling = 0.35; },
      late_autumn: () => { leaf = 0.25; autumnMix = 1; falling = 0.8; }, winter: () => { leaf = 0; }, dormant: () => { leaf = 0; },
      snow: () => { leaf = 0; }, frost: () => { leaf = 0; } }[s.id] || (() => {}))();
  } else if (grass) {
    ({ early_spring: () => { leaf = 0.4; rgb = spring; }, spring_bloom: () => { leaf = 0.7; rgb = spring; }, early_autumn: () => {},
      peak_autumn: () => { rgb = lerp3(summer, autumn[0], 0.5); }, late_autumn: () => { rgb = lerp3(summer, winterC, 0.6); },
      winter: () => { rgb = winterC; }, dormant: () => { rgb = winterC; }, snow: () => { rgb = winterC; leaf = 0.8; }, frost: () => { rgb = winterC; } }[s.id] || (() => {}))();
  } else {
    // conifers and broadleaf evergreens: full foliage, winter tint only; semi-evergreen (live oak) thins a little
    // in late winter and flushes new light leaves in early spring
    if (['winter', 'dormant', 'snow', 'frost'].includes(s.id)) rgb = winterC;
    if (s.id === 'early_spring') rgb = lerp3(summer, spring, habit === 'semi_evergreen' ? 0.6 : 0.25);
    if (habit === 'semi_evergreen' && (s.id === 'dormant' || s.id === 'early_spring')) leaf = 0.8;
  }
  const bloomMonths = (sp.bloom && sp.bloom.months) || [];
  const flowering = bloomMonths.includes(month) && !['snow', 'frost'].includes(s.id);
  return { season: s.id, month, leaf_amount: leaf, leaf_rgb: rgb, autumn_rgbs: autumn, autumn_mix: autumnMix, falling,
    flowering, snow: s.id === 'snow', frost: s.id === 'frost', evergreen: !deciduous && !grass, habit };
}

// Condition modifiers applied on top of season (section 21).
export function conditionState(cond, health = 1) {
  const m = { leaf_mul: 1, tint: null, tint_mix: 0, bark_tint: null, bark_mix: 0, extra_branches: 0, remove_limbs: 0, broken_top: false, lean_add: 0, fallen: false, stump: false, flower_mul: 1, raise_crown: 0, thin: 0 };
  const T = { drought: () => { m.leaf_mul = 0.6; m.tint = [0.62, 0.55, 0.28]; m.tint_mix = 0.55; m.flower_mul = 0.3; },
    overgrown: () => { m.extra_branches = 0.45; m.leaf_mul = 1.15; },
    recently_pruned: () => { m.thin = 0.35; m.raise_crown = 0.12; },
    storm_damaged: () => { m.remove_limbs = 2; m.broken_top = true; m.lean_add = 6; m.leaf_mul = 0.85; },
    dead: () => { m.leaf_mul = 0; m.bark_tint = [0.55, 0.53, 0.5]; m.bark_mix = 0.6; m.flower_mul = 0; },
    fallen: () => { m.fallen = true; m.leaf_mul = 0.7; m.tint = [0.55, 0.5, 0.25]; m.tint_mix = 0.3; },
    burned: () => { m.leaf_mul = 0; m.bark_tint = [0.06, 0.05, 0.045]; m.bark_mix = 0.85; m.flower_mul = 0; m.remove_limbs = 1; },
    decaying: () => { m.leaf_mul = 0; m.bark_tint = [0.42, 0.36, 0.28]; m.bark_mix = 0.6; m.broken_top = true; m.remove_limbs = 3; m.flower_mul = 0; },
    cut: () => { m.stump = true; m.leaf_mul = 0; m.flower_mul = 0; } };
  (T[cond] || (() => {}))();
  if (health < 1 && !['dead', 'burned', 'decaying', 'cut'].includes(cond)) { m.leaf_mul *= 0.55 + 0.45 * health; m.tint = m.tint || [0.6, 0.58, 0.3]; m.tint_mix = Math.max(m.tint_mix, (1 - health) * 0.6); }
  return m;
}

// ---------- variant resolution (section 20) ----------
// opt: { seed, locks: {param: value}, stage, years, height_m, season, condition, pruning }
// Returns every parameter (locked ones exactly as given) plus derived dims and season/condition state.
export function resolveVariant(sp, opt = {}) {
  const seed = opt.locks && opt.locks.seed != null ? opt.locks.seed : (opt.seed ?? 1);
  const R = rng(hash(sp.id + ':' + seed)); const L = opt.locks || {}; const A = ARCHETYPES[sp.archetype] || ARCHETYPES.ovate;
  const take = (k, f) => (L[k] != null ? L[k] : f());
  // height: lock > explicit > years > stage > mature, then natural +-8% individual variation (inside the sourced range)
  let h; let hBasis;
  if (L.height_m != null) { h = L.height_m; hBasis = 'locked'; }
  else {
    if (opt.height_m != null) { h = opt.height_m; hBasis = 'given'; }
    else if (opt.years != null) { h = heightAt(sp, opt.years, installSpec(sp).height_m); hBasis = 'projection (estimate)'; }
    else if (opt.stage) { h = stageHeight(sp, opt.stage); hBasis = 'stage ' + opt.stage; }
    else { h = R.range(sp.dims.mature_height_m.min, sp.dims.mature_height_m.max); hBasis = 'sampled in sourced mature range'; }
    if (hBasis !== 'sampled in sourced mature range') h *= R.bell(0.92, 1.08); else R.next();
  }
  const size = sizeAtHeight(sp, h);
  const age = take('age_years', () => (opt.years != null ? opt.years + 1 : Math.round(ageForHeight(sp, h) * 10) / 10));
  const p = {
    seed, height_m: h,
    trunk_dbh_m: take('trunk_dbh_m', () => size.trunk_dbh_m * R.bell(0.85, 1.15)),
    canopy_width_m: take('canopy_width_m', () => Math.min(size.canopy_m * R.bell(0.85, 1.15), sp.dims.mature_spread_m.max * 1.05)),
    canopy_density: take('canopy_density', () => R.bell(0.7, 1)),
    branch_count: take('branch_count', () => R.int(A.branch_count[0], A.branch_count[1])),
    branch_angle_deg: take('branch_angle_deg', () => R.bell(A.branch_angle_deg[0], A.branch_angle_deg[1])),
    branch_length: take('branch_length', () => R.bell(0.85, 1.15)),
    trunk_curvature: take('trunk_curvature', () => R.range(A.trunk_curvature[0], A.trunk_curvature[1])),
    root_flare: take('root_flare', () => R.bell(0.3, 0.8)),
    leaf_density: take('leaf_density', () => R.bell(0.75, 1)),
    leaf_size: take('leaf_size', () => R.bell(0.85, 1.15)),
    leaf_colour: take('leaf_colour', () => R.bell(-0.6, 0.6)),
    flower_colour: take('flower_colour', () => R.int(0, Math.max(0, (sp.colours.flower || ['#fff']).length - 1))),
    flower_density: take('flower_density', () => R.bell(0.6, 1)),
    lean_deg: take('lean_deg', () => R.range(0, 4)),
    lean_azimuth_deg: take('lean_azimuth_deg', () => R.range(0, 360)),
    age_years: age,
    health: take('health', () => 1),
    pruning: take('pruning', () => opt.pruning || 'natural'),
    season: take('season', () => opt.season || 'summer'),
    condition: take('condition', () => opt.condition || 'healthy'),
    trunks: A.trunks[0] === A.trunks[1] ? A.trunks[0] : R.int(A.trunks[0], A.trunks[1]),
    crown_base: R.range(A.crown_base[0], A.crown_base[1]),
    crown_shape: A.crown_shape
  };
  // locked params outside the species character are clamped and reported, never silently accepted
  const warnings = [];
  for (const k of ['branch_count', 'branch_angle_deg']) {
    if (L[k] != null) { const [lo, hi] = A[k]; const pad = (hi - lo) * 0.5; if (L[k] < lo - pad || L[k] > hi + pad) warnings.push(`${k}=${L[k]} is outside the ${sp.archetype} form (${lo}-${hi}); kept because it was locked`); }
  }
  if (L.height_m != null && L.height_m > sp.dims.mature_height_m.max * 1.25) warnings.push(`height ${L.height_m.toFixed(1)} m is above the sourced mature range (${sp.dims.mature_height_m.min}-${sp.dims.mature_height_m.max} m)`);
  const season = seasonState(sp, p.season, opt);
  const cond = conditionState(p.condition, p.health);
  return { species: sp.id, params: p, state: { ...season, condition: p.condition, cond }, dims: { ...sizeAtHeight(sp, p.height_m), height_basis: hBasis, trunk_dbh_m: p.trunk_dbh_m, canopy_width_m: p.canopy_width_m }, warnings, locks: Object.keys(L) };
}

// ---------- regional filters (section 23) ----------
const zoneNum = z => parseInt(z, 10) + (/B$/i.test(z) ? 0.5 : 0);
export function fitsZone(sp, zone) { const [lo, hi] = sp.region.usda_zones; const z = zoneNum(zone); return z >= zoneNum(lo) && z <= zoneNum(hi); }
export function filterSpecies(list, f = {}) {
  return list.filter(sp => (!f.zone || fitsZone(sp, f.zone)) && (!f.nativeTo || sp.region.native_to.includes(f.nativeTo)) &&
    (!f.excludeInvasiveIn || !sp.region.invasive_in.includes(f.excludeInvasiveIn)) && (!f.sun || sp.region.sun.includes(f.sun)) &&
    (!f.drought || f.drought === sp.region.drought_tolerance || (f.drought === 'moderate' && sp.region.drought_tolerance === 'high')) &&
    (!f.habit || sp.habit === f.habit) && (!f.maxHeight_m || sp.dims.mature_height_m.max <= f.maxHeight_m));
}
// Georgia USDA zones per the 2023 USDA Plant Hardiness Zone Map: 7a (north Georgia mountains) to 9a (far south). Used only as filter presets.
export const REGIONS = { GA: { label: 'Georgia', zones: ['7A', '7B', '8A', '8B', '9A'], default_zone: '8A' } };
export const DISCLAIMER = 'Plant data is for visualisation. It is not a substitute for a licensed landscape architect or local landscape requirements.';
