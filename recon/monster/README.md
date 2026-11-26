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
| Workbench master (ccc_monster_v8.glb) | `python3 monster_g1.py out.glb` | 146,254 |
| game LOD0 (not shipped yet) | `python3 monster_g1.py out.glb --q=0.42 --qbody=1` (v7: was 0.5) | 99,429 |
| game Low / far rivals (not shipped yet) | `python3 monster_g1.py out.glb --q=0.45 --qbody=0.7` | 78,971 |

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

## Rear end, window trim and cab (v7, Edgar 2026-11-26)

The rear gets the same treatment as the front: a raised stamped tailgate panel with the handle in a black pocket (v8: no rail or gap line across the top; the tailgate is a drop-down gate whose side gaps run over the top edge, `build_tailgate_line`, with hinge pivots `build_tailgate_hinges`)
(`build_bed_parts`; the bed's flat end plates are shrinking rings, so they no longer shade as an X), tail lamps in chrome
housings standing proud, and a pressed step bumper (`build_rear_bumper`: the front's `channel_bumper` turned round, step pads,
plate pocket, hitch on a crossmember). Every glass opening has a bright reveal moulding (`bead_loop` round the outer edge of the
black surround grid) and the roof has drip rails, because black trim alone vanishes against dark glass. The cab is the 90s Ford
shape: windshield about 37 degrees from vertical, level roof, tumblehome 0.11 with a 4 cm shoulder handle, door glass ending
3 cm ahead of the door's rear edge. Game files: LOD0 at `--q=0.42`, shut lines and tailgate end rings thinned below Q 0.8, and
`tube` splits straight runs under 1 m (PFX-M01 stretched triangles).

Gates: `MF_FEATURES=out.features.json MF_SEAMS=engine/fuse/integrity_seams_monster.json python3 recon/sedan/gates.py NEW.glb host/public/models/data/ccc_monster.glb OUT.json`.
Evidence: evidence/monster_g1.
