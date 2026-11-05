# ModelForge whole-object reconstruction: viability report (Phase 1)

Date: 2026-11-02. Status: **research**. Nothing in this report is a prototype, a quality claim or a production release.
It answers the eight first-return questions in the "Master Reconstruction Architecture Correction" directive.
Every finding below was checked on this machine today, unless it is marked as a judgement.

## Evidence key

- **Measured**: observed in a run or log today.
- **Inferred**: follows from a model or prior plus measured data, with a stated uncertainty.
- **Unknown**: no evidence either way.

## 1. What the current engine actually does

| Module | What it does | Single global frame? |
|---|---|---|
| `recon/loft_recon.py` | Lofts 64 parts from pixel columns of an AI-generated 5-view sheet. That sheet is not a photo of the owner's truck. | No. Each part is lofted from its own view slices. |
| `recon/hull_recon.py` | Silhouette SDF hull with projected texture and parametric wheels. | One frame, but only for the outline. It has no panels. |
| `recon/vehicle_recon.py` | Ingests an AI mesh. | Whatever the generator produced. |
| `recon/photo_fit.py` | Solves one camera from a silhouette and scores outline overlap (92.0% for V1/V2). | Per photo. |
| `recon/landmark_check.py`, `recon/qc.py` | Landmark errors, waviness, penetrations and attachment rules on a finished mesh. | Checks only. They do not reconstruct. |
| `recon/hood_bench.py`, `recon/hood_fit.py` (PR #6) | Two-photo joint bundle adjustment with left/right symmetry, a width scale prior and a 12-parameter hood, with Monte Carlo and hold-outs. | **Yes, but only for hood landmarks.** |
| `recon/inference/` | Provider abstraction for AI generators with a $0 spend cap. | Not applicable. Every real provider is unreachable from here. |
| Workbench (`studio/workbench`) | three.js viewer, part select, carving, clay/wire/material modes, IndexedDB saves, GLB export. | Displays whatever it is given. |

## 2. Why the components come out disconnected or inconsistent

1. **No shared solve.** V1 and V2 parts were each shaped against their own view (loft slices, then per-feature landmark corrections in V2). No single set of cameras and 3D points ties the hood, fenders and grille together. The hood benchmark proved this: the solved hood is 121 ± 5 cm wide at the front. V2's is 76 cm, and V2's fenders and grille were built around that wrong 76 cm.
2. **The source was not the truck.** V1 and V2 came from an AI sheet, so even perfect lofting reproduces a generic truck.
3. **Panels have no shared boundaries.** Each part owns its own edges, so a gap or overlap between neighbours is invisible to the builder. It only shows up later as a QC penetration.
4. **The metric rewarded the wrong thing.** Silhouette overlap (92%) cannot see a hood 45 cm too narrow when the fenders cover the outline.
5. **Scale was taken from the wheelbase.** That fails when the two photos show different wheels (a 14% swing, measured in PR #6).

## 3. Whole-object technologies that can run here

Machine: 4 CPUs, 15 GB RAM, **no GPU**, about 26 GB free disk. Network: pypi.org and github.com are reachable. huggingface.co and download.pytorch.org are blocked.

| Technology | Status here | Evidence |
|---|---|---|
| **COLMAP sparse SfM** (pycolmap 4.2.1, BSD) | **Runs on CPU.** | Measured: a synthetic control with 30 renders of the V2 model registered 30/30 cameras and 4,850 points, with 0.27 px reprojection error. Camera centres came back within 6 mm median (11 mm max). The solve took 15 s. |
| COLMAP dense (PatchMatch MVS) | **Does not run.** | Measured: "Dense stereo reconstruction requires CUDA or HIP". |
| OpenMVS (AGPL) dense and mesh, CPU | Probably buildable from GitHub source. | Inferred, not yet built. The AGPL licence matters if it is ever served to customers. Keep it as an offline tool. |
| OpenMVG (MPL-2) | Buildable. Overlaps with COLMAP. | Inferred. COLMAP is preferred. |
| Neural depth (Depth Anything, DUSt3R/MASt3R, VGGT) | **Blocked.** The weights are on Hugging Face and the PyTorch wheels are on a blocked host. Without a GPU it would be slow even if reachable. | Measured network block. |
| AI single-image or multi-image 3D (TRELLIS, Hunyuan3D, Tripo) | **Blocked.** No reachable host and $0 budget. Edgar called past outputs "melted plastic". | Measured. |
| Landmark and curve bundle adjustment (our own, scipy) | **Runs.** Proven on the hood. | Measured, PR #6. |

## 4. Capabilities reusable immediately

- The hood benchmark solver: two-photo cameras, symmetry linking, EXIF focal prior, structural priors, Monte Carlo, hold-outs. It extends to whole-vehicle landmarks without new dependencies.
- COLMAP sparse SfM for any future photo set with overlap.
- `qc.py`: penetrations, waviness and attachment rules. These become the interface checks.
- `landmark_check.py` and `hood_overlay.py`: per-photo reprojection overlays.
- Blender render scripts for clay, wire and material views.
- The Workbench viewer, saves, GLB export and the test harness (`tests/workbench_check.js`).

## 5. Recommended architecture and sequence

The **global object model** is one record holding:
- cameras;
- 3D landmarks and curves, each tagged with its source (photo-measured, symmetry-inferred, spec prior or assumption) and a covariance;
- vehicle-level parameters: length, width, height, wheelbase, track, axle positions, cab and bed break, and roof line.

Components are derived from that model and never stored independently.

1. **Global solve (G1).** Extend `hood_bench` into `recon/global_solve.py`. It jointly adjusts all cameras plus about 60 whole-vehicle landmarks: wheel centres, arch and fender edges, belt line, roof, windshield, mirrors, bumper, grille and lamps. It enforces symmetry with known asymmetries flagged. Scale comes from published widths and track, held by priors only where they apply to this exact configuration.
2. **Global template (G2).** Fit a parametric vehicle template to G1: body sections along the length, cab, camper shell and dually rear fenders. Unknown regions keep a wide covariance and are drawn as "inferred".
3. **Interface graph (S1).** Panels are cut from the template along named shared boundary curves, for example `hood|fender_L`, `hood|grille`, `hood|cowl`. Two neighbours reference one curve, so a gap or overlap cannot arise silently. Each component carries an ID, parameters, material, mounts, and provenance and confidence for every vertex region.
4. **Edit validation (S2).** An edit re-evaluates every interface it touches. A violation is reported and blocked. Neighbours whose curves are photo-verified are never moved automatically.
5. **Validation suite (V1).** Per photo: landmark error in px and cm, boundary distance, gap and overlap map, and a support map showing photo-measured, symmetry-inferred and unknown regions. Results are kept as separate checks, not one score.
6. **Dense path (D1, when photos allow).** COLMAP sparse, then a CPU MVS (OpenMVS build, or our own plane sweep). The dense cloud becomes another constraint on G2. It never replaces the provenance tags.
7. **Domain generality (P6).** The template layer is swappable per domain. G1, S1, S2 and V1 are object-agnostic.

## 6. What the photos already available can demonstrate

Available to me: passenger photo A (Nov 2024 configuration) and driver photo B. Three more photos sit in Drive but are too large for the connector to download.

- **Measured, with two opposite-side photos:**
  - side profile in both photos: wheelbase, overhangs, belt line, roof, window line, wheel and arch geometry;
  - hood, front corner and grille from the three-quarter views.
- **Symmetry-inferred:** the far side of each photo.
- **Unknown or prior only:**
  - true top view, rear, and the inside of the bed or shell;
  - absolute scale beyond the published width and track priors;
  - mirror depth;
  - any underside.
- **Demonstrable soon:** a whole-vehicle G1 and G2 skeleton in one frame, with the hood, fenders and grille cut from shared curves, overlaid on both photos with a support map. **Not demonstrable:** photogrammetric dense geometry. COLMAP found 17 raw and 0 verified matches between A and B, because they show opposite sides and different configurations.

## 7. Missing evidence that prevents accurate reconstruction

1. An overlapping photo set of the Nov 2024 configuration: about 20–40 photos walking around the truck. COLMAP needs about 60% overlap. Edgar has said not to ask him for photos, so this is listed only as the reason dense reconstruction cannot be claimed.
2. The three Drive photos the connector cannot download (7–10.5 MB).
3. Rear, top and camper-shell detail views.
4. Verified dimensions for this exact configuration: crew cab DRW, bed length, shell model and the aftermarket parts. Today only the Edmunds width and wheelbase are verified.

## 8. Tests that will establish whether the new approach works

| ID | Test | Pass condition |
|---|---|---|
| T1 | Synthetic whole-vehicle recovery. Render a known model from 2 views like A and B, solve G1 and G2, then compare to the truth. | Landmarks within 2 cm median. Unknown regions are flagged as unknown, never reported as measured. |
| T2 | Real photo hold-outs. Hide each landmark group in turn and predict it. | Predicted error stays inside the reported 90% interval for at least 90% of the groups. |
| T3 | Interface integrity. For every shared boundary on the assembled model. | Gap and overlap ≤ 2 mm. No penetrations. Every panel edge references a named shared curve. |
| T4 | Edit propagation. Edit the hood width. | The hood and its interface curves change. Photo-verified fenders do not move. A violation is reported. |
| T5 | Multi-photo reprojection. For each photo and region, measure px and cm error. | Reported separately for measured, inferred and unknown regions. Medians stay under 1.5 cm for measured regions. |
| T6 | COLMAP control. The 30-view synthetic set. Already passing. | 30/30 registered, reprojection < 0.5 px, camera error < 2 cm. |
| T7 | Configuration fidelity checklist for the F-350: crew cab DRW, shell, vents, wheels, mirrors and so on. | Each item is present and traced to a photo, or marked unknown. Owner review is required. No AI agent approves. |
| T8 | Regression. The existing test suites (loft 17, hull, hood 8, workbench). | No new failures. V1, V2 and the hood benchmark are untouched. |

## Coordination findings

- **GitHub:** `edgarbirlew-source/birco-modelforge` is reachable. PR #6 is merged.
- **Railway:** 11 projects, no ModelForge project. Nothing is deployed for ModelForge. Workbench is a private claude.ai artifact.
- **AgentBridge:** the config was read before Drive operations. It has work-order routes for ShopNav, Tracker, PreCon, BidLogic, StewardOne and C3. **No ModelForge route and no Grok route exist.** ModelForge work-order folders were created earlier (docs/STATUS.md lists their IDs), but the config line that would route agents to them was only proposed. It was not applied, because rule 5 forbids unrequested config edits. **No research or coding was delegated to Perplexity or Grok,** because no agent is routed to ModelForge. Closing the gap needs the owner, or the config maintainer, to add the proposed line from docs/STATUS.md and a Grok entry.
- **Spend:** $0. No purchases.

## Readiness, tracked separately

- **Research:** this report.
- **Prototype:** hood benchmark only (PR #6). Not approved.
- **Quality:** no whole-object results yet.
- **Production:** nothing. The game asset is not replaced.
