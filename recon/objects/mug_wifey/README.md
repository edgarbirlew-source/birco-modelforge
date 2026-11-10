# WIFEY coffee mug: photo-to-3D test (non-vehicle)

First ModelForge run on a plain household object. Input: Edgar's 5 phone photos (2026-11-10) of a white
hand-thrown glazed mug with thin black "WIFEY" capitals, a US quarter on the counter in every photo.
**Private development result. Not published, not in any game.**

## How it was made
1. **Masks**: ISNet general-use (ONNX, CPU) on a loose box around the mug (`masks.py`). Model file goes in
   repo-ignored `.cache/isnet-general-use.onnx` (from the rembg GitHub release). GrabCut was tried first and failed on
   the bright sink/backsplash, so it is kept only as a fallback function.
2. **Shape**: parametric mug (`mugmodel.py`): rounded-square body (superellipse loft, taper, bulge, base fillet),
   swept D-handle (attach heights, reach, corner radius, width, thickness taper). Wall 6 mm and rim radius 3 mm are
   assumptions (silhouettes cannot see them).
3. **Cameras + scale** (`fit.py`, `refine.py`, `refine2.py`): one pinhole camera per photo; silhouette XOR loss plus the
   quarter's ellipse (24.26 mm circle on the counter plane) for metric scale. Scale is set only by the quarter, and only
   in photos where it is fully visible (p1, p2, p3). Final per-photo quarter scale factors agree within 1.1%:
   {'p1_front_WIFEY': 1.0104, 'p2_left_rim': 1.005, 'p3_handle_rear34': 0.9991}.
4. **Holdout**: p5 was never used to fit the shape. For p5 the shape is frozen and only its camera is solved, then
   the outline is scored. This is an independent check of the shape, not of the camera.
5. **Paint (R2)**: no photo pixels anywhere. Glaze is a clean PBR material (warm white, roughness 0.12). "WIFEY" is
   vector strokes (`build.py`): stroke ends were read off p1 and ray-cast onto the fitted body through p1's solved
   camera, 1.0 mm stroke width, 0.12 mm proud of the glaze. Interior coffee stain: not modelled (optional, skipped).

## Result
Size (body, no handle): height **113.5 mm**, width 89.5 mm (handle axis) x 87.8 mm.
Overall with handle: 130.4 x 88.2 x 113.6 mm. GLB: 53008 triangles,
parts `body`, `handle`, `decal_WIFEY`; materials `glaze_white`, `decal_black` (`out/mug_wifey.glb`).

| photo | role | outline IoU | mean outline error (px @750w) | (mm) | quarter used for scale |
|---|---|---|---|---|---|
| p1_front_WIFEY | fit | 0.923 | 5.8 | 2.2 | yes |
| p2_left_rim | fit | 0.961 | 3.1 | 1.1 | yes |
| p3_handle_rear34 | fit | 0.948 | 4.8 | 1.6 | yes |
| p4_handle_side | fit | 0.937 | 5.0 | 2.0 | no (partly hidden) |
| p5_blank_side | holdout | 0.975 | 1.9 | 0.7 | no (partly hidden) |

Evidence: `out/compare_photos.jpg` (photo | model at solved camera | outlines, green = photo, red = model),
`out/six_views.jpg`, `out/renders/`, `work/fit/fit.json` (all parameters and cameras), `work/masks/`.

## Known gaps (honest)
- **Fit vs independent**: p1-p4 scores are fit scores (those photos shaped the model). Only p5 is independent, and
  it is the easiest view (plain side, no handle). The handle has **no** independent check.
- The real mug is hand-thrown: dented lower body, slight lean, uneven rim. The model is a clean symmetric idealisation,
  which is why p1 (0.92) is the weakest fit; dents are visible in shading but not in outlines, so outlines cannot fit them.
- Handle: in-plane thickness converged to the 5 mm lower bound with a large corner radius; it reads thinner than the
  real handle in the front view. Optimiser (Powell) stalls on handle parameters; a better handle needs a smoother loss
  or a dedicated handle-profile fit.
- Quarter in p1 never fits better than ~3 px (reflection on the glossy counter likely enlarges the detected blob).
- Lettering is a hand-placed vector trace of one photo: letter positions are photo-derived, shapes are simplified.

Rerun: `python masks.py && python fit.py && python refine.py && python refine2.py && python build.py && python render.py && python compose.py`
(needs opencv, onnxruntime, trimesh, rtree, scipy, bpy).
