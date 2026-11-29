// Landscape catalog: one lookup over everything an assembly can place.
//   plant:<species>          species palette (data/species.json): real mature sizes, zones, regions. Shown with the vegetation
//                            lanes' model when one exists (species.model), else an existing kit piece as a labelled STAND-IN,
//                            else a labelled PLACEHOLDER shape. Neither is ever called finished.
//   lsc_hardscape#<piece>    landscape accessories kit (data/hardscape_catalog.json, built by recon/landscape/lsc_hardscape_g1.py)
//   scn_rocks#<piece>        rocks kit already in the library (approved by Edgar 2026-11-27 for the game)
// status: 'finished' | 'candidate' (built, awaiting review) | 'stand-in' | 'placeholder'

export const KITS = {
  lsc_hardscape: 'data/lsc_hardscape_v1.glb', scn_trees: 'data/scn_trees_v2.glb', scn_shrubs: 'data/scn_shrubs_v1.glb',
  scn_cacti: 'data/scn_cacti_v3.glb', scn_rocks: 'data/scn_rocks_v2.glb',
};
// kit review state (library.json checks): trees and rocks approved by Edgar 2026-11-27; shrubs and cacti await his look review
export const KIT_STATE = { scn_trees: 'approved kit', scn_rocks: 'approved kit', scn_shrubs: 'awaiting review', scn_cacti: 'awaiting review', lsc_hardscape: 'awaiting review' };

export const GROUPS = {
  deciduous_tree: 'Deciduous trees', conifer: 'Evergreen and coniferous trees', flowering_tree: 'Flowering and ornamental trees',
  fruit_tree: 'Fruit and nut trees', palm: 'Palms and cycads', shrub: 'Shrubs and hedges', perennial: 'Flowers and perennials',
  grass: 'Grasses and bamboo', groundcover: 'Groundcover and ferns', cactus: 'Desert plants', aquatic: 'Aquatic and wetland', vine: 'Vines',
};
export const HARDSCAPE_GROUPS = ['planters', 'edging', 'structures', 'furniture', 'water features', 'lighting', 'fences', 'walls', 'paving', 'irrigation'];
const LINEAR = new Set(['fences', 'walls', 'edging']);
const OVERLAY = new Set(['paving', 'edging', 'irrigation']);

const ROCKS = [
  ['round', 'Boulder, rounded', 1.6], ['slab', 'Rock slab', 0.9], ['standing', 'Standing stone', 2.4], ['outcrop', 'Rock outcrop', 2.2],
  ['split', 'Split boulder', 1.4], ['cluster', 'Rock cluster', 1.2], ['pebbles', 'River pebbles', 0.3],
];

export class Catalog {
  constructor(species, hardscape, regions) {
    this.map = new Map(); this.regions = regions;
    for (const s of species) {
      const status = s.model ? (s.model.status || 'candidate') : s.standin ? 'stand-in' : 'placeholder';
      this.map.set(`plant:${s.id}`, { ...s, id: `plant:${s.id}`, species: s.id, kind: 'plant', category: GROUPS[s.group] || s.group, status });
    }
    for (const h of hardscape) {
      this.map.set(h.id, { ...h, name: h.title, kind: 'hardscape', status: 'candidate', kit: 'lsc_hardscape', linear: LINEAR.has(h.category), overlay: OVERLAY.has(h.category) });
    }
    for (const [node, name, h] of ROCKS) {
      this.map.set(`scn_rocks#${node}`, { id: `scn_rocks#${node}`, node, name, kind: 'rock', category: 'rocks', status: 'finished', kit: 'scn_rocks', dims_m: null, nominal_h: h, regions: [] });
    }
  }
  get(id) { return this.map.get(id); }
  all() { return [...this.map.values()]; }
  plants(filter = {}) {
    return this.all().filter(a => a.kind === 'plant'
      && (!filter.groups || filter.groups.includes(a.group))
      && (!filter.forms || filter.forms.includes(a.form))
      && (!filter.region || a.regions.includes(filter.region))
      && (!filter.zone || (a.zones[0] <= filter.zone && filter.zone <= a.zones[1]))
      && (!filter.water || filter.water.includes(a.water))
      && (!filter.ids || filter.ids.includes(a.species)));
  }
  // where the 3D comes from: { kit, node, status, standin }
  source(id) {
    const a = this.get(id); if (!a) return null;
    if (a.kind === 'plant') {
      if (a.model) return { glb: a.model.glb, node: a.model.node, status: a.status };
      if (a.standin) {
        const pick = a.standin[hash(a.species) % a.standin.length]; const [kit, node] = pick.split('#');
        return { kit, node, status: 'stand-in', note: `stand-in: ${kit} ${node} (${KIT_STATE[kit]}), scaled to this species' height` };
      }
      return { placeholder: true, status: 'placeholder', note: 'placeholder shape for layout only' };
    }
    return { kit: a.kit, node: a.node, status: a.status };
  }
  search(q, { region, category, kind, status } = {}) {
    const words = (q || '').toLowerCase().split(/\s+/).filter(Boolean);
    return this.all().filter(a => {
      if (kind && a.kind !== kind) return false;
      if (category && a.category !== category) return false;
      if (status && a.status !== status) return false;
      if (region && a.kind === 'plant' && !a.regions.includes(region)) return false;
      const hay = `${a.name} ${a.botanical || ''} ${a.category} ${a.sub || ''} ${a.group || ''} ${(a.regions || []).join(' ')}`.toLowerCase();
      return words.every(w => hay.includes(w));
    });
  }
}
export function hash(s) { let h = 2166136261; for (const c of String(s)) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619) >>> 0; } return h; }

// loader: base is the URL/path of the landscape folder; getJSON(path) -> object (fetch in the browser, fs in node)
export async function loadCatalog(getJSON, base = '') {
  const [sp, hs, rg] = await Promise.all([getJSON(`${base}data/species.json`), getJSON(`${base}data/hardscape_catalog.json`), getJSON(`${base}data/regions.json`)]);
  return new Catalog(sp.species, hs.items, rg.regions);
}
