# 6 mm metric hex L-key prototype

Work order 09 includes grippable, dimensionally grounded hand tools. The ModelForge library had no equivalent hex key. The existing ModelForge Blender sweep, material and export helpers can make an unbranded visualization prototype on CPU.

The 6.00 mm drive width and 38 × 186 mm overall arm spans use the published dimensions for a representative extra-long key. The prototype uses a rounded elbow and chamfered tips. The exact manufactured elbow radius and tip transitions are unknown. The exported material has a packed nickel microfinish and explicit metallic and roughness factors.

| LOD0 | LOD1 | Drive points | Pivot |
| ---: | ---: | --- | --- |
| 788 triangles | 176 triangles | Short and long tips with insertion axes | Short drive tip |

The [registry](../../library/tools/candidates/registry.json) records references, hashes, grip and attachment anchors, and approval status. The [Blender report](../../evidence/hex_key/blender_checks.json) records four end-fit checks across the two reimported GLBs. The 6.05 mm across-flats hex fixture is a synthetic test socket. Both keyed ends accept the fixture for the checked 8 mm engagement. The checks also cover mesh connectivity, winding, UVs, texture packing and PBR parameters. Open the native master in Blender to inspect the editable geometry and anchor metadata. Both exports passed the [local PerceptiFX mesh and texture checks](../../evidence/hex_key/perceptifx_summary.md). The [plan and three-quarter renders](../../evidence/hex_key/look.jpg) show the two keyed ends.

PerceptiFX initially skipped texture scoring because its vehicle material classifier treated “plated” as a match for “plate.” The descriptive material name “Satin nickel on steel” stays accurate and lets the current PerceptiFX rule inspect the microfinish. The rule itself is unchanged.

Build and retest in an unused output directory:

```sh
blender -b -t 2 --python-exit-code 1 --python recon/hand_tools/build_hex_key.py -- /tmp/hex-key-build
blender -b -t 2 --python-exit-code 1 --python recon/hand_tools/check_hex_key.py -- /tmp/hex-key-build /tmp/hex-key-check.json
```

The prototype supports visual socket snapping. A physical tool tolerance drawing, character grip test and engine collision test remain unverified. All three release-review votes, owner approval and integration authorization are pending.
