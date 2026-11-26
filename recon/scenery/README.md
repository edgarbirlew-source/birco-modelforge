# Scenery kits (ModelForge recon/scenery)

Pilot batch 1 (2026-11-26) for the Cross Country Chaos maps. Plan and audit: docs/SCENERY_PLAN.md. Evidence: evidence/scenery_g1.

- `scn_g1.py` builds `host/public/models/data/scn_trees_v1.glb`, `scn_rocks_v1.glb`, `scn_roadside_v1.glb` (and with
  `--game <car-game>/assets/props/mf` the game copies). Pure Python + numpy + Pillow; no Blender needed. `scnlib.py` = mesh helpers + GLB writer.
- Node names `<variant>__lod<k>__<part>`; the game loader is car-game `src/mfkit.js`.
- `game_leaf_atlas.png` is the game's own leaf atlas (car-game src/jungle_leaf.js) so leaf cards match the game.

Audit (what every map draws): copy car-game `src/` to a temp dir, `python3 instr.py` there (wraps every exported scenery builder
with a counter), then `SRC=<tmp>/src OUT=. node count.mjs` (all maps, ~5 min) and `python3 fam.py` (families).
Budget and layout check with the kit on/off: `CG=/home/claude/car-game OUT=. node kitcmp.mjs us_rockies home_circuit`.
