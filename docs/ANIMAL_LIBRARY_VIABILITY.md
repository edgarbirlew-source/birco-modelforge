# Animal Asset Library: viability assessment (2026-11-29)

Work order: MODELFORGE MASTER ANIMAL ASSET LIBRARY (Edgar, 2026-11-29 15:18Z), lane 1 of 7: viability, permanent registry,
master target list, progress tracker. Sibling lanes own rigs/animations, facial expressions, the library screen,
materials and style modes, export and QC, and the 14 pilot animals. The "Build dinosaurs and map creatures" thread owns
the current dinosaur work; this document only records it.

Every number below was read from the repository, the model files or the GPU ledger on 2026-11-29, unless it is marked
**estimate** or **to confirm**. Labels: **Created** (exists in the repo), **Tested** (checked by a script or a test),
**Proposed** (not built), **Blocked** (cannot proceed without something outside this lane).

Files from this lane:

| File | What it is | State |
|---|---|---|
| `docs/animals/targets.json` | Master target list: 191 animals, permanent asset ids MFA-0001 to MFA-0191, species, rig family, aliases, shared-rig variants, version prefixes, GPU build ids | Created |
| `tools/animal_registry.py` | Builds the registry and the tracker from the model files; `--check` for CI, `--find` for duplicates | Created, Tested |
| `host/public/animals/registry.json` | Permanent registry (generated), read by the Animal Library screen (lane 4) | Created |
| `docs/animals/gpu_jobs.json` | Snapshot of the GPU build ledger (mf-gen-jobs branch) with cost per build | Created |
| Status page, section "Animal Asset Library" | Counts and phase progress bars (generated) | Created |

## 1. Existing ModelForge creature work

Live in the library today (`host/public/models/library.json`, kind `creature`): 14 models covering 13 registry animals.
Older versions preserved in `archive.json` for rollback: 31. All 45 belong to a registry entry (the check fails otherwise).

