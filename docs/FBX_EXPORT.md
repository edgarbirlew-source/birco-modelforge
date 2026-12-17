# Download FBX (2026-12-17)

Edgar asked (comparison doc, addition 4) for rigged and face-rigged models to export as FBX for Blender, Maya and
Unreal, next to the existing GLB download.

## Where
- Workbench: **Model** tray (⚙) → **Download FBX**. It converts the file now on screen, including an accepted edit such as Rig it.
- Models page: **Download FBX** next to Download GLB.
- Made in the browser on Edgar's device. Nothing is uploaded and nothing is paid for.

## What goes in the file
- Binary FBX 7.4 (the version Blender, Maya 2016+ and Unreal read). Y up, metres (UnitScaleFactor 100, so Unreal reads centimetres correctly).
- Every node becomes an FBX Model. Bones become LimbNodes with a skeleton attribute.
- Skinned meshes get a Skin deformer with one Cluster per bone (indexes, weights, bind matrices) and a BindPose.
- Morph targets become BlendShape channels that keep their names from `extras.targetNames` (face rigs: jawOpen, blink and so on).
- Base colour, normal and emissive maps are embedded. WebP textures are turned into PNG first, because Unreal and Maya do not read WebP.
- Each animation clip becomes one AnimationStack. Bone moves and face-shape weights are included. Clips are resampled at 30 fps, plus every key time of the GLB, with glTF quaternions converted to FBX euler degrees.
- Meshes are welded (same position, weights and shape deltas become one control point), so the surface is connected when edited in Blender or Maya.
- GLBs from gltfpack (meshopt compression, quantized positions) work. The quantization scale is baked into the vertices so bones keep clean bind matrices.
- When a GLB's rest pose is not its bind pose (the Cohen talk files: neck and head), the FBX bones are written in the bind pose and every clip keys them. Clips match exactly. Only the unanimated default pose shows the bind pose.

## Not carried over
- Metal/roughness and occlusion maps (FBX has no standard slot for them), KHR_texture_transform offsets, and points and lines. The page says so when a model has them.
- Draco-compressed GLBs are refused. None are in the library.

## Code
- `host/public/mf-fbx.mjs`: the converter (`glbToFbx`), the binary writer and a reader (`readFbx`). Plain JavaScript, no Blender (AGENTS.md).
- `host/public/mf-fbx-download.js`: the page side (meshopt decoder, WebP to PNG, download, the summary line).
- `host/test-fbx.mjs` (CI): a face-rigged test file built in the test, a rest-is-not-bind file, the black bear and Chip. Each FBX is read back, then evaluated with FBX rules (bones, curves, clusters, blend shapes) and compared with `tools/fbx_truth.mjs` (plain glTF rules). All match within 0.0001 mm.
- `tools/fbx_reimport_check.py`: **offline check only, never part of the app.** It needs `pip install bpy` and node. It imports the FBX with Blender's own FBX importer and compares the deformed surface with the glTF truth in two poses of a clip and with every face shape on. It also compares bones, shape-key names, images and clips with Blender's import of the GLB.

## Verification (2026-12-17)
- Blender 5 FBX import vs glTF truth: triceratops v6, black bear v4, Chip v3, teacup, Cohen talk v2 and Cohen player v3 (47 bones, 28 face shapes, 13 clips) all pass. The worst gap is 0.002 mm. Bone counts, shape-key names, images and clips match.
- Assimp 5 (`assimp info`) reads the same bones, embedded textures and every clip. Exporting from Assimp back to glTF keeps the 28 morph targets on the head, mouth and hair.
- In Chromium, the Workbench button saved `Chip_v3.fbx`: 9 bones, skin weights, a PNG texture and 3 clips. It passed the Blender check.
- Not tested: opening the file in Maya or Unreal. No Autodesk FBX SDK or Unreal was available here. The file structure follows what Blender's exporter writes, which Unreal and Maya read.
