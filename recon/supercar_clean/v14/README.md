# Supercar v14: clean rebuild traced to the original (Edgar chose this on 2026-11-27)

1. `shell14.py 1.4 2.2 10` (cwd with `../v12/bodyVF.npz` and `../v12/skinA.ply.w.npy`): winding-number volume of the
   original scan; wing, mirrors and wipers removed (erosion components + boxes), top pockets filled by column fill above
   0.70 m, side intakes and fender flares filled along x, mirrored L/R, EDT signed distance, blur, clean wheel wells
   (capped), marching cubes. Writes shell.ply, parts.json (wing/mirror boxes), pockets_top.npy.
2. Blender decimate to 112k (`../v12/bdec.py`), Taubin 12 + 6 mm outward offset (undoes shrink), classes from v11
   (`../v12/dec.py`) -> shell_cls2.npz.
3. `CUT_ITER=60 MFGEOM=recon/sedan python3 build14.py shell_cls2.npz out.glb`: faces flipped outward, glass interiors
   smoothed, zones cut along clean lines (`cut13.py`: L/R mirror, headlamp polygon, windshield base z=-1.11, cowl band,
   hood stays paint, vents as rounded rectangles from `vents_top.json`, circular arch lips), trim (`trim13*.py`),
   parts (`parts14.py`: wing measured off the original, mirrors, wipers, louvres, door handles), wheels.
About 191k triangles. Outline IoU vs v8: top 0.984, side 0.975, front 0.972.
