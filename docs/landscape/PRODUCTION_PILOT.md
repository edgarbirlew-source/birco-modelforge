# Landscape production pilot

ModelForge ran the CPU rock and terrain generators from [draft PR #476](https://github.com/edgarbirlew-source/birco-modelforge/pull/476) against the [landscape work order](https://drive.google.com/file/d/1G2M_Zczop_CHCVjpQj9T2cwdAnLIQajs/view). The [registry from PR #469](https://github.com/edgarbirlew-source/birco-modelforge/pull/469) supplies permanent IDs. The original scenery kits remain available as prior work. This batch uses freshly generated meshes and original procedural materials.

## Candidate files

The pilot manifest records the GLB paths, triangle counts, and SHA-256 digests. Granite and sandstone masters have a 1,024 px Blender-baked color atlas, a UV layout, and a nonmetallic rough material. Their separate game LOD files use the original procedural vertex colors for smaller exports. The terrain slab contains lossless base color, normal, and packed occlusion/roughness/metallic maps. The source folder also includes the height map.

- Granite boulder uses granite grain and color as descriptive references. The specimen is generic, so its physical dimensions are unknown. The manifest contains the generated mesh bounds in glTF Y-up metres. [National Park Service granite reference](https://www.nps.gov/articles/two-different-types-of-granite.htm)
- Sandstone boulder uses natural sandstone as a descriptive reference and procedural bedding for the shape. The specimen is generic, so its physical dimensions are unknown. The manifest contains the generated mesh bounds in glTF Y-up metres. [USGS sandstone glossary](https://pubs.usgs.gov/gip/19/downloads/Appendixes/V_Glossary.pdf)
- Georgia red clay soil uses the Cecil Bt description of red clay and mica. The palette is a procedural interpretation. Its 2 m repeat is an authored tiling dimension and the site dimensions are unknown. [USDA NRCS Cecil series](https://soilseries.sc.egov.usda.gov/OSD_Docs/C/CECIL.html)

The cited federal pages supply descriptive facts. No reference images, texture files, or meshes were copied. Geometry and materials were generated in ModelForge.

## Corrections

- The rock SDF mesher reversed already outward-facing marching-cubes triangles. The correction removed the reversal and disabled degenerate faces. Each exported master and LOD is checked for connectedness, closed edges, positive volume, and consistent orientation.
- Rock SDFs consumed random draws during evaluation. Different chunks of a single sampling grid received different fracture planes, pits, or joints. All 31 recipes now use stable seeded features across chunk boundaries. When dense sandstone geometry stalls above a lower LOD budget, the simplifier retries from the previous LOD. The test enforces each pilot budget and limits drift in bounds and volume.
- Terrain tiles had an open underside. A temporary fan cap closed the mesh but failed PerceptiFX for its long, thin triangles. The final cap uses a regular grid with a matched perimeter. Terrain UVs align with height-map sampling, and the writer exports an explicit tangent basis for the normal map.
- PerceptiFX could not measure a base texture on vertex-color-only rock masters. Blender now unwraps the master and bakes the original procedural colors into its base color atlas.

## Reproduction

Use Python 3.12 with numpy, scipy, Pillow, scikit-image, fast-simplification and trimesh, plus Blender 4.3.2. Run these commands from the repository root.

```bash
OPENBLAS_NUM_THREADS=1 python recon/landscape/build_pilot.py
OPENBLAS_NUM_THREADS=1 python tests/landscape_pilot_test.py
npm install --no-save --no-package-lock --prefix tools/perceptifx @gltf-transform/core@4.5.1 @gltf-transform/extensions@4.5.1 meshoptimizer@1.3.0
OPENBLAS_NUM_THREADS=1 python tools/perceptifx/gate.py --library evidence/landscape/pilot/manifest.json --all --width 640 --out /tmp/modelforge-landscape-qc
```

The included evidence records the Khronos glTF validator, Blender import, mesh regression, and measured PerceptiFX results. The PerceptiFX run covered the masters. Image review PFX-M07 and release reviews from Claude, Gemini and OpenAI are pending. The assets remain candidates pending those reviews and Edgar's approval. No game or live library integration was performed. Photorealism, game-engine imports, separate collision packages and target-device performance remain unverified.
