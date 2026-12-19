# Animal export, LODs and quality gate (Master Animal Library, lane 6)

Status 2026-11-29 15:45Z: PAUSED by Edgar (credits reset Wednesday 2026-12-02). Nothing released, nothing sent to the AI reviewers.

## What exists (tools/animal_export/, Blender 5.3 via `pip install bpy`)
- `export_pack.py master.glb out --id X`: cinematic master (as built + Blender re-write), glTF (separate files), FBX (all clips, embedded textures),
  .blend (packed), USD + USDZ (Idle) + one USD per clip (a USD skeleton carries one animation), OBJ (static bind pose + PNG textures),
  texture pack (PNG + materials.json listing present and missing PBR maps), animation pack (skeleton + clips, GLB + FBX),
  LODs high 90k / standard 35k / mobile 12k tris (GLB + FBX; small parts reduced only while they keep shape; seams welded before
  reduction; texture gaps padded; clips key-reduced with measured bone error), compound collision (bone-parented UCX_ hulls, FBX + GLB) + capsules.json, manifest.json with SHA-256.
- `reimport_check.py out`: reads every file back into Blender and compares parts, tris, bones, clips, materials/textures, morph targets,
  and the posed skin in every clip (point-to-surface). Black bear: 25/25 pass.
- `engine_check.mjs out`: Khronos glTF-Validator + three.js r160 in Chromium (clips play, skin finite, render compared to master).
  Black bear: every delivered GLB passes; the as-built master has 11 validator errors (non-unit normals from Rig it), delivered copies are clean.
  Found and fixed: mobile LOD showed seam cracks (glTF splits vertices per UV island) -> weld before reduction.
- `qc.py glb --id X --out dir --export out`: section 12 gate (holes, floating pieces, rig, stretch/collapse, detached parts, jaw, teeth/tongue,
  eyes, ground, foot skid, limb clipping, export, performance). WRITTEN BUT NOT YET RUN OR CALIBRATED. Profiles in profiles.json.
- Godot: running a downloaded Godot binary was not allowed in the cloud session; planned as a CI job instead.

## First steps on resume
1. Run qc.py on cr2_black_bear_v4 and calibrate limits on all 7 live animals (look at every FAIL before trusting it).
2. Add render_sheet.py (six angles + extreme poses, Cycles CPU) for `--renders`.
3. Add .github/workflows/animal-export.yml (bpy + Godot glTF/FBX import job), artifacts per animal.
4. Then the 3-API release review (2 of 3) for animals that pass, and Workbench links.
