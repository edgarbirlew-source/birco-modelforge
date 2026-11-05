# F-350 quality correction (2026-11-04): root causes, approach selection, candidate C

Status: **candidate C prototype. NOT APPROVED. Nothing released to the game; car-game is unchanged.** Gates A to D wait for Edgar. Cleanup pass on 2026-11-04: see `docs/F350_CLEANUP.md`.
Prototype page: https://claude.ai/artifact/V1vRdtpDgeb7nQ8dPfnDR6 (private). Evidence: `evidence/f350_correction/`.

## Rules read before work
- Rules of Engagement v1.6 with R22 (Drive `rules_of_engagement.md`, 19ZZkIfJN1psU-Swxre4HHefWYvD1qyq_), plus amendments 1.7 (R23) and 1.8 (R24).
- AgentBridge config (1KlaHn8bhg2Vr75aZCMAv8PLXVFT3_m-h) was read on 2026-11-04. **Gap:** it has no ModelForge entry, so no Drive folder for ModelForge resolves from it. Under the 2026-10-10 amendment, nothing was written to Drive.
- Delegation (R21) had no verified route this session:
  - The only Perplexity connector is Perplexity Computer, which imports dashboards and has no research tool.
  - There is no Grok Bot route.
  - Research and coding were therefore done directly here, which is permitted: "missing routes must not halt work".

## QC method (reusable for any object)
| Tool | What it does |
|---|---|
| `engine/qc/clay_render.py` (Blender workbench, run headless with Mesa EGL) | One flat clay colour with cavity shading, no textures and no gloss. Renders 7 review views, 8 close-ups (`CLOSE=1`), and every solved photo camera at the photo's exact size. |
| `engine/qc/photo_overlay.py` | Three panels: photo with marked landmarks, clay alone, clay over photo. Draws model and photo outlines; computes silhouette IoU when the photo is a cut-out. |
| `engine/qc/landmark_distance.py` | Distance from each photo-triangulated landmark (both sides) to the nearest model surface. Only landmarks marked in two photos are summarised. This is a floor, not a full score: a feature in the wrong place on a nearby surface still scores well, so read it together with the overlays. |
| `engine/qc/game_export.py` | Converts to the game frame (Y up, metres, front −Z, ground y = 0). Writes LOD0/1/2 and checks triangles, wheel nodes, size and open edges. |
| `engine/qc/game_loader_check.mjs` | Runs car-game's own `src/glb.js` parser and fitter **read-only** on a candidate. |

## Root causes (demonstrated)
| Model | Defect | Source shown by |
|---|---|---|
| Game asset `assets/vehicles/f350.glb` (sha ebd267) | Clean but the wrong truck | Its parametric builder's blueprint was read off the AI sheet and scaled to **2023** F-350 figures: 6.76 m length and a recalled 4.47 m wheelbase (the sheet itself gave 4.51 m). The published 2013 crew cab long-bed DRW is 6680 mm long, 2437 mm wide and 2029 mm high, with a 4368 mm wheelbase (auto123.com); edmunds gives 172.4 in. The sheet also drew a lifted truck on 1.01 m tyres. See the table below and `overlays/ov_game_*.jpg`. `build_f350.py` hard-codes absolute coordinates, so the blueprint cannot simply be re-dimensioned (a trial blueprint, `blueprint_photo_trial.json`, crashes the loft). Smoothing is not a cause: the known Catmull-Clark effect is about 1 cm (rule MF-R001), against errors of 20 to 30 cm. |
| Hunyuan3D-2 | Melted | Clay renders of `mesh_raw.glb` and the processed mesh are the same (`clay/cmp_close.jpg` rows 2 and 3), so the defect comes from the generator's surface extraction, not from our reduce, align or paint steps. |
| TRELLIS.2 | Crisp front; collapsed rear duals, slumped shell, wavy sides | The generator sees one photo and invents the hidden surfaces (`overlays/ov_t2_B.jpg`, which shows the driver side it never saw). The output was about 25 % too short and was stretched ×1.338 to length. Approach A (voxel remesh at 1.2 cm plus corrective smoothing) changed no landmark statistic (`clay/cmp_apA.jpg`). |

Game asset compared with the photo-measured values. Heights are measured above the front hub; z is measured from the front axle.

| dimension | game | photo | diff |
|---|---|---|---|
| wheelbase | 4.509 | 4.379 (published) | +13.0 cm |
| tyre radius | 0.505 | 0.405 | +10.0 cm |
| hood front edge | 1.110 | 0.888 | +22.2 cm |
| grille top | 1.105 | 0.781 | +32.4 cm |
| headlamp top | 1.055 | 0.757 | +29.8 cm |
| windshield top | 1.671 | 1.448 | +22.4 cm |
| roof | 1.720 | 1.539 | +18.1 cm |
| mirror head outer x | 1.460 | 1.314 | +14.6 cm |

