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

### `--keep-shape` (the ModelForge app's optional "clean quads copy", 2026-12-17)

For finished models (image-to-3D builds, and Fine scans after the scan finishing step, rule 2026-12-08: smooth and
fill gaps, keep the real shape, invent nothing). No X mirroring; only holes with a rim under `--hole-frac` (12%) of the
size are closed, so the side a scan stood on stays open (open shells skip the voxel remesh, which would wrap them in a
new skin); voxels are finer (size/400, trying /550, /300, /700 until the gates pass); colour and normal detail are
baked over from the input (colour via an emission bake: a DIFFUSE colour bake came out black on glTF materials).
Extra gates, measured both ways between the input surface and the clean one: `shape_kept` (99% of the input within
`--shape-tol`, 1% of the size, and no point further than `--max-frac`, 5%: a lost horn or tail fails) and
`nothing_invented` (the same limits for new surface, e.g. a cap over an opening). The shape numbers are reported in
every mode.

In the app: Uploads > "Make a clean quads copy (free, optional)" -> `/api/builds/retopo` -> app-builds.yml input
`retopo=<build id>` -> `tools/app_builds.mjs retopo` (pip `bpy==4.5.3` on the runner's CPU). Only a copy that passes is
sent, as `model_retopo.glb` beside `model.glb`; the model, its finishing, review and Approve/Deny are never changed.
A Fine scan must be finished first.

Tested 2026-12-17 on the buffalo Hunyuan build (150k tris, 3.3 m): PASS, 18.8k quads, 99% of the surface within
15.5 mm (max 114 mm on the horn tips; the size/400 try lost 248 mm and was refused), colour kept, 61-92 s. An open
bowl stays open with `--keep-shape`; without it the opening is capped and the report shows `nothing_invented: false`.

Exit code 2 = a gate failed (report lists which). Raw meshes stay references; nothing here publishes.

Tested 2026-11-29 on bpy 4.5.3 (CPU) with a synthetic lumpy, holed, asymmetric blob plus a floating speck:
PASS, 98-99% quads, 0 non-manifold edges, size back to spec, 24-31 s. Not yet run on a real ModelForge build.

Known: QuadriFlow's manifold check rejects some voxel sizes on noisy meshes; the script retries 5 sizes.
On the test blob only the coarsest worked, so watch `retopo_attempts` and `voxel_m` in the report.
`--bake-colour` is for characters/creatures only; vehicle paint stays material classes (R2).
