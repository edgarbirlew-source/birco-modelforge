# Photo-mesh fit (exotics rebuild from Edgar's reference photos)

1. `stage1p.py model_parts.glb out.npz L W H`: takes the app build's split mesh (mf-gen-jobs `jobs/app_<id>_a1/out_gpu/model_parts.glb`),
   puts the nose at -Z (glTF), sizes it to the published length, body width (mirrors excluded) and height, grounds it, and
   prints the wheel centres measured from the wheel parts (save as JSON).
2. `stage2.py out.npz wheels.json kit.glb game.glb --wb=<spec wheelbase> --tyre_f=R,W --tyre_r=R,W --body_tris=N --root=name`:
   remaps the length so the wheelbase matches the spec (overhangs scaled to keep the length), splits the body into
   paint / trim / glass / lamp / interior parts (texture colour + split labels, smoothed), decimates to the triangle
   budget, swaps in the kit wheels (four `wheel_*` nodes from the builder car) at the measured arches, exports the game GLB.
3. `look.py game.glb out.jpg --views=... --cam=name:az,el,zoom`: renders the angles of the reference photos
   (C8 sheet: side -90,2,1 / f34 -52,5,0.85 / r34 130,9,0.9 / fr 0,4,1 / rr 180,6,1 for a nose-at--Z model).
   `recon/gt3rs/compare_sheet.py` puts each photo next to its render.

No photo pixels go into the paint: the texture is only read to tell paint from trim, glass and lamps.
