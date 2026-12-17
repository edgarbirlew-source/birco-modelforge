# Character elbow pose diagnostic (#758)

Run the deterministic acceptance and rejection fixtures:

```sh
node --test host/test-elbow-audit.mjs
```

For a private pilot, use the signed-in Workbench's Three.js loader and skinned mesh
on the same exported GLB the user would download. Hash the actual imported bytes
and compare with the exact reviewed export SHA-256 before sampling. Use triangle
offsets from verified elbow patches on that mesh (one per side); do not derive the
patch from the deformed result. If comparing versions, independently confirm that
the position and index data match or have equivalent reviewed patches on each.

Call `measureElbow` once per side. Pass the rest position and index accessors and
a pose adapter for each frame. The adapter prepares a real clip sample or a
verified independent elbow rotation, updates scene and skeleton transforms, and
returns mesh-local posed positions from the skinned mesh. Sample at least 20 Run
phases and both 90° and 135° bends using the asset's actual bend axis. Compose
bone rotation with its authored rest orientation if not identity. Compare results
with matched captures from the elbow front and side.

The output reports local edge-length ratios and triangle-area ratios to distinguish
compression from stretch. Reference length, e.g. model height, is only for
filtering tiny rest elements. A ratio of 1 means unchanged; a triangle area below
0.25 is a strong compression signal, not a universal publish threshold. The
metric does not detect all twist, self-intersection, seam gaps, or anatomy. An
unsupported export does not pass. Do not use this measurement alone to promote a
preview, allow release, or substitute for separate face/part checks and visual QA.

## First pilot finding (private Milo v5; Dec 16)

The signed renderer loaded both the original and the stabilized-head preview
from the local ModelForge host. An exploratory near-joint patch chosen once on
the original mesh reported 86 left-elbow and 51 right-elbow triangles. At the
135° pose, 35 and 29, respectively, fell below a quarter of original triangle
area. Both exports returned identical elbow results; the head-weight change
did not repair elbows. Twenty Run samples also had the same elbow metrics.
These provisional patches are for this comparison only; no asset, photo,
face/vertex annotations, account data, or private GLB is in this PR.
