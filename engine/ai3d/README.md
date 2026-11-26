# ModelForge AI 3D pipeline (image to 3D): the standard pipeline

Approved by Edgar 2026-11-23 ("Yes, cap $10"). Reference images go to a real image-to-3D model, and Blender
scripts finish the result for the consumer (game character or game vehicle). Shapes are **not** built in code.

First two products:
- **Recon the Raccoon** (Season 1 look, 1.37 m): rigged + 7 clips, 652 KB GLB, used by the Recon Games 7-9 and 10-12 games.
- **Kathy's supercar** for Cross Country Chaos: textured body + 4 separate wheels, 2.8 MB GLB (car-game PR #256, live).

## 1. Image to 3D (paid step)
From the phone: ModelForge web app, Models tab, **Make a 3D model** (host/gen.mjs; cost shown and confirmed on screen,
same cap). Results and the finished models (Recon v3, supercar) are listed on `/models/`.

`rodin_job.py` runs `hyper3d/rodin` Gen-2 on Replicate with up to 5 views (about $0.80 a run at quality high).
It keeps a spend ledger and refuses a run that would pass the cap (default $10). Rules: AGENTS.md (no paid runs
without Edgar's approval). Characters: `--tapose`. Vehicles: `--mesh-mode Raw` (keeps texture detail).
Best inputs: clean views on a plain background, one object, the same design in every view (left, front, rear, right, top).

## 2a. Character finish (`run_character.sh`)
Blender as a Python module (`pip install bpy==5.3.0`), headless, CPU only.

| step | script | what it does |
|---|---|---|
| 1 | character/prep_mesh.py | scale to height, feet at z=0, centre, decimate (Recon 0.34 = 32k tris) |
| 2 | character/recon_rig.py | armature `recon_rig` with the game bone names, heat weights on a voxel proxy, region clean-up |
| 3 | character/upperarm_islands.py | upper-arm weight off the torso, except sleeve islands (fixes strap/shoulder stretch) |
| 4 | character/cut_hand_body.py | cuts faces that bridge a hand to the hips or legs |
| 5 | character/fix_tail.py | re-poses the tail chain (one tail; the tip used to curl back and read as a second tail) |
| 6 | character/weights_smooth.py | smooths upper-body weights only, max 4 influences, no arm weight on the head |
| 7 | character/recon_anim.py | procedural clips: cheer, idle, interact, point, run, sit, walk (analytic leg IK; cheer = fists up) |
| 8 | character/export_glb.py | GLB with every action; then `gltf-transform optimize` (meshopt, webp 1024) and a base64 copy |

Game contract (Recon Games): bones hips, spine, chest, neck, head, upperarm/forearm/hand .L/.R,
thigh/shin/foot .L/.R, tail1-3; armature `recon_rig`, mesh `geometry_0`; meshopt + webp + KHR_mesh_quantization.
Owner fixes on record: two tails and wrong cheer arms (2026-11-23, fixed in v2).

## 2b. Vehicle finish (`run_vehicle.sh`)

Wheel positions: `vehicle/find_wheels.py raw.glb` gives the axle positions and wheel size in the numbers `car_fit.py`
takes (tests/find_wheels_test.py). Positions are close (1-7 cm on six game cars); the radius can read up to about 20 %
large and the monster truck's flattened tyres are refused, so the planned "Finish for game" button shows the found
wheels on a side view to confirm or nudge (docs/WORK_IN_MODELFORGE.md, step 2).

`vehicle/car_fit.py` joins the model, samples the texture per face and sorts faces into `paint_body`
(recoloured by the game's paint shop), `satin_trim`, `body_misc`, `light_tail` and four `wheel_*` nodes
(spin and steer), decimates under the game budgets (body 60k tris keeps its texture, wheels 7k), scales to the
car length, points the nose at glTF -Z, centres each wheel and exports GLB without normals (the game recomputes them).
`vehicle/car_matviz.py` renders the material classes; `vehicle/check_glb.mjs` loads the file through the game's own
`parseGLB` + `fitModel` and prints parts, triangles, classes, size and scale-fit flags.

Car-game GLB contract: Y up, metres, front toward -Z; nodes named `wheel*` spin; one body texture; extensions limited to
unlit, texture_transform, emissive_strength, texture_webp, specular, ior (no meshopt, quantization or Draco); 15 MB max.
Set the car's `W` in car-game `src/vehicles.js` so the uniform-fit check passes (within 10 % of the model width).

Smoother viewer copy: `vehicle/car_smooth.py -- finished.glb raw_scan.glb out.glb [LEVELS] [BODY_TRIS] [SHARP_DEG]`
subdivides the finished body, shrink-wraps it back onto the raw scan (aligned with car_fit's transform; fails if the
median gap is over 1 cm), decimates to `BODY_TRIS` (default 200k), welds and shades smooth by angle, and exports with
normals. `vehicle/quantize_glb.py in.glb out.glb` then packs it with KHR_mesh_quantization for the ModelForge viewer.
For a cleaner viewer copy use `vehicle/car_rebuild.py -- finished.glb raw_scan.glb out.glb [TOTAL_TRIS]` instead: it rebuilds
every part from the closed raw scan (the finished car is torn along its old UV islands) with the finished car's part and
material labels, and turns small highlight/shadow patches inside the paint back into paint. Then `vehicle/car_paint.py --
in.glb out.glb [ITERS] [PIN_DEG] [DEPTH]` makes `paint_body` one flat metallic colour under a clearcoat, Taubin-smooths the
paint surface and rebuilds normals; `vehicle/car_look.py -- in.glb out.png hdri` renders it under an HDRI to check.
None of these outputs meets the car-game contract above (body over 60k, quantized), so the game keeps its own copy until
car-game raises its body budget and uses authored normals.

## Checking (every model)
`views_any.py` (framed views), `ortho.py` + `grid.py` (measured ortho views with a grid), `anim_strip.py` + `strip.py`
(frame strips of a clip). Look at the renders before shipping; the owner reviews on the check page.

## Moving files (sandbox notes)
The Composio GitHub proxy takes request bodies up to 4.7 MB, so a file pushed through it must be under about 3.4 MB.
replicate.delivery downloads may be blocked by a sandbox proxy; download in the Composio workbench instead.
