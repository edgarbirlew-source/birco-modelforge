# F-350 whole-truck prototype (Phase 2, G1 + G2), 2026-11-02

**Status: prototype, not approved.** Not a scan, not dimensionally certified, not released to the game, no deployment.
The milestone met is "one coherent truck in one coordinate frame with visible uncertainty and shared panel interfaces".
Owner visual approval is still required before any production use.

The four tracks are kept apart on purpose:

| Track | Status |
|---|---|
| Research (G1 solve, method) | Working; one acceptance test fails (T1, below) |
| Interactive prototype (workbench) | Working: https://claude.ai/artifact/43noZQ8s7DW4XjiMZ14SQV, versions "whole truck G2" (2024) and "G2 2026" |
| Geometry quality | Coarse envelope. Front and cab sides are photo-constrained; rear, roof top, underside are inferred or unknown |
| Production | Not ready, not approved, not released |

## Evidence used

| Source | Kind | Used for |
|---|---|---|
| Photo A, `20241127_081836.png` (Drive 1zm0tuR_8cwYWiDd9EcNw1QngBbI9AiIs) | Actual owner photo, Nov 2024, passenger front 3/4, background removed (crop of a 4000x3000 frame) | Camera A, 2024 configuration (camper shell) |
| Photo B, `20260501_065024.jpg` (Drive 1PTdjyvvi1JsJJ8SlntAYMBGo0ERbNjUp) | Actual owner photo, May 2026, driver side | Camera B, body proportions only (no shell, other wheels) |
| Wheelbase 172.4 in, width 79.9 in (edmunds.com, secondary) | Manufacturer reference figures | Scale priors only, listed in the record |
| AI reference sheets and synthetic views | Not photos of this truck | Not used as evidence |

Three larger originals could not be retrieved; file IDs, sizes and every failure message are in
`evidence/whole_truck/photo_recovery_receipts.json`. No access control was bypassed and no new photos were requested.

## G1: one global solve

`recon/global_solve.py`, marks in `fixtures/f350/global_marks.json` (45 points marked in at least one photo, plus 19 named
candidates listed as not visible in either photo and not invented; per-photo wheel marks and hood-child corners on top). Output: one versioned object record
`evidence/whole_truck/f350_object_g1.json` (`modelforge.object/f350`, version `g1-2026-11-02-6adb00e1`) holding both
cameras, 3D points with covariance, curves, scale priors, stated assumptions, provenance and uncertainty.

- Joint least squares over both cameras (rotation, position, focal length near the EXIF value) and all points; 176 pixel
  observations, 154 parameters, chi-square 31.4, nothing at a bound.
- Camera A sits 3.5 m to the passenger side and 2.0 m ahead of the front axle; camera B 4.5 m to the driver side.
- Left/right symmetry is used because A sees the passenger side and B the driver side. **"Two views" therefore means one
  view of each side joined by symmetry**, not two views of the same physical point. Asymmetric items (fuel door, step bars)
  are marked as such.

| Evidence class | Points | Typical 1-sigma (x / y / z, cm) |
|---|---|---|
| Two views (A + B through symmetry) | 32 | front and cab 3-5 / 2-5 / 2-9; rear doors and bed 5-13 front-to-back; fx4 decal 33 |
| One view + centreline | 1 (Ford oval) | 0 / 4 / 4 |
| One view + symmetry | 1 (grille top corner) | 4 / 5 / 3 |
| One view + stated assumption | 11 (grille bottom, headlamp inner, taillights, bed rear, fuel door, shell windows) | headlamp inner x 18-19; rear items z 15-30 |

Scale rests on the published width prior; using the wheelbase alone instead moves front points by up to about 15 cm
(`scale_source_swing_cm` per point). Nine sensitivity runs (focal, principal point, side flatness, rake, looser
assumptions, no step bars, wheelbase-only scale) are stored in the record.

## G2: one coherent body

`recon/g2_assembly.py`. The body is a set of cross-section lattices in the G1 frame. A panel is an index range of a
lattice, so neighbours share the same boundary points. Every vertex carries an evidence class (green measured, amber
inferred, red unknown), exported as vertex colours.

