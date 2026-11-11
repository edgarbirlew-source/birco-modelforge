# Pink Crocs slide v7: one surface fitted to all photos at once (rejected, v6 stays)

Tried after Edgar asked whether we learn or guess. The idea: the depth matching used in v4-v6 does badly on plain pink foam,
so fit one surface to every photo at once instead (2D Gaussian surfels, hbb1/2d-gaussian-splatting, GPU job model `gs2d`,
engine/gen3d/gpu/pod_2dgs.py, job jobs/pink_slide_gs2d_1 on mf-gen-jobs).

What happened:
- The fit ran (30k steps, 1500 px, L40S, $0.82; setup failures before it ~$1.2, all fixed in pod_2dgs.py).
- 2DGS's own mesh step came out empty: open3d's ScalableTSDFVolume returns empty meshes in these builds. We mesh the exported
  fitted depth ourselves (`gs_points.py` + `gs_hullclip.py` + `gs_poisson.py`).
- **Finding:** each photo's fitted depth agrees with the others within ~0.25 mm (median), except P16 (7 mm), P17 (4 mm) and
  P31 (22 mm), whose camera positions are wrong (`photo_disagreement_mm.json`). Those three are left out of v7. They were part
  of v4-v6 too.
- Flaps of the fit outside the slide are trimmed by the photo outlines (same carve as v5).

Result (`evidence/v6_vs_v7.jpg`, Workbench option `pink_slide_v7`): rougher than v6, with tears at the charm and ragged edges
at the sole. Not better, so v6 stays the current version. No holdout run for a rejected candidate.
