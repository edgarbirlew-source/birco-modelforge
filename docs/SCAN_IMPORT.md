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

## Fine build (every photo) and the size sheet (2026-12-07)

Edgar: "build a finer version that uses every photo (true photogrammetry) plus a printable marker sheet for exact size."

- **Size sheet**: `/capture/marker.html` (made by `tools/make_marker_sheet.py`). Sheet A has ArUco DICT_4X4_50 ids 0-3,
  sheet B ids 4-7; four 70 mm squares on a 180 x 250 mm area (fits Letter and A4). Print at 100%, lay it flat on the
  floor beside the subject. Sheet B is for cars and big things (other side).
- **Capture page**: "Fine build (every photo)" sends every capture photo (12 to 200) with `fine: true`, the mode and
  the photo taken facing the subject. `host/builds.mjs createFineBuild` copies them at full size (stood upright only),
  reads only the typed words with Claude (never a photo), and queues a private job of type `photogrammetry`.
- **GPU**: `tools/app_builds.mjs fineJob` makes a `colmap_mvs` job with `capture_mode` (photos in `img/`, $3 reserve
  against the monthly cap). `pod_colmap.py` cuts a person out of each photo (DeepLabV3) for fusion only, matches every
  pair (SuperPoint + LightGlue), solves the cameras, PatchMatch depth at 2000 px, fuses, then `capture_mesh.py`:
  finds the sheets, triangulates their corners and fits them to the printed layout (true size, floor, up), crops to the
  subject, Poisson surface, trims, reduces to the triangle count, writes `mesh.glb` (metres, Y up, front +Z, on y = 0,
  photo colours as unlit vertex colours). No sheet: up from the phone, size from the typical height/length (app).
- **Privacy**: the fused points, depth maps and photos never leave the pod/runner; mf-gen-jobs keeps only the cost record.
- Test: `python3 tests/capture/test_capture_mesh.py` (synthetic orbit + sheet: size within 0.5%, front and floor).
- Next: texture bake from the photos instead of vertex colours.

## Scan finishing: smoothing and gap filling (2026-12-08, every Fine build)

Owner rule: a scan is not "complete" until it has been smoothed and its small gaps filled. `engine/gen3d/mesh_smooth_fill.py`
(numpy + scipy, CPU, free) runs on the build runner right after every Fine build (`tools/app_builds.mjs` finishOne):

1. loose crumbs (pieces under 2% of the main piece) are removed;
2. every open loop narrower than 12% of the object's size is patched from its own edge points (rings shrunk to the
   loop's centre, then relaxed into a smooth membrane, colours blended from the edge); the widest opening, the side the
   object stood on that no photo saw, always stays open;
3. Taubin smoothing (keeps volume, so a thin strap does not shrink), capped so 99.5% of points move under 1.2% of the size;
4. colour flecks (floor or background colour caught at edges) take their neighbours' median colour, then a light blur.

The raw scan is kept beside it as `model_raw.glb`. Uploads shows "Not complete" until the report arrives, and Approve
is refused until the current model.glb is the smoothed one. Uploads buttons: **Smooth and fill gaps (free)** (workflow
input `smooth`, always from the raw scan) and **Undo smoothing** (puts the raw scan back). Test:
`tests/capture/test_mesh_smooth_fill.py`.

2026-12-10: the button is now **Finish again (free)** and the step also checks the model against the build's own photos
(fog removed, colours from the photos, smoothing capped at the surface noise, quality gate, before/after pictures,
**Undo** puts the earlier version back). See `docs/SCAN_QUALITY_PLAN.md`.

## Additions 2026-12-10 (useful parts of a Gemini "camera to GLB" brief)

The brief proposed a new Next.js / FastAPI / Celery / OpenMVS / Blender stack. ModelForge already has capture, quick
and Fine (COLMAP) builds, smoothing and scan import, so only these ideas were taken over, on the existing code:

- **Walk-round video** (Capture page, "Use a video instead"): read in the browser at 2.5 frames a second x 3 tries,
  sharpest of each window kept, frames under 0.45 x the median sharpness (Laplacian variance) dropped, at most 200.
  Two passes so the phone never holds every full-size frame at once. Only the photos are uploaded (private), never the
  video. Then Fine build as usual (`capture-core.mjs` `videoTimes`, `pickVideoFrames`).
- **Live warnings** on the Capture camera: too dark / burnt out (`light`), subject drifting to an edge (`framing`,
  centre of edge strength, must hold 1.5 s before it is said), very little surface detail (`plainSubject`).
- **HEIC**: the Uploads page turns HEIC/HEIF into JPEG in the browser when it can (Safari); otherwise it says how to
  switch the camera to JPEG. The build API says the same instead of "pick at least one photo".
- **Game-ready copy** (scan page, also "Game-ready copy" on every finished build in Uploads: `/scan/?job=<id>`):
  5,000 / 15,000 / 40,000 triangles (meshoptimizer, sloppy collapse for the rest of a hard budget), every transform
  baked into the points, on the floor with its middle at 0,0,0, metres, glTF axes (Y up, front +Z), optional WebP
  pictures (EXT_texture_webp). Draco is left off on purpose: the Workbench and the game load without a Draco decoder.
  Downloaded to the device; nothing is stored. Rigged models are refused (export them from the Workbench).
- **GPU guards** (`pod_colmap.py`): a capture build whose photos did not line up (under 40% registered or under 500
  points) stops before the 40-minute depth step with a plain "FEATURELESS" reason the app shows; the depth-map cache is
  at most 40% of the pod's free memory (was a fixed 48 GB).

Not taken: PBR baking to new UVs (Fine builds are vertex-coloured; a bake step would be a separate piece of work),
AR dome auto-capture (Capture already has rings, arrows and coverage paint), a REST/MCP job API (no owner ask yet).

## Low lap and turned-over capture (2026-12-10)
Edgar: "Why doesn't it ask for under? ... That way most of the product is covered."
- Capture has three circles: middle = chest height (pitch -20..+8), inner = from above (below -20), outer = low down, phone
  tilted up more than 8 degrees (person: knee height; object: table top; vehicle: crouched, bumpers and wheel wells).
  5-degree dead bands at both lines. The check needs the low lap for person, object and vehicle (`NEED.low` 0.6); the bowl
  has a third band below the middle; blue arrows say go up or go low. Photos carry `ring` and `pass` in X-Capture.
- Objects only: "Flip it over" starts a second capture (pass 2, upload names `..._flip_NNN.jpg`, own circles). The Fine
  build sends them as `flip` (12 to 100 used); they go to `img_flip/` and `pod_colmap.py` runs a second, separate solve
  (`tag '_flip'`: the object moved, the room did not). `capture_flip.py` lines the two meshes up (FPFH+RANSAC and 72 starting
  turns, ICP, colour ICP), needs the size sheet in both (same size), refuses a poor match (overlap < 30%), and adds only
  the points the first capture did not see, then remeshes. Any failure keeps the standing model and reports why
  (`meta.flip`, shown on Uploads). Pod life 3 h for two solves.
- Scan finishing reports `openings`: the bottom openings as % of the footprint and other openings left; Uploads states it.
- Not possible from the side: the soles of a standing person's feet and the flat underneath of a vehicle stay open.
