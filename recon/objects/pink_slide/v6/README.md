# Pink Crocs slide v6: v5 shape, coloured from the photos

Edgar, on v5 in the Workbench: "No way this is passable". By default v5 showed blotchy pale-pink and blue patches, with
specks along the edges. v6 is about how the model looks. The shape is the v5 closed solid (see `../v5/`).

1. `v6_texture.py`: 80 Taubin steps over the whole surface to remove depth speckle (p95 move 0.46 mm).
   Each vertex is then coloured from the photos that actually see it. Visibility is found by ray-casting against the mesh.
   Frontal, close views carry more weight, and the colour is the median of the best 6 views.
   Each photo gets a colour gain matched to the shared colour, to even out exposure between shots.
   67% of vertices are seen directly; the rest (deep inside the foot opening) copy the nearest seen colour.
2. `v6_delight.py`: the slide is one pink foam, so the shade and tint differences between its sides come from the room light.
   Colours near the material colour are pulled 70% (lightness) and 80% (tint) toward it, with the well-lit side as the target.
   The charm, the vents and dirt keep their photo colour.
3. `glb_v6.py`: `pink_slide_v6.glb` is one photo-coloured mesh (glTF vertex colours converted to linear).
   `pink_slide_v6_evidence.glb` is the same model with outline-filled faces in blue (44.5% measured).

Holdout shape numbers are unchanged from v5 (0.897 mean / 0.809 worst outline IoU). Smoothing moved the surface less than 0.5 mm at p95.
Known looks gaps: small lumps on the strap and footbed, ragged bits on the rim, and the far side still reads darker in the viewer's light.
