# Pink Crocs slide v5: closed model from the same 42 photos

v5 adds no photos. It uses the v4 GPU depth (all 43 photos at 4000 px, see `../gpu_v4/`) and fills what depth could not
measure from the slide's outline in every photo. The result is one closed solid with an open foot opening and a flat sole.

## How it is built
1. `hull.py`: voxel block (1 mm) carved by every photo's cut-out (kept if inside the outline in all but 3 photos), then
   carved by measured depth (a voxel goes when at least 3 photos, and 40% of those that see it, measured surface more
   than 5 mm behind it). Largest piece, smoothed, marching cubes.
2. `merge_hull.py`: hull surface points are added only where no measured point is within 1.5 mm, coloured blue.
3. `mesh_v5.py`: screened Poisson (depth 10), decimate to 120k faces, light Taubin. A face counts as measured when it
   lies within 1 mm of a measured point; otherwise it is filled-in (blue in the Workbench).
4. `v5_post.py`: only filled-in surface is relaxed (150 Laplacian/Taubin steps, weight 0 within 0.5 mm of a measured
   point); nothing below the table plane (z = 0 in the v3 frame).
5. `glb_v5.py`, then `../stills/scripts/glb_double_sided.py`.

No AI shape was needed: outline + depth closed every gap, including the sole.

## Numbers
| | v4 | v5 |
|---|---|---|
| closed surface | no (sole partly open) | yes, one piece |
| size (quarter scale) | 198 x 90 x 76 mm | 196 x 88 x 73 mm |
| measured share of the surface | 74% of a partial surface | 44.5% of the full closed surface (~27,600 mm2) |
| holdout outline IoU, 6 photos (rescored) | 0.875 mean, 0.762 worst | **0.897 mean, 0.809 worst** |
| holdout outline edge distance, mean of 6 | 47 px | 22 px |

Holdout: the mesh for the test is rebuilt from the 37 build photos only (`post_build.json`); the 6 held-out photos are
never used for cameras, depth, outline carving or mesh. Each is localised by PnP and the frozen mesh is drawn from it.

**Scoring fix.** The old `holdout.py` drew all triangles with one `cv2.fillPoly` call, which uses even-odd fill, so where
front and back surfaces overlap it punched holes in the model's silhouette. That undercounted every earlier result, and
closed models the most (v5 scored 0.63 with it). `holdout2.py` draws one triangle at a time. v4 is rescored with the same
fixed tool in `holdout_v4_rescored.json`; the v3/v4 numbers in older READMEs used the old tool.

Worst photos are still the sole-up ones (P27 0.817, P41 0.809): the sole edge is filled from outlines, not measured.
