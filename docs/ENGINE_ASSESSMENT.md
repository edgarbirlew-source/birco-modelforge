# ModelForge engine: technical assessment and viability (2026-11-02)

Baseline: PR #2, branch `photo-to-3d-poc` (780afc9, now 30a4acc). Directive: Master 3D Modeling Engine Correction.
Measurements below come from runs in this session; files are under `evidence/assessment/`.

## Audit: state verified before any change

- **GitHub:**
  - PR #2 is open and mergeable at 30a4acc.
  - PR #3 (D1 contract v1.1, from another thread) is open and was not touched.
  - main is at cff6348.
- **Railway:** there is no ModelForge project. The 11 projects listed are other products (propormit-iq among them). Nothing is deployed for ModelForge.
- **Drive:**
  - AGENTBRIDGE_CONFIG read first. It has no ModelForge entry, and nothing was written.
  - Four real photos of the truck are in Drive folder `1EJodSk1_2RfkAfP0ulk5ONOqDhhZqreR`: 20241127_081836, 20241127_081842, 20240926_121022 and 20260501_065024.
  - Only 20260501 could be downloaded. The connector refuses files over 10 MB and dropped the connection on the 7 to 9 MB files.
  - The 2026-05 photo shows the truck **without the camper shell**, on black wheels with larger all-terrain tyres. The configuration has changed since the Nov 2024 photo the model was built against.
- **Reference material actually used so far:**
  - one real photo (2024-11, 768 px derived crop);
  - an AI-generated 5-view sheet;
  - published wheelbase.
  - No verified measurements.

### What is automatic, configured by hand, or simulated

| Function | State |
|---|---|
| Silhouette extraction, carving, lofting, boolean detail cuts, component split, GLB export | Automatic |
| Camera solve against a real photo (`photo_fit.py`) | Automatic |
| Feature positions for the F-350 (grille, lamps, arches, windows, bumpers) | **Configured by hand** (pixels marked by eye in `configs/f350_2013_crewcab_drw.json`) |
| Wheel sizes and dually offsets | Parametric, from published specs plus the sheet |
| AI guide mesh (TRELLIS etc.) | **Simulated in tests only** (local mock of each API). Never reached a real provider from here |
| Furniture photos | **Synthetic** renders |
| Room reconstruction | Automatic on synthetic rooms; real photos untested |
| Saves | Browser-local (IndexedDB). Not durable |

## 1. Why the geometry is distorted even when outline overlap is high

1. **The outline constrains only the edge of the shape.** Hood height in the middle, grille depth, where the headlamps sit, panel curvature: none of these change the outline, so none are constrained.
   - Measured on the real 2024 photo, the lofted model has 92.0% outline overlap.
   - The same model puts 13 hand-marked features a **median of 12 cm** from where they are in the photo (worst 18 cm), even with the camera re-solved on those features.
   - The hood front corner sits **12 to 17 cm too high**.
   - **Correction (later the same evening):** the hood-corner figure came from a vertex rule that did not find the body's true front corner. Measured on the body's actual front-top-outer corner, the error is about **30 cm, mostly sideways and forward rather than vertical**: the loft nose is rounded and the hood is narrower than the real full-width hood. The other 12 landmarks are unaffected.
   - `recon/landmark_check.py` → evidence/assessment/loft_landmarks.json.
2. **Overlap is an area score.** A 15 cm error along the hood edge is a few hundred pixels out of 190,000 (about 0.2%). Big errors in small features barely move it.
3. **The views were not real.** The five views come from an AI-generated sheet. Its views disagree with each other (the front view has perspective the side view lacks), and it does not show the owner's exact truck. Lofting reconciles views that disagree, and the disagreement comes out as ripples.
4. **There is no surface-fairness objective.**
   - Each 2.5 cm station is built from pixel columns, with 1-D smoothing.
   - Nothing penalises curvature changes across stations, so panels ripple.
   - Measured local waviness, median within 12 cm patches:

     | Surface | Waviness |
     |---|---|
     | Clean 3 m dome | 0.14 mm |
     | Lofted doors | 2.0-2.5 mm |
     | Lofted fenders | 2.5 mm |
     | TRELLIS-based model doors | 18-25 mm |

