# Pink slide v4: full-resolution GPU depth from all 43 photos (2026-11-11)

Measured only. No template and no AI shape. Private, and not in the game. Workbench option `pink_slide_v4`.

## What changed from v3
- **All 43 photos are used, at full 4000 x 3000.** v3 used 34 photos at 2000 px.
  - The 9 photos v3 left out (P04, P05, P06, P12, P20, P27, P33, P35, P41) were each matched to the checked v3 camera solve and placed by PnP, using `scripts/localize.py`.
  - P05 and P06 are portrait photos with their own camera. P33 needed its cut-out redone, because the old one was inverted.
- **Camera model.** `scripts/build_fullres.py` writes `cameras_4000px/`, the full-resolution COLMAP text model of all 43 cameras.
- **Depth on a RunPod GPU.** The GPU route is job model `colmap_mvs`, code in `engine/gen3d/gpu/pod_colmap.py`. It runs COLMAP PatchMatch at full resolution, with geometric consistency at 3 px.
  - Each photo's depth sources are the 15 photos closest in view direction, between 4 and 60 degrees away.
  - Build photos never use a held-out photo as a source.
  - Fusion is run twice: build photos only, then all photos.
  - The run also saved the depth maps, so fusion can be redone without the GPU.
- **Outline check.** `scripts/carve.py` keeps a point only if it lies inside the slide's cut-out in at least 90% of the photos that frame it. The cut-outs are dilated by 25 px for this. This removed 17% of the points: table, shadow and stray points.
- **Mesh.** Statistical outlier removal, then denoise, then screened Poisson at depth 10, decimated to 150k faces with 10 Taubin passes. A face counts as measured if it lies within 1 mm of a measured point; the rest is filled in and shown blue.

## Results
| | v3 | v4 |
|---|---|---|
| photos used | 34 at 2000 px | 43 at 4000 px |
| fused points | ~0.15 M | 1.14 M (0.95 M after the outline check) |
| size | 202.5 x 90.0 x 74.9 mm | 197.8 x 90.3 x 76.4 mm |
| measured share of surface | 80.6% | 74.4% (the surface is bigger now: more of the sole and rim) |
| holdout outline IoU, 6 photos | 0.794 mean, 0.660 worst | 0.790 mean, 0.696 worst |

- **Holdout test.** The mesh is built from the 37 build photos only, then drawn from each held-out photo's own PnP camera (`holdout.json`, `evidence/holdout_sheet.jpg`).
  - In top and side views the outlines match closely.
  - The two sole-up holdouts, P27 and P41, are the worst. The sole is still only partly measured, so the mesh does not fill their outline.
- **GPU cost.** Run 3 cost $0.60 (L40, 52 min). Total on this object: $2.27.
  - Run 1 failed because the GPU's own camera solve folded the photos.
  - Run 2 worked, but its 1 px consistency threshold dropped most of the points.
  - The other attempts were setup failures, at a few cents each.

## Known problems (not finished)
- The **sole** is only partly measured. The 7 sole-up photos are weakly tied to the rest, because the slide was flipped and there are few photos per placement, so their depth adds noise along the bottom edge.
- The **lower edge** is lumpy, and the **left side colour** is darker. That is lighting, baked into the vertex colour.
- **Size** is 198 mm. The video in v1 gave 213 mm and v3 gave 202 mm. The quarter scale comes from one placement; the gap is not resolved.
