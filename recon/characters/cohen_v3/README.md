# Cohen avatar v3: texture rebuilt from the full-size photos

Shape, pose and size are the app build job-20261128T043857Z-956b19 (kept unchanged). Only the paint is new.

Why v2 looked bad: the builder shrank the 3000x4000 photos to 1280 px and Hunyuan3D-2 paints from 512 px views of the whole
body, so the face got about 40 px; its texture islands were not padded, so the black cut-out halo and gaps showed as flecks.

Steps (CPU, no GPU cost). Run with MESH=<190k copy>; the copy is the app mesh welded and quadric-reduced to 190k (library limit 200k):
1. `fit.py <photo#...>`: line each photo up with the model by its outline (rembg u2net_human_seg masks, 23 mm phone lens).
2. `fit_head.py`: line the head up again on its own; `headfinal.json` keeps the head fits that agree (others use the body fit).
3. `uv.py`: new xatlas atlas, head scaled 3x before unwrapping so it gets 3x the texture.
4. `bake.py 4096`: texel positions/normals; old colours picked from triangle centres (avoids the old seam flecks).
5. `colour.py 4096 0,9,11,1,2,3,4,5,6,7`: project photos (visibility by ray cast, mask feathered).
6. `merge.py 4096 out.png`: exposure match, smooth per-photo weights, gap fill, class check vs old texture, fleck pass, 24 px padding.

Inputs live outside the repo (owner photos, private). Photos 8, 12, 13, 14 (top-down/odd angles) not used.
