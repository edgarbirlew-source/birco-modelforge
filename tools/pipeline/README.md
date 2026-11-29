# tools/pipeline: modular 2D-to-3D pipeline helpers

Spec: Claude Doc "ModelForge Modular 2D-to-3D Pipeline Spec" (https://claude.ai/artifact/LwR6moXZGBn9ZXxmiqnarL), Stage 5.

## mf_postprocess.py (Stage 5 starter)

Headless Blender clean-up of a raw image-to-3D part: clean, spec-size scale (R1), voxel remesh,
QuadriFlow quad retopology (retries voxel sizes, then falls back to decimate + tris-to-quads),
X symmetry, outward normals, smooth by angle, UV unwrap + pack, optional normal/colour bake from
the raw mesh, LOD0 < 100k tris gate (R8), report JSON, GLB export with `mf_part` extras.

```
# bpy 4.5.3 needs Python 3.11:  uv venv -p 3.11 venv && uv pip install bpy==4.5.3
python tools/pipeline/mf_postprocess.py --in raw.glb --out clean.glb --height 1.37 --target-faces 12000
python tools/pipeline/mf_postprocess.py --in hat_raw.glb --out hat.glb --symmetry none --keep-sharp --bake
blender -b -P tools/pipeline/mf_postprocess.py -- --in raw.glb --out clean.glb
```

Exit code 2 = a gate failed (report lists which). Raw meshes stay references; nothing here publishes.

Tested 2026-11-29 on bpy 4.5.3 (CPU) with a synthetic lumpy, holed, asymmetric blob plus a floating speck:
PASS, 98-99% quads, 0 non-manifold edges, size back to spec, 24-31 s. Not yet run on a real ModelForge build.

Known: QuadriFlow's manifold check rejects some voxel sizes on noisy meshes; the script retries 5 sizes.
On the test blob only the coarsest worked, so watch `retopo_attempts` and `voxel_m` in the report.
`--bake-colour` is for characters/creatures only; vehicle paint stays material classes (R2).
