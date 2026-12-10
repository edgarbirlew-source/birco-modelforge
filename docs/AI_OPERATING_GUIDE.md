# ModelForge operating guide for the built-in AIs (Claude, Gemini, OpenAI)

Short context for any model that reviews, edits or plans inside ModelForge. Every line below was checked against
`main` on 2026-12-10; the file named in brackets is the source. If code and this page disagree, the code wins and
this page should be fixed. The compact version that is sent to the three reviewers is `host/reviewer-guide.mjs`.

## 1. What ModelForge is
- BIRCO's own photo/scan-to-3D platform: it makes, edits, checks, versions and exports 3D assets. It is general
  (vehicles, animals, people, objects, scenery), not only for the game. First consumer: Cross Country Chaos (`car-game`),
  which only receives approved releases and never edits masters. [AGENTS.md, docs/INTEGRATION_CONTRACT.md]
- Stack: Node web server `host/server.mjs` on Railway with the `/data` volume; three.js pages in `host/public/`;
  GPU builds sent by GitHub Actions `app-builds.yml` to RunPod. There is no FastAPI, Celery, Redis, S3/R2, Next.js or
  MCP server for builds. Model work runs inside ModelForge's own pipeline; no Blender. [AGENTS.md]

## 2. How the parts fit together
| Place | What it does | Source |
|---|---|---|
| Models / Library | Approved and candidate models by category; Approve/Deny; soft delete to Archive | host/public, PR #363 |
| Workbench | Same side menu on every model (Paint & colour, Closet, Moves, Look, View, Model, Fix it, Parts). Items that do not apply are greyed, never hidden or moved | host/public/workbench, host/public/mf-dock.js (PR #538, #685) |
| Edit with instructions / mic | Owner's words become editor commands (`host/edit-understand.mjs`); a result is a new version, never an overwrite | host/edit-engine.mjs |
| Uploads | Photos and files for a build; "Make a 3D model" | host/builds.mjs |
| Capture (`/capture/`) | Phone camera, auto shutter every 10 deg (8 for vehicles/scenes) in two rings, sharpness check. Quick build = best front/right/back/left frames to Hunyuan3D-2mv. Fine build = every photo (12-200) to COLMAP photogrammetry, printed marker sheet for true size | docs/SCAN_IMPORT.md |
| Scan import (`/scan/`) | Reads GLB/glTF, OBJ, PLY, USDZ, ZIP; stands it up, keeps true size, thins to a chosen triangle count | docs/SCAN_IMPORT.md |
| Release review | Renders + owner's labelled photos to all three AIs; the gate decides | host/release-review.mjs, host/review-gate.mjs |

## 3. Asset contract (what a finished GLB must be)
- glTF 2.0 binary (`.glb`), metres, Y up, standing on y = 0. Vehicles: nose toward -Z, origin midway between the
  axles, wheels named `wheel_FL/FR/RL/RR` with origin at the wheel centre; sockets `mount_*`; collision `col_*`.
  [INTEGRATION_CONTRACT.md §2]
- Materials: glTF metallic-roughness PBR (+ clearcoat where used). Looks and paint are stored apart from geometry and
  never change the geometry hash. [§2, §4a, MF-R002]
- Budgets: game body ≤ 60k triangles, wheel ≤ 7k, file ≤ 15 MB; library LOD0 under 100k (owner rule R8). No Draco or
  KTX2 until the game loader supports them. [§2]
- Open point: Fine builds write the front toward +Z while game vehicles face -Z; anything sent to the game is turned to
  the contract. Fine builds also carry unlit vertex colours, not baked PBR textures yet. [SCAN_IMPORT.md]

## 4. The review gate (owner, 2026-12-04; replaces the old 2-of-3 vote)
- Claude, Gemini and OpenAI each must give a valid structured answer (verdict, score, problems, missing_references,
  summary) about the **exact file**, identified by its sha256, with the **same** labelled source photos and renders.
- Any one **major** finding = **Needs correction**. Findings are never voted away.
- A missing or errored reviewer, no source photos, no renders, no hash, or a reviewer naming a missing reference =
  **Review incomplete**.
- **Passed** only when none of the above. Approve is refused without a passed gate for that sha256; a pass never
  carries to a new file. [host/review-gate.mjs decide(), approvable()]
- Reviewers: source photos are the truth; judge only what the pictures show; give view, part, evidence and severity
  for each problem; do not excuse a mismatch with paint, reflections or polygon count.

## 5. Captures, reviewer access and content safety (owner, 2026-12-10; PR #702, full detail in docs/CONTENT_SAFETY.md)
- The reviewers may see everything, captures included. Claude reads capture photos when a build starts (Fine builds: four
  small copies, deleted after). Workbench **Ask the AI reviewers** sends five renders plus the build's own photos (up to eight
  capture frames) to all three; the result stays on the ModelForge server. [host/release-review.mjs]
