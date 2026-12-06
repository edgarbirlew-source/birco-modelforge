# Phone scan import (/scan/)

Edgar 2026-12-06: bring phone scans of bigger items (vehicles, scenery, buildings) into ModelForge.

## What it does
- Page `/scan/` (linked from Uploads). Reads GLB/glTF, OBJ (+MTL + pictures), PLY (mesh or point cloud), USDZ (USDA or binary USDC, as Apple apps write), or a ZIP of those, all in the browser with three.js r187 loaders (`host/public/vendor/three-r187/`, MIT; the rest of the app stays on r160).
- Stands the scan upright (USD up axis read from the file; PLY `z_up` comment; a "Stand it up another way" button cycles the six up axes), keeps its true size (phone scans are metres; OBJ/PLY bigger than 80 units are read as millimetres; the unit can be changed), lays the long side along Z like every ModelForge vehicle, centres it and puts it on y = 0.
- Thins it to the chosen triangle count with meshoptimizer (MIT); a mesh with several materials is split per material first so every material is kept. Point clouds are thinned to 3 million points and kept as points.
- Writes one GLB and stores it as an ordinary upload, so Workbench, Rig it, looks and Move to… work on it. The original file(s) are stored beside it (`scan_source_for`).
- Scan record (`host/scans.mjs`, in the upload's meta file, server-checked): format, source app (read from the file), original names, uploads and sha256, units, up, turn, true size, triangles/points, licence (own / permission / CC0 / CC-BY / other + note), subject, `people` flag, `authority: shape-and-size`.

## Rules it follows
- The scan is the shape and size authority; clean parts are fitted on top. Spec numbers do not override it.
- Scans stay on the private volume, never in the repo. A scan of a person is flagged and never goes to the game without Edgar.
- Not read yet: LAS/E57 point clouds, FBX.

## Tests
- `node --test host/test-scans.mjs` (CI): record checks and the upload round trip.
- `python3 tests/scan/make_fixtures.py /tmp/scanfx && node tests/scan/scan_import.test.mjs /tmp/scanfx` (needs Playwright + Chromium, and `usd-core` for the USDZ fixture): PLY Z-up in mm, PLY point cloud, OBJ+MTL+texture ZIP, USDZ (USDC, Z-up, cm), thinning 1.34M -> 300k triangles, bad file message. Synthetic boxes only.

# Capture (/capture/, phone camera)

Edgar 2026-12-06: his phone is a Samsung Galaxy (no lidar), so ModelForge captures with the camera itself. First use: his children's avatars.

## What it does (first version)
- Tab **Capture**. Pick person / object / vehicle / scene, type who or what it is, start the camera (rear, up to 3840x2160).
- **Lock focus and light**: holds focus, exposure and white balance where the phone allows it (Chrome on Android exposes these on most phones).
- **Auto shutter**: from the first tap, a frame is taken each time the phone has moved round another 10 deg (8 for vehicles and scenes) in the same ring, only when the phone is steady and the frame is at least 55 % as sharp as the median (Laplacian variance), and never the same picture twice. The coverage ring shows the level ring and the high ring (pitch below -20 deg). Without a compass (desktop) it takes one every 1.5 s.
- Every frame uploads at once as a **private** upload with where the phone was (`capture`: session, angle round the subject, pitch, sharpness).
- **Build the 3D model** picks the sharpest level frame within 25 deg of the front, right, back and left (angles from the phone's compass; walking towards the subject's right side is +90) and starts a **private** multi-view build (Hunyuan3D-2mv on the GPU builder, 300k triangles; people: People folder, humanoid rig, height from the typed words such as "9 years old", marked typical, not measured).

## Privacy (children)
- A private build never sends its photos to Claude (only the typed words are read), is refused by the three-API review endpoints, is never part split, and the GitHub job keeps only its cost record on the public mf-gen-jobs branch (no words, no photo list, no model). Actions logs show only the build id.
- A private photo ticked on the Uploads screen makes that build private too.
- The photos do go to the RunPod GPU builder (the same private route as every build).

## Next
- Photogrammetry from all the frames (COLMAP + SuperPoint/LightGlue on the GPU, as in the pink slide test) for true shape, with a printable marker sheet for true scale.
