# MF-KATHY2c3: supercar recess detail (side intakes, bonnet vents)

Owner orders: OWNER-REQUEST-MODELFORGE-20261121-0650 and -2158 (CCC cars first).

## What this step does
`recon/kathy/detail_fit.py` runs inside `python -m recon.kathy.hull_fit` after the section fit (MF-KATHY2c2);
`MF_DETAIL_FIT=0` turns it off.

- Outlines cannot show a recess, but the renderings shade it. A recess is a dark opening (mean V <= 62) fully
  enclosed by body paint, 150 to 2,500 px, at most 60 px on a side. Glass (larger, lighter) and lamps (bright) are
  left alone.
- Found in the side views (cut inward along X) and the top view (cut down along Y), from the outermost surface.
- Depth is NOT visible in any view and is ASSUMED: side intake 0.15 m, top vent 0.06 m (reported as assumed).
- Pockets are placed against each view's own mirror axis (`hull_fit.symmetry_axis`, edge-map mirror symmetry),
  then mirrored to both sides. A rim of 1 px stays round every pocket and a wall of at least 6 voxels stays behind it.
- Any front/side/plan outline cell a pocket would empty is put back, so the six outlines are explained exactly as
  before.

## Result on Kathy's supercar
| | 2c2 (before) | 2c3 |
|---|---|---|
| front IoU | 0.885 | 0.886 |
| rear | 0.863 | 0.863 |
| left / right | 0.938 / 0.933 | 0.936 / 0.931 |
| top / underside | 0.881 / 0.883 | 0.881 / 0.885 |
| game body | 58,196 tris, closed | 58,196 tris, closed |

Openings found: one side intake per side view (behind the doors), two bonnet vents and the top of the side intake
in the top view. Pocket volume 0.024 m3; outline cells changed 0. Depth kept in the game mesh after smoothing and
decimation: side intake 0.145 m, bonnet vents about 0.05 m, side-intake tops about 0.06 m.

Wing: the side view is the wing's section (the wing spans the car), so the carve already shapes it from that outline;
the report gives a rough measure only.

## Finding for MF-KATHY2e
The registration moves top and underside sideways by +10 px and +6 px (the 10 px bound), front +4 px, rear -4 px,
away from each view's mirror axis (top/underside 100.5, front 252.5, rear 250.0). Locking them to the mirror axis
(`MF_SYMMETRY_AXIS=1`) lowers front/rear/top IoU to 0.843/0.821/0.848, so something else (likely the side-view
wheel-anchored scale or the cropped long edges) is being absorbed by those offsets. That is the next IoU lead.

## Not done yet (honest)
No colour yet, and the 7.5 Perceptifx/Kathy bar is not claimed. Not handed to CCC. Next: MF-KATHY2d (bake, GLB,
score, hand-off).

## Test
`python tests/kathy_detail_fit_test.py` (synthetic, no renderings): one side opening and one top vent found, cut
at the assumed depth, mirrored, glass and lamp left alone, outlines unchanged, mirror axis of a symmetric image found.