5. **One surface is cut into panels.** Panels are labels on one skin, not modelled panels with their own edges, thickness and gaps. That is why a door edit can only displace the skin.
6. **Visual-hull methods (hull_recon) are biased outward.** They return the largest shape consistent with the outlines, which makes tops flat and bodies bloated. TRELLIS output is lumpy. Projected photo texture made both look better than their geometry is.
7. **Integrity problems.** Measured with `recon/qc.py`: the tailgate penetrates the rear bumper by 12 cm. Rims and hubs overlap by design and need declared attachment rules.

## 2. Retain, correct, replace

| Module | Decision | Why |
|---|---|---|
| `inference.py` (provider client, $0 cap) | Retain | Works against mocks; real providers untested |
| `photo_fit.py` (camera solve) | Retain, extend | Needed for every real-photo check; extend to several photos and to landmark/PnP cameras |
| `qc.py`, `landmark_check.py` (new) | Retain | First checks that see past the outline |
| `loft_recon.py` | **Correct** | Keep its part structure, symmetry, boolean details and parametric wheels. Replace pixel-column sections with a fitted, fair surface constrained by real-photo landmarks |
| `hull_recon.py`, projected texture | Keep as comparison baseline only | Outward-biased; texture hides geometry. Never used for geometry acceptance |
| `vehicle_recon.py` (AI mesh scale/correct/split) | Retain as guide-mesh ingest | Used only once a provider is reachable; the AI mesh is evidence, not ground truth |
| `workflow.py` | Retain | Single entry point for every category |
| Object carving (furniture) | Correct, then supersede | Phantom legs: add view-consistency pruning and component-count priors; later fit primitives to an AI guide mesh |
| `photo_to_room.py` | Retain | ProPorMit plan stays the authority for buildings |
| Workbench, Studio, shared core (ids, versions, approvals) | Retain | Add version compare, warnings, server-side saves |

## 3. Realistic path to Tripo-class (or better) quality

Tripo-class output is a learned generator plus a learned texturer. Matching its look takes a learned generator too. Beating it on accuracy and editability takes a fitting stage that a generator lacks. The proposed combination:

1. **Guide shape from a learned multi-view generator** (GPU):
   - TRELLIS / TRELLIS.2 (MIT) first.
   - Hunyuan3D-2.x as a second opinion only after licence review: its community licence has territory and usage limits, to be verified.
2. **Category templates fitted to the evidence**:
   - The evidence is the guide mesh, the real photos (outline, landmarks, edges) and published dimensions.
   - A vehicle template has real panels, gaps and parametric wheels. Fitting is by optimisation with a fairness term, so the result is clean and editable by construction.
   - This is the step that turns "looks like" into "is the right shape".
3. **Photogrammetry when enough real photos exist** (20 or more overlapping): COLMAP-class SfM/MVS on CPU gives true geometry and calibrated cameras. With the 1 to 4 photos on file now, it cannot run.
4. **Monocular depth** (Depth Anything V2 Small, Apache-2.0, to be verified) for single photos: a relative-depth constraint for the fitting step. It runs on CPU once the weights can be downloaded (that host is blocked).
5. **Learned part segmentation** where no template exists (furniture, props). Research stage; needs a GPU.
6. **Materials last:**
   - PBR per part (already in place), then clean UVs, then texture baking from the photos.
   - Geometry is accepted untextured (clay) before any texture is applied.

## 4. Possible now, with no paid inference

- Real-photo feature checks (done): landmark placement in metres, panel waviness, integrity, penetrations.
- Correct the F-350 front end from the real-photo landmarks: hood front height, grille and headlamp size and position.
- A fair-surface body fit (smoothing-spline sections with a curvature penalty across stations) to remove the 2 mm ripples.
- Fix the tailgate/bumper penetration; declare attachment rules (rim on hub, scoop on hood).
- The camper shell as an optional component, so the 2024 and 2026 truck configurations are both representable.
- Six views, plus clay, material, overlay and exploded views, for every build.
- Version comparison and a warnings panel in the Workbench.
- Phantom-leg pruning for furniture.

