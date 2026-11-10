# Dress shoe: photo-to-3D test (third object, 2026-11-10)

Edgar sent 10 phone photos of one black leather cap-toe oxford with brogue detail, laces and a stacked heel. The shoe
sits on a shoebox lid in a cluttered room. **There is no scale object in any photo, so the size is NOT measured.** The
length is set to an assumed 300 mm (about a men's US 10). Every millimetre value below is "assumed scale".

Private test. It is not in the game. The Workbench option is `dress_shoe` in the Objects group.

## Result

Scores are outline IoU: the model's outline at the solved camera against the photo's cut-out.

| Photo | Role | Outline IoU |
|---|---|---|
| s01_side_toe_right | fit | 0.880 |
| s02_top_toe_right | fit | 0.903 |
| **s03_front_low** | **holdout: shape frozen, only its camera solved** | **0.845** |
| s04_side_toe_left | fit | 0.923 |
| s05_top_toe_left | fit | 0.966 |
| s06_rear | fit | 0.896 |
| s07_lying_outer_up | fit | 0.939 |
| s08_sole_up | fit | 0.943 |
| s09_lying_inner_up | fit | 0.898 |
| s10_sole_oblique | fit | 0.784 |

The fit-photo scores are not an independent test, because those photos shaped the model. Only s03 is a test.

Sheets (built by `compose.py` into `out/`, which is git-ignored):
- `compare_photos.jpg`: photo, then the render at that photo's camera, then the outlines (green is the photo, red is the model).
- `six_views.jpg`: outer side, inner side, toe, heel, top and perspective.

Size at the assumed scale is 300 x 107 x 115 mm, with a heel of about 8 mm.

## Method

1. **`masks.py`** cuts the shoe out of each photo using ISNet with a crop box per photo. Thresholds are set per photo where the matte black leather melts into the black lid.
2. **`shoefit.py`** solves a camera per photo and carves a visual hull, alternating between the two.
   - Each photo has a prior on view direction.
   - In the 6 photos where the shoe stands on the lid, the camera is required to be above it. Without this, one top view had flipped to "seen from below", because a silhouette cannot tell the two apart. That tilted and fattened the shape.
3. **`lastfit.py`** fits a smooth parametric shoe (a "last") to the same cut-outs, re-solving the cameras in alternating rounds.
   - The shoe is 18 stations along the length. Each station has a lateral width, medial width, bottom height and top height.
   - Each cross-section is a superellipse, flat underneath.
   - A heel block is added.
   - The frame is the scene's up, levelled on the shoe's own heel and ball.
   - The carved hull looked like a lumpy box even with fair scores, so it is used only to start this fit.
4. **`build.py`** builds the parts in the shoe's frame from the fitted stations.
   - Upper: spline-smoothed.
   - Foot opening: traced on s05 and ray-cast onto the fitted surface, cut with a rolled edge, then a black lining and a silver-grey insole.
   - Welt sole, a stacked heel with a rubber top-lift, laces with eyelets and a bow.
   - Toe-cap seam and brogue dots: traced on s02, s04 and s05, then ray-cast through those photos' cameras.
   - Paint is plain PBR materials. **No photo pixels are used.**
   - The model is about 58k triangles (LOD0 is under 100k).
5. **`render.py`** renders in Blender (bpy) at every solved camera, plus the six views. **`compose.py`** builds the sheets. **`overlay.py`** draws the outline check.

Rerun:

```
python masks.py
python shoefit.py
ROUNDS=4 LAM=0.02 python lastfit.py
cp work/last/last.json /tmp/l.json && LAM=0.08 WARM_LAST=/tmp/l.json ROUNDS=2 python lastfit.py
python build.py && python render.py && python compose.py
```

The camera fit in `shoefit.py` was run in stages with `WARM=` and `RESEARCH=`; see the docstrings.

Needs: numpy, scipy, scikit-image, opencv, trimesh, onnxruntime (the ISNet model is in `.cache/`), fast_simplification and bpy.

## Known gaps (judge by the sheets, not by the numbers)

- **Shape is crude.**
  - The rear is too tall and boxy, and the heel back is flat.
  - The waist pinches in the top view.
  - The toe is a little pointed. The real cap toe is rounder.
  - The model has no heel spring or counter shape.
  - 18 stations with 4 numbers each cannot hold those details.
- **The heel is too low**: about 8 mm against the real stacked heel of about 25 mm. The heel block sits inside the silhouette, so the outlines barely constrain its height.
- **Cameras are only partly consistent.**
  - s10 scores lowest at 0.78.
  - The holdout front view is 0.84, against the carved hull's 0.90.
  - The smooth shape trades outline score for looks.
- **Brogue lines, the toe-cap seam and eyelets** are traced by hand on one photo each. Their placement is only as good as that photo's camera.
- **No colour or texture capture**: there are no creases or wear. The material is one glossy black leather.
