# Tree library (landscape lane 2) — WORK IN PROGRESS, PAUSED 2026-11-29

Paused by Edgar 2026-11-29 15:43Z (hold the mass asset libraries until his credits reset Wed 2026-12-02).
Nothing here is in the library, the Workbench or the game yet. No tree has been reviewed.

## What exists
- `species.json`  generator presets for 8 Southeast species (live_oak, white_oak, red_maple, sweetgum, tulip_poplar,
  southern_magnolia, flowering_dogwood, loblolly_pine). Ids match the plant-variation lane's profiles
  (host/public/flora/species/<id>.json) and the landscape registry (library/landscape/registry.json, PR #469).
- `texart.py`  procedural texture painter: tileable bark (furrowed, ridged_flat, blocky, plates, smooth, mottled, fibrous)
  with normal maps; leaf-cluster atlases (2x2: front, underside, bloom/fruit, front b) drawn from leaf outline recipes
  (pinnate/lobed, palmate, notched), venation, arrangement (alternate/opposite/tip whorl), needles and scale foliage.
- `treegen.py`  skeleton grower (excurrent leader or decurrent scaffolds, crown envelope per shape, gravitropism/droop,
  pipe-model radii, root flare with buttress lobes, branch collars) + mesher (lod0-2, folded two-sided leaf cards with
  crown-volume normals, baked AO in COLOR_0, wind attributes _WIND_A/B/C per the plant-variation lane's convention).
- `build.py`  writes tree_<id>_v1.glb (bark/leaves/bloom parts, <tree>__lod<k>__<part> names, lod3 billboard via bake.py).
- `bake.py`  Blender: billboard atlas render, look sheet (full, crown close-up, trunk base, LOD row).

## State at pause (first-pass look renders, not shown to Edgar)
- Red maple: crown shape OK; too many triangles (bark 79k: ~2,000 twigs), bark texture weak, underside leaves read as white patches (darkened since, not re-rendered).
- Live oak: scaffold limbs cut short by the envelope (fixed: wide low envelope + dome shape, not re-rendered); crown too sparse.
- Billboard bake path written but not run yet.

## First steps on resume
1. Re-render red_maple + live_oak looks (`python3 build.py <id> --out=/tmp/x --no-billboard`, then `python3 bake.py look ...`).
2. Budget: lod0 <= ~70k tris per tree (skip/merge last-level twigs into the cards), file size < 10 MB (quantise colours/wind).
3. Bark realism pass (compare with Edgar's reference photos — ask him for bark + leaf photos of each species).
4. Run billboard bake, Perceptifx gate, close-up self-check, then release-review (2 of 3) on the branch before any library entry.
5. Update registry entries (status + evidence) and SPECIES.md sources per species.
