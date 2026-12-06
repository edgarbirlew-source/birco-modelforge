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
