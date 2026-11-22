# MF-KATHY2c: supercar body fitted to all six renderings (outline hull)

Owner orders: OWNER-REQUEST-MODELFORGE-20261121-0650 (CCC vehicles from Kathy) and -2158 (CCC cars top priority).

## What this step does
`python -m recon.kathy.hull_fit supercar <dir with the six PNGs> <out>` carves a 1 cm voxel grid in the contract
frame (metres, Y up, nose -Z, right +X) by the outline of each rendering at its fixed orthographic camera from
`fixtures/supercar/cameras.json`.

- Cropped edges are open: a view never carves past an edge the car touches (every view touches one).
- Side views keep the wheelbase scale (2.70 m, assumed). Front, rear, top and underside have no wheel anchor, so each
  gets a bounded correction (scale <= 5 %, offset <= 10 px) chosen by the mean reprojection IoU of a coarse hull.
- Side-view ground shadow is removed below the wheel centres (grey, brighter than V 120); the car's own low parts
  there are darker than V 80.
- Left-right symmetric by construction; wheel openings cut outboard of the wheel inner face; four separate tyre
  solids from the side-view wheel circles. Tyre width and track are ASSUMED (not visible uncropped in any view).
- Game body: quadric decimation to <= 60k triangles, one closed solid.

## Result (evidence/kathy_supercar_2c/fit_report.json)
| View | IoU (model vs rendering outline) |
|---|---|
| 01_front | 0.892 |
| 02_rear | 0.870 |
| 03_left | 0.930 |
| 04_right | 0.926 |
| 05_top | 0.887 |
| 06_underside | 0.887 |

Gates: game body 58,196 triangles (<= 60k), one closed solid, every view IoU >= 0.85. Hi body 663k triangles.

The evidence sheet (rendering next to the model's outline per view) and the preview GLB stay in Drive with the
renderings (not committed, same rule as fixtures/gt40).

## Not done yet (honest)
This is the outline hull, the first half of the GT40 step. A hull is boxy between the outlines: tumblehome,
intakes, the wing's aerofoil and concave scoops are not shaped, so it does not meet the 7.5 bar and is NOT handed
to CCC. Next: MF-KATHY2c2, section-shape fit (G7 rule: smooth section curves fitted to the same six outlines), then
MF-KATHY2d bake, GLB, Perceptifx score, hand to CCC.

## Test
`python tests/kathy_hull_fit_test.py` (synthetic solid, no renderings): size within 3 cm, view IoU >= 0.95,
symmetry, cropped edge open, game body closed and within budget.
