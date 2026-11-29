# Red maple CPU prototype v4

This revision extends the source-backed Acer rubrum prototype for `ls-tdec-red-maple`, built from ModelForge [tree draft #480](https://github.com/edgarbirlew-source/birco-modelforge/pull/480). The geometry and textures are original procedural assets. The master export measures 19.85 m tall and 10.56 m across, within the published landscape ranges. The generated specimen's 0.496 m trunk diameter is a design parameter. [UF/IFAS ST041](https://ask.ifas.ufl.edu/publication/ST041)

ModelForge now exports an explicit tangent basis for normal-mapped wood and leaves. The bark UV and normal charts wrap the surface and close both ends of every rendered woody tube. The new cap vertices on each rim retain the same wind data as the matching side vertices. The glTF normal map derivatives follow increasing image U and V.

The master is 6,331,180 bytes and has 30,784 triangles. The two smaller geometry exports have 15,772 and 3,196 triangles. The regression welded coincident positions and verified positive volume, closed ends and consistent winding across 267, 157 and 17 separate wood shells. It also verified the exported tangent vectors, dimensional ranges, LOD bounds and triangle budgets. Khronos reported zero errors and warnings. Blender 4.3.2 imported and rendered the master, which passed PerceptiFX M01 and M06. See `geometry.json`, `gltf-validation.json`, `look.jpg` and `perceptifx.json` for exact-file evidence.

The far-distance export contains two crossed cards with four triangles and a single alpha atlas. The source now pads the bake on the top and bottom and leaves a half-texel inset at the atlas seam. Twenty-five sampled storm poses per geometry LOD held the trunk base fixed and limited bark edge-length change to 0.532%. The check uses the CPU deformation from [Plant Lab PR #482](https://github.com/edgarbirlew-source/birco-modelforge/pull/482).

The billboard's first bake combined directional lighting with the runtime-lit material and scored 0.087 on PerceptiFX M06. Baking albedo and ambient occlusion leaves directional shading to the runtime and reduced the score to 0.060. A lighter bend held the four-triangle billboard to 0.240% edge-length change over the same storm poses. [Billboard gate](billboard-perceptifx.json) · [Wind test results](wind.jsonl)

Build in a fresh directory with Blender and the landscape Python dependencies installed.

```sh
python recon/trees/build.py red_maple --out=/tmp/modelforge-maple --separate-lods
python tests/landscape_red_maple_prototype_test.py /tmp/modelforge-maple
for glb in /tmp/modelforge-maple/tree_red_maple*_v1.glb; do
  node tests/landscape_red_maple_wind_test.mjs "$glb"
done
```

## Browser wind check

In headless Chromium 156 with Three.js r160 and SwiftShader, the original wind shader failed to compile both normal-mapped master materials because its replacement normal chunk omitted `objectTangent`. The fix rotates the tangent with the normal while retaining the glTF handedness. The browser regression compiles both materials and renders all 30,784 triangles of the exact master with no shader errors.

A separate test scene rendered all four fixed-hash exports in distance order and back again with the tangent correction. The billboard shows a darker overlap when enlarged. [Browser results](webgl-lod.json) · [Four rendered LODs](webgl-lod.jpg)

A transform-feedback probe of the original deformation recorded a worst CPU/WebGL position delta of 1.683 mm and a normal-vector delta of 0.000500. Both exceed the probe limits of 0.05 mm and 0.000020. The largest deltas occurred under storm wind without contacts. [Parity measurements](webgl-wind-parity.json)

Run the browser regression from the repository root with Playwright and Chromium installed. Set `MODELFORGE_CHROMIUM` if using a system Chromium.

```sh
node tests/landscape_red_maple_wind_webgl_test.mjs
```

The original SwiftShader path used an imprecise trigonometric approximation. The corrected shader passes the same parity limits on the four unchanged GLBs. The largest sampled differences were 0.01005 mm in position and 0.00000347 in normal-vector distance, including storm and contact poses. Run `node tests/landscape_red_maple_wind_parity_test.mjs` to repeat the comparison. [Corrected measurements](webgl-wind-parity-corrected.json)

This remains a prototype. Woody branch junctions still use intersecting shells. Target-device transitions, reviewer votes and owner approval remain open.
