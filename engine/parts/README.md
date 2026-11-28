# engine/parts: split a one-piece build into named parts

`python -m engine.parts.split_parts SRC.glb OUT.glb --report R.json --kind vehicle|object [--spec SPEC.json] [--preview P.jpg]`

Renders 15 views with open3d ray casting (each pixel knows its triangle), segments each with SAM 2.1 base on the CPU
(free; weights from the Ultralytics GitHub release, ~35 s a view), joins regions across views by shared triangles,
names vehicle parts (wheels, glass, lamps, grille, bumpers, mirrors, hood scoop, exhausts, then body panels by
position), and writes one node per part with the same triangles and the original texture bytes.

`specs/*.json`: published dimensions per subject (`match` words in the build name pick the sheet). Each dimension
carries its source URL. The split report measures the model against it (length, width, height, wheelbase, tracks,
mirror size). Pipeline: `tools/app_builds.mjs split` after each GPU build, and `workflow_dispatch` input `split` for
older builds.
