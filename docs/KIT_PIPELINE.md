# Kit pipeline: production vehicles from a base model

For common production vehicles, Cross Country Chaos trucks start from a suitable base 3D model and are customized with a recipe, instead of
reconstructing the whole vehicle from photos. Customer photos guide paint, clean vector decals, wheels and visible accessories only.
A skin cannot fix a wrong body shape: if the base is wrong, use compatible parts or a better base.

**The from-scratch reconstruction path is unchanged** (recon/, engine/qc, GT40 and F-350 candidate pipelines, scanning of objects,
buildings and houses). The kit pipeline is an additional path, not a replacement.

## Steps
1. **Base** (`engine/kit/prep_base.py SOURCE.glb library/bases/<id>/prep.json`): scale to spec length, game frame (+Y up, nose -Z),
   map source materials to own roles, delete brand parts (logged), decimate to the game budget, replace wheels with parametric wheels,
   find named mounts by ray casts. Writes `base.glb` + `base.json`. Each base needs a `SOURCE.md` license record.
2. **Accessories** (`accessories/*.json`): parametric parts (`engine/kit/parts.py`), with brand/SKU fields left empty.
3. **Recipe** (`kit/recipes/*.json`): base id + version, paint, wheels/tyres/spacers, lift, accessories with positions, decals.
4. **Build** (`engine/kit/assemble.py build RECIPE OUT.glb REPORT.json`): deterministic; the recipe is stored inside the GLB;
   `reload IN.glb OUT.glb` rebuilds from it. Fit checks: wheel clearance with steer and bump, accessory contact, ride height,
   base unchanged, collision proxies, decal conformity, budget.
5. **Preview**: `/kit/` configurator page (signed in).
6. **Tests**: `python tests/kit_test.py`.

## Own base, fitted to the owner's truck (no licence)
When no licensable or clean base exists, the base is BIRCO's own parametric body: `engine/kit/body_hd.py` builds a heavy-duty
crew-cab dually from a `body.json` of proportions (`library/bases/birco_hd_crewcab_drw_01/`). The proportions are fitted to the
owner's photos: `engine/kit/photo_fit.py KIT.glb FIT.json OUT` scores outline overlap at each photo's solved camera and the
distance from the solved owner points to the model, and `render_at_photo` makes photo | render | overlay sheets.
No emblems, badge text or carmaker grille patterns are modelled. Evidence: `evidence/kit_hd_01/REPORT.md`. Tests: `python tests/kit_hd_test.py`.

Release rules R1-R8 still apply. A kit truck is not a certified replica and must say so.
