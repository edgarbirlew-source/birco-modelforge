# Police Interceptor v2: reusable sedan base + police kit (2026-11-26)

Edgar (2026-11-26) approved the '32 Hot Rod and asked for the next vehicle. The police car is next because it is a
plain four-door sedan: its clean body becomes the **reusable sedan base** (recon/sedan/sedan_g1.py, driven by a SPEC of
profiles), and the police gear is a **kit** of separate kit_* parts (light bar, push bar with pads, driver spotlight,
antenna pucks) that can be swapped or left off (`--nokit`). The fifties cruiser and the muscle coupe can reuse the base.

How it is built (the hot rod / GT40 way): lofted analytic sections, one continuous skin from bumper to bumper, the
greenhouse rising out of the shoulder on G1 blends (no cab set on top), wheel arches cut by exact boolean, glass and
black window surrounds laid on the exact skin, lamps, grille and inserts laid on the nose and tail faces, shut lines as
grooves, mirrors on feet bolted to the doors (one welded solid each), ambient occlusion baked to vertex colour.
No textures, no photo pixels in the paint, no clearcoat extension (stays inside the game contract).

Reference: the game's current police car file (data/ccc_police.glb, v1) for wheel centres, tyre size and outline.
This is a check against the file it replaces, **not a photo test**: there are no photos of a real car behind it.

What changed comes from the model only (procedural geometry). No camera estimate and no photo mask were used.

## Gates (recon/sedan/gates.py, gates.json)
| gate | result |
|---|---|
| size: wheel centres vs game car | within 2 mm; overall within 4.2 cm (light bar 4 cm taller) |
| outline IoU vs game car (>= 0.90 each view) | side 0.944, front 0.906, top 0.961 (gates_outline_*.png: grey both, red old only, blue new only) |
| smooth paint skin (no visible crease > 20 deg) | 0 creases |
| overlap (sedan seam list, engine/fuse/integrity_seams_sedan.json) | PASS, 0 failing pairs; every contact is a listed mount |
| orphan (< 50 cm2 loose pieces) | PASS (lug nuts, wheel vents, small lenses, handles, antenna pucks on the approved list) |
| triangles LOD0 < 100k | 98,863 |
| paint: no textures | PASS |
| Perceptifx model gate (local run) | M01, M02, M04 (worst view 0.9% unpainted), M05 pass; AI look review runs in CI |

Fixes made while gating: mirror moved off the door gap; a boolean sliver on the right mirror removed (triangulate
then drop pieces under 10 mm2); pillar feet eased and sampled more densely (the A and C pillar feet had 45-55 degree
facets); the light bar housing and the grille / intake inserts are named as light-unit and radiator-opening
materials and the mirror housings are body colour, so the paint shop paints every body panel.

Rollback: v1 file host/public/models/data/ccc_police.glb is unchanged, listed in archive.json as ccc_police_v1, and is
still the game's file. v2 goes to the game only after Edgar approves it.

Rebuild: `pip install bpy scipy` then `python3 recon/sedan/sedan_g1.py out.glb` (`--lo`, `--noao`, `--nokit`,
`--spec other_sedan.json`; `SEDAN_Q=` overrides the density). Gates: `python3 recon/sedan/gates.py out.glb ref.glb out.json`
(needs trimesh, rtree, networkx).