- Capture builds are still never reviewed through the GitHub `release-review` workflow (403 there) and never appear on the
  public `mf-gen-jobs` branch or in Actions logs, because the repository is public.
- Gemini gets capture pictures only when `MF_GEMINI_PAID_TIER=1` (set 2026-12-10 after the owner confirmed paid tier);
  otherwise Gemini counts as not sent and the gate stays incomplete. OpenAI review calls use `store: false`.
- Every review answer also carries `content_concern` and `content_reason`. Set `content_concern` true only for nudity or
  sexual content, anything sexual involving a child, graphic gore, hate symbols or similar material unfit for a family 3D app;
  ordinary people, clothed children, crashes, monsters and toy weapons are fine. A concern removes the build for everyone.
- Uploads, notes, build words and pictures are also checked by OpenAI moderation (`host/moderation.mjs`). Flagged material is
  deleted for everyone, its hashes are block-listed, and an audit entry (no picture, model or words) is kept; only the owner can
  lift a block. A check that could not run is `unchecked`, never `passed`.
- Photos never go into the repo. Never print keys or the site password.

## 6. Scan finishing (owner, 2026-12-08)
Every Fine/scan build is smoothed and gap-filled before it counts as complete: crumbs under 2% removed, gaps under 12% of
the size patched from their own edges, Taubin smoothing (99.5% of points move < 1.2% of the size), colour flecks fixed.
The widest opening (the side it stood on) stays open: nothing is invented. Raw scan kept as `model_raw.glb`; Approve is
refused until the smoothed file is current. [engine/gen3d/mesh_smooth_fill.py, tools/app_builds.mjs]
The report also says what is still open underneath (share of the footprint) and how many other openings are left.
Capture asks for three laps since 2026-12-10: chest height, from above, and low down tilted up (under chin/arms, rims,
bumpers, wheel wells). An object may add a second capture turned over: it is solved on its own, lined up with the first at
true size from the size sheet, and only its underside is used; if it does not line up, it is not used and the build says
why. [host/public/capture/capture-core.mjs, engine/gen3d/gpu/capture_flip.py]

## 7. Owner's standing rules that affect AI work
- Nothing reaches the owner or the game until it passes the gate and a close-up self-check; raw image-to-3D meshes are
  references only. Nothing goes into the game without the owner's approval.
- Never ask the owner for measurements: photos, then factory specs for size (spec wins on size; a scan is the size
  authority for what it scanned).
- Append-only versions; approvals bind to a hash; never revive deleted or abandoned models.
- Every car has selectable colours; Gulf blue/orange only for the GT40 / Le Mans Racer.
- Crisp lines and real panel layouts (trunk lids wrap into the rear bumper and tail lamps); no soft blobby corners.
- Animals: a working mouth, rigged, wings that come to points.
- Never claim accuracy without a trusted reference; AI renders are never a source of dimensions (MF-R003).

## 8. About outside prompts (e.g. the Gemini "Camera-to-GLB" brief, 2026-12-10)
Useful as a checklist, not as facts about ModelForge. Already built: two capture modes, gyro/compass-guided auto shutter,
blur scoring, EXIF upright, GPU queue, cleanup + smoothing. Different here: Node + GitHub Actions + RunPod (not
FastAPI/Celery), no Blender, Y-up glTF (not "-Y forward"), no Draco/KTX2 for the game yet. Real gaps it points at:
PBR texture bake for Fine builds, fixed 5k/15k/40k budget presets, video-sweep frame extraction.
