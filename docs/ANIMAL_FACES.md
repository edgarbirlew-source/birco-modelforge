# Animal facial expression system (Master Animal Library, section 6)

Status 2026-11-29 15:45Z: **paused** (Edgar: hold the mass asset library until credits reset on Wednesday 2026-12-02).

## What exists (this branch)
- `recon/creatures_v2/expressions.py in.glb out.glb --profile=mammal|herbivore|reptile|beak [--eyes=x,y,z,r] [--report=r.json]`
  runs LAST on a finished, rigged animal (finish -> mouth -> Rig it -> skin_detail -> expressions). It keeps every mesh,
  bone, material and clip and adds:
  - 43 morph targets (ARKit names where they fit): jawOpen, mouthClose, eyeBlink/Squint/Wide/Droop L+R, brows, noseSneer,
    mouthUpperUp/LowerDown/Smile/Frown/Stretch L+R, pucker, funnel, cheekPuff, tongueOut, throatSwallow, nostrilFlare,
    eyesLook Left/Right/Up/Down, ears Back/Forward/Droop L+R (mammals only). Stored sparse, so files grow ~1-2 MB.
  - an `eyelids` mesh (upper + lower lid per eye, skinned to `head`, skin colour sampled round the eye, dark lash line).
  - `--eyes=` for animals with only painted eyes (Triceratops): adds a glossy eyeball 35% sunk into the skin so it can blink.
  - expression library in scene extras `faceRig`: all 34 faces of the work order, realistic (per profile limits) and
    cartoon (exaggerated), plus the 15 standard talking mouth shapes (visemes).
  - clips that animate only face weights: `Face <name>`, `Cartoon <name>`, and moving ones (Blink, Chew, Eat, Swallow,
    Drink, Pant, Yawn, Sleep, Growl, Roar, Look around, Idle, Talk, Cartoon Talk).
- `recon/creatures_v2/gltfio.py`: read/extend an existing GLB in place (sparse morph accessors).
- Workbench face panel (`host/public/workbench/face-rig.js`): Realistic/Cartoon toggle, one button per expression,
  talking mouth shapes, moving faces, extra slider groups (eye look, droop, ears, nose, tongue/throat/cheeks), animal
  face close-up; face clips are kept out of the body-moves bar.
- Checked: three.js loads all targets and clips; GLTFExporter round trip keeps all 43 targets and 94 clips.

## Settings used in the test runs (on the library models of 2026-11-29 morning)
| animal | profile | extra |
|---|---|---|
| black bear v4 | mammal | ears auto |
| white-tailed deer v4 | herbivore | |
| T-rex, Utahraptor, Brachiosaurus | reptile | |
| Pteranodon | beak | |
| Triceratops | beak | `--eyes=.539,2.745,3.0,.075` (painted eye found from the texture) |

## Known issues seen in the test renders
- Mid-blink (weights ~0.3-0.7) the lid edge dips into the eyeball for a frame; expressions use Squint/Droop instead, and
  the Blink clip passes through it in 0.06 s.
- Bear ears move only a little (small round ears); deer ears not yet checked close up.
- Brachiosaurus and T-rex Roar show a dark corner flap at the mouth corner: that comes from mouth.py (also in the
  existing Roar clip), not from the face system.
- Beak animals have few visible face moves (no lips): realistic by design; cartoon set relies on brows and eyes.

## First steps on resume (2026-12-02)
1. Rebase on main; run expressions.py on the CURRENT library versions (skin-detail dinos are trex_v3, utahraptor_v3,
   brachiosaurus_v6, triceratops_v5, pteranodon_v5; bear v4, deer v4).
2. Close-up self-check sheets (eyes, ears, snarl, roar, talk), then add `_v+1` library rows (archive the old ones)
   and run release-review.yml on the PR branch ref; publish only on 2 of 3 "ready".
3. Then roll the face pass into the pilot-animal pipeline (one line per animal in the build script).
