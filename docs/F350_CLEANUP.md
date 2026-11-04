# F-350 Candidate C: final geometry cleanup (2026-11-04)

Status: **PROTOTYPE, NOT APPROVED.** Nothing was released to the game, and car-game is unchanged.
The baseline Candidate C is kept as it was: `evidence/f350_correction/f350_candidate_C.glb` (31 parts, 118,953 triangles).
The cleaned model is `evidence/f350_correction/cleanup/f350_candidate_C_cleanup.glb` (36 parts, 134,636 triangles).
All the evidence below is in `evidence/f350_correction/cleanup/`.

This pass did not redesign the truck. The proportions, wheelbase, roof, cab and shell are unchanged:
- The landmark median stays at 1.8 cm. p90 went from 9.6 to 9.5 cm, and the count over 10 cm stays at 8 of 78.
- Photo A silhouette IoU is 0.894, the same as before.
- Overlays are in `overlays/`.

## How it was checked
- **Mesh audit:** `engine/qc/mesh_audit.py IN.glb OUT`. Topology is judged on positions, so vertices split only for shading are welded first. For each part it reports:
  - open boundary edges and loops, with the perimeter and centre of each loop
  - non-manifold edges, duplicate faces and zero-area faces
  - winding, and closed parts with flipped normals
  - for every pair of closed parts: the share of sampled surface inside the other part and the maximum depth. Up to 12 mm counts as seated contact; deeper counts as an intersection.
- **Clay and wireframe:** `CLOSE=1 WIRE=1 clay_render.py` renders every edge drawn on flat clay, with no materials. There are 12 close-ups: front_corner, headlamp, grille, hood, bumper, windshield, roof, shell, rear_arch, rear_duals, front_arch and door_side.
- **Before/after sheets:** `compare/cmp_*.jpg`. Each sheet has four rows: before clay, after clay, before wire, after wire.

## Audit totals (before -> after)
| | before | after |
|---|---|---|
| open boundary edges (loops) | 739 (22) | **0 (0)** |
| non-manifold edges | 1,304 | 75 (explained below) |
| zero-area faces | 1,344 | 24 (needle slivers, explained below) |
| closed parts with inverted normals | 10 | **0** |
| duplicate faces | 0 | 0 |
| intersections deeper than 12 mm | 2 (door trim in rear bumper, shell rear window in shell) | **0** |

## Defects found and repaired
| Where | Defect | Repair |
|---|---|---|
| Hood to fenders (both sides) | A 15 to 20 cm open strip into the engine bay between the photo-fitted hood edge and the fender crest. The game hood it replaced was wider. | New `fender_top_L/R` panels follow both edges, leave a 5 mm shut line at the hood, and close down onto the headlamp top. |
| Hood to grille | An open slot between the grille surround top and the hood front edge. | New `grille_shroud` panel runs from behind the surround ring, flush with its top, back under the hood lip. |
| Hood front | The photo-fitted hood folded at its front lip, which showed as shards and a crumple at the front right. | The hood was re-skinned from its own surface: sampled on a 2 cm grid, lightly smoothed, and rebuilt as one closed panel with a crisp outline and a front lip down to the hood-corner mark. Heights match the old hood to within 1 to 6 mm. Louvres and scoop are unchanged. |
| Headlamp to fender | The lamp's outer corner stood 4 cm proud of the fender side, which read as a slab. | The outer corner was set flush at x = 1.00. The mark was 1.037 ± 0.056, so this is 0.7 sigma. The housing now tucks inside the fender side. |
| Rear dually fenders and body arches | Single-sided paper-thin sheets with open arch edges: 120 open edges per fender and 409 on the body. | Given real thickness (fenders 12 mm, body 8 mm, glass 5 mm, tailpipes 3 mm) with walled rims, so the arch lips are crisp and the parts are closed. |
| Rear wheel wells | Looking up through the dually arch showed the frame and the back of the fender. | New `well_liner_L/R`: an arc 9.5 cm above the tyre, cut back where the underside box already fills the well. This is **inferred**: it is not visible in either photo. |
| Wheels, steps, mirrors, tail lights, rear bumper | Collapsed faces and touching CSG vertices (1,300+ non-manifold edges after welding). | Coincident positions welded, collapsed and duplicate faces dropped, positions unchanged (`clean()` in `f350_c.py`). |
| 10 closed parts | Inverted normals, from a double flip after mirroring. | The double flip was removed (trimesh already flips winding on a mirror). |
| Door trim | Tailgate strip fully buried in the rear bumper (26 mm deep). | Removed (it was invisible). |
| Shell rear window | Sat 2 cm inside the shell's back, so it was hidden. | Moved out 22 mm onto the surface. |

## Remaining exceptions (measured, not hidden)
- **Rear duals:** 35 non-manifold edges in each rear wheel group. The reversed outer dish's shell touches the hub face at one plane, inside the wheel. This contact has zero gap and is not visible.
- **Body:** 5 non-manifold edges where two walled rims of the old body cut meet: at the centreline under the grille (y 0.335) and at both cowl corners.
- **Needle slivers:** 24 zero-area slivers (badges 12, headlamps 6 + 6). Their three vertices are distinct, so removing them would open holes; they render as nothing.
- **Seated contacts, both ≤ 12 mm and intended:**
  - window frames on the cab glass, 2 mm
  - the cab-back trim strip on the shell front, 10.8 mm
- **Still simplified (from the earlier report):**
  - The headlamp face is a faceted lens patch.
  - At the front end of the right fender-top panel there is a small fold where it drops to the lamp top (visible in `cmp_front_corner.jpg`, headlamp close-up).
  - Mirror heads and window outlines keep their simple shapes.
  - Lettering and grille mesh are texture work.
- **Inferred, not measured:** rear duals, cab back, shell back, bed floor, underside and the new well liners.

## Intentional open boundaries
None remain. Every part is now closed.
The single-sided panels that used to be open (body skin, rear fenders, cab and shell glass, tailpipes) were open by construction, not torn. They are now solid, and the audit lists none.

## Game readiness (read-only check; nothing swapped)
- The game build is `SEC=32 BLOCKS=0 HOOD_FACES=2500 HOOD_STEP=0.04`, exported with `LOD0=0.83`.
- Triangles: LOD0 49,831, LOD1 28,482, LOD2 13,592.
- Four wheel nodes, each ≤ 7,000 triangles.
- The new wheel-well liners are deliberately not named `wheel*`, because the game spins any node with that name.
- car-game's own loader accepts LOD0 with no flags (the result is in `game/`).
- The game entry `20_edgars_f350` would still need its dimensions updated at release. That is a game-side change and was not made.

## Reproduce
```
python engine/hardsurface/f350_c.py <warped game base> out.glb dims.json      # high-res
SEC=32 BLOCKS=0 HOOD_FACES=2500 HOOD_STEP=0.04 python engine/hardsurface/f350_c.py <base> game.glb
LOD0=0.83 python engine/qc/game_export.py game.glb outdir f350_C3
python engine/qc/mesh_audit.py out.glb audit
```