| Animal | Current model | How it was made | Facts read from the file | State |
|---|---|---|---|---|
| T-rex | cr2_trex_v3 | words build + finish + mouth + skin detail + Rig it | 193,688 tris, 2048 px colour + normal map, 14 joints, 8 clips | waiting on Edgar's look |
| Brachiosaurus | cr2_brachiosaurus_v6 | same | 193,260 tris, colour + normal, 19 joints, 8 clips | waiting on look |
| Triceratops | cr2_triceratops_v5 | same | 192,696 tris, colour + normal, 19 joints, 8 clips | waiting on look |
| Utahraptor | cr2_utahraptor_v3 | same | 194,012 tris, colour + normal, 14 joints, 8 clips | waiting on look |
| Pteranodon | cr2_pteranodon_v5 | same + paint pass + skin detail | 198,516 tris, 19 joints, 7 clips (flyer) | v4 look approved 2026-11-29 03:42Z; v5 (skin detail, PR #466) waiting on look |
| Black bear | cr2_black_bear_v4 | words build + finish + mouth + Rig it | 193,004 tris, 17 joints, 8 clips | waiting on look (mouth v4) |
| White-tailed deer | cr2_whitetail_deer_v4 | same | 192,204 tris, 17 joints, 8 clips | waiting on look (mouth v4) |
| Elk | elk_v3 | Hunyuan3D-2 from Edgar's photos, rebuilt surface | 194,998 tris, 4096 px colour + normal + gloss, 16 joints, 5 clips | waiting on look |
| Polar bear, grizzly, moose, arctic wolf, Stegosaurus | cr_*_v1 | v1 creature kit (simple shapes) | 112k-138k tris, vertex colour only, 17-19 joints, 5 clips | **style rejected by Edgar 2026-11-28**: need realistic rebuilds |

Working tools (Created, used on the animals above):

- Words build: the app draws front/side/back reference views from the animal's name, then Hunyuan3D-2mv builds a textured mesh
  on our RunPod GPU (`.github/workflows/app-builds.yml`, `tools/app_builds.mjs`, `engine/gen3d/gpu/runpod_run.py`).
- `recon/creatures_v2/finish.py` (stray pieces, paint holes, glossy eyeballs, centring), `mouth.py` (working jaw, teeth, tongue,
  lips), `wingtips.py`, `paint_pteranodon.py` (colour pass and skin normal map), sizes in `recon/creatures_v2/SPECS.md`.
- Rig it (`host/rig.mjs`, Workbench button): four-legged, two-legged (legs=2) and flyer skeletons, automatic weights,
  clips Idle, Walk, Run, Sit, Lay, Eat, Browse, Roar (flyers: Flap, Glide). Tested by `host/test-rig.mjs`.
- Paint an animal (`mf-paint.mjs`, PR #441): per body-part colours with fades, saved looks. Sounds tab (PR #366).
- Perceptifx model gate (CI): 200,000-triangle limit and Edgar's visual rules on every library model.
- Raw GPU builds not yet finished into the library: bison (2 builds from Edgar's photos), grizzly, moose, polar bear.
  The arctic wolf build failed after 130 s.

Lessons already learned (from project memory and Edgar's reviews): raw builds come out flat beige and need a colour pass;
painted eyes blur on big heads, so use real eyeballs; every animal needs a real mouth; wings end in points; never show
a raw GPU mesh as a finished animal.

## 2. Generation engines

| Engine | Where it runs | Used for | Quality evidence | Verdict |
|---|---|---|---|---|
| Hunyuan3D-2mv (multi-view) | own RunPod GPU, $40/month cap | all realistic v2 animals | 7 animals reached rigged and animated; textures 2048 px colour, normal maps only after the skin detail pass (PR #466) | **Main engine**: keep |
| Hunyuan3D-2 (single photo) | own RunPod GPU | elk, bison from Edgar's photos | elk_v3 is the best-textured animal (4096 px + normal map) after rework | Keep for animals Edgar has photos of |
| TRELLIS / TRELLIS.2 | own RunPod GPU (gen3d-trellis2 branches) | F-350 tests only | lumpier surfaces on hard bodies; not tried on animals | Try on 2 pilot animals before using at scale |
| Replicate (any model) | paid API | none | — | **Not used** (Edgar 2026-11-29: own RunPod route only) |
| v1 creature kit (SDF shapes) | ModelForge CPU, $0 | 2026-11-28 v1 animals | rejected by Edgar ("terrible") | **Do not use** for delivery |

What the engines do not give us, and which lanes must add: anatomy-true limbs and digits (claws, hooves, pads come out
blurred), mouths (we cut them), eyes (we add eyeballs), species surface detail (fur direction, scales, feathers need normal
and roughness maps), thin parts (whiskers, antennae, insect legs, fins, tentacles come out fused or missing). Thin-limbed
animals (insects, spiders, birds' legs, octopus) are the highest risk for image-to-3D and will likely need parts built in
ModelForge on top of the generated body (the same "photo mesh is the body, clean parts on top" rule used for cars).

## 3. Rigging and animation

Created and Tested: four-legged, level-body two-legged and flyer rigs with 8 clips. Rig it refuses upright bodies
("Upright animals are not supported yet"), so these rig families are **missing** and belong to the rigs/animations lane:
primate (upright and knuckle-walking), bird (perching, wing fold), snake (spine chain), fish and marine mammal (body wave,
fins, flukes), reptile (sprawling legs), insect and multi-legged (6 to many legs), tentacled, soft body (worm, snail,
caterpillar). The registry records the needed family per animal (`rig`) and which animal shares another's rig
(`variant_of`, 30 animals), so one rig serves several species. Clip names in a file are not proof of good motion: QC decides.

## 4. Facial expressions

No animal carries morph targets today (checked in every GLB: 0). The project already has a face rig for people
(Cohen face rig, `workbench/face-rig.js`), which is the starting point for the facial lane. Animal mouths already open on
a jaw bone (`mouth.py`), so jaw-driven expressions (mouth open, roar, eat, pant, yawn) can start before morph targets.

## 5. Licensing

| Item | Licence | What it means for us |
|---|---|---|
| Hunyuan3D-2 / 2mv weights | Tencent Hunyuan 3D 2.0 Community License | Use allowed for our products, **not in the EU, UK or South Korea**, and a separate Tencent licence is needed above 1 million monthly active users. Outputs are ours. Recorded on every build (`engine/gen3d/gpu/pod_job.py`). **Owner decision 1.** |
| TRELLIS / TRELLIS.2 | MIT (docs/LICENSES.md) | No territory limit: the fallback if the Hunyuan territory limit matters |
| AI-drawn reference views | generated by our app from words | No third-party photos inside the model; sizes come from published facts (Britannica, museum pages), which are not copyrightable |
| Edgar's uploaded photos (bison, elk) | Edgar's | Edgar confirms rights before any public release (standing rule) |
| Third-party animal models or textures | none used | Any future one needs a licence record in docs/LICENSES.md first; no purchases without approval |
| Approved character assets (Recon the Raccoon, Cohen, CCC vehicles) | ours | Never altered by this library; the generic raccoon (MFA-0049) is a separate asset |

## 6. Storage

Today every model lives in git (`host/public/models/data`, deployed to Railway with the app). Measured 2026-11-29:
the folder is 1.27 GB, the git history 1.1 GB, the 53 creature files (all versions, kit game copies included) 370 MB.
A finished animal is about 10 MB, and animals have kept 2 to 6 versions each.

**Estimate:** 191 animals x (master + game + mobile copies + about 3 kept versions) is roughly 8 to 11 GB. That does not
fit in a git repository deployed on every push (GitHub warns above a few GB; single files must stay under 100 MB).

Proposed (needs **owner decision 2**):

1. Keep in git only the current game-size GLB of each animal (what the app shows), as today.
2. Move masters, older versions and texture/animation packages to permanent storage, recorded in the registry by
   sha256 so a file can never silently change. Options:
   - GitHub Release assets on this repository: no extra cost, up to 2 GB per file, versioned by tag. **Recommended.**
   - A Railway bucket or volume: billed per GB per month on Railway (price **to confirm** before any purchase).
   - The BIRCO Drive folder: free within existing storage, but slower to serve and not addressable by hash.
3. Never use the GPU builder's temporary download links as storage: raw builds are already copied to the mf-gen-jobs branch.

Until then nothing is lost: every version is in git and in the registry. The decision is needed before about 50 finished animals.

## 7. Processing capacity and costs

GPU (from `docs/animals/gpu_jobs.json`, RunPod list price x pod lifetime, an estimate not an invoice):

- 16 GPU attempts on animals so far: **$1.14** total; median **$0.067** per attempt (range $0.008 to $0.18), 2 failed.
- All app builds this month: $3.54; all GPU work this month including other jobs: $9.81 of the **$40 monthly cap**
  (owner-approved). No new subscription or purchase is needed for animal production.
- **Estimate:** at about 3 attempts per animal (build, retry, part re-builds), 150 animals cost about $30 of GPU, inside one
  month's cap. GPU money is not the bottleneck.

Real bottlenecks (in order):

1. Finishing labour per animal: eyes, mouth, colour pass, rig fit, clips, fixes after Edgar's review. The 8 animated
   animals took 2 to 6 versions each (registry version history) and, **estimate**, about 1.5 days of thread time.
2. Edgar's review time: every animal needs his look review, and 0 animals have passed it on their current version.
3. Rig families that do not exist yet (section 3): 100 of the 191 animals need a rig family that does not exist yet (registry `rig` field: 30 bird, 15 reptile, 12 primate, 11 insect, 9 fish, 8 marine mammal, 5 multi-legged, 4 snake, 3 tentacled, 3 soft body).
4. Repository size (section 6).

Other running costs: Claude, Gemini and OpenAI calls for reviews and reference-view drawing are on existing keys and are not
metered per asset yet; the registry records GPU cost per animal and marks the rest as not metered.

## 8. Asset registry and tracker

Each animal has a permanent entry (`host/public/animals/registry.json`) with every field from section 13 of the work order:
asset id, name, species, category, current version, model/texture/rig/animation/expression files, export formats,
references, licence, QC evidence, readiness, known limitations, cost, last change, and the full version history including
archived versions. Facts like triangles, texture sizes, joints, clips and morph targets are read from the GLB itself.

Duplicate prevention (Tested by `--check`): no repeated asset id, slug, name or alias; every live library creature must
belong to an entry; asset ids are never renumbered or reused; `--find <name>` before adding an animal; 30 animals are
marked `variant_of` another so their rig and clips are reused instead of regenerated.

Stage definitions (each stage needs the one before it):

| Stage | Counts when |
|---|---|
| Identified | on the master list |
| Queued | assigned to an active lane (the 14 pilot animals) or a GPU build ran |
| Generated | a finished model is in the library (kit v1 models count but are flagged awaiting correction) |
| Textured | the file has a base-colour texture |
| Rigged | the file has a skeleton bound to the mesh |
| Animated | the file has at least one clip |
| QC passed | every automatic check on the model passes and Edgar's look review of that version passed |
| Production-ready | QC passed, export/re-import evidence in `evidence/animals/<id>/export*`, facial morph targets, and Idle, Walk, Run clips |
| Failed | a GPU build failed and no model exists |
| Awaiting correction | kit-only model, a failing check, or a rejected look review |

Tracker percentages are met items divided by total items, computed by the script: animal counts for the production
phases, a feature list for the prototype (a feature counts when the Animal Library page marks it with
`data-feature="<key>"` or the Workbench already has it), and the sections of this document plus the pilot validation
for the research phase. Nothing is typed in by hand. The registry and Status page refresh on every change
(`python3 tools/animal_registry.py`; publish-check fails on a duplicate animal and warns when the registry is out of date). The 6 AM, noon and 6 PM Eastern report
reads the same numbers.

## 9. Risks and blockers

- Image-to-3D quality on thin parts (insects, spiders, bird legs, tentacles, whiskers): high risk. Plan parts built in
  ModelForge on top. Test 2 thin-limbed animals early.
- No animal has passed Edgar's look review on its current version, so QC passed is 0 of 191.
- Upright, snake, fish, insect and tentacle rigs do not exist (lane 2).
- Repository size (section 6): Blocked on owner decision 2 beyond about 50 animals.
- FBX, USD and Blender exports are not built; today only GLB downloads exist (lane 6).

## 10. Owner decisions (Edgar)

1. **Hunyuan territory limit**: the Hunyuan licence excludes the EU, UK and South Korea. If BIRCO games or shows will be
   released there, switch animal production to TRELLIS (MIT) or get a Tencent licence. Recommended: keep Hunyuan for
   now and test TRELLIS on two pilot animals so we can switch without rework.
2. **Permanent storage for masters and old versions**: GitHub Release assets (no cost, recommended), a Railway bucket
   (monthly cost, needs purchase approval) or Drive.
3. Nothing reaches a game without Edgar's approval (standing rule, unchanged).

## 11. Recommended production order

1. Pilot 14 (lane 7): lion, gorilla, orangutan, grizzly bear, gray wolf, giraffe, zebra, beaver, African elephant,
   crocodile, bald eagle, bottlenose dolphin, python, raccoon. They cover every rig family except insects and tentacles.
2. Rebuild the four kit-only map animals (polar bear, grizzly, moose, arctic wolf) and finish the bison from the builds
   that already exist (no new GPU cost for bison, grizzly, moose and polar bear).
3. Then variants that reuse a finished rig (`variant_of`): 30 animals at low cost.
4. Then group by rig family, highest-recognition animals first, insects and tentacled animals last.
