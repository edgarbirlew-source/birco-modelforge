# BIRCO HD crew-cab base, fitted to the owner's truck (kit_hd_01)

**Status:** review only. Not in the game, not public (R6: Tom verifies, Edgar approves first). Not a certified replica.

## Why this exists
(Updated 2026-11-10: the 2026-11-09 wording "licensing is off the table" is superseded. Edgar's PROJECT HEAD: development continues privately, every asset keeps a source and licence record, and Edgar reviews the rights for the intended uses before any public release; see docs/ASSET_RECORDS.md.) At the time, licensing a carmaker's design was set aside (Edgar, 2026-11-09). Free models of a modern dually are either branded,
old, or the wrong truck (see `/mnt/project-files/truck_kit_pilot/free_pickup_candidates.jpg`). So the base is our own:
a parametric heavy-duty crew-cab dually body (`engine/kit/body_hd.py`) whose numbers come from the owner's truck, then the
normal kit pipeline (paint, wheels, lift, accessories) dresses it.

- **Own geometry, no brand features.** No emblem, no badge text, no carmaker grille pattern. The grille is a generic
  horizontal-bar insert with a centre post; the headlamps, mirrors, bumpers and hood scoop are generic shapes.
- **It still looks like the owner's truck** because the shape is fitted to the owner's two photos: the 58 points of the truck
  solved in 3-D from the photos (evidence/whole_truck_g3) and the outline of the truck at each photo's solved camera.
- **Reusable.** Another owner's crew-cab dually gets a new `body.json` (same code, their numbers). Other body types
  (single cab, SRW, SUV) are new parameter sets or small additions to the same code.

## Files
| What | Where |
|---|---|
| Body generator | `engine/kit/body_hd.py` (manifold3d CSG; lofts, plan and side extrusions) |
| Base (owner-fitted numbers) | `library/bases/birco_hd_crewcab_drw_01/body.json`, `base.glb`, `base.json` |
| Camper shell accessory | `accessories/camper_shell_cab_high.json` (new category `camper_shell`) |
| Owner recipes | `kit/recipes/owner_truck_nov2024.json` (stock wheels, shell), `owner_truck_may2026.json` (35 in tyres, black wheels, 2 cm lift) |
| Photo check | `engine/kit/photo_fit.py` (outline overlap, outline distance, landmark distance, colour render at the photo camera) |
| Tests | `tests/kit_hd_test.py` (all pass, `tests.json`) |

## Likeness to the owner's truck
| Setup | Photo outline overlap (IoU) | Photo outline within 2 % of image height | Owner points: median / p90 / within 5 cm |
|---|---|---|---|
| Nov 2024 (camper shell, stock wheels) | **0.914** | 0.77 | **1.2 cm** / 8.4 cm / 78 % (58 points) |
| May 2026 (35 in tyres, black wheels) | photo B has no cut-out yet | n/a | **1.0 cm** / 6.7 cm / 83 % (52 points, shell points skipped) |

Largest point misses: rear mud flap (not modelled, 19 cm), headlamp inner top (that solved point is uncertain, 14 cm),
camper shell roof (12 cm), rear door crease (11 cm). Outline misses are mostly at the front corner of the far side
(mean 51 px there vs 10 to 18 px elsewhere on a 1590 px photo).

Images: `colour_nov2024.jpg`, `colour_may2026.jpg` (photo | our model rendered at the photo's camera | model over photo),
`overlay_*.jpg` (cyan = model outline, pink = photo outline), `side_by_side_*.jpg` (silhouettes).

## Fit checks (kit pipeline)
Both recipes build deterministically and pass wheel clearance (worst 34 mm Nov, 19 mm May, limit 15 mm with 25 deg steer and
75 mm bump), ride height, budget (about 23k triangles) and accessory attach (shell sits on the bed rails, clears the cab).

## Known gaps (next steps)
1. Surfaces are still faceted and boxy next to the real truck (hood edge, fender shoulders, mirror heads). Next: rounder
   sections and more of them on the hood, fenders and cab corners.
2. The far-side front corner still sticks out about 3 % of the photo height.
3. Wheels are the kit's parametric wheels: right size, not the owner's exact wheel design.
4. Photo B needs a cut-out so the May 2026 setup gets an outline score too.
5. Decals and the light bar are not on the owner variants yet.
