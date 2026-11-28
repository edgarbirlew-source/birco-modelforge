# Cohen avatar v4 (rigged)

Library entry `cohen_avatar_v4`. Built from v3's shape (app build 20261128T043857Z-956b19) and the owner photos; v3 stays unchanged.

Why v3 looked blocky up close: the head surface came from a voxel grid and had 4 mm stair steps, and the exported shading normals were split at every texture seam (about 12,000 breaks), which showed as square blocks and lines across the face and down the sleeve. The texture itself was sharp.

Steps (scripts in this folder, CPU only, $0):
1. `surgery1.py` cut the arms off the hoodie (they were fused from hip to armpit) and the feet off; `surgery2b.py` pulls in the left-shoulder bump, erodes the cut 3 cm and closes the sides with smooth patches.
2. `remesh_head.py` smooths the whole body lightly, smooths and remeshes the head at 2.8 mm, decimates the body to fit 200k.
3. `surgery3.py` builds sleeves along fitted shoulder/elbow/wrist joints; `assemble.py` closes and smooths the hands; `legtaper.py`; `shoes.py` black sneakers.
4. `combine.py` then the v3 pipeline (uv, bake, colour, merge in `../cohen_v3/`) with `MESH=skin.glb`; `fixtex.py` cleans sleeve, shorts and shin colours.
5. `build_static.py` rotates arms 35 degrees into an A-pose; `rig_build.py` (Blender) builds `cohen_avatar_rig` with the Season 1 humanoid bones and procedural weights, merges seam vertices so normals stay continuous; `anim.py` (from `engine/ai3d/character/recon_anim.py`, `RIG=cohen_avatar_rig ARMDOWN=37`) adds the 8 moves; `export_rig.py` writes the GLB.
