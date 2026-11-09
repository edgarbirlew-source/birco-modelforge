# Owner truck: BIRCO kit truck vs GPU candidates vs Tripo (kit_compare_01)

Requested by Edgar, 2026-11-09 23:48Z. Review only: nothing is published and nothing goes to the game (R6).

## What was compared
Only existing outputs were used. There was no new generation and no spending.

| ID | Candidate | File | Made from |
|---|---|---|---|
| `birco` | BIRCO kit truck (own parametric body + kit, recipe `owner_truck_nov2024`) | built from `kit/recipes/owner_truck_nov2024.json` (PR #104) | owner photos A + B (58 points solved from both), outline of photo A |
| `gpu_hy` | GPU: Hunyuan3D-2mv, textured | `host/public/generator/m/f350_AB_gpu_r.glb` (job `f350_AB_gpu_r`) | owner photos A + B |
| `gpu_t2` | GPU: TRELLIS.2, textured + finishes | `host/public/generator/m/f350_T2_photoA.glb` (job `f350_T2_gpu`, mesh t2_0) | owner photo A |
| `triposr` | Tripo, using the only Tripo setup we have: the open **TripoSR** model on GitHub Actions (`gen3d.yml`) | `host/public/generator/m/f350_A_single_aligned.glb` (job `f350_A_single`) | owner photo A |

**Not tested:** Tripo's commercial generator (Tripo 2.x/3.x). We have no Tripo account, API key or Tripo output anywhere (repo, `mf-gen-jobs`, Drive or project files). A Drive-wide search for 3D files finds only an unrelated GT prototype. The Drive folder "Realistic Vehicle References — Tripo Uploads" has no truck model, and its `20_edgars_f350` folder is empty. Testing the commercial generator needs Edgar's OK for a paid credit.

## Method (same for every candidate)
- **Frame and scale.** All four models are placed in the G3 fit frame: metres, y = 0 at the front hub, z toward the rear.
  - The GPU and TripoSR meshes keep the scale and placement they were given on 2026-11-03/04, fitted to G3. TRELLIS.2 was stretched per axis (length ×1.338 relative to height), and the other two were scaled uniformly.
  - The BIRCO truck is moved from the game frame by `[0, -0.41, +2.1895]`.
- **Cameras.** The solved cameras A and B from `evidence/whole_truck_g3/f350_object_g3.json` (also in `evidence/kit_hd_01/fit_*.json`). The same renderer (`engine/kit/render.cjs`) and the same lighting are used for all.
  - Plain grey uses the same clay material for all four, so paint cannot hide the body.
  - Textured uses each model's own materials and textures.
  - Studio views (front 3/4, side, rear 3/4, front) use one fixed camera for all four.
- **Scores.**
  - Photo A outline overlap (IoU) against the owner's cut-out.
  - Share of the photo outline within 2 % of the image height of the model outline.
  - Distance from each of the 58 solved owner points to the model surface, overall and by region.
- **Photo B.** It shows the May 2026 setup without the camper shell. All four models are the Nov 2024 configuration with the shell, so photo B is a visual check only and has no outline score.

**This is not an independent accuracy test.** Photos A and B were used to fit every candidate:
- The BIRCO proportions were tuned directly to these 58 points and to the photo A outline, so its numbers are fit residuals and will look better than a held-out test would.
- The AI models only had size and placement fitted.
- No third owner photo exists to hold out.

## Results

| | BIRCO kit | GPU Hunyuan3D-2mv | GPU TRELLIS.2 | TripoSR |
|---|---|---|---|---|
| Photo A outline overlap (IoU) | **0.914** | 0.830 | 0.850 | 0.585 |
| Photo outline within 2 % of height | **0.77** | 0.33 | 0.39 | 0.15 |
| Mean outline miss (% of photo height) | **1.6** | 4.0 | 3.2 | 14.0 |
| Owner points: median / p90 (cm) | **1.2 / 8.4** | 9.6 / 22.0 | 7.5 / 22.1 | 19.3 / 75.6 |
| Owner points within 5 cm | **78 %** | 28 % | 38 % | 10 % |
| Size L × W × H incl. mirrors and hoop (m) | 6.81 × 2.66 × 1.96 | 6.89 × 3.08 × 2.20 | 6.84 × 2.81 × 2.03 | 5.44 × 2.89 × 2.13 |

Published size of a 2013 crew cab long bed DRW, for scale: L 6.68, W 2.44 (body), H 2.03 m.

Median distance to the owner points by region (cm; number of points in brackets):

| Region | BIRCO | Hunyuan | TRELLIS.2 | TripoSR |
|---|---|---|---|---|
| Cab (10) | 1.4 | 9.5 | 4.3 | 20.2 |
| Cab roof (3) | 1.1 | 10.1 | 22.3 | 17.1 |
| A-pillars / windshield (3) | 0.2 | 9.0 | 4.1 | 20.6 |
| Hood (2) | 2.0 | 3.6 | 2.0 | 69.2 |
| Grille (2) | 0.1 | 6.3 | 3.7 | 73.4 |
| Headlights (5) | 4.9 | 10.6 | 10.8 | 73.5 |
| Mirrors (4) | 0.5 | 24.3 | 31.2 | 10.2 |
| Bed (4) | 0.9 | 19.3 | 5.0 | 18.9 |
| Dually fenders (6) | 1.5 | 6.6 | 10.4 | 6.6 |
| Front bumper (3) | 0.9 | 13.0 | 16.2 | 81.5 |
| Camper shell (6) | 8.4 | 5.3 | 16.2 | 6.1 |
| Running boards (2) | 0.3 | 5.4 | 10.6 | 14.1 |

There are no owner points on the wheels themselves. Wheel fit for the BIRCO truck is checked by the kit's clearance test instead (34 mm worst with steer and bump).

### What the plain grey renders show (`compare_photoA.jpg`, `compare_photoB.jpg`, `compare_studio_grey.jpg`)
- **BIRCO:** the closest proportions and stance, with clean, flat panels. It is simplified: a boxy hood edge, square fender shoulders, generic grille and headlights, and block mirror heads. It has no brand features.
- **TRELLIS.2:** the most detail. The grille bars, bull bar, wheels and tyre tread, and the door and window lines are readable. The surfaces are lumpy, especially the hood, doors and shell (`compare_studio_grey.jpg`). The shell roof sags, the mirrors are thin blades, and the hidden (driver) side and rear are invented. It copies the carmaker's grille shape and oval into the geometry.
- **Hunyuan3D-2mv:** a soft, "melted" body with rounded-off edges and blob-like wheels. A tall shell dominates the side, the mirrors are wrong (24 cm), and the bed is 19 cm off.
- **TripoSR:** the front is collapsed (70 to 80 cm off at the grille, headlights and bumper), the truck is 1.2 m short, and the surfaces are noisy. It is not usable.

### Parts, cleanup and game performance

The game budget is a body of 60k triangles or fewer plus 7k per wheel. R8 sets LOD0 under 100k.

| | BIRCO kit | Hunyuan3D-2mv | TRELLIS.2 | TripoSR |
|---|---|---|---|---|
| Triangles | **23,448** | 150,000 | 388,309 | 138,628 |
| Separate usable parts | **yes:** body, glass, lamps, trim, chrome, chassis, 2 axles, 4 wheel nodes that spin, named mounts (roof, bumper, bed, hitch, hubs) | no: one fused mesh. A 23-part split exists (`_parts.glb`) but its cuts are planes set by eye | no: one fused mesh plus a paint/glass split by material. A 23-part split exists, also cut by planes | no: one fused mesh (18-part plane split) |
| Wheels swap or spin | **yes** (kit wheels, tyre size, lift and clearance checks) | no: fused to the body | no: fused, and rebuilding them needs cutting and filling | no |
| Accessories (shell, light bar, bumper) | **yes:** kit accessories attach to mounts and are checked | baked into the mesh | baked into the mesh | baked into the mesh |
| Textures | none (materials only; recolourable `paint`) | 1 × 2048² PNG (3.1 MB), photo pixels baked in | 2048² JPEG + 2048² PNG + 1024² JPEG, photo pixels and reflections baked in | vertex colours from the photo |
| File size | **0.69 MB** | 6.9 MB | 10.0 MB | 2.8 MB |
| GPU texture memory (est.) | 0 | about 22 MB | about 49 MB | 0 |
| Game budget | **passes** | 2.5× over: needs decimation, wheel separation, a texture rebake without photo pixels (R2) and badge removal | 6.5× over: same cleanup, plus de-lumping the surfaces | 2.3× over and the shape is wrong: not worth cleaning |
| Expected game performance | lightest: 1 draw call per material, no texture memory | heavier: about 6× the triangles and a 2k texture | heaviest: about 16× the triangles and 3 textures | heavy for its quality |

These performance notes are estimates from triangle counts and texture sizes. No frame-rate test was run, because none of the AI meshes can load in the game without cleanup.

### Cost

| | Spent so far | A new run |
|---|---|---|
| BIRCO kit | $0 (CPU in this container) | $0 (a rebuild takes about 1 min on CPU) |
| Hunyuan3D-2mv (`f350_AB_gpu_r`) | $0.048 for this run (RTX 3090). Earlier Hunyuan setup failures were about $0.16 | about $0.05 to $0.25, depending on GPU |
| TRELLIS.2 (`f350_T2_gpu`) | $0.37 for this run (L40S) plus $1.03 in three failed setup tries, $1.40 in total | about $0.37 |
| TripoSR | $0 (GitHub Actions free minutes) | $0 |
| Tripo commercial | $0, never run | unknown: needs a Tripo account and paid credits, and Edgar's OK |

### Source and licence

| | Source | Licence | Game use | ModelForge reusable commercial base |
|---|---|---|---|---|
| BIRCO kit | BIRCO code (`engine/kit/body_hd.py`, kit parts); no third-party geometry | ours | **yes** (after R6 approval) | **yes** |
| Hunyuan3D-2mv | Tencent model | Tencent Hunyuan 3D 2.0 Community License: not licensed in the EU, UK or South Korea, and above 1M monthly users needs a Tencent licence | restricted: territory limits, photo pixels and the carmaker's badge in the texture | no: territory limits, and it copies the carmaker's design |
| TRELLIS.2 | Microsoft model (MIT); image encoder DINOv3 (Meta DINOv3 licence, which needs a legal read before commercial use) | MIT plus DINOv3 terms | only after removing the badge and grille shape and rebaking the texture | no as is: it reproduces the carmaker's grille and oval in the geometry |
| TripoSR | VAST/Stability (MIT) | MIT | the shape is too wrong to use | no |
| Tripo commercial | not tested | Tripo's terms (not reviewed here) | unknown | unknown |

All three AI outputs copy what is in the photo, including the carmaker's grille shape and emblem. The licensing decision (no carmaker insignia) rules that out for a shipped base.

## Recommendation
Keep the **BIRCO kit truck as the production base** (template-first). It is the only candidate that:
- is ours to ship;
- has no carmaker design;
- is inside the game budget;
- has separate wheels, glass, lamps and mounts that work with the kit (paint, wheels, lift, shell);
- is closest to the owner's truck on every region except the camper shell and one front-fender point. These are fit numbers, not an independent test.

Its weakness is the look up close: boxy surfaces, plus a generic grille, headlights and mirrors. Fix that inside the BIRCO body. Use the TRELLIS.2 output as a **shape reference only** for rounding the hood edge, fender shoulders and cab corners. Do not take geometry or texture from it.

Keep the GPU generators (TRELLIS.2 first) in ModelForge's separate reconstruction path for custom vehicles and other objects, where no template exists.

If Edgar wants commercial Tripo tested, that needs his OK for a paid credit. It would be scored with these same scripts and cameras.

## Files and how to re-run
- `metrics.json`: every number above.
- `compare_photoA.jpg` and `compare_photoB.jpg`: photo, then each model in grey (top row) and textured (bottom row) at the solved camera.
- `compare_studio_grey.jpg` and `compare_studio_tex.jpg`: the same 4 fixed views for every model.
- `outline_A_<id>.jpg`: cyan is the model outline and pink is the photo outline (photo A).
- `scripts/compare.py` (scores), `scripts/renders.py` (renders) and `scripts/sheets.py` (sheets). Before running them:
  - Build the BIRCO truck with `python engine/kit/assemble.py build kit/recipes/owner_truck_nov2024.json /tmp/claude-0/sp/own_nov.glb`.
  - The owner photos come from Drive (ids in `evidence/kit_hd_01/fit_*.json`) and go in `/home/claude/owner_photos`.
- `engine/kit/render.cjs` now computes normals for meshes that have none. Without that, the Hunyuan and TripoSR grey renders came out black.
