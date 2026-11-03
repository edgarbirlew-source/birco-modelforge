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

Second attempt (run 41638487990): the 5-step turbo variants in float32, installed from Tencent's source at commit
f8db630. The multi-view job finished: 3.4 min model load, 10.5 min diffusion, 75 min volume decoding at octree 256
(92 min in total). The run then hit its 150-minute limit while decoding the AI-sheet job.

### Hunyuan3D-2mv turbo, photos A (as front) + B (as left), REAL photos

| Check | vs G3 2024 | vs G3 2026 |
|---|---|---|
| Mesh | 191,034 vertices, 382,428 faces, watertight, 41 components (loose fragments) | same mesh |
| Width / length, raw output (G3) | 0.509 (0.407), inflated by loose fragments beside the body | 0.509 (0.390) |
| Height / length, raw output (G3) | 0.330 (0.288) | 0.330 (0.294) |
| Length after one uniform fit (G3) | 6.54 m (6.73 m) | 6.50 m (6.73 m) |
| Roof width (G3) | 1.78 m (1.92 m) | 1.78 m (1.69 m) |
| Surface distance gen to G3, median / p90 | 10.2 / 40.9 cm | 10.8 / 54.0 cm |
| Surface distance G3 to gen, median / p90 | 8.0 / 21.9 cm | 6.9 / 19.4 cm |
| Cab / hood / fenders L, R | 8.9 / 8.2 / 6.9, 8.6 cm | 7.1 / 7.6 / 6.8, 8.1 cm |
| Grille / headlights L, R | 5.3 / 6.1, 12.5 cm | 4.3 / 5.6, 7.0 cm |
| Front bumper and bull-bar | 6.8 cm | 6.7 cm |
| Wheels FL, FR, RL, RR | 5.5, 5.8, 9.5, 11.7 cm | 4.5, 4.9, 5.6, 6.4 cm |
| Doors (4) | 4.7 to 8.0 cm | 3.7 to 6.9 cm |
| Bed / camper shell | 7.8 / 9.5 cm | 8.8 / n/a |
| Mirrors L, R / rear bumper | 14.6, 19.9 / 30.2 cm | 13.1, 17.9 / 35.2 cm |
| Parts / edit test | 22 parts; accepted with shared edge unmoved, other parts unchanged; shared-edge move refused | 21 parts; same |

Reading:

- Hunyuan3D-2mv from the two real photos gives a much closer truck than TripoSR: the front end, which TripoSR from
  photo A placed 70 to 90 cm off, is now 5 to 13 cm from G3, and the side profile follows the G3 outline including
  the camper shell (photo A shows it). Weak areas: mirrors, the rear bumper, and loose fragments that a clean-up step
  must remove.
- The model inferred a shell, so the result reads as the 2024 configuration. Because B is a 2026 photo, this run
  mixes configurations and the closeness to both G3 versions is within a few centimetres of each other.
- Like-for-like check, below: the same model family and settings on photo A alone.

### Hunyuan3D-2 turbo, photo A alone (same settings), and what the second photo changed

Run 41663049890: 80 min in total; 142,991 vertices, 286,070 faces, watertight, 7 components. The automatic fit chose
the wrong end as the front (lower ICP residual, 10.1 vs 11.7 cm, because the foreshortened mesh is nearly symmetric
in length); the comparison below uses the correct orientation, chosen by eye from the ortho views with `--flip 0`.
Production needs an automatic orientation check (for example the photo camera direction) instead of this override.

| Check vs G3 2024 | Photo A alone | Photos A + B | Change |
|---|---|---|---|
| Length after one uniform fit (G3 6.73 m) | 6.15 m | 6.54 m | closer |
| Height / length, raw (G3 0.288) | 0.359 | 0.330 | closer |
| Front bumper / grille / headlights | 19.0 / 18.8 / 26 cm | 6.8 / 5.3 / 6 to 12.5 cm | closer |
| Hood / cab | 9.3 / 15.3 cm | 8.2 / 8.9 cm | closer |
| Doors / fenders | 8.1 to 8.7 / 8.6 to 8.7 cm | 4.7 to 8.0 / 6.9 to 8.6 cm | closer |
| Bed / camper shell | 13.5 / 12.4 cm | 7.8 / 9.5 cm | closer |
| Rear bumper / mirrors | 23.0 / 17 to 18 cm | 30.2 / 15 to 20 cm | rear bumper worse |
| Surface distance G3 to gen, median / p90 | 11.2 / 24.0 cm | 8.0 / 21.9 cm | closer |

**Acceptance test 2 (more photos improve accuracy): shown for this pair**, with one caveat: photo B is the 2026
configuration, so the second view adds the true side profile but from a different state of the truck. The single 3/4
photo is still foreshortened (too short, too tall), which is the perspective effect the owner pointed out: the far end
of a 3/4 photo looks smaller and the model copies it. The straight-on views of the owner's reference sheet are the
next test (job `f350_SHEET4_hy2mv`, AI-generated inputs, labelled as such).
- The AI-sheet job (`f350_AIREF_hy2mv`) is on hold to save runner minutes. Its inputs are AI-generated images and its
  output would be labelled as such.

