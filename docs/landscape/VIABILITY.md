# Landscape Library: viability assessment (lane 1, 2026-11-29)

Work order: MODELFORGE MASTER LANDSCAPE & ENVIRONMENT ASSET LIBRARY (Edgar, 2026-11-29 15:19Z). The text received stops
inside section 26 ("Random seed"); sections 13 onward (rocks, terrain, water, and anything after 26) are covered here by
**lane-1 proposals**, marked `"source": "lane1_proposed"` in the registry so Edgar can tell them from his own list.

Labels used: **Created** (in this repo now), **Tested** (a check ran and passed), **Proposed** (a plan, not built),
**Blocked** (needs something we do not have), **Owner decision** (Edgar's call).

## 1. Verdict

Viable without purchases, at a quality and pace that depend on two things we do not have yet: reference photos per species
(builders cannot download web photos; Edgar supplies them) and somewhere to store hundreds of model files outside git.

- 500+ distinct base assets: **viable as a list now** (501 entries, Created), **not viable as finished models in days.**
  Realistic species-accurate trees are the slowest item; rocks, ground surfaces and grasses are fastest.
- Thousands of variations: **viable** through procedural parameters (season, growth stage, pruning, wind, colour,
  random seed) on one base each, which is the method already proven on the scenery kits and the vehicle kits.
- Professional architectural-visualisation realism: **possible for near-camera hero assets, not yet demonstrated.**
  Every current scenery kit is a stylised game kit (see section 2); none is species-accurate.
- Not a substitute for a licensed landscape architect or civil engineer. Sizes are typical published ranges for
  visualisation, not site design, planting specification or engineering data.

## 2. What already exists (inventory, Created + Tested where noted)

Six scenery kits in the library (`host/public/models/library.json`), all rule-made in Python (numpy/trimesh/manifold),
no photos, no AI images, no third-party meshes. All are stylised game assets with near/far LODs for Cross Country Chaos.

| Library id | File (current) | Contents | State | Maps to registry |
|---|---|---|---|---|
| scn_trees | data/scn_trees_v2.glb (2.0 MB) | generic oak, maple, cottonwood, birch, fir, spruce, pine, snowy fir | Edgar: "look good" (2026-11-27); game PR #296 not merged | 7 entries, `nearest_generic` |
| scn_rocks | data/scn_rocks_v2.glb (6.4 MB) | round boulder, slab, standing stone, outcrop, split, cluster, pebbles; 5 finishes | Edgar: "look good"; same game PR | 7 entries |
| scn_cacti | data/scn_cacti_v3.glb (8.6 MB) | saguaro, barrel, prickly pear, ocotillo, agave | closed-solid check passes; awaiting Edgar | 5 entries, `species_named` |
| scn_shrubs | data/scn_shrubs_v1.glb (4.4 MB) | round bush, flowering bush, sagebrush, hedge, grass tuft, pampas-style grass, spinifex, fern, wildflowers, reeds/cattails | awaiting Edgar | 10 entries |
| scn_roadside | data/scn_roadside_v1.glb | poles, fences, rail, signs, billboards | out of scope (structures) | none |
| scn_farm | data/scn_farm_v1.glb | barns, silos, bales, windpump, towers | out of scope (structures) | none |

29 registry entries are therefore status **prototype** ("only an older stylised kit version exists"). They are counted
separately and are **not** counted as built.

Reusable tooling (Created, in repo): `recon/scenery/scnlib.py`, `fam.py` (variant families), `cactsdf.py` (SDF stems,
smooth union, marching cubes), `check_closed.py` and `check_welded.py` (closed / welded solid gates), `kit_look.py`
(Blender render of every variant), `count.mjs` / `kitcmp.mjs` (game triangle audit), the Perceptifx model gate, the
3-API release review (`docs/` release-review workflow; 2 of 3 = ready), Workbench `?model=lib:<id>` links.

## 3. Generation engines (Proposed choices)

| Need | Choice | Why | Licence (recheck at adoption) |
|---|---|---|---|
| Trees: trunk, limbs, twigs | Own Python space-colonisation / L-system generator on top of the existing scn_g1 tree base, run headless; Blender worker for skinning and bakes | Proven pipeline, full control of species rules, no new dependency | Own code; Blender GPL-3.0 as separate process (docs/LICENSES.md) |
| Fast browser tree preview (Plant Lab) | ez-tree (three.js) as a reference/preview only | Live parameter editing on phone | MIT per its repository ([github.com/dgreenheck/ez-tree](https://github.com/dgreenheck/ez-tree)); confirm before bundling |
| Blender tree add-on | Sapling Tree Gen | Good branch structure, runs headless | GPL add-on; generated meshes are ours. Keep inside the Blender worker |
| Leaves, needles, flowers | Leaf cards and small modelled clusters, atlas per species; alpha-tested | Only way to hit game budgets; hero LOD can carry modelled leaves | Own art |
| Grass, groundcover | Card clumps + instanced blades + terrain material blend | Fields of millions of blades only work as instances | Own |
| Rocks, terrain | SDF + noise sculpt (rocks v2 method), heightfield patches, PBR material sets | Already proven (rocks v2) | Own; CC0 texture libraries (Poly Haven, ambientCG) are optional and CC0 |
| Water | Shader + mesh surfaces (shoreline, river spline, waterfall cards) | Water is a material problem, not a mesh problem | Own |
| Photo to 3D (references only) | Own RunPod route (TRELLIS / Hunyuan3D), per project rule | Body-shape reference for odd forms (baobab, banyan, cactus); never the final mesh | TRELLIS MIT; Hunyuan3D has its own community licence with territory limits: **verify before any commercial use** |
| Paid tree tools (SpeedTree etc.) | **Not used** | Rule: no purchases | n/a |

## 4. Licensing and records (Created: fields; Proposed: process)

Each registry entry carries `licence.geometry`, `licence.textures`, `licence.third_party[]` and `references[]`
(source, url, accessed, what, licence). Default for everything we generate: `"geometry": "original-birco"`.
Any CC0 texture or third-party item must be listed with its URL and licence before it can reach `candidate`.
Botanical reference sources to use (public, free):

- USDA PLANTS Database (names, native status by state) - public domain.
- USDA Plant Hardiness Zone Map (2023) - zones.
- UGA Cooperative Extension and the Georgia invasive lists (GA-EPPC / UGA "Invasive plants: know the lists for Georgia",
  [site.extension.uga.edu/paulding/2026/01/invasive-plants-know-the-lists-for-georgia](https://site.extension.uga.edu/paulding/2026/01/invasive-plants-know-the-lists-for-georgia)),
  Georgia Forestry Commission "Dirty Dozen", Trees Atlanta invasive list.
- NC State Extension Plant Toolbox, Missouri Botanical Garden Plant Finder, University of Florida IFAS (sizes, forms).
- ANSI Z60.1 American Standard for Nursery Stock (container and caliper classes for "newly planted" sizes).

Native and invasive flags in the registry are **draft** (`provenance: draft_unverified`): 18 entries flagged
`listed` and 18 `verify` from general knowledge. They must be checked against the lists above; the plant
variation lane's species profiles (`host/public/flora/species/*.json`) carry sourced values and replace the draft.

## 5. Storage (Proposed; one Owner decision)

Facts: the repo's `.git` is 3.4 GB and `host/public/models/data` holds 290 files (1.2 GB). The six scenery kits average
about 4.5 MB per kit file of 5-11 variants. A species-accurate tree with 3 LODs and textures will be roughly 2-8 MB
(estimate). 500 base assets is therefore of the order of 1-4 GB more (estimate), which git will not carry well.

Options, no cost committed:
1. **Railway volume** already used by the app (`/data`): store GLBs there, keep only registry + small thumbnails in git.
   Free within the current plan's volume size; growth may need a larger volume (cost) - Owner decision.
2. **Git LFS on GitHub**: simplest for agents, but the free quota is small; beyond it is a paid data pack - Owner decision.
3. **Google Drive (BIRCO ModelForge folder)** as an archive of approved releases only; not a serving store.

Recommendation: option 1 for working files and the Workbench, option 3 for approved-release archive. Until Edgar
decides, lanes keep committing GLBs to git as today, one kit file per family to keep the file count low.

## 6. Cost (Tested: $0 so far)

- Procedural generation, checks, renders and the registry run on the existing cloud sessions and GitHub Actions: $0.
- Photo-to-3D reference meshes: RunPod, inside the existing $40/month cap; only for odd forms. Not needed for most plants.
- 3-API release review: existing Claude / Gemini / OpenAI keys; a few cents per asset per review (estimate).
- No purchases, subscriptions or paid asset packs.

## 7. Capacity (estimates, labelled as such)

Based on the scenery kits (one family of 5-11 stylised variants took one thread about half a day including review fixes):

| Family | Species-accurate base assets per lane-day (estimate) | Limiting factor |
|---|---|---|
| Rocks, terrain surfaces, water | 10-20 | material quality, review |
| Grasses, groundcover, flowers | 8-15 | flower structure accuracy, reference photos |
| Shrubs | 5-10 | pruning forms, leaf atlases |
| Trees | 2-5 | branch structure per species, bark/leaf references, near-camera realism |

At 5 parallel build lanes that is weeks, not days, for all 501; Georgia/Southeast priority (295 entries) first.
These rates are guesses until the first lane-day is measured; the tracker will replace them with real counts.

## 8. Registry and tracker (Created, Tested)

- `library/landscape/registry.json`: 501 base assets, permanent ids `ls-<category>-<slug>`, 19 categories, owning lane,
  priority (1 = Georgia/Southeast, 295 entries), status, evidence, prior work, append-only versions (glb, sha256, LOD tris,
  checks, 3-API review, approved_by), references, licence, real-world dimensions (mature height/spread, trunk DBH, growth
  rate, ANSI Z60.1 nursery sizes, provenance, sources), region (USDA zones, climates, regions), native/invasive flags.
- `schemas/birco-landscape-asset-1.schema.json`: the entry schema.
- `tools/landscape/registry.py`: `check` refuses overstated progress (status past planned needs evidence; candidate needs a
  hashed GLB; passed_review needs 2 of 3 reviewers; approved/in_game need Edgar; sizes need sources); `link` attaches
  species profiles; `tracker` writes `docs/landscape/TRACKER.md` and `library/landscape/tracker.json`.
- `tests/landscape_registry_test.py` runs in publish-check.
- Variations are not counted as base assets.

## 9. Owner decisions for Edgar

1. **Storage** for hundreds of model files: Railway volume (recommended), Git LFS, or stay in git for now.
2. **Proposed entries**: 214 of the 501 are lane-1 additions (Georgia natives and invasives, rocks, terrain, water,
   dead wood, fungi, vines, assemblies) because the work-order text stops at section 26. Keep, trim, or send the rest of the order.
3. **Invasive species** (kudzu, privet, cogongrass, Bradford pear ...): build them (realism of Georgia roadsides) with the
   invasive flag shown in the library? Recommended yes.
4. **Reference photos**: builders need species photo sets; Edgar to supply or approve a source per species.
