# Mid-engine sports base (recon/sports/sports_g1.py)

Generic procedural sports-car body for ModelForge, built the hot rod / police car / monster truck way: one continuous analytic
skin lofted from superellipse sections (profiles ZT/ZB/HW/HC/FB/UC as PCHIP splines), the greenhouse cut out of the shoulder,
real separate parts laid on by ray casts, baked ambient occlusion, no textures. Needs `pip install bpy scipy`.
Shared helpers: `recon/sedan/mfgeom.py`, `recon/kit/lampkit.py`.

Kits: `--kit=supercar` (Cross Country Chaos supercar, Kathy's blue Lambo-style design). The default (GT40 shape) was a first
trial and is not maintained.

## Builds (supercar)

| use | command | triangles |
|---|---|---|
| Workbench master (ccc_supercar_v9.glb) | `python3 sports_g1.py out.glb --kit=supercar` | 158,229 |
| game LOD0 (not shipped yet) | `python3 sports_g1.py out.glb --kit=supercar --q=0.62 --qbody=0.70` | 94,789 |

Size comes from the v8 game file: length 4.6 m, wheel centres front (+-0.875, 1.269, 0.400), rear (+-0.876, -1.436, 0.392).

## Gotchas

- Openings (lamps, intakes, grilles, vents) are dished pockets under the skin. The skin over them is removed with one EXACT
  boolean against prisms built on each rim outline (`RIMS`). Deleting whole skin faces instead leaves a sawtooth edge.
  The skin is an open surface, so the solver also keeps the cutter walls and caps: the cutter gets a temporary material
  (`material_mode='TRANSFER'`) and those faces are deleted afterwards. Small skin islands left between pockets are dropped
  (`drop_loose(min_faces=400)`).
- A rim path whose last point repeats the first gives a zero-length tube ring (NaN vertices exported at the origin), which
  stretches the lamp bezels to the origin and makes VG19 find no lamps. `recess` trims repeated end points.
- VG21: blacks are 42-48 sRGB (carbon, satin wheel), never darker. VG22: the door front line starts on a window-trim vertex,
  so the trim grid is kept fine enough that the vertex survives the LOD.
- Calipers are their own node (`brake_calipers`), never under a `wheel*` node: the game spins anything named wheel.
