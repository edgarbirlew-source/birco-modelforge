# Adjustable five-tier shelving prototype

Work order 08 includes modular furniture for household and architectural scenes. The existing farm and roadside kits and architecture sample room do not contain an equivalent freestanding adjustable shelf. The ModelForge Blender worker can generate a workable CPU prototype from published external dimensions and an original frame and finish.

| Model | Width × depth × height | Shelf adjustment pitch | LOD0 / LOD1 triangles |
| --- | --- | ---: | ---: |
| Five-tier boltless utility shelf | 914.4 × 457.2 × 1,828.8 mm | 38.1 mm | 10,124 / 2,228 |

Five shelf groups contain independently editable particleboard decks and steel support rails. LOD0 includes through-slot rows on both flanges of each instanced angle post and attachment tabs on each shelf. LOD1 retains the groups and dimensions with plain steel posts. Both exports include a packed procedural particleboard map and charcoal powder-coat material. The dimension source gives the outside size, adjustment pitch and 15.875 mm board thickness. Slot shape, tab detail, frame section and first slot location are prototype design choices.

The [registry](../../library/furniture/candidates/registry.json) stores the source, file hashes and approval status. [Blender checks](../../evidence/utility_shelving/blender_checks.json) verify both export imports, the original envelope, the 46 through-slot rows on both flanges of the shared upright mesh, and four deck support contacts. They also move shelf 3 two increments after import, verify its modeled attachment tab fits the new opening, and confirm the next shelf stays in place. The Blender master opens with separate shelf groups for interactive editing.

The first deck triangulation left long thin triangles on the board edges. The builder now segments deck edge faces. Both rebuilt exports passed the [local PerceptiFX mesh and texture checks](../../evidence/utility_shelving/perceptifx_summary.md). The [export renders](../../evidence/utility_shelving/look.jpg) show the assembled frame, decks and tier separation.

```sh
blender -b -t 2 --python-exit-code 1 --python recon/furniture/build_shelving.py -- /tmp/utility-shelf-build
blender -b -t 2 --python-exit-code 1 --python recon/furniture/check_shelving.py -- /tmp/utility-shelf-build /tmp/utility-shelf-check.json
```

Game and BIM imports, target hardware performance, full collision checks, physical assembly and load ratings are unverified. Claude, Gemini and OpenAI release votes, owner approval and integration authorization are pending.
