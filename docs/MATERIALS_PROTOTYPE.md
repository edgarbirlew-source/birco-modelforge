# Universal materials viability and prototype

Work order 17 lists concrete and steel. ModelForge scenery uses seeded CPU
noise to generate surface variation. Some models already use vertex colors or
embedded base-color textures. The repository inventory has no standalone
universal material library or earlier packs for these two surfaces.

Reusable opaque PBR packs are viable with the existing procedural tools.
The first interactive prototype uses Blender, ModelForge's current mesh and
render worker, to expose editable materials on flat and curved swatches.
It remains a private prototype pending independent review and owner acceptance.

The recipes describe generic, authored surfaces. Specimen dimensions and
material measurements are unknown. The tile size is an authored UV setting.
No third-party imagery, logos or source assets were used.

Work order: https://drive.google.com/file/d/1FMJDSscPR8ZzM1hDoA-DfNe7jyl-I9rD/view

## Candidate packs

| Stable ID | Authored tile width and height | Finish |
|---|---|---|
| `mat-concrete-cast` | 1 m | Opaque cast concrete with small pores and exposed aggregate |
| `mat-steel-brushed` | 0.25 m | Opaque steel with directional brushing |

The `library/materials/surfaces_v1` manifest contains version, hashes,
color spaces, tier sizes and height decoding. Each candidate has 512² and
256² PNG sets. The base color uses sRGB. Tangent-space normals use +Y.
Packed linear ORM channels are ambient occlusion, roughness and metallic.
The 16-bit linear height map has its own range in metres.

Build and open the editable Blender scene with the following commands.

```sh
python tools/materials/make_surfaces.py /tmp/modelforge-surfaces-v1
python tests/material_pack_test.py
blender -b -t 4 --python-exit-code 1 --python tools/materials/preview_surfaces.py -- \
  library/materials/surfaces_v1 /tmp/modelforge-surface-preview
blender /tmp/modelforge-surface-preview/material_swatches.blend
```

The preview uses normal, roughness and metallic maps. Height is packed
for inspection and external displacement workflows. Ambient occlusion
is available in the ORM map for runtimes that consume it. The preview
uses Cycles lighting for occlusion.

The first steel bake exceeded the normal-map seam tolerance. The noise
function now wraps lattice coordinates and preserves that period through
all octaves. The regenerated packs pass the same seam check. The
preview sphere uses a whole number of tiles around its circumference.

Further review covers target-engine imports, material matching under
target lighting, and rights acceptance. This batch is unreviewed.
