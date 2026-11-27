# Supercar v12 rebuild (clean closed body + procedural wheels), 2026-11-27

Run from a folder holding r4.glb (v10 float build: restore_trim.py output) and v11's float build (f5.glb, path in dec.py):
1. Export body triangles (glTF Y-up) to bodyVF.npz (V, F) from r4.glb's body primitives.
2. `python3 vol2.py bodyVF.npz 0.007 0.8 skinA.ply`: generalized winding number on a 7 mm grid (saves skinA.ply.w.npy).
   The scan is open (cracks, open underside, see-through cabin); the winding number still tells inside from outside.
3. `python3 vol3.py bodyVF.npz 0.007 1.2 skinC.ply skinA.ply.w.npy`: exact distance to the scan in a narrow band, sign from
   the winding number; wheel wells carved as cylinders (r 0.435 / 0.445 m, |x| > 0.60) capped 22 mm under the fender skin;
   Gaussian blur 1.2 voxels; marching cubes. One closed part.
4. `python3 bdec.py skinC.ply skinC_d.ply 140000` (Blender decimate), then `python3 dec.py skinC_d.ply skinC_dec.npz 0`:
   classes from v11 by nearest face; wells and underside dark trim; arch lips paint.
5. `CUT_ITER=24 MFGEOM=../../sedan python3 build12.py skinC_dec.npz out.glb`: island removal, majority tidy, smooth border
   cuts (cut12.py), materials (same blue as v10/v11, no paintHue), smooth by angle, and procedural wheels at the original
   wheel-mesh centres (|x| 0.876, R 0.394/0.390, W 0.345): ten spokes, centre-lock nut, black; discs and blue calipers on the body.
6. `quantize_glb.py out.glb q.glb`; `python3 overlay.py r4.glb q.glb overlay.png` prints the silhouette IoU per view.
Gotcha: wheel empties sit at |x| 0.957 but the original wheel meshes are centred at |x| 0.876; use the mesh centre.
Gotcha: trimesh reads KHR_mesh_quantization glbs without dequantizing; compare against the float build (r4.glb), not v8.glb.
