# Concrete masonry prototype batch

Work order 03 covers modular wall construction. The current ModelForge library has farm and roadside kits, and the existing architecture prototype has sample walls, openings and generic casework. The concrete masonry units fill a separate construction component gap. A scale-controlled Blender batch is viable with the existing ModelForge primitive, material and GLB export helpers on CPU. The two prototypes use an instancing-friendly origin and carry their nominal laying pitch in metres.

| Asset | Specified length × width × height | Through cores | LOD0 / LOD1 triangles |
| --- | --- | ---: | ---: |
| 8 × 8 × 16 nominal hollow unit | 396.875 × 193.675 × 193.675 mm | 2 | 1,908 / 100 |
| 4 × 8 × 16 nominal solid unit | 396.875 × 92.075 × 193.675 mm | 0 | 1,420 / 12 |

Open each `master.blend` to inspect and edit the unit in Blender. Each version includes two independent GLBs. They share the same bottom-centre pivot, specified envelope, and periodic grey concrete base-color, roughness and normal maps. The distant LOD uses sharp edges. The native masters pack the texture maps. The modular pitch assumes standard mortar spacing. The original geometry and textures reference published dimensions and typical configurations. Surface grain, color and edge softening are visual design parameters. Actual production tolerances and properties vary by manufacturer.

The [candidate registry](../../library/world/candidates/registry.json) records product references, rights, file hashes and review status. The [Blender report](../../evidence/cmu_prototype/blender_checks.json) records four reimported GLBs and two reopened native masters. Checks cover supported dimensions, origin, texture packing, UV triangle area, watertightness, winding, component connectivity, Euler characteristic, unobstructed cores and LOD ordering.

The first Boolean prototype produced a degenerate cap triangle. Shared shell-and-web topology fixed the cap. The initial smooth bevel also failed PerceptiFX M01 because long chamfers produced stretched triangles. Localized edge subdivision corrected the strips, and the distant LOD omits the bevel. Both corrections preserve the published envelope. All four exports passed the [local PerceptiFX measurements](../../evidence/cmu_prototype/perceptifx_summary.md) for mesh integrity and texture blotchiness. [PerceptiFX renders of the exported GLBs](../../evidence/cmu_prototype/look.jpg) shows the three-quarter and top views.

Build and retest using a new output directory:

```sh
blender -b -t 2 --python-exit-code 1 --python domains/arch/build_cmu.py -- /tmp/cmu-build
blender -b -t 2 --python-exit-code 1 --python domains/arch/check_cmu.py -- /tmp/cmu-build /tmp/cmu-check.json
```

The GLBs include explicit tangent attributes for their normal maps. This resolves the portability warning from the initial exports. The rebuilt files passed Blender and PerceptiFX again. Khronos reported zero errors and warnings across all four. [Khronos results](../../evidence/cmu_prototype/gltf-validator.json)

The prototypes are for visualization. City-block assembly, IFC/BIM import, target hardware performance and a separate physics collision asset remain untested. All three release-review votes are missing. Owner approval and integration authorization remain pending.