- 2024 configuration: 50 meshes (cab, hood, cowl, windshield, roof, A-pillars, four doors with glass, fenders, grille
  surround, headlamps, bed sides, bed front, tailgate, camper shell, four flares, tyres incl. duals, mirrors, step bars,
  bumpers, and the hood's children: 8 louvres and the scoop). 2026 configuration: 49 (no shell, 2026 tyres).
- The hood is the hood benchmark surface refitted with the G1 cameras.
- 43 named shared interface curves found automatically (two or more coincident points), every one within 0.83 mm.
- Scoop and louvres are hood-attached children, added after the hood interfaces passed.
- `edit_hood` checks every seam the hood shares and refuses an edit that moves a seam more than 2 mm next to a
  photo-verified neighbour; an accepted edit rebuilds only the hood and its children.
- Output: `evidence/whole_truck/f350_g2_2024.glb`, `f350_g2_2026.glb`, `f350_g2_assembly.json`.

Known rough areas: shell top underestimated (coloured unknown), scoop and bumpers are boxes (inferred), 2026 rear track
unreliable (rear hub weakly seen from B), B tyre-top mark about 30 px high.

## Tests (`tests/whole_truck_test.py`, full output `evidence/whole_truck/whole_truck_test_log.txt`)

14 pass, 1 fail, 2 reported.

| Test | Result |
|---|---|
| T1 synthetic recovery, two-view median <= 2 cm | **FAIL**: 2.73 cm median, 12.7 cm max (one-view 8.98 cm); 100% within 2.5 sigma |
| T1 one-view points carry larger stated uncertainty | PASS (25.6 vs 8.3 cm) |
| T2 real-photo hold-outs inside the predicted 90% region | PASS: 98% of 66 informative cases; median miss 1.2 cm |
| T3 shared interfaces <= 2 mm; touching panels named; no penetration > 4 mm | PASS (43 interfaces <= 0.83 mm) |
| T4 hood edit validation (5 checks) | PASS: +1.5 mm accepted; +5 cm refused naming hood/fender_R and hood/cowl; neighbours unmoved |
| T5 two-view landmark reprojection <= 1.5 cm median per photo | PASS. One-view residuals reported separately: a single observation fits itself, so zero is not evidence |
| T6 COLMAP control | PASS, **synthetic only, not real-truck validation** |
| T7 configuration checklist | Every item present; owner visual approval pending. Bumpers present but not traced |
| T8 no new regression | PASS. Two failures that already exist on origin/main 5d3c6e7 with identical output: `recon_loft_test.py` 15/17 (V1 config waviness and mirror/glass penetration, the known V1 defects) and `photo_room.test.mjs` 61/62 (cluttered stress room) |

Other suites: hood bench 8/8, hull 14/14, workflow 8/9 + 1 known defect, inference mock 13/13, studio 16/16,
arch room 37/37, ppm design 45/45, workbench browser check 17/18 + 1 known defect (whole-truck steps all pass).

No completion percentage or outline-overlap score is given for G2: neither measures geometric accuracy.

## Outputs

- Per-photo overlays (evidence colours, white shared seams, cyan marked landmark joined to the red model point):
  `evidence/whole_truck/overlay/overlay_A.jpg`, `overlay_B.jpg`.
- Renders: `evidence/whole_truck/renders/` (8 views, evidence colours, plus clay and evidence contact sheets).
- Workbench screenshots: `evidence/whole_truck/workbench/`.
- Landmark residuals: `fit.residuals` in the G1 record. Hold-outs: `t2_holdouts.json`. Checklist: `t7_configuration_checklist.json`.

Reproduce (Python with numpy, scipy, opencv, trimesh; Blender bpy only for renders):

```
python recon/global_solve.py fixtures/f350/global_marks.json OUT          # G1 record
python recon/g2_assembly.py fixtures/f350/global_marks.json OUT/f350_object_g1.json OUT
python recon/g2_overlay.py fixtures/f350/global_marks.json OUT/f350_object_g1.json PHOTO_DIR OUT
THREE_DIR=<three package> V2_GLB=<v2 parts glb> python tests/whole_truck_test.py fixtures/f350/global_marks.json OUT/f350_object_g1.json OUT --regression
```

## AgentBridge

AGENTBRIDGE_CONFIG.txt was re-read before the Drive work. It has no ModelForge route and no Grok route. The file is
read-only to this connector; Edgar (organizer of the BIRCO drive) is the only maintainer who can add them. No work was
delegated to Perplexity or Grok, because neither route exists. The proposed lines are in docs/STATUS.md.

## Blockers and next action

1. T1 fails its 2 cm target: the solve is only as good as hand-marked pixels on two photos, one of each side.
2. Rear, roof top and underside are inferred or unknown; nothing in the two retrieved photos constrains them.
3. Three larger photos are blocked by connector size limits (receipts above).
4. AgentBridge routes need the owner.
5. Next action: owner visual review of the overlays and the workbench G2 views; then tighten the rear with the
   Sep 2024 photo if it can be retrieved, and replace the boxed scoop and bumpers with traced shapes.