## 5. What needs a GPU, a network change or more reference data

| Need | Requires |
|---|---|
| AI guide mesh (TRELLIS etc.) | Network access to a provider + token, or a $0 HF Space route; paid runs need an owner-set cap |
| Learned part segmentation, learned texturing | GPU |
| Monocular depth | Weights from huggingface.co (blocked); CPU is enough after that |
| Dimensional accuracy of the custom truck beyond published specs | The other 3 real photos (blocked by the Drive connector's 10 MB limit; a smaller copy in Drive would solve it), and any verified dimensions the owner already has on file |
| Photogrammetry | A set of 20+ overlapping real photos (none on file) |

## 6. Telling correct geometry from a convincing but wrong model

Each check is reported separately, never blended into one score. Geometry is judged untextured.

| Check | Measure | Proposed first threshold (to be calibrated) |
|---|---|---|
| Outline | IoU per real photo, per solved camera | ≥ 0.92 (necessary, not sufficient) |
| Feature placement | Landmark error in metres, landmark camera (photo points carry their stated ±3 px) | median ≤ 3 cm, max ≤ 6 cm |
| Dimensions | Wheelbase, length, height, front/rear track vs published or verified values | within 1% of verified, flagged if only published |
| Surface fairness | Median 12 cm patch residual per panel | ≤ 0.5 mm on class-A panels (clean dome reads 0.14 mm) |
| Integrity | Penetration depth between non-attached parts, stray pieces, winding | 0 penetrations > 4 mm; 0 stray pieces |
| Components | Expected component list per category, attachment rules | all present, rules satisfied |
| Editing | Other components' hashes unchanged after an edit | identical |
| Export | GLB reopens with names, materials and transforms | identical |
| Materials | Clay-vs-material review; texture never compensates for geometry | owner review |
| Owner fidelity | Custom features (bumper, wheels, flares, shell) present as shown in the owner photos | owner review |

Thresholds are proposals. They become acceptance criteria only after they are checked against a model the owner accepts.

## 7. Implementation sequence

| Step | Depends on | Acceptance test | Measurable result |
|---|---|---|---|
| A. QC suite: qc.py, landmark_check.py, six-view/clay/exploded render set | none | runs on loft, hull and TRELLIS models | per-check numbers in evidence/assessment |
| B. F-350 front-end correction from real-photo landmarks | A | landmark_check on the 2024 photo | hood corner and grille errors drop from 12-17 cm toward ≤ 6 cm |
| C. Fair-surface body fit | A | qc fairness | door/fender median waviness from 2.0-2.5 mm toward ≤ 0.5 mm, outline not worse |
| D. Integrity and attachments; camper shell optional | A | qc penetrations | 0 unintended penetrations |
| E. Second real photo (2026-05, driver side) with its own camera solve and landmarks | A | outline + landmarks on a second view | errors reported per photo |
| F. Workbench: version compare, warnings, rotate/scale, durable save design | B-D | browser check | each owner operation 1-12 demonstrated |
| G. AI guide mesh in the loop | provider access | real run, ledger entry | landmark and fairness compared with and without the guide |
| H. Correction records (owner edits stored with before/after, tests) and a held-out check | F | an edit rule improves an unseen asset without harming others | measured on a second vehicle |
| I. Furniture phantom-leg pruning; scenery research | A | workflow_test stool | 4 components, no phantom legs |

## Viability

Viable as a prototype engine, not yet as a production engine.

- The editing, versioning, export and QC framework is sound.
- The vehicle geometry is about 10 to 15 cm off on features. The CPU fitting work (B, C) can likely cut this substantially, but only against the one or two real photos available.
- Tripo-class appearance needs a learned generator (GPU, step G) under the fitting stage.
- Production readiness: none. Nothing is approved or deployed.
