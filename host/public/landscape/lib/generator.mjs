// ModelForge procedural landscape generator: params -> an editable assembly (assembly.mjs).
// Same params + same seed -> the same assembly, item for item (tests/landscape.test.mjs checks this).
//
// params (work order sections 25 and 26):
//   template        one of TEMPLATES (residential front yard, parking island, cypress swamp ...)
//   site            { width_m, depth_m }   plan size of the site
//   slope           { percent, direction_deg }   grade and downhill direction (0 = toward the street, -Z)
//   region          regions.json id (Georgia first: ga_piedmont, ga_coastal, ga_mountains)
//   zone            USDA hardiness zone override (default: the colder zone of the region)
//   density         0.1 .. 2   multiplies how many plants and pieces a template places
//   spacing         0.5 .. 2   multiplies plant-to-plant spacing (1 = mature spread, the nursery rule)
//   species         [species ids]   only use these where they fit the role (empty = the region's palette)
//   age             0 .. 1   0 = newly planted nursery stock, 1 = mature size
//   season          spring | summer | autumn | winter   (stored; the viewer shows blooms, autumn colour, bare winter trees)
//   seed            integer
import { SCHEMA, rng, groundY, newUid } from './assembly.mjs';

export const DEFAULTS = { template: 'residential_front_yard', site: { width_m: 30, depth_m: 22 }, slope: { percent: 0, direction_deg: 0 },
  region: 'ga_piedmont', zone: null, density: 1, spacing: 1, species: [], age: 0.75, season: 'summer', seed: 1 };

// ------------------------------------------------------------------ geometry helpers
export const rect = (x0, z0, x1, z1) => [[x0, z0], [x1, z0], [x1, z1], [x0, z1]];
export const ellipse = (cx, cz, rx, rz, n = 28, wobble = 0, r = null) =>
  Array.from({ length: n }, (_, k) => { const a = 2 * Math.PI * k / n, w = 1 + (r ? (r() - .5) * 2 * wobble : 0); return [cx + rx * w * Math.cos(a), cz + rz * w * Math.sin(a)]; });
export function inPoly(x, z, poly) {
  let c = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, zi] = poly[i], [xj, zj] = poly[j];
    if ((zi > z) !== (zj > z) && x < (xj - xi) * (z - zi) / (zj - zi) + xi) c = !c;
  }
  return c;
}
const bbox = poly => poly.reduce((b, [x, z]) => [Math.min(b[0], x), Math.min(b[1], z), Math.max(b[2], x), Math.max(b[3], z)], [Infinity, Infinity, -Infinity, -Infinity]);
export function polyArea(poly) { let a = 0; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) a += (poly[j][0] + poly[i][0]) * (poly[j][1] - poly[i][1]); return Math.abs(a / 2); }

