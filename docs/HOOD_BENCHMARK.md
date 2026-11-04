# F-350 hood: first isolated reconstruction benchmark (2026-11-02)

This answers the V2 review. V1, V2, the workbench and all earlier evidence are unchanged; nothing here replaces V2 in the game or anywhere else.

The hood is **not approved**. It needs owner review, and several dimensions still carry real uncertainty (listed below).

## 1. Audit: what produced the inaccurate surfaces

| Method (V1/V2) | What went wrong | Status now |
|---|---|---|
| Pixel-column lofting from an AI-generated 5-view sheet (`loft_recon.py`) | Every section came from silhouettes of views that disagree with each other, so panels ripple and the shape follows the outline instead of the real panels. | Kept for V1/V2 only; not used for the hood |
| Hand-set feature boxes and corrections (`landmarks`, `corrections`) | Widths, heights and corners were estimated by eye on one 768 px photo, then pushed around by a silhouette score. That is how V2 ended up with a hood about 45 cm too narrow at the front. | Replaced, for the hood, by measurements from two real photos |
| Silhouette overlap as the main score | An area score: a 20 cm error at the hood edge costs well under 1%. | Not used. Every check below is a named feature, in cm |
| One skin cut into panels | Panel boundaries are labels on one surface, not real panel edges. | The hood is now its own surface with its own edges |

## 2. Method used for the hood (no AI, no invented measurements)

1. **Two real photos of the owner's truck.**
   - A: Nov 2024, 2916×1590, passenger front three-quarter.
   - B: May 2026, 4000×3000, driver side.
   - The other three photos in Drive could not be downloaded (see Blockers).
2. **Marks.** 14 body points, 3 roof lights and 4 hood curves (`fixtures/f350/hood_bench_marks.json`), each with a stated uncertainty in pixels.
   - Panel gaps were snapped to the darkest thin line with a black-hat filter.
   - The roof lights were found automatically by their amber colour.
