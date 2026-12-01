# Standard beverage can prototype

Work order 07 includes beverage packaging. ModelForge's scenery writer can produce a small reusable GLB with a separate pull tab, rivet, and sealed score line. The blank satin-aluminum finish suits shelf layouts, product blocking, and editable packaging designs.

The model uses a 66.10 mm outside body diameter, 48.00 mm base diameter, 52.40 mm plug diameter, and 122.22 mm finished height from the 355 mL product specification. The visual profile between those stations, closed opening, tab and rivet shapes, and satin texture are authored. The finished model has a bottom-centre pivot. The GLB includes the authored tab pivot as metadata. The model depicts a sealed can. [Cascadia Can specification, edition A1](https://www.cascadiacan.com/wp-content/uploads/2021/01/12oz-Can-Spec-Sheet.pdf)

Two GLBs are listed with SHA-256 hashes, reference provenance and gate status in the [candidate registry](../../library/food/candidates/registry.json).
Blender verified the four distinct closed meshes, outward winding, base contact, scale, and embedded texture in both LODs. PerceptiFX mesh and texture checks passed on both exports. [Blender report](../../evidence/beverage_can/blender-checks.json) · [Measured QC](../../evidence/beverage_can/summary.md) · [Exported model preview](../../evidence/beverage_can/look.jpg)

```sh
PYTHONPATH=recon/scenery python recon/food/build_can.py /tmp/modelforge-beverage-can
blender -b -t 2 --python-exit-code 1 --python recon/food/check_can.py -- \
  /tmp/modelforge-beverage-can /tmp/modelforge-beverage-can-checks.json
```

Separate opening deformation, filled mass properties, close-range label artwork, target runtime tests, three-API review and owner approval remain pending.
