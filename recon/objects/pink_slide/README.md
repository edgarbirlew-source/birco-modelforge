# Pink slide: first MEASURED photogrammetry object (2026-11-10)

Edgar filmed a pink Crocs slide with a charm, with a US quarter on the table beside it. There are two phone videos in
Drive `04 Evidence and Tests/Test Videos` (`20261110_071311.mp4`: 58 s, high ring; `20261110_071421.mp4`: 78 s, low ring).

This is the first object built the way Edgar asked after the dress-shoe verdict: **surface from measured points only, no
template, no silhouette carving.** Private test. It is not in the game. The Workbench option is `pink_slide` in the
Objects group.

## Result

| | value |
|---|---|
| Size (quarter scale) | **213.4 x 95.9 x 79.6 mm** (L x W x H, measured to the outermost surface) |
| Scale source | quarter (24.26 mm) found in 23 top-down frames of video 1: 76.46 mm per model unit, per-frame spread 3.8%, mean +/- 0.8% |
| Measured surface | **88.5% of the mesh area** lies within 1 mm of a measured point (`measured_surface` part, scan colour) |
| Filled-in surface | **11.5%** has no measured point within 1 mm (`filled_in_surface` part, shown blue): the underside edge of the sole, inside the strap tunnel, and small gaps |
| Holdout outline match | **IoU 0.879 mean, 0.816 worst, over 16 frames never used to build** (table below) |
| Triangles | 92,589 (under the 100k LOD0 rule) |

Surface that was never seen (the sole bottom, where it sits on the table) is **left open**, not invented.

## How it was made (all CPU, $0)

1. `select.py`: frames at 6 fps; the sharpest frame in each 0.5 s window is kept. **32 frames in 8 two-second blocks (4 per video) are held out** and never used for cameras, depth or mesh.
2. `sfm2.py` (pycolmap 4.2.1): SIFT features, matching of neighbouring frames plus every 4th frame against all, incremental SfM. Video 1: 99/99 frames solved, 66,719 points, 0.55 px reprojection error. Video 2: 135/141 frames, 0.69 px.
3. `masks.py`: GrabCut cut-out seeded from strongly pink pixels. The masks are used only to choose which pixels to measure and to score holdouts. **They never shape the surface.**
4. `prep2.py`: object points are sparse points that land inside the cut-out in at least 80% of the frames that see them. The table plane comes from RANSAC on the surrounding points.
5. `dense.py`: for every frame, two neighbours 5 to 22 degrees away are rectified and matched per pixel (OpenCV SGBM), giving one depth per pixel. Video 1 gave 38M raw points.
6. `quarter.py`: each frame is warped to a top-down view of the table plane. An ellipse is fitted to the quarter; its radius sets mm per unit.
7. `fuse.py`: a 0.75 mm voxel survives only if **at least 4 different reference frames** put a point in it (multi-view agreement). This is followed by outlier removal, dropping table-level points and keeping the largest cluster. Normals point towards the measuring cameras.
8. `denoise.py`: local plane projection (k = 80, 3 passes) removes stereo noise. Points moved 0.33 mm median, 1.03 mm p95.
9. `mesh.py`: screened Poisson (depth 9). Any surface more than 3 mm from a measured point is deleted. The mesh is decimated to under 100k triangles, then given 10 Taubin passes (0.75 mm p95 move). Each face is classed as measured (centroid within 1 mm of a measured point) or filled.
10. `holdout.py`: each held-out frame gets its own camera by matching its SIFT features to the solved 3D points of nearby frames (PnP, thousands of inliers). The frozen mesh is drawn from that camera, and its outline is compared with the frame's cut-out.
11. `glb.py`: exports two parts in metres, Y-up. `render.py` draws the sheets.

## Holdout (video 1, frames never used to build)

| frame | IoU | frame | IoU |
|---|---|---|---|
| A_0037 | 0.881 | A_0210 | 0.913 |
| A_0042 | 0.890 | A_0213 | 0.926 |
| A_0045 | 0.890 | A_0215 | 0.932 |
| A_0046 | 0.892 | A_0217 | 0.937 |
| A_0124 | 0.888 | A_0297 | 0.841 |
| A_0127 | 0.889 | A_0299 | 0.840 |
| A_0130 | 0.861 | A_0303 | 0.831 |
| A_0134 | 0.837 | A_0304 | 0.816 |

What the misses are (`evidence/holdout_sheet.jpg`; green is the photo cut-out, red is the model):
- The model's base edge sits 2 to 4 mm outside the real sole edge in the side views. This is leftover filled-in surface at the table line.
- In some frames the cut-out itself is wrong: GrabCut notches at the strap edge and the charm. That lowers those scores without the model being at fault.

This is a test on unseen frames from the **same video**, so it is not an independent capture.

## What did not work (recorded, not hidden)