// ------------------------------------------------------------------ generation context
class Ctx {
  constructor(cat, p) {
    this.cat = cat; this.p = p; this.r = rng(p.seed); this.W = p.site.width_m; this.D = p.site.depth_m;
    const reg = cat.regions.find(x => x.id === p.region) || cat.regions[0];
    this.region = reg; this.zone = p.zone || reg.zones[0];
    this.items = []; this.ground = []; this.occ = []; this.notes = [];
  }
  get w() { return this.W / 2; }
  get d() { return this.D / 2; }
  n(k) { return Math.max(0, Math.round(k * this.p.density)); }
  zoneAdd(kind, poly, id) { this.ground.push({ id: id || `${kind}${this.ground.length}`, kind, poly }); return poly; }
  inside(x, z, m = 0) { return Math.abs(x) <= this.w - m && Math.abs(z) <= this.d - m; }
  free(x, z, rad) { return this.occ.every(o => Math.hypot(o[0] - x, o[1] - z) >= (o[2] + rad) * 0.92); }
  claim(x, z, rad) { this.occ.push([x, z, rad]); }
  item(asset, x, z, o = {}) {
    const a = this.cat.get(asset); if (!a) throw new Error(`generator: unknown asset ${asset}`);
    const it = { uid: newUidStable(this), asset, kind: a.kind, pos: [x, groundY({ slope: this.p.slope }, x, z), z], rot: o.rot ?? 0, scale: o.scale ?? 1, role: o.role || '', locked: false };
    if (a.kind === 'plant') it.height_m = o.height_m ?? this.height(a);
    if (o.claim !== false) this.claim(x, z, o.rad ?? this.radius(it, a));
    this.items.push(it); return it;
  }
  radius(it, a) {
    if (a.kind === 'plant') { const h = (a.height_m[0] + a.height_m[1]) / 2, sp = (a.spread_m[0] + a.spread_m[1]) / 2; return sp / 2 * Math.min(1.1, it.height_m / h) * this.p.spacing; }
    if (a.dims_m) return Math.max(a.dims_m.w, a.dims_m.d) / 2 * (it.scale || 1);
    return (a.nominal_h || 1) * 0.6;
  }
  // plant height from the species' mature range and the age slider (nursery stock -> mature)
  height(a) {
    const mature = a.height_m[0] + (a.height_m[1] - a.height_m[0]) * this.r();
    const tree = /tree|conifer|palm/.test(a.group);
    const nursery = tree ? Math.min(mature * 0.5, a.group === 'palm' ? 2.5 : 2.4) : Math.min(mature * 0.5, a.group === 'shrub' ? 0.45 : 0.25);
    const t = Math.pow(Math.min(1, Math.max(0, this.p.age)), 1.15);
    return +(nursery + (mature - nursery) * t).toFixed(2);
  }
  // species for a role: region + zone palette, narrowed to the user's species list when it has a fit
  species(filter, fallbackAnyRegion = true) {
    const base = { ...filter, zone: this.zone };
    let c = this.cat.plants({ ...base, region: this.region.id });
    if (this.p.species && this.p.species.length) {
      const own = c.filter(a => this.p.species.includes(a.species));
      const ownAny = this.cat.plants({ ...filter, ids: this.p.species });
      if (own.length) c = own; else if (ownAny.length) c = ownAny;
    }
    if (!c.length && fallbackAnyRegion) {
      c = this.cat.plants(filter);
      if (c.length) this.notes.push(`No ${JSON.stringify(filter)} plant listed for ${this.region.name} zone ${this.zone}; used one from another region.`);
    }
    return c;
  }
  pickSpecies(filter, k = 1) {
    const c = this.species(filter); if (!c.length) return [];
    const out = [], pool = [...c];
    while (out.length < k && pool.length) out.push(pool.splice(Math.floor(this.r() * pool.length), 1)[0]);
    return out;
  }
  plant(filterOrAsset, x, z, o = {}) {
    let a = typeof filterOrAsset === 'string' ? this.cat.get(filterOrAsset) : this.pickSpecies(filterOrAsset)[0];
    if (!a) return null;
    return this.item(a.id, x, z, { rot: this.r() * 360, ...o });
  }
  // dart-throwing scatter inside a polygon, keeping plants at their spread apart
  scatter(poly, count, filterOrSpecies, o = {}) {
    const [x0, z0, x1, z1] = bbox(poly), placed = [];
    const list = Array.isArray(filterOrSpecies) ? filterOrSpecies : null;
    for (let tries = 0; placed.length < count && tries < count * 40; tries++) {
      const x = x0 + (x1 - x0) * this.r(), z = z0 + (z1 - z0) * this.r();
      if (!inPoly(x, z, poly) || !this.inside(x, z, o.margin ?? 0.3)) continue;
      const a = list ? list[Math.floor(this.r() * list.length)] : this.pickSpecies(filterOrSpecies)[0];
      if (!a) break;
      const h = this.height(a), sp = (a.spread_m[0] + a.spread_m[1]) / 2 * Math.min(1.1, h / ((a.height_m[0] + a.height_m[1]) / 2));
      const rad = sp / 2 * this.p.spacing * (o.tight ?? 1);
      if (!this.free(x, z, rad)) continue;
      placed.push(this.item(a.id, x, z, { height_m: h, rot: this.r() * 360, role: o.role || 'scatter', rad }));
    }
    return placed;
  }
  // a row of the same plant or piece from a to b at a spacing (metres)
  row(asset, a, b, spacing, o = {}) {
    const L = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(1, Math.floor(L / spacing + 1e-6)), out = [];
    const rot = -Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI;
    for (let i = 0; i <= n; i++) {
      if (o.bays && i === n) break;
      const t = o.bays ? (i + 0.5) / n : (n ? i / n : 0.5);
      const x = a[0] + (b[0] - a[0]) * t, z = a[1] + (b[1] - a[1]) * t;
      if (!this.inside(x, z, 0)) continue;
      const it = this.cat.get(asset).kind === 'plant' ? this.item(asset, x, z, { rot: this.r() * 360, role: o.role, claim: o.claim })
        : this.item(asset, x, z, { rot: rot + (o.rotOff || 0), role: o.role, claim: o.claim ?? false, scale: o.bays ? (L / n) / this.cat.get(asset).dims_m.w : 1 });
      out.push(it);
    }
    return out;
  }
  // fence or wall bays along a line: bays end to end, each bay scaled to fit exactly
  run(asset, a, b, o = {}) {
    const bay = this.cat.get(asset).dims_m.w, L = Math.hypot(b[0] - a[0], b[1] - a[1]); const n = Math.max(1, Math.round(L / bay));
    const rot = -Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI, out = [];
    for (let i = 0; i < n; i++) {
      const t = (i + 0.5) / n, x = a[0] + (b[0] - a[0]) * t, z = a[1] + (b[1] - a[1]) * t;
      out.push(this.item(asset, x, z, { rot: rot + (o.rotOff || 0), role: o.role || 'run', claim: false, scale: +(L / n / bay).toFixed(3) }));
    }
    return out;
  }
  pathStones(a, b, step = 0.61) {
    const L = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(1, Math.floor(L / step));
    for (let i = 0; i <= n; i++) { const t = i / n; this.item('lsc_hardscape#stepping_stone', a[0] + (b[0] - a[0]) * t + (this.r() - .5) * .08, a[1] + (b[1] - a[1]) * t, { rot: this.r() * 360, role: 'path', rad: 0.25 }); }
  }
  pave(poly, asset = 'lsc_hardscape#paver_running_bond') {
    // paving zone plus a 4 ft patch piece per 4 ft square so the paving is real geometry that can be swapped (brick / concrete / slab)
    this.zoneAdd('paving', poly);
    const [x0, z0, x1, z1] = bbox(poly), s = 1.2192;
    for (let x = x0 + s / 2; x < x1; x += s) for (let z = z0 + s / 2; z < z1; z += s)
      if (inPoly(x, z, poly)) this.item(asset, x, z, { role: 'paving', claim: false, scale: 1.0 });
    this.claimPoly(poly);
  }
  claimPoly(poly) { const [x0, z0, x1, z1] = bbox(poly); for (let x = x0 + .5; x < x1; x += 1) for (let z = z0 + .5; z < z1; z += 1) if (inPoly(x, z, poly)) this.claim(x, z, .5); }
}
function newUidStable(ctx) { ctx._uid = (ctx._uid || 0) + 1; return `g${ctx.p.seed}-${ctx._uid}`; }

const TREE = ['deciduous_tree'], SHADE = { groups: ['deciduous_tree'], forms: ['broad', 'upright', 'spreading'] };
const ORN = { groups: ['flowering_tree'] }, SHRUB_ROUND = { groups: ['shrub'], forms: ['round'] }, SHRUB_FLOWER = { groups: ['shrub'], forms: ['flowering'] };
const PEREN = { groups: ['perennial'] }, ORN_GRASS = { groups: ['grass'], forms: ['ornamental_grass'] }, GCOV = { groups: ['groundcover'] };

