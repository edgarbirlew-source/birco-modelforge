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
| Workbench master (ccc_monster_v6.glb) | `python3 monster_g1.py out.glb` | 133,614 |
| game LOD0 (not shipped yet) | `python3 monster_g1.py out.glb --q=0.5 --qbody=1` | 99,257 |
| game Low / far rivals (not shipped yet) | `python3 monster_g1.py out.glb --q=0.45 --qbody=0.7` | 75,027 |

`--q` samples wheels, glass, chassis and small parts less densely; `--qbody` keeps the body skin at full density (lower body
density brings back facet creases at the A-pillar feet). Same script, same placements. A rebuild is byte-identical.

## Crisp lines (v3, Edgar 2026-11-26)

The look comes from SPEC keys, so the next square vehicle can reuse them: `NT`/`NB` (section squareness), `crease_z`,
`crease_h`, `crease_w`, `crease_tuck`, `crease_d` (the body crease and the tuck under it), `arch_sq` (squared arch: top height,
top corners, feet, as fractions of the arch radius), `end_r` / `end_r_back` (nose and cab-back turn-over), `roof_edge` (roof
edge handle). Notes: the side must be sampled evenly in height (a boxy superellipse skips the flat sides in its angle), and a
ring point has to sit on the crease or the fold is shared by two edges and reads soft. The black cowl panel covers the
windshield pillar feet, where the tight greenhouse would otherwise fold over 20 degrees.

## Real lamps and front end (v4, Edgar 2026-11-26)

Lamps, grille and bumper come from the shared kit `recon/kit/lampkit.py` (any vehicle can use it): `rect_headlamp`, `turn_lamp`,
`round_lamp`, `tail_lamp`, `egg_crate_grille`, `channel_bumper`, each a set of named layers (bezel, bucket, reflector, bulb, lens)
in a local frame (x across, y out of the body, z up) that `place()` puts on a raycast hit. `materials(master=...)` makes the lenses
see-through (blended alpha; master=True adds transmission, which tools/models_check.py blocks for library models). Door lines use `section_line` (the analytic body section, so they ride over the
crease to the window); the nose end-round uses `inplane=True` for a square nose.

## Taller cab, glass line-up, declared crisp edges (v5, Edgar 2026-11-26)

`roof_full` 0.47 (cab 8.5 cm taller). Glass and surrounds are placed by arc length along the wall (`side_glass_grid`) and the
roof cap (`cap_grid`) from the pillar corners, so pillars are even strips and corners line up. Crisp edges are declared: the build
writes `OUT.features.json` (roof edge, A-pillar corner, cab-back and nose outlines, shoulder and sill corners) and the smooth gate
allows folds up to 40 degrees only along them. Pass it with `MF_FEATURES=OUT.features.json`.

## Front end (v6, Edgar 2026-11-26)

On a monster truck the nose face is 0.67 m tall: size the grille, lamps and bumper to fill it (big grille between the lamps,
headlamp and amber lamp in one housing, the bumper top just under them), so no flat painted band is left. `egg_crate_grille`
takes `recess` to set the bars back behind the surround lip. Round lights stand on the bumper face on plates, stubs and U-yokes.

Gates: `MF_FEATURES=out.features.json MF_SEAMS=engine/fuse/integrity_seams_monster.json python3 recon/sedan/gates.py NEW.glb host/public/models/data/ccc_monster.glb OUT.json`.
Evidence: evidence/monster_g1.
