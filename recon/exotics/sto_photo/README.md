# Huracán STO candidate from Edgar's photos (c1, 2026-11-29)

Edgar's photo sheet of a stock 2022 STO in Viola Pasifae (side, front, rear, 3/4s and close-ups) is the shape authority.

1. Side, front and rear crops go to Hunyuan3D-2mv (job `sto_viola_hy2mv` on mf-gen-jobs, free CPU runner). The left view is the
   mirrored right side.
2. `norm.py mesh.glb sto_ref.glb`: moves the mesh into the builder frame (x right, y nose, z up) and scales each axis to the
   published 4549 x 1945 x 1220 mm.
3. `build.py sto_ref.glb KIT.glb out.glb` then does the following:
   - It moves the tyre contact patches onto the published axles (wheelbase 2620 mm) and smooths lightly with Taubin smoothing,
     which keeps the volume.
   - It cuts out the mesh's blob wheels.
   - It labels each face from the colour classes in the photos (paint, black, red, white). These are labels only, with no photo
     pixels in the paint. Labels are cleaned by a neighbour vote and by geometry zones: sills, the black lower rear, the swept
     head lamps, the tail lamp band, the bonnet outlets, the carbon wing and the greenhouse glass.
   - It adds clean wheels from the exotics kit build (`exotic_g1.py --car=sto`).
4. `dec.py`: decimates the body to the game copy (ratio 0.60, giving 174,469 triangles; Edgar's limit is 200k).
5. `cmpsto.py`: side-by-side against the photo panels at the same angles.

Gates on the exact game copy (`gates_c1.json`):

| Gate | Result |
| --- | --- |
| size, profile, outline, smooth, paint, orphan | PASS |
| tris | FAIL against the old 100k LOD0 rule; under Edgar's new 200k limit |
| overlap | FAIL: the photo mesh folds through itself at the wing, the bonnet and the lamp edges, and the rear tyres touch the arch liners |

Known look gaps:
- The surfaces are lumpy rather than crisp.
- The lamps are flat patches.
- The front and rear meshes are coarse.
- There are no exhaust tips.