The full list is in `landmarks/game_vs_photo_dimensions.txt`.

## Target configuration
Photo A (Nov 2024), which Edgar named as the benchmark on 2026-11-02:
- camper shell
- silver steel dually wheels
- aftermarket plate bumper with hoop bull bar
- smoked projector headlamps
- hood louvres and scoop

Photo B (2026: no shell, black wheels, larger tyres) is used only for body panels that did not change. The two configurations are not blended.

## Approaches (same checks for all)
| model | landmark median | p90 | > 10 cm | photo A IoU |
|---|---|---|---|---|
| current game asset | 5.4 cm | 12.4 | 19/78 | 0.801 |
| Hunyuan raw | 9.1 | 16.8 | 30/78 | 0.830 |
| TRELLIS.2 | 5.0 | 22.4 | 27/78 | 0.850 |
| A: TRELLIS.2 remeshed | 5.0 | 22.4 | 27/78 | not rendered |
| B: game parts warped | 3.3 | 9.9 | 8/78 | 0.905 |
| **C: B + photo-built parts** | **1.8** | 9.6 | 8/78 | 0.894 |
| G3 assembly (circular: built from these marks) | 0.6 | 6.7 | 2/78 | 0.899 |

**Choice: C.** It has the best landmark median with the same miss count as B, a clean, named, editable mesh, and it is the only approach that replaces the generic parts. Cost: $0, because everything ran on CPU here.

B's outline IoU is slightly higher than C's. C's new bumper wings and bull bar hoop are narrower than the old block bumper, which costs overlap in the lower front corner. That trade is accepted because the parts now match the photo.

## Candidate C
- **Builders:**
  - `engine/hardsurface/warp_game.py` (game parts → photo proportions)
  - `engine/hardsurface/f350_c.py` (assembly)
  - `engine/hardsurface/parts.py` (CSG part library)
- **Dimensions:** every dimension records its evidence in `candidate_C_dimensions.json`, marked M (measured), M1 (one photo), P (published) or I (inferred).
- **New parts:**
  - grille surround with two bars, dividers, mesh and Ford oval
  - headlamps with projector bowls, DRL and amber corner
  - plate bumper with wings, skid and hoop bull bar
  - photo-fitted hood surface from G3 / the hood benchmark, with new louvres and scoop
  - A/T tyres
  - 17 in steel dually wheels with five hand holes, 8 lugs and hub pilot; outer rear dish reversed
- **Inherited from the game body (re-proportioned):** cab, doors, windows, mirrors, flares, fenders, steps, shell and lights.
- **Materials:** PBR (paint, powder coat, chrome, steel wheel, rubber, glass and lenses). Geometry is identical in clay and materials mode.
- **Reproducibility:** a rebuild from the repository copies gives the same 118,953 triangles. GLB bytes differ between exports, so check by triangle count and renders, not file hash.
- **Game check:**
  - LOD0 has 47,705 triangles, LOD1 23,458 and LOD2 12,407.
  - Wheel nodes wheel_FL/FR/RL/RR are centred, each ≤ 6,412 triangles (cap 7,000).
  - The game's own loader accepts LOD0 with no flags; the current asset is flagged as 20 % too wide.
  - The game entry `20_edgars_f350` (L 6.76, r 0.5, axles −2.09/2.15) would need updating at release; that is a game-side change and was not made.

## Still wrong (not hidden by materials)
- Headlamp lenses are faceted slabs.
- Front fender corners are blocky.
- The hood front edge is a thin sheet with a step to the grille.
- The scoop and louvres are simplified.
- Mirrors, window outlines and the shell's side windows keep the game shapes.
- Lettering and the grille mesh would be texture work; they are not modelled.
- Many inherited game parts are open shells (listed in `game/f350_C_game_check.json`).
- Rear duals, cab back, shell back, bed floor and underside are not visible in either photo: inferred, not measured.

## Next actions
1. Rebuild the front fenders and headlamp lenses as photo-fitted surfaces, using the hood-benchmark method on the fender and lamp marks.
2. Rebuild the tow mirrors, and the window and shell window outlines, from their marks.
3. Run a TRELLIS.2 multi-view job (about $0.40) as a shape guide for the hidden rear and shell only, never as geometry.
4. Owner gates A to C on the prototype; then gate D: swap into the game only on Edgar's approval.
