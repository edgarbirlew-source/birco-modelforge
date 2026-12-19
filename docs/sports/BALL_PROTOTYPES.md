# Tennis and table tennis ball prototypes

Work order 12 includes reusable game and recreational equipment. No equivalent ball was found in the current ModelForge catalog. Both are feasible with the existing ModelForge Blender material and GLB export helpers, without generative services, imported geometry or branded materials.

| Prototype | Diameter | Mass metadata | Finish | LOD0 / LOD1 triangles |
| --- | ---: | ---: | --- | ---: |
| Type 2 tennis ball | 67.0 mm | 57.7 g | Yellow felt with a stitchless seam | 3,968 / 528 |
| Table tennis ball | 40.0 mm | 2.7 g | Matte orange plastic | 3,968 / 528 |

The tennis ball diameter and nominal mass are prototype values selected within ITF ranges. The table tennis dimensions, nominal mass and color/material class follow the ITTF laws. The sphere center is the origin. The native masters pack original base-color, roughness and normal maps alongside the editable mesh. Each GLB retains the center pivot and a sphere-collider radius for downstream integration. Rebound, deformation, material wear and target game-engine behavior remain untested.

The [candidate registry](../../library/sports/candidates/registry.json) stores the ITF and ITTF sources, file hashes, and approval state. The [Blender report](../../evidence/sports_balls/blender_checks.json) records four GLB reimports and two reopened native masters. The geometry checks cover dimensions, outward normals, manifold surfaces, nondegenerate geometry and UVs, all three packed maps, collider contact on six axes and LOD ordering. All four GLBs passed the [local PerceptiFX measurements](../../evidence/sports_balls/perceptifx_summary.md) for mesh integrity and texture blotchiness. The [three-quarter renders](../../evidence/sports_balls/look.jpg) show the felt seam and matte plastic finish.

The first exports used runtime-generated tangents for their normal maps. The shared Blender exporter now supports explicit tangents for these assets. All four rebuilt files passed Khronos validation with zero errors and warnings. [Khronos results](../../evidence/sports_balls/gltf-validator.json)

Build and retest in an unused output directory:

```sh
blender -b -t 2 --python-exit-code 1 --python recon/sports_equipment/build_balls.py -- /tmp/sports-ball-build
blender -b -t 2 --python-exit-code 1 --python recon/sports_equipment/check_balls.py -- /tmp/sports-ball-build /tmp/sports-ball-check.json
```

Open either native master to inspect and adjust its geometry, surface and prepared collider metadata. All three release-review votes remain pending, along with owner approval and integration authorization.