**Acceptance test 2 (more photos improve accuracy) is not yet shown.** Photos A and B show different configurations
(2024 with shell, 2026 without), so a multi-view job from them mixes two states of the truck; it is run to test the
mechanism, and its comparison is read with that caveat. A clean test needs two or more photos of one configuration.
The owner photo set has only photo A for the 2024 benchmark, and new photos are not requested.

### Owner's reference sheet (AI-GENERATED), four straight-on views

The owner pointed out that a 3/4 photo makes the far end of the truck look smaller and the model copies that. He
supplied a 12-panel AI-generated reference sheet; the intact front, rear, left and right panels were cropped and given
to Hunyuan3D-2mv turbo as the four named views (job `f350_SHEET4_hy2mv`, run 41667393526, 165 min while sharing the
runner pool with another run).

| Check vs G3 2024 | Sheet, 4 views | Photos A + B | Photo A alone |
|---|---|---|---|
| Length after one uniform fit (G3 6.73 m) | 5.87 m | 6.54 m | 6.15 m |
| Height / length, raw (G3 0.288) | 0.365 | 0.330 | 0.359 |
| Front bumper / grille / headlights | 51.0 / 44.9 / 47 to 48 cm | 6.8 / 5.3 / 6 to 12.5 cm | 19.0 / 18.8 / 26 cm |
| Hood / cab | 6.6 / 11.4 cm | 8.2 / 8.9 cm | 9.3 / 15.3 cm |
| Doors / wheels | 5.4 to 6.3 / 6.4 to 8.9 cm | 4.7 to 8.0 / 5.5 to 11.7 cm | 8.1 to 8.7 / 7.2 to 9.1 cm |
| Rear bumper / mirrors | 19.7 / 20 to 22 cm | 30.2 / 15 to 20 cm | 23.0 / 17 to 18 cm |

Why the sheet came out short: measured on its own silhouettes, the sheet's side views have height/length 0.34 (left
0.338, right 0.341), against 0.288 for G3, which is built from the real photos and scaled from the published 79.9 in
width. Its front view agrees with G3 (height/width 0.70 vs 0.71). So the sheet draws the truck about 18% too short, and
the model reproduced that. A straight-on view removes perspective, but only helps if its proportions are right.

Next test (job `f350_SHEET4L_hy2mv`): the same sheet with its side views stretched horizontally (x1.174 left, x1.184
right) to the G3 ratio. The stretch uses one number from the real truck; it is input normalisation, not hand-placed
geometry, and it is recorded in the job's `view_scale_x`.

### Reference sheet with corrected side views (job `f350_SHEET4L_hy2mv`)

115 min on the runner; 155,845 vertices, watertight, 9 components (fewer loose fragments than the other runs).

| Check vs G3 2024 | Sheet, corrected | Sheet, as drawn | Photos A + B |
|---|---|---|---|
| Length after one uniform fit (G3 6.73 m) | 6.10 m | 5.87 m | 6.54 m |
| Height / length, raw (G3 0.288) | 0.327 | 0.365 | 0.330 |
| Front bumper / grille / headlights | 32.7 / 24.5 / 29.4 cm | 51.0 / 44.9 / 47 to 48 cm | 6.8 / 5.3 / 6 to 12.5 cm |
| Hood / cab | 4.3 / 6.3 cm | 6.6 / 11.4 cm | 8.2 / 8.9 cm |
| Bed / camper shell | 7.3 / 7.5 cm | 9.7 / 9.9 cm | 7.8 / 9.5 cm |
| Doors / fenders / wheels | 7.9 to 8.4 / 6.5 / 7.0 to 7.6 cm | 5.4 to 6.3 / 8.6 to 9.1 / 6.4 to 8.9 cm | 4.7 to 8.0 / 6.9 to 8.6 / 5.5 to 11.7 cm |
| Surface distance G3 to gen, median / p90 | 7.6 / 23.5 cm | 9.0 / 30.1 cm | 8.0 / 21.9 cm |

Reading: correcting the sheet's ratio halved the front-end error and gives the closest cab, hood, bed and shell of any
run, but the model still compresses length (6.10 m) and the front stays 25 to 33 cm off. The closest front end still
comes from the two real photos. Neither result is approved; all are prototypes for the owner's visual review.

## Summary of the F-350 runs

| Run | Inputs | Front end vs G3 | Body panels vs G3 | Runtime (free CPU) |
|---|---|---|---|---|
| TripoSR | REAL photo A | 70 to 90 cm | 16 to 32 cm | 7 min |
| TripoSR | REAL photo B | 6 to 12 cm | 4 to 13 cm; roof 41 cm narrow | 6 min |
| Hunyuan3D-2 turbo | REAL photo A | 19 to 26 cm | 8 to 15 cm | 80 min |
| Hunyuan3D-2mv turbo | REAL photos A + B | 5 to 13 cm | 5 to 9 cm | 92 min |
| Hunyuan3D-2mv turbo | AI sheet, as drawn | 45 to 51 cm | 5 to 11 cm | 165 min (shared pool) |
| Hunyuan3D-2mv turbo | AI sheet, side ratio corrected | 25 to 33 cm | 4 to 8 cm | 115 min |

Distances are per-part medians after one uniform scale, measured against G3, itself a prototype.
