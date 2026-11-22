# MF-KATHY2d: supercar colour baked from Kathy's six renderings

Owner orders: OWNER-REQUEST-MODELFORGE-20261121-0650 and -2158 (CCC cars first). Stacked on MF-KATHY2c3 (PR #180).

## What this step does
`recon/kathy/bake.py` runs at the end of `python -m recon.kathy.hull_fit` (`MF_BAKE=0` turns it off) and writes
`body_baked.glb` (body + wheels, one texture) and `atlas.png`.

- Texture atlas = the six renderings tiled 2 x 3 at their own resolution. No hand painting, no AI fill.
- Each face takes its colour from the view that faces it most squarely among the views that see it. Visibility is a
  face-id buffer drawn back to front along each fixed orthographic camera.
- A face samples a view only if its corners are inside that view's vehicle mask and its centre is at least 3 px inside
  (edge pixels carry background grey). A 3-round neighbour vote on the chosen view cuts seams and speckles.
- Faces no view sees (inside wheel arches, under the wing, about 23%) take the view of the nearest seen face.
- Outlines, triangle count and closed body are unchanged (IoU 0.886 / 0.863 / 0.936 / 0.931 / 0.881 / 0.885,
  58,196 body tris, closed).

## Holdout check (honest)
For each view, faces are re-assigned without that view and the model is drawn in it, then compared with the rendering
inside the vehicle mask:

| view | mean abs RGB error (0-255) | share of px within 40 |
|---|---|---|
| front | 56.3 | 0.39 |
| rear | 67.4 | 0.37 |
| left | 59.9 | 0.34 |
| right | 74.6 | 0.29 |
| top | 63.6 | 0.31 |
| underside | 49.5 | 0.54 |

A holdout is strict (each view's own lighting and detail are withheld), but the errors are high. 3/4 previews
(`recon/kathy/bake_preview.py`) read clearly as Kathy's blue supercar (wheels, intakes, wing, rear lamps, glass), with
smeared patches where views meet: front quarters, rear haunches, the wing ends.

## Not done yet
The Perceptifx/Kathy 7.5 bar is NOT claimed and the car is NOT handed to CCC. The seam smears come mostly from the
lateral registration offsets (top +10 px, front/rear +-4 px off each mirror axis, see MF-KATHY2e): the same body point
lands on different car features in different views. Next: MF-KATHY2e (lock lateral to the mirror axis without losing
IoU), then re-bake and score.

## Test
`python tests/kathy_bake_test.py` (synthetic box, six flat-colour cameras): every face takes the colour of the camera
facing it, no face left unseen, GLB carries the texture atlas, holdout renders cover pixels.
