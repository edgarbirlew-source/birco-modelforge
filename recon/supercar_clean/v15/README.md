# Supercar v15: v14's weak spots fixed (2026-11-27)

Starts from the v14 shell (`../v14/shell14.py` -> shell_cls2.npz, not committed: 4.8 MB, rebuild it with the v14 steps).

`CUT_ITER=60 MFGEOM=recon/sedan python3 build15.py shell_cls2.npz out.glb` (cwd = this folder):
1. Sill clamp, 3 mm inset along normals (env INSET), Blender decimate to 0.79 keeping classes (env BODY_DEC).
2. `refine15.py`: splits long edges whose ends (or midpoint) fall on different sides of a designed border (vents, lamps,
   front fascia, fangs, tail lamps, rear panel), and pokes big faces whose centre falls in a different zone, so cuts
   follow the drawn shapes instead of zig-zagging (this also removed a paint wedge bridging a hood vent).
3. `cut15.py`: class weights per vertex, designed shapes (headlamp polygon in the lamp plane `lampframe.npy`, front
   fascia satin with paint fangs, tail lamp polygon and satin rear panel, vents from `vents_top.json`), cut at 0.5.
4. Vent panels smoothed and set 6 mm in, lamps recessed (head 7 mm, tail 4 mm). Needs `bm.verts.index_update()`
   after the cut, otherwise `v.index` is stale and the recesses silently do nothing.
5. Trim (`trim13.py`, ribbon seg 6), materials (anything black that is not paint is named `trim_*` so gate M04 counts
   it as trim), wheels (tyre seg 48), `trim13b.py`, then `parts15.py`: wing lofted from sections measured off the
   original, splitter plate from `splitter.json`, DRL strips, exhausts, diffuser fins, arch lips, vent beads, louvres
   (stop at the vent edge, never bridge a gap), mirrors, wipers, door handles.

About 191k triangles; zero-area slivers dissolved before export (gate M01) (game limit 200k). Outline IoU vs the original game car: top 0.992, side 0.982, front 0.983.
