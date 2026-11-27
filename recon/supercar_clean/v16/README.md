# Supercar v16: shape first, at full resolution (2026-11-27)

Edgar on v15: "You're going to need an obscene amount of polygons on this car to make it right before you apply the
finish." v16 fixes the body geometry at full resolution before any paint is laid on.

1. `python3 fair16.py ../v14/shell.ply f.ply 0.6 6 16 4000 60`: thin-plate fairing of the full 1.46M-triangle shell
   (v14 step 1, 7 mm marching cubes). Solves (W + K D^-1 K) x = W x0: ripples shorter than ~0.6 m go, vertices on
   sharply curved creases (curvature on a 60-pass smoothed copy, 6..16 /m) are pinned so the character lines stay.
   Trials kept for the record: cut-off 0.25 left ripples; 1.2 m and an edge-weighted (crease-cut) Laplacian melted
   the car into a soap bar.
2. `python3 post16.py f.ply s.ply`: wheel arches snapped to exact circles (clean lip).
3. `python3 ../v12/dec.py s.ply s_cls.npz 0`: classes from v11.
4. `CUT_ITER=60 MFGEOM=recon/sedan python3 build16.py s_cls.npz out.glb`: v15 pipeline with no decimation
   (BODY_DEC=1) and no inset; vent floors, engine cover and both lamp lenses are relaxed smooth (sparse Laplacian,
   outlines held) before they are set in; no headlamp light-strip tube (the "white spike").
   Game copy: same command with BODY_DEC=0.055 (192,796 triangles).

Full-resolution build (BODY_DEC=1): 1,569,545 triangles, 31.6 MB, over the /models/ 15 MB and 400k-triangle gates, so not
published. The Workbench copy is BODY_DEC=0.18 (393,368 triangles, 7.9 MB): in zebra stripes it looks the same as the
1.57M build, because the smoothness comes from the faired shape, not the triangle count.
Outline IoU vs the original: top 0.991, side 0.982, front 0.980.
