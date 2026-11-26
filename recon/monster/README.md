# Monster truck (recon/monster/monster_g1.py)

Procedural Blender build of the Cross Country Chaos monster truck, the hot rod / police car way: one continuous cab-and-front
skin, real separate parts, baked ambient occlusion, no textures. Needs `pip install bpy scipy` (gates also trimesh rtree networkx).

## Measured from the game truck (car-game assets/vehicles/monster.glb = host/public/models/data/ccc_monster.glb, 2026-11-26)

| | value (Blender frame: +Y nose, +Z up, metres) |
|---|---|
| wheel centres | front (+-1.237, 1.731, 0.733), rear (+-1.237, -1.715, 0.733) |
| tyre | radius 0.733 (centre height), width 0.77 |
| body | nose 2.37, tail -2.49, half width 0.88, rocker 1.22-1.24, hood 2.00-2.04, roof 2.43 |
| arches | front opening top about 1.70, rear about 1.52 |

The old truck's five roof lamp pods are not rebuilt on the roof: the roof is a clean flat crown so the shop's roof scoop and
roof light bar seat (car-game test/accessory_fit.js). Four driving lamps stand on the front bumper instead.

## Builds

| use | command | triangles |
|---|---|---|
| Workbench master (ccc_monster_v2.glb) | `python3 monster_g1.py out.glb` | 117,494 |
| game LOD0 (not shipped yet) | `python3 monster_g1.py out.glb --q=0.5 --qbody=1` | 95,760 |
| game Low / far rivals (not shipped yet) | `python3 monster_g1.py out.glb --q=0.45 --qbody=0.7` | 71,738 |

`--q` samples wheels, glass, chassis and small parts less densely; `--qbody` keeps the body skin at full density (lower body
density brings back facet creases at the A-pillar feet). Same script, same placements. A rebuild is byte-identical.

Gates: `MF_SEAMS=engine/fuse/integrity_seams_monster.json python3 recon/sedan/gates.py NEW.glb host/public/models/data/ccc_monster.glb OUT.json`.
Evidence: evidence/monster_g1.