- **Video 2 (low ring) could not be joined to video 1.** Matching found zero shared details between the two videos. The slide was most likely picked up between them, and the low views see a different background. Its depth was also noisier: grazing views of the glossy table gave doubled strap edges and false heel spikes. Joining it by shape-fitting (ICP) gave a 0.54 mm median agreement but a visibly doubled heel. **It is therefore left out of the mesh**, and its frames are not used as a test, because tying them to the mesh would need the same shape-fit. The model is built from video 1 alone.
- Vent holes are measured as dimples, not cut through. The cameras rarely see through them.
- The strap's inside (the tunnel over the toes) is mostly filled-in (blue).

## Capture advice for the next object

The high ring (video 1) is what worked. One continuous video in two rings, high and mid, **without moving the
object** between rings, would let both rings share one camera solution. Keep the quarter flat and fully in view.

## v2 (2026-11-10, after Edgar's review: "not a finished product, very crappy")

Same video, same cameras. `dense_mv.py` computes depth for each frame from 6 neighbouring frames and keeps a
pixel only where at least 3 of them agree within 0.6%, then averages them. `fused_combo` adds v1 points only where v2 has none
(the sole sidewall). Workbench option `pink_slide_v2`.

- Better: broad surfaces (strap, footbed) are smoother, and the vent holes come out as real holes.
- Worse: crumbs remain where v1 points fill gaps, and the sole bottom is still broken. Holdout outline IoU **0.857 mean, 0.789 worst**
  (v1: 0.879 / 0.816). 83.9% of the area is measured.
- Building OpenMVS (a proper multi-view stereo tool) from source was blocked in this session.

Conclusion: the 1080p compressed video limits quality. The next capture should be 40 to 60 still photos, flash off,
in steady even light, on a matte patterned surface, with the object never moved.

## v3 from still photos (2026-11-10, Drive `04 Evidence and Tests/Test Pictures/Pink Croc Slide`)

There are 43 photos at 4000 x 3000 (Galaxy Z Fold8 Ultra). P33 was dropped because it is underexposed and its cut-out
failed. Six photos were **held back and never used**: P04, P12, P20, P27, P35, P41. The remaining 36 were built from.
Workbench option `pink_slide_v3`. The code is in `stills/scripts/`, the records are in `stills/*.json`, and the
pictures are in `stills/evidence/`.

| | value |
|---|---|
| Size (quarter scale) | **202.5 x 90.0 x 74.9 mm** (the video v1 gave 213.4 x 95.9 x 79.6; the two disagree by about 5%, see below) |
| Scale | Quarter found in P00, P01 and P02: radius agrees within 0.12% across the 3 photos, giving 47.94 mm per model unit |
| Measured surface | **80.6%** of the area is within 1 mm of a measured point. The other 19.4% is filled in and shown blue |
| Holdout outline match | **0.794 mean, 0.660 worst** over 6 held-back photos. The upright views score 0.79 to 0.89; the sole views score 0.78 and 0.66 because the sole bottom is open |

How it was made (CPU, $0):

1. Cut-outs: GrabCut seeded from pink pixels.
2. The slide was turned over between sets, so the camera solve can only use the slide itself.
   - Plain SIFT linked only 5 photos.
   - SuperPoint + LightGlue (ONNX models from the fabio-sim/LightGlue-ONNX v2.0 release, run on the CPU) on greyed-background crops placed all 34 build photos at 1.25 px reprojection error.
3. Check against the table: a separate whole-scene solve finds the groups of photos where the slide sat still. Within each group, the slide-to-table rotation stays within 0.5 to 3.3 degrees.
4. Scale: table points are triangulated with the slide-solve cameras for placement P00 to P07, and a plane is fitted. The quarter's outline is projected back onto that plane and a circle is fitted.
5. Depth: plane sweep with NCC (15 px window, 160 planes, best 3 of up to 6 neighbours) for each photo. A point is kept only if 2 or more other photos' depth agrees within 1%.
6. Mesh: denoise, screened Poisson at depth 9, delete anything more than 3 mm from a measured point, decimate to 95k triangles, then Taubin smoothing. Faces are classed as measured or filled.

What did not work (recorded, not hidden):

- **The six sole-up photos (P26, P28 to P31, P42) could not be locked in.** Their only links to the other photos are 15 to 120 matches. Their points landed about 1 cm off as a false curl at the heel (`evidence/sole_photos_misplaced.jpg`).
  - A re-solve with a second matcher (DISK) added flipped P07 by 166 degrees against the table check.
  - A shape fit (ICP) wanted an 11 degree, 33 mm move, but only 37% of points ended up within 2 mm.
  - Neither is trustworthy, so those photos are left out. **The sole bottom is open.**
- The held-back sole views suggest the model is about 1 cm short at one end, which fits the 5% size gap with the video. A second quarter check on placement P09 to P22 failed: the quarter is seen only at grazing angles there. **The true length is therefore uncertain between about 202 and 213 mm.** The sole is marked size "12 C13".
- The charm side of the strap (the left side in the views) is noisy, with doubled rims around the vent holes.
- Plain pink foam gives stereo matching little to lock onto.

Capture advice that would fix the sole:

- Lay the slide on a patterned sheet, such as newspaper. Every placement is then locked by the background, as P00 to P07 were.
- Take about 20 photos per placement, one every 15 to 20 degrees, rather than 6 to 8.
- Keep the quarter flat and in view in every placement.
