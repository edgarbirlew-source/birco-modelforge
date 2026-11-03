# AI generator test on the F-350 (2026-11-03)

Engine and design: `docs/AI_GENERATOR_ENGINE.md`. Interactive results: the "ModelForge Generator" page
(https://claude.ai/artifact/3RJEM315J2J7PLxAq5HDvK, private to the owner).

## Inputs and labelling

| Input | What it is | Configuration |
|---|---|---|
| Photo A | **REAL owner photo** 20241127_081836, passenger front 3/4 | Nov 2024, camper shell (the benchmark) |
| Photo B | **REAL owner photo**, driver side, cropped | May 2026, no shell |
| AI sheet views | **AI-GENERATED** reference sheet images, not photographs of this truck | Shell |

AI-generated images are tagged "AI IMAGE" on the page and in each job's `source` field. They are never mixed into a
real-photo job. Everything a model shows on a side the photo does not see is **inferred geometry** (an AI prediction),
not a measurement.

No roof, hood, door or panel coordinates were entered by hand. The only operator inputs are the photo, the model
name and, for the comparison only, the G3 reference.

## Method

1. The job (photo plus model name) is pushed to the `mf-gen-jobs` branch. A free GitHub-hosted CPU runner downloads
   the open weights and runs the model. Outputs: `mesh.glb`, what the model saw after background removal, turntable
   renders (TripoSR) and `meta.json` with model, code commit, licence, timings and input hashes.
2. `engine/gen3d/align_segment.py` places the generated mesh on G3 for comparison: initial heading from the photo's
   solved camera, then symmetric trimmed ICP with **one uniform scale**. No shape is changed.
3. Each generated triangle takes the label of the nearest G3 component, smoothed over mesh adjacency. Shared boundary
   loops between parts are stored once.
4. Edit test: push one part's interior vertices out 2 cm. Accepted only if its shared boundary vertices do not move and
   no other part changes. Moving the shared edge itself is refused.

Distances measure **agreement with G3**, not absolute accuracy. G3 is itself a prototype with its own uncertainty.
The checks are reported separately and not combined into a score.

## Results: TripoSR (MIT), single photo

| Check | Photo A vs G3 2024 | Photo B vs G3 2026 |
|---|---|---|
| Runtime on free CPU runner | 418 s total (inference 38 s, mesh 109 s) | 349 s total |
| Mesh | 69,394 vertices, 138,628 faces, 11 components | 48,328 vertices, 96,484 faces |
| Width / length, raw output (G3) | 0.564 (0.407) | 0.425 (0.390) |
| Height / length, raw output (G3) | 0.503 (0.288) | 0.377 (0.294) |
| Length after one uniform fit (G3) | 5.44 m (6.73 m) | 6.47 m (6.73 m) |
| Roof width (G3) | 1.76 m (1.92 m) | 1.28 m (1.69 m) |
| Surface distance gen to G3, median / p90 | 14.8 / 35.3 cm | 9.9 / 48.6 cm |
| Surface distance G3 to gen, median / p90 | 16.4 / 53.6 cm | 9.1 / 22.2 cm |
| Cab | 18.2 cm | 9.7 cm |
| Hood / fenders L, R | 31.7 / 24.9, 25.1 cm | 4.8 / 8.7, 12.5 cm |
| Grille / headlights L, R | 73.1 / 79.0, 73.4 cm | 7.4 / 10.8, 12.3 cm |
| Front bumper and bull-bar | 86.4 cm | 6.4 cm |
| Wheels FL, FR, RL, RR | 37.3, 41.3, 12.1, 13.1 cm | 11.3, 10.4, 11.8, 14.2 cm |
| Doors (4) | 16.3 to 19.4 cm | 4.3 to 9.2 cm |
| Bed | 13.9 cm | 10.0 cm |
| Camper shell | 10.6 cm | n/a (2026 has no shell) |
| Parts produced | 18 | 21 |
| Edit test | Accepted, shared edge unmoved, other parts unchanged; shared-edge move refused | Same |

Repeat run: a second, independent runner (run 41568214031) regenerated both jobs from the same inputs and produced
the same mesh for photo A (69,394 vertices, 138,628 faces), so TripoSR output is reproducible from the recorded
inputs and code commit.

Reading:

- **Acceptance test 1 (one photo to a complete rotatable truck): met at prototype quality.** Both photos produced a
  complete, closed-looking truck with all four wheels, the cab, the bed and (photo A) the camper shell, including the
  sides the photo does not show. Nothing was placed by hand.
- From photo A (front 3/4) TripoSR **foreshortens the truck**: too short and too tall for its length, so the front end
  (grille, headlights, bumper) sits 70 to 90 cm from where G3 has it after a uniform fit. This is a known weakness of
  single-image feed-forward models on long objects seen at an angle.
- From photo B (side) length and the side panels agree with G3 to within about 5 to 12 cm, but the roof is narrow
  (1.28 m vs 1.69 m): the side photo carries no width information, so width is guessed.
- Surface detail is coarse (TripoSR marching cubes at 320³ on CPU, vertex colour only). Not game-ready.
- **Acceptance test 3 (components editable without damaging the assembly): met** for the edit test above on both
  meshes. Segmentation currently borrows part names from G3; for objects with no reference it needs the learned
  segmenter planned for the GPU phase.

## Results: Hunyuan3D-2 and multi-view

First attempt (run 41568214042, 30 steps, bfloat16, CPU runner): the model loaded and the inputs were processed, but
diffusion sampling took **about 80 minutes per step** (2 of 30 steps in 2 h 40 min) and the run hit its 5-hour limit.
Hunyuan3D-2 at full settings is not practical on the free CPU runner.

Second attempt (in progress): the 5-step turbo variants (`hunyuan3d-dit-v2-0-turbo`, `hunyuan3d-dit-v2-mv-turbo`) in
float32, installed from Tencent's source. Results are added here when the run finishes.

**Acceptance test 2 (more photos improve accuracy) is not yet shown.** Photos A and B show different configurations
(2024 with shell, 2026 without), so a multi-view job from them mixes two states of the truck; it is run to test the
mechanism, and its comparison is read with that caveat. A clean test needs two or more photos of one configuration.
The owner photo set has only photo A for the 2024 benchmark, and new photos are not requested.