// ------------------------------------------------------------------ templates
// each: (ctx) => void. registry = Landscape Library registry id (library/landscape/registry.json) where one exists.
export const TEMPLATES = {
  residential_front_yard: { name: 'Residential front yard', group: 'Residential', registry: null, site: [30, 22], fn(c) {
    const { w, d } = c, houseZ = d - 7;
    c.zoneAdd('building', rect(-w + 4, houseZ, w - 4, d), 'house');                  // house footprint: not part of this library
    c.zoneAdd('lawn', rect(-w, -d, w, houseZ - 2.4));
    c.zoneAdd('road', rect(-w, -d, w, -d + 1.5), 'street_edge');
    c.pave(rect(-0.6, -d + 1.5, 0.6, houseZ - 2.4), 'lsc_hardscape#paver_square_slab');   // walk to the door
    c.pave(rect(w - 7, -d + 1.5, w - 3.6, houseZ), 'lsc_hardscape#paver_square_slab');    // driveway
    foundationBed(c, -w + 4, w - 7.6, houseZ - 2.4, houseZ);
    c.plant(SHADE, -w * 0.5, -d * 0.25, { role: 'shade tree' });
    if (c.p.density >= 0.6) c.plant(ORN, w * 0.25, -d * 0.35, { role: 'specimen' });
    c.row('lsc_hardscape#path_light', [-1.1, -d + 2.5], [-1.1, houseZ - 3], 3, { role: 'path lights' });
    c.row('lsc_hardscape#path_light', [1.1, -d + 2.5], [1.1, houseZ - 3], 3, { role: 'path lights' });
    c.item('lsc_hardscape#lamp_post', -1.6, -d + 2.2, { role: 'lamp post' });
    lawnHeads(c, rect(-w + 0.5, -d + 2, w - 8, houseZ - 2.6));
  } },
  residential_backyard: { name: 'Residential backyard', group: 'Residential', registry: null, site: [30, 24], fn(c) {
    const { w, d } = c;
    c.zoneAdd('building', rect(-w + 4, -d, w - 4, -d + 5), 'house');
    c.zoneAdd('lawn', rect(-w, -d + 5, w, d));
    c.pave(rect(-5, -d + 5, 5, -d + 9.3), 'lsc_hardscape#paver_brick_herringbone');
    c.item('lsc_hardscape#pergola_10x10', -2.6, -d + 7.2, { role: 'pergola', claim: false });
    c.item('lsc_hardscape#picnic_table', 2.4, -d + 7.2, { role: 'table', claim: false });
    c.run('lsc_hardscape#fence_privacy_6ft', [-w, -d + 5], [-w, d]); c.run('lsc_hardscape#fence_privacy_6ft', [-w, d], [w, d]); c.run('lsc_hardscape#fence_privacy_6ft', [w, d], [w, -d + 5]);
    for (let k = 0; k < Math.max(1, c.n(2)); k++) c.item('lsc_hardscape#raised_bed_4x8', w - 3, d - 3 - k * 2.4, { rot: 90, role: 'vegetable bed' });
    c.scatter(rect(-w + 1, d - 4, w - 6, d - 1), c.n(5), { groups: ['flowering_tree', 'conifer'], forms: ['small_round', 'pyramid', 'column', 'vase'] }, { role: 'screen planting' });
    c.plant(SHADE, -w * 0.45, d * 0.25, { role: 'shade tree' });
    c.pathStones([5.4, -d + 8], [w - 4, d - 6]);
    lawnHeads(c, rect(-w + 1, -d + 10, w - 5, d - 5));
  } },
  estate_grounds: { name: 'Estate grounds', group: 'Residential', registry: null, site: [80, 70], fn(c) {
    const { w, d } = c;
    c.zoneAdd('lawn', rect(-w, -d, w, d));
    c.zoneAdd('gravel', rect(-3, -d, 3, d - 18), 'drive');
    c.zoneAdd('building', rect(-14, d - 16, 14, d - 2), 'house');
    const oak = c.species({ groups: ['deciduous_tree'], forms: ['broad'] })[0];
    if (oak) for (const sx of [-1, 1]) c.row(oak.id, [sx * 7, -d + 4], [sx * 7, d - 22], 12 / Math.max(0.4, c.p.density), { role: 'allee' });
    c.zoneAdd('lawn', ellipse(0, d - 24, 7, 4), 'circle');
    c.item('lsc_hardscape#fountain_tiered', 0, d - 24, { role: 'fountain' });
    const box = c.cat.get('plant:boxwood') ? 'plant:boxwood' : c.pickSpecies(SHRUB_ROUND)[0]?.id;
    if (box) { c.row(box, [-14, d - 17.5], [-4, d - 17.5], 0.9, { role: 'formal hedge', claim: false }); c.row(box, [4, d - 17.5], [14, d - 17.5], 0.9, { role: 'formal hedge', claim: false }); }
    c.item('lsc_hardscape#gazebo_octagon_12', -w + 14, d - 22, { role: 'gazebo' });
    c.item('lsc_hardscape#bench_park', -w + 14, d - 28, { rot: 180, role: 'bench' });
    c.scatter(rect(-w + 2, -d + 2, -10, d - 30), c.n(16), { groups: ['deciduous_tree', 'conifer', 'flowering_tree'] }, { role: 'park trees' });
    c.scatter(rect(10, -d + 2, w - 2, d - 20), c.n(16), { groups: ['deciduous_tree', 'conifer', 'flowering_tree'] }, { role: 'park trees' });
    c.run('lsc_hardscape#stone_wall_dry', [-w, -d], [-4, -d]); c.run('lsc_hardscape#stone_wall_dry', [4, -d], [w, -d]);
    c.item('lsc_hardscape#lamp_post', -4, -d + 1, { role: 'gate light' }); c.item('lsc_hardscape#lamp_post', 4, -d + 1, { role: 'gate light' });
  } },
  commercial_entrance: { name: 'Commercial entrance', group: 'Commercial', registry: null, site: [40, 18], fn(c) {
    const { w, d } = c;
    c.zoneAdd('building', rect(-w + 3, d - 4, w - 3, d), 'building');
    c.zoneAdd('road', rect(-w, -d, w, -d + 4), 'drive lane');
    c.pave(rect(-w + 3, d - 10, w - 3, d - 4), 'lsc_hardscape#paver_square_slab');
    for (const sx of [-1, 1]) {
      c.zoneAdd('mulch', rect(sx > 0 ? 6 : -w + 3, -d + 5, sx > 0 ? w - 3 : -6, d - 11));
      const tree = c.pickSpecies({ groups: ['flowering_tree'], forms: ['vase', 'small_round'] })[0];
      if (tree) c.row(tree.id, [sx * 9, -d + 7.5], [sx * (w - 5), -d + 7.5], 7, { role: 'accent trees' });
      c.scatter(rect(sx > 0 ? 6.5 : -w + 3.5, -d + 9.5, sx > 0 ? w - 3.5 : -6.5, d - 11.5), c.n(12), { groups: ['shrub'] }, { role: 'mass planting', tight: 0.8 });
      const edge = c.pickSpecies({ groups: ['groundcover'], forms: ['tuft'] })[0];
      if (edge) c.row(edge.id, [sx > 0 ? 6.5 : -w + 3.5, -d + 5.4], [sx > 0 ? w - 3.5 : -6.5, -d + 5.4], 0.45, { role: 'border', claim: false });
    }
    for (const x of [-4, -2, 2, 4]) c.item('lsc_hardscape#bollard_light', x, d - 10.4, { role: 'bollards' });
    for (const x of [-w + 6, w - 6]) c.item('lsc_hardscape#planter_square', x, d - 7, { role: 'planter' });
    c.item('lsc_hardscape#bench_backless', -w + 12, d - 6, { role: 'bench' }); c.item('lsc_hardscape#bench_backless', w - 12, d - 6, { role: 'bench' });
  } },
  parking_island: { name: 'Commercial parking island planting', group: 'Commercial', registry: 'ls-asmb-commercial-parking-island-planting', site: [5.5, 18], fn(c) {
    const { w, d } = c;
    c.zoneAdd('road', rect(-w, -d, w, d), 'asphalt'); c.zoneAdd('mulch', rect(-w + 0.4, -d + 0.6, w - 0.4, d - 0.6), 'island');
    c.run('lsc_hardscape#retaining_wall_block', [-w + 0.2, -d + 0.3], [-w + 0.2, d - 0.3]);
    const tree = c.pickSpecies({ groups: ['deciduous_tree'], forms: ['upright', 'vase'] })[0] || c.pickSpecies(ORN)[0];
    if (tree) c.row(tree.id, [0, -d + 4], [0, d - 4], 9, { role: 'island trees' });
    c.scatter(rect(-w + 0.8, -d + 1, w - 0.8, d - 1), c.n(10), { groups: ['shrub', 'grass'], forms: ['round', 'ornamental_grass'] }, { role: 'low planting', tight: 0.7 });
    c.item('lsc_hardscape#street_light', 0, 0, { role: 'pole light', claim: false });
  } },
  street_trees: { name: 'Street trees and verge', group: 'Commercial', registry: null, site: [60, 10], fn(c) {
    const { w, d } = c;
    c.zoneAdd('road', rect(-w, -d, w, -d + 4), 'road'); c.zoneAdd('lawn', rect(-w, -d + 4, w, -d + 6.2), 'verge');
    c.zoneAdd('paving', rect(-w, -d + 6.2, w, -d + 7.8), 'sidewalk');
    const tree = c.pickSpecies({ groups: ['deciduous_tree'], forms: ['upright', 'vase', 'broad'] })[0];
    if (tree) c.row(tree.id, [-w + 4, -d + 5.1], [w - 4, -d + 5.1], 9 / Math.max(0.4, c.p.density) * c.p.spacing, { role: 'street trees' });
    c.row('lsc_hardscape#street_light', [-w + 8.5, -d + 4.4], [w - 8.5, -d + 4.4], 36, { role: 'street lights', rotOff: 180 });
    c.row('lsc_hardscape#bench_park', [-w + 15, -d + 8.4], [w - 15, -d + 8.4], 30, { role: 'benches', rotOff: 180 });
  } },
  residential_foundation_planting: { name: 'Residential foundation planting', group: 'Planting beds', registry: 'ls-asmb-residential-foundation-planting', site: [16, 6], fn(c) {
    c.zoneAdd('building', rect(-c.w, c.d - 1.2, c.w, c.d), 'house'); foundationBed(c, -c.w + 0.3, c.w - 0.3, -c.d + 1, c.d - 1.2); c.zoneAdd('lawn', rect(-c.w, -c.d, c.w, -c.d + 1));
  } },
  privacy_screen_row: { name: 'Privacy screen row', group: 'Planting beds', registry: 'ls-asmb-privacy-screen-row', site: [30, 6], fn(c) {
    c.zoneAdd('lawn', rect(-c.w, -c.d, c.w, c.d)); c.zoneAdd('pine_straw', rect(-c.w + 0.5, -1.5, c.w - 0.5, 1.5));
    const s = c.species({ groups: ['conifer', 'shrub'] }).filter(a => a.screen)[0] || c.pickSpecies({ groups: ['conifer'], forms: ['column', 'pyramid'] })[0];
    if (s) { const sp = (s.spread_m[0] + s.spread_m[1]) / 2 * 0.6 * c.p.spacing; for (const [i, z] of [[0, -0.6], [1, 0.6]]) c.row(s.id, [-c.w + 1 + i * sp / 2, z], [c.w - 1, z], sp, { role: 'staggered screen', claim: false }); }
  } },
  formal_hedge_garden: { name: 'Formal hedge garden', group: 'Gardens', registry: 'ls-asmb-formal-hedge-garden', site: [20, 20], fn(c) {
    const { w, d } = c; c.zoneAdd('gravel', rect(-w, -d, w, d));
    const box = c.cat.get('plant:boxwood') ? 'plant:boxwood' : c.pickSpecies(SHRUB_ROUND)[0]?.id;
    for (const [sx, sz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
      const x0 = sx * 1.2, x1 = sx * (w - 1.2), z0 = sz * 1.2, z1 = sz * (d - 1.2);
      c.zoneAdd('lawn', rect(Math.min(x0, x1), Math.min(z0, z1), Math.max(x0, x1), Math.max(z0, z1)));
      if (box) for (const [a, b] of [[[x0, z0], [x1, z0]], [[x1, z0], [x1, z1]], [[x1, z1], [x0, z1]], [[x0, z1], [x0, z0]]]) c.row(box, a, b, 0.75, { role: 'parterre hedge', claim: false });
      c.plant({ groups: ['flowering_tree'], forms: ['small_round', 'vase'] }, sx * w / 2, sz * d / 2, { role: 'centre tree' });
    }
    c.item('lsc_hardscape#fountain_tiered', 0, 0, { role: 'fountain' });
    for (const [x, z, r] of [[0, -d + 0.6, 0], [0, d - 0.6, 180]]) c.item('lsc_hardscape#bench_backless', x, z, { rot: r, role: 'bench' });
  } },
  japanese_garden: { name: 'Japanese garden', group: 'Gardens', registry: 'ls-asmb-japanese-garden', site: [24, 18], fn(c) {
    const { w, d } = c, r = c.r; c.zoneAdd('gravel', rect(-w, -d, w, d), 'raked gravel');
    const pond = c.zoneAdd('water', ellipse(-2, 1, 6, 3.5, 32, 0.12, r), 'pond');
    c.zoneAdd('lawn', ellipse(6, -4, 5, 3.5, 24, 0.1, r), 'moss lawn');
    c.item('lsc_hardscape#bridge_garden_arched', -2, 1, { rot: 90, role: 'bridge', claim: false });
    c.claimPoly(pond);
    for (const node of ['outcrop', 'standing', 'round', 'split', 'cluster']) {
      for (let t = 0; t < 20; t++) { const x = (r() - .5) * 2 * (w - 2), z = (r() - .5) * 2 * (d - 2); if (!inPoly(x, z, pond) && c.free(x, z, 1.2)) { c.item(`scn_rocks#${node}`, x, z, { rot: r() * 360, scale: 0.5 + r() * 0.5, role: 'stone' }); break; } }
    }
    const maple = c.cat.get('plant:japanese_maple') ? 'plant:japanese_maple' : null;
    for (let k = 0; k < c.n(3) && maple; k++) { for (let t = 0; t < 30; t++) { const x = (r() - .5) * 2 * (w - 2), z = (r() - .5) * 2 * (d - 2); if (!inPoly(x, z, pond) && c.free(x, z, 2)) { c.item(maple, x, z, { rot: r() * 360, role: 'maple' }); break; } } }
    c.scatter(rect(-w + 1, d - 4, w - 1, d - 0.5), c.n(6), { groups: ['conifer', 'shrub'], forms: ['pine', 'round', 'pyramid'] }, { role: 'backdrop' });
    c.scatter(rect(-w + 1, -d + 1, w - 1, d - 1), c.n(14), { groups: ['groundcover'] }, { role: 'moss and fern', tight: 0.6 });
    c.pathStones([w - 1.5, -d + 1.5], [3, -1]);
    c.item('lsc_hardscape#bench_backless', 5, 5, { rot: 200, role: 'bench' });
  } },
  cottage_garden: { name: 'Cottage garden', group: 'Gardens', registry: 'ls-asmb-cottage-garden', site: [16, 12], fn(c) {
    const { w, d } = c; c.zoneAdd('soil', rect(-w, -d, w, d), 'beds');
    c.zoneAdd('gravel', rect(-0.6, -d, 0.6, d), 'path');
    c.run('lsc_hardscape#fence_picket_4ft', [-w, -d], [-1.4, -d]); c.run('lsc_hardscape#fence_picket_4ft', [1.4, -d], [w, -d]);
    c.item('lsc_hardscape#arbor_arch', 0, -d + 0.3, { role: 'arbor', claim: false });
    c.item('lsc_hardscape#bird_bath', 0, 0, { role: 'bird bath' });
    for (const sx of [-1, 1]) {
      c.scatter(rect(sx > 0 ? 1 : -w + 0.5, -d + 0.8, sx > 0 ? w - 0.5 : -1, d - 0.5), c.n(28), { groups: ['perennial', 'shrub'], forms: ['flowers', 'flowering', 'clump'] }, { role: 'cottage mix', tight: 0.55 });
    }
    c.item('lsc_hardscape#trellis_panel', -w + 1, d - 0.5, { role: 'trellis' }); c.item('lsc_hardscape#trellis_panel', w - 1, d - 0.5, { role: 'trellis' });
    c.item('lsc_hardscape#bench_park', 0, d - 0.8, { rot: 180, role: 'bench' });
  } },
  tropical_courtyard: { name: 'Tropical courtyard planting', group: 'Gardens', registry: 'ls-asmb-tropical-courtyard-planting', site: [14, 14], fn(c) {
    const { w, d } = c; c.pave(rect(-w, -d, w, d), 'lsc_hardscape#paver_square_slab');
    c.ground = c.ground.filter(g => g.kind !== 'paving'); c.zoneAdd('paving', rect(-w, -d, w, d)); c.occ = [];
    for (const [x, z] of [[-w + 2, -d + 2], [w - 2, -d + 2], [-w + 2, d - 2], [w - 2, d - 2]]) { c.zoneAdd('mulch', ellipse(x, z, 1.8, 1.8, 18)); c.plant({ groups: ['palm'] }, x, z, { role: 'palm' }); }
    c.item('lsc_hardscape#fountain_tiered', 0, 0, { role: 'fountain' });
    for (const [x, z] of [[-3, 0], [3, 0], [0, -3], [0, 3]]) { c.item('lsc_hardscape#planter_pot_round', x, z, { role: 'pot' }); c.plant({ groups: ['perennial', 'shrub'], forms: ['clump', 'flowering', 'flowers'] }, x, z, { role: 'potted', claim: false, height_m: 0.6 }); }
    c.item('lsc_hardscape#bench_backless', 0, d - 1, { rot: 180, role: 'bench' });
  } },
  xeriscape_garden: { name: 'Xeriscape garden', group: 'Gardens', registry: 'ls-asmb-xeriscape-garden', site: [16, 12], fn(c) {
    const { w, d } = c, r = c.r; c.zoneAdd('dg', rect(-w, -d, w, d), 'decomposed granite');
    const dry = { water: ['dry'], groups: ['cactus', 'shrub', 'grass', 'perennial'] };
    c.scatter(rect(-w + 0.5, -d + 0.5, w - 0.5, d - 0.5), c.n(22), dry, { role: 'dry planting', tight: 0.8 });
    for (const node of ['round', 'cluster', 'slab']) { const x = (r() - .5) * (c.W - 3), z = (r() - .5) * (c.D - 3); if (c.free(x, z, 0.8)) c.item(`scn_rocks#${node}`, x, z, { rot: r() * 360, scale: 0.5, role: 'boulder' }); }
    c.pathStones([-w + 1, 0], [w - 1, 0.5]);
  } },
  desert_scatter: { name: 'Desert vegetation scatter', group: 'Natural', registry: 'ls-asmb-desert-vegetation-scatter', site: [60, 60], fn(c) {
    c.zoneAdd('sand', rect(-c.w, -c.d, c.w, c.d));
    const reg = c.region.id === 'desert_sw' ? c : null; if (!reg) c.notes.push('Desert scatter uses the Desert Southwest palette whatever region is chosen.');
    const pal = c.cat.plants({ region: 'desert_sw' });
    c.scatter(rect(-c.w, -c.d, c.w, c.d), c.n(60), pal, { role: 'desert', tight: 1.6 });
    for (let k = 0; k < c.n(8); k++) { const x = (c.r() - .5) * c.W * .9, z = (c.r() - .5) * c.D * .9; if (c.free(x, z, 1.5)) c.item(`scn_rocks#${c.r.pick(['round', 'outcrop', 'cluster', 'split'])}`, x, z, { rot: c.r() * 360, scale: 0.4 + c.r() * 0.8, role: 'rock' }); }
  } },
  maintained_flower_bed: { name: 'Maintained flower bed', group: 'Planting beds', registry: 'ls-asmb-maintained-flower-bed', site: [8, 3], fn(c) {
    c.zoneAdd('lawn', rect(-c.w, -c.d, c.w, c.d)); const bed = c.zoneAdd('mulch', rect(-c.w + 0.3, -c.d + 0.3, c.w - 0.3, c.d - 0.3));
    c.run('lsc_hardscape#edging_brick_soldier', [-c.w + 0.3, -c.d + 0.3], [c.w - 0.3, -c.d + 0.3]);
    const back = c.pickSpecies(SHRUB_FLOWER)[0], mid = c.pickSpecies(PEREN, 2), front = c.pickSpecies({ groups: ['groundcover', 'perennial'], forms: ['tuft', 'flowers'] })[0];
    if (back) c.row(back.id, [-c.w + 1, c.d - 0.8], [c.w - 1, c.d - 0.8], 1.2, { role: 'back row', claim: false });
    mid.forEach((m, i) => c.row(m.id, [-c.w + 0.8 + i * 0.3, 0], [c.w - 0.8, 0], 0.6, { role: 'middle row', claim: false }));
    if (front) c.row(front.id, [-c.w + 0.6, -c.d + 0.7], [c.w - 0.6, -c.d + 0.7], 0.35, { role: 'front edge', claim: false });
    void bed;
  } },
  island_flower_bed: { name: 'Island flower bed', group: 'Planting beds', registry: 'ls-asmb-island-flower-bed', site: [10, 8], fn(c) {
    c.zoneAdd('lawn', rect(-c.w, -c.d, c.w, c.d)); const bed = c.zoneAdd('mulch', ellipse(0, 0, c.w - 1, c.d - 1, 32, 0.08, c.r));
    c.plant(ORN, 0, 0, { role: 'centre' });
    c.scatter(ellipse(0, 0, c.w - 2.2, c.d - 2.2, 24), c.n(8), { groups: ['shrub', 'grass'], forms: ['flowering', 'ornamental_grass', 'round'] }, { role: 'middle ring', tight: 0.8 });
    c.scatter(bed, c.n(20), PEREN, { role: 'edge flowers', tight: 0.5 });
  } },
  landscape_flower_border: { name: 'Landscape flower border', group: 'Planting beds', registry: 'ls-asmb-landscape-flower-border', site: [20, 4], fn(c) {
    c.zoneAdd('lawn', rect(-c.w, -c.d, c.w, c.d)); c.zoneAdd('mulch', rect(-c.w + 0.3, -c.d + 0.6, c.w - 0.3, c.d - 0.2));
    c.run('lsc_hardscape#fence_privacy_6ft', [-c.w, c.d - 0.05], [c.w, c.d - 0.05]);
    c.run('lsc_hardscape#edging_steel', [-c.w + 0.3, -c.d + 0.6], [c.w - 0.3, -c.d + 0.6]);
    c.scatter(rect(-c.w + 0.5, 0.2, c.w - 0.5, c.d - 0.5), c.n(10), { groups: ['shrub', 'grass'], forms: ['flowering', 'ornamental_grass'] }, { role: 'back', tight: 0.8 });
    c.scatter(rect(-c.w + 0.5, -c.d + 0.8, c.w - 0.5, 0.4), c.n(30), PEREN, { role: 'front drifts', tight: 0.5 });
  } },
  flower_bouquet: { name: 'Flower bouquet (potted cluster)', group: 'Planting beds', registry: 'ls-asmb-flower-bouquet', site: [2, 2], fn(c) {
    c.zoneAdd('paving', rect(-c.w, -c.d, c.w, c.d)); c.item('lsc_hardscape#planter_pot_round', 0, 0, { role: 'pot', claim: false });
    for (let k = 0; k < Math.max(3, c.n(7)); k++) { const a = k / 7 * 2 * Math.PI, rr = 0.08 + 0.1 * (k % 2); c.plant(PEREN, rr * Math.cos(a), rr * Math.sin(a), { role: 'stems', claim: false, height_m: 0.35 + c.r() * 0.15 }); }
    c.notes.push('Cut-flower bouquet modelling (single stems, wrap, vase) belongs to the flowers lane; this is a potted cluster for layout.');
  } },
  wildflower_meadow: { name: 'Wildflower meadow', group: 'Natural', registry: 'ls-asmb-wildflower-meadow', site: [30, 20], fn(c) {
    c.zoneAdd('meadow', rect(-c.w, -c.d, c.w, c.d));
    c.scatter(rect(-c.w, -c.d, c.w, c.d), c.n(120), { groups: ['perennial', 'grass'], forms: ['flowers', 'ornamental_grass'] }, { role: 'meadow', tight: 0.45, margin: 0 });
    c.run('lsc_hardscape#fence_split_rail', [-c.w, -c.d + 0.2], [c.w, -c.d + 0.2]);
  } },
  natural_field: { name: 'Natural field', group: 'Natural', registry: 'ls-asmb-natural-field', site: [60, 40], fn(c) {
    c.zoneAdd('meadow', rect(-c.w, -c.d, c.w, c.d));
    c.scatter(rect(-c.w, -c.d, c.w, c.d), c.n(140), { groups: ['grass', 'perennial'], forms: ['ornamental_grass', 'flowers'] }, { role: 'field', tight: 0.6, margin: 0 });
    c.scatter(rect(-c.w, c.d - 8, c.w, c.d), c.n(8), { groups: ['deciduous_tree', 'conifer'] }, { role: 'field edge trees' });
  } },
  rain_garden: { name: 'Rain garden', group: 'Water', registry: 'ls-asmb-rain-garden', site: [8, 8], fn(c) {
    c.zoneAdd('lawn', rect(-c.w, -c.d, c.w, c.d));
    c.item('lsc_hardscape#rain_garden_basin', 0, 0, { role: 'basin', claim: false });
    c.scatter(ellipse(0, 0, 0.9, 0.9, 12), c.n(5), { water: ['wet'], groups: ['aquatic', 'grass', 'groundcover'] }, { role: 'wet zone (bottom)', tight: 0.5 });
    c.scatter(ellipse(0, 0, 1.4, 1.4, 16), c.n(8), { water: ['wet', 'medium'], groups: ['perennial', 'grass', 'groundcover'] }, { role: 'mid slope', tight: 0.6, margin: 0.2 });
    c.scatter(rect(-c.w + 0.5, -c.d + 0.5, c.w - 0.5, c.d - 0.5), c.n(6), { water: ['medium', 'dry'], groups: ['shrub', 'perennial'] }, { role: 'berm', tight: 0.7 });
  } },
  pond_edge_planting: { name: 'Pond edge planting', group: 'Water', registry: 'ls-asmb-pond-edge-planting', site: [20, 16], fn(c) {
    c.zoneAdd('lawn', rect(-c.w, -c.d, c.w, c.d)); const pond = c.zoneAdd('water', ellipse(0, 0, c.w - 3, c.d - 3, 36, 0.1, c.r), 'pond');
    const edge = ellipse(0, 0, c.w - 2.2, c.d - 2.2, 36);
    for (let k = 0; k < c.n(40); k++) { const [x, z] = edge[Math.floor(c.r() * edge.length)]; const a = c.pickSpecies({ groups: ['aquatic', 'grass'], water: ['wet'] })[0]; if (a && c.free(x, z, 0.35)) c.item(a.id, x + (c.r() - .5) * .8, z + (c.r() - .5) * .8, { role: 'marginal', rad: 0.35, rot: c.r() * 360 }); }
    c.claimPoly(pond);
    c.scatter(rect(-c.w + 1, -c.d + 1, c.w - 1, c.d - 1), c.n(5), { water: ['wet'], groups: ['deciduous_tree', 'shrub'] }, { role: 'wet-tolerant' });
    c.item('lsc_hardscape#bench_park', 0, -c.d + 1, { role: 'bench' });
  } },
  forest_edge_transition: { name: 'Forest edge transition', group: 'Natural', registry: 'ls-asmb-forest-edge-transition', site: [40, 30], fn(c) {
    c.zoneAdd('lawn', rect(-c.w, -c.d, c.w, -c.d + 8)); c.zoneAdd('meadow', rect(-c.w, -c.d + 8, c.w, -c.d + 14)); c.zoneAdd('forest_floor', rect(-c.w, -c.d + 14, c.w, c.d));
    c.scatter(rect(-c.w, c.d - 14, c.w, c.d), c.n(26), { groups: ['deciduous_tree', 'conifer'] }, { role: 'canopy' });
    c.scatter(rect(-c.w, -c.d + 12, c.w, -c.d + 18), c.n(14), { groups: ['flowering_tree', 'shrub'] }, { role: 'understory edge' });
    c.scatter(rect(-c.w, -c.d + 8, c.w, -c.d + 14), c.n(40), { groups: ['grass', 'perennial'] }, { role: 'meadow band', tight: 0.5 });
  } },
  loblolly_plantation: { name: 'Loblolly pine plantation stand', group: 'Forest', registry: 'ls-asmb-loblolly-pine-plantation-stand', site: [60, 60], fn(c) {
    c.zoneAdd('pine_straw', rect(-c.w, -c.d, c.w, c.d));
    // typical Southeast planting: 6 x 10 ft (rows 10 ft apart) widened by thinning at age; spacing slider widens
    const row = 3.05 * c.p.spacing * (1 + c.p.age), along = 1.83 * c.p.spacing * (1 + c.p.age * 1.5);
    for (let z = -c.d + row / 2; z < c.d; z += row) for (let x = -c.w + along / 2; x < c.w; x += along) {
      if (c.r() > Math.min(1, 0.9 * c.p.density)) continue;   // mortality gaps
      c.item('plant:loblolly_pine', x + c.r.normal() * 0.15, z + c.r.normal() * 0.1, { rot: c.r() * 360, role: 'plantation row', claim: false });
    }
  } },
  southern_hardwood_forest: { name: 'Southern hardwood forest stand', group: 'Forest', registry: 'ls-asmb-southern-hardwood-forest-stand', site: [60, 60], fn(c) {
    c.zoneAdd('forest_floor', rect(-c.w, -c.d, c.w, c.d));
    c.scatter(rect(-c.w, -c.d, c.w, c.d), c.n(55), { groups: ['deciduous_tree'] }, { role: 'canopy', tight: 0.7 });
    c.scatter(rect(-c.w, -c.d, c.w, c.d), c.n(30), { groups: ['flowering_tree', 'shrub'] }, { role: 'understory', tight: 0.7 });
    c.scatter(rect(-c.w, -c.d, c.w, c.d), c.n(60), { groups: ['groundcover'] }, { role: 'forest floor', tight: 0.5 });
    for (let k = 0; k < c.n(6); k++) { const x = (c.r() - .5) * c.W * .9, z = (c.r() - .5) * c.D * .9; if (c.free(x, z, 1)) c.item('scn_rocks#round', x, z, { rot: c.r() * 360, scale: .5 + c.r() * .5, role: 'boulder' }); }
  } },
  longleaf_savanna: { name: 'Longleaf pine savanna', group: 'Forest', registry: 'ls-asmb-longleaf-pine-savanna', site: [80, 60], fn(c) {
    c.zoneAdd('meadow', rect(-c.w, -c.d, c.w, c.d), 'wiregrass');
    c.scatter(rect(-c.w, -c.d, c.w, c.d), c.n(28), [c.cat.get('plant:longleaf_pine')].filter(Boolean), { role: 'open pine canopy', tight: 1.8 });
    c.scatter(rect(-c.w, -c.d, c.w, c.d), c.n(120), { groups: ['grass', 'perennial'], water: ['dry', 'medium'] }, { role: 'groundcover', tight: 0.5, margin: 0 });
  } },
  cypress_swamp: { name: 'Cypress swamp stand', group: 'Water', registry: 'ls-asmb-cypress-swamp-stand', site: [50, 40], fn(c) {
    c.zoneAdd('water', rect(-c.w, -c.d, c.w, c.d), 'blackwater');
    c.scatter(rect(-c.w, -c.d, c.w, c.d), c.n(40), [c.cat.get('plant:bald_cypress'), c.cat.get('plant:black_gum')].filter(Boolean), { role: 'swamp canopy', tight: 0.6 });
    c.scatter(rect(-c.w, -c.d, c.w, c.d), c.n(60), { groups: ['aquatic'], water: ['wet'] }, { role: 'emergent', tight: 0.5 });
  } },
  coastal_dune_planting: { name: 'Coastal dune and beach', group: 'Water', registry: 'ls-asmb-coastal-dune-planting', site: [40, 30], fn(c) {
    c.zoneAdd('water', rect(-c.w, -c.d, c.w, -c.d + 6), 'ocean'); c.zoneAdd('sand', rect(-c.w, -c.d + 6, c.w, c.d), 'beach and dune');
    const oats = c.cat.get('plant:sea_oats');
    c.scatter(rect(-c.w, c.d - 12, c.w, c.d - 2), c.n(90), [oats, c.cat.get('plant:muhly_grass')].filter(Boolean), { role: 'dune grass', tight: 0.45 });
    c.scatter(rect(-c.w, c.d - 3, c.w, c.d), c.n(8), [c.cat.get('plant:sabal_palm'), c.cat.get('plant:live_oak'), c.cat.get('plant:yucca')].filter(Boolean), { role: 'back dune' });
    c.run('lsc_hardscape#fence_split_rail', [-c.w, c.d - 12.5], [c.w, c.d - 12.5]);
    c.notes.push('Walkover boardwalk is not in the accessories kit yet.');
  } },
  peach_orchard_rows: { name: 'Peach orchard rows', group: 'Agriculture', registry: 'ls-asmb-peach-orchard-rows', site: [60, 48], fn(c) {
    c.zoneAdd('lawn', rect(-c.w, -c.d, c.w, c.d), 'orchard floor');
    const sp = 6.1 * c.p.spacing, row = 6.1 * c.p.spacing;      // 20 x 20 ft, a common Georgia peach spacing
    for (let z = -c.d + row / 2; z < c.d; z += row) { c.zoneAdd('soil', rect(-c.w, z - 0.9, c.w, z + 0.9)); for (let x = -c.w + sp / 2; x < c.w; x += sp) c.item('plant:peach', x, z, { rot: c.r() * 360, role: 'orchard row', claim: false }); }
  } },
  pecan_grove: { name: 'Pecan grove', group: 'Agriculture', registry: 'ls-asmb-pecan-grove', site: [100, 80], fn(c) {
    c.zoneAdd('lawn', rect(-c.w, -c.d, c.w, c.d));
    const sp = 18.3 * c.p.spacing;                                  // 60 x 60 ft mature grove spacing
    for (let z = -c.d + sp / 2; z < c.d; z += sp) for (let x = -c.w + sp / 2; x < c.w; x += sp) c.item('plant:pecan', x, z, { rot: c.r() * 360, role: 'grove', claim: false });
  } },
  vineyard: { name: 'Vineyard rows', group: 'Agriculture', registry: null, site: [40, 30], fn(c) {
    c.zoneAdd('lawn', rect(-c.w, -c.d, c.w, c.d));
    const rowSp = 2.74 * c.p.spacing, vine = 1.83 * c.p.spacing;    // 9 ft rows, 6 ft between vines
    for (let z = -c.d + 1.5; z < c.d - 1; z += rowSp) {
      c.zoneAdd('soil', rect(-c.w + 1, z - 0.3, c.w - 1, z + 0.3));
      c.run('lsc_hardscape#fence_split_rail', [-c.w + 1, z], [c.w - 1, z], { role: 'trellis row' });
      for (let x = -c.w + 1.5; x < c.w - 1; x += vine) c.item('plant:grape', x, z + 0.12, { role: 'vine', claim: false });
    }
    c.notes.push('Trellis rows use the split-rail bay until a vineyard post-and-wire trellis is in the accessories kit; vines are placeholders until the vines lane delivers.');
  } },
  overgrown_property: { name: 'Overgrown property', group: 'Residential', registry: null, site: [30, 22], fn(c) {
    const { w, d } = c;
    c.zoneAdd('building', rect(-w + 5, d - 7, w - 5, d), 'house');
    c.zoneAdd('meadow', rect(-w, -d, w, d - 7), 'unmown lawn');
    c.zoneAdd('gravel', rect(w - 7, -d, w - 3.6, d - 7), 'broken drive');
    c.run('lsc_hardscape#fence_chain_link', [-w, -d + 0.2], [w - 8, -d + 0.2]);
    c.scatter(rect(-w, -d, w - 7.5, d - 7), c.n(70), { groups: ['grass', 'perennial'] }, { role: 'tall weeds', tight: 0.45, margin: 0 });
    c.scatter(rect(-w, -d, w, d - 7), c.n(10), { groups: ['shrub'] }, { role: 'unpruned shrubs', tight: 0.9 });
    c.scatter(rect(-w, d - 12, w, d - 7), c.n(6), { groups: ['deciduous_tree', 'conifer'], forms: ['pine', 'spreading', 'upright'] }, { role: 'volunteer trees' });
    for (const it of c.items) if (it.kind === 'plant') it.height_m = +(it.height_m * (1.15 + c.r() * 0.3)).toFixed(2);   // past maintained size
    c.item('lsc_hardscape#planter_pot_round', -2, d - 7.8, { rot: 80, role: 'tipped pot' });
  } },
};

// ------------------------------------------------------------------ shared sub-layouts
function foundationBed(c, x0, x1, z0, z1) {
  c.zoneAdd('pine_straw', rect(x0, z0, x1, z1), 'foundation bed');
  c.run('lsc_hardscape#edging_steel', [x0, z0], [x1, z0]);
  const sh = c.pickSpecies(SHRUB_ROUND)[0], fl = c.pickSpecies(SHRUB_FLOWER)[0], gc = c.pickSpecies({ groups: ['groundcover'], forms: ['tuft'] })[0];
  const zb = z1 - 0.8;
  if (sh) c.row(sh.id, [x0 + 0.8, zb], [x1 - 0.8, zb], 1.2 * c.p.spacing, { role: 'foundation shrubs', claim: false });
  if (fl) for (const x of [x0 + 0.9, x1 - 0.9]) c.item(fl.id, x, z0 + 0.8, { rot: c.r() * 360, role: 'corner accent', claim: false });
  if (gc) c.row(gc.id, [x0 + 0.4, z0 + 0.35], [x1 - 0.4, z0 + 0.35], 0.45, { role: 'front edge', claim: false });
  c.claimPoly(rect(x0, z0, x1, z1));
}
function lawnHeads(c, poly) {
  // irrigation: rotor heads at head-to-head spacing (about 10 m for a residential rotor), shown at grade
  const [x0, z0, x1, z1] = bbox(poly), s = 9.5;
  for (let x = x0; x <= x1 + 0.01; x += s) for (let z = z0; z <= z1 + 0.01; z += s) if (c.free(x, z, 0.15)) c.item('lsc_hardscape#sprinkler_rotor', x, z, { role: 'irrigation', claim: false });
}

// ------------------------------------------------------------------ entry point
export function generate(cat, params = {}) {
  const tpl = TEMPLATES[params.template || DEFAULTS.template];
  if (!tpl) throw new Error(`unknown template ${params.template}`);
  const p = { ...DEFAULTS, ...params, site: { width_m: tpl.site[0], depth_m: tpl.site[1], ...(params.site || {}) }, slope: { ...DEFAULTS.slope, ...(params.slope || {}) } };
  p.density = Math.min(2, Math.max(0.1, +p.density)); p.spacing = Math.min(2, Math.max(0.5, +p.spacing)); p.age = Math.min(1, Math.max(0, +p.age));
  const c = new Ctx(cat, p);
  tpl.fn(c);
  c.items = c.items.filter(it => c.inside(it.pos[0], it.pos[2], 0));
  return { schema: SCHEMA, id: `asm-${p.template}-${p.seed}`, name: tpl.name, template: p.template, registry_id: tpl.registry, params: p,
    site: { width_m: p.site.width_m, depth_m: p.site.depth_m, slope: p.slope }, ground: c.ground, items: c.items, notes: c.notes, version: 1, history: [], future: [],
    generated: { by: 'ModelForge landscape generator v1', region: c.region.id, zone: c.zone } };
}
export { newUid };