3. **Symmetry links the two photos.** A passenger-side point in A and the same driver-side point in B are one 3D point and its mirror image. This is what lets two photos taken from opposite sides constrain each other.
4. **Joint camera solve** (`recon/hood_bench.py`): both cameras, focal lengths from EXIF (23 mm equivalent), and all marked points, by bundle adjustment.
5. **Scale.** Two published sources:
   - wheelbase 172.4 in;
   - body width 79.9 in without mirrors ([Edmunds 2013 F-350 Lariat specs](https://www.edmunds.com/ford/f-350-super-duty/2013/st-200445639/features-specs)).
   - Neither is verified on the owner's truck.
   - **Finding: the wheelbase alone cannot fix the scale.** Each photo shows different wheels and tyres, so the hubs must be free across the width, and then any scale fits. Using the wheelbase alone gives everything about 14% smaller with the same fit quality.
   - The body width pins the scale, and the wheel marks stay consistent with it (χ² 14.3 vs 13.8).
6. **Hood surface** (`recon/hood_fit.py`): one smooth surface defined by 12 named, editable parameters:
   - front corners (from the solve);
   - front-edge centre height and position;
   - side seam (a quadratic in plan and height, from the corner on the headlamp to the cowl);
   - centreline profile;
   - crown shape.
   - It is fitted to the photo evidence only: the front-edge gap in A, the side seam in A and B, the hood's upper outline in B, and the two louvre tips.
7. **Uncertainty.**
   - 40 Monte Carlo runs: every mark moved by its stated sigma (whole curves shift together plus per-point jitter), cameras re-solved and the hood re-fitted each time.
   - One run per unverifiable assumption: A's principal point, the focal priors, cab-side flatness, body rake, and scale from the wheelbase only.
   - Three hold-out runs: one curve left out of the fit, then predicted.

## 3. Results

Heights are measured from the 2024 front hub centre (marked *).

| Dimension | Fitted | 1σ | 5–95% | If scale came from wheelbase only | V2 |
|---|---|---|---|---|---|
| Front width, top corners | 121.0 cm | 4.8 | 114–129 | 104.4 | 76.4 |
| Front width, bottom corners (on the headlamps) | 129.3 cm | 5.1 | 119–135 | 111.6 | |
| Rear width at the cowl | 188.1 cm | 16.5 | 181–238 | 162.6 | 113.8 |
| Length on the centreline | 108.5 cm | 3.8 | 102–114 | 92.7 | 135.0 |
| Front top corner height* | 87.8 cm | 3.0 | 83–94 | 74.7 | |
| Front corner drop to the headlamp | 8.5 cm | 0.8 | 7–10 | 7.4 | |
| Front centre height* | 87.4 cm | 3.0 | 83–92 | 74.2 | 79.8 |
| Rear centre height* | 99.6 cm | 3.4 | 93–103 | 83.5 | 106.6 |
| Crown at mid-length | 11.5 cm | 1.8 | 8–13 | 7.4 | |
| Centreline rise, front to rear | 12.2 cm | 2.6 | 6–15 | 9.3 | |
| Front edge ahead of the front axle | 66.4 cm | 3.1 | 61–70 | 59.0 | 93.7 |

V2 is placed by matching its roof-light bar to the solved roof lights. Its heights depend on that placement.

**Where each hood lands on the photos** (distance from the marked edge, at that edge's depth):

| Feature | New hood, fitted (median / worst) | New hood, **held out** (median / worst) | V2 (median / worst) |
|---|---|---|---|
| Side seam, photo A | 0.9 / 1.9 cm | **0.7 / 2.2 cm** | 12.2 / 26.6 cm |
| Side seam, photo B | 0.7 / 1.8 cm | (always fitted) | 10.4 / 14.0 cm |
| Front edge, photo A | 0.1 / 1.4 cm | **4.6 / 11.6 cm** | 19.1 / 37.3 cm |
| Upper outline, photo B | 0.9 / 1.1 cm | **6.9 / 14.3 cm** | 2.1 / 4.5 cm |

How to read the held-out column:

- **The side seam is a real cross-check.** Fitted without photo A's seam, the hood still predicts that seam within 0.7 cm (worst 2.2 cm), using photo B and symmetry. This is the first independent confirmation that the two-photo method measures the hood edge.
- **The front edge and the upper outline are each the only evidence for something.**
  - The front edge is the only evidence for the front-centre height.
  - The upper outline is the only evidence for the centreline profile and the length.
  - Left out, the hood misses them by 5 to 7 cm, with the length off by up to 36 cm.
  - So length and centre profile currently rest on a single photo curve each, with no independent check.

**Other checks** (`tests/hood_bench_test.py`, 8/8; passing is not an approval):

- The hood is one closed solid and symmetric within 0.4 mm.
- Outer-surface waviness: median 0.10 mm in 12 cm patches. A clean dome reads 0.14 mm; V2's hood reads 0.59 mm.
  - The 95th percentile is 3.6 mm, at the tightly wrapped front corners.
- No fit parameter sits at its search bound.
- **Edit isolation.** The new hood was placed into V2's 60+ part assembly. Raising the crown and the front centre then changed the hood and nothing else (hashes of every other component identical), and the corners measured from the photos stayed put.
- Penetration with V2's neighbours is reported, not tested. The hood intersects V2's scoop by 2.8 cm, because the scoop was shaped for V2's hood.

## 4. Unresolved: what this benchmark cannot yet claim

1. **Absolute scale rests on one published width** (79.9 in, secondary source, SRW listing). Assumption: the door skin at handle height is 3 ± 3 cm inside that width.
   - If the scale came from the wheelbase only, every dimension would be about 14% smaller.
   - A verified width or any verified body dimension already on file would settle it. This is not a request for new measurements.
2. **The rear width (188 cm, 5–95%: 181–238 cm) is the weakest number.** It rests on the photo A seam marks near the cowl, the faintest lines on black paint in a grazing view. The plan shape (much wider at the cowl than at the nose) needs owner review against the truck.
3. **Length and the centreline profile** each rest on one curve in one photo (see the held-out results).
4. **Not modelled yet:**
   - the raised centre section of the hood;
   - the scoop and the louvres (still V2's parts, and they now intersect the new hood);
   - the exact radius of the front corners. The crown-shape parameter alone ranges from 2.7 to 9.8 at 5–95%.
5. **The two photos show different configurations** (tyres and ride height). Only body-fixed points were used, so this does not bias the hood; the wheel marks are kept only as consistency checks.
6. **Photo A's principal point is unknown** (it is a cropped cut-out). Freeing it moves the front width by +5.8 cm and the length by −6 cm. This is included in the assumption runs.

## 5. Research note: is the procedural engine enough?

**Not on its own.** The evidence is this benchmark:

- **Procedural (parametric) surfaces are the right output.** They are smooth, editable, with named parameters, and edits stay inside the component. That is now demonstrated.
- **The weakness was the input.** Silhouettes of AI-generated views cannot place panel edges. Real-photo measurement can, but only where at least two views see the feature or symmetry links them.

The hybrid that follows from this:

1. **Parametric CAD-style surfaces as the output (keep).** Every component gets a few named parameters fitted to evidence, as the hood now has. The same pattern extends to fenders, grille, bumper and doors.
2. **Multi-photo measurement as the input (new, and it works).** Joint camera solve, plus symmetry, plus published dimensions for scale. Accuracy here is 1 to 5 cm on features seen in two photos, with uncertainty measured.
   - Photogrammetry proper (COLMAP-class: 20+ overlapping photos, automatic features) would remove the hand-marking and most of the uncertainty. It needs a photo set we do not have; it runs on CPU.
3. **AI-assisted reconstruction as a guide, not a source.**
   - Single-image depth (for example Depth Anything V2, Apache-2.0) or a multi-view generator (TRELLIS, MIT) can propose shape where photos are silent, such as the hood's raised centre.
   - Their output should be one more constrained input, checked against photo measurements. It should never be accepted as geometry directly.
   - Both need model downloads or GPU hosts that are blocked here, and the cap stays at $0.
4. **Platform-level.**
   - The pieces are not truck-specific:
     - marks with stated uncertainty;
     - joint camera solve;
     - symmetry (most vehicles, furniture, many buildings);
     - scale from published or plan dimensions (ProPorMit plans for buildings);
     - parametric components;
     - Monte Carlo uncertainty;
     - hold-out checks.
   - What changes per category is the component template.

## 6. Blockers

1. The other three photos in Drive (20241127_081836.jpg, 20241127_081842.jpg, 20240926_121022.jpg) cannot be downloaded through the Drive connector:
   - it refuses files over 10 MB;
   - it drops the connection at 7 to 9 MB.
   - More real views would give independent checks of the length, profile and rear width.
2. The project rules route Perplexity and Grok work through AgentBridge, and AgentBridge has no ModelForge route. So research and coding were done directly.
3. There is no verified dimension of the owner's truck. Scale uses published, secondary-source values.

## 7. Next action

1. Owner review of the hood: review sheet, overlays on both photos, the table above.
2. If the method is accepted, apply it next to the fenders and the grille surround. They share the seam and front edge already measured here.
3. The scoop and louvres become child components placed on the hood surface, so a hood edit carries them along.
