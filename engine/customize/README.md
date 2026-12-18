# engine/customize: base + parts + recipe vehicles

For **common production vehicles**: freeze an existing base model, then customize with materials, clean
decals, accessories on named mounts and transform-only kits (lift, tyres). The from-scratch reconstruction
path (`recon/`, `engine/gen3d/`, `engine/fuse/`, `engine/hardsurface/`) stays for unusual custom vehicles and
for scanning objects, buildings and houses; this folder does not replace or narrow it.

| File | Job |
|---|---|
| `kit.py` | Blender helpers: import/export GLB, order-independent mesh hash, BVH, joins, materials |
| `bases/<id>.json` | Base profile: source file, wheel patterns, brand marks to remove, parts split off as accessories, logged corrections, LOD budgets, mount probes |
| `prep_base.py` | Profile -> frozen base GLB + `<id>.base.json` (mounts, wheels, mesh hashes, removals, corrections) |
| `photo_guide.py` | Owner photo -> paint / rim colour hints (median of a luminance band; never a texture) |
| `build_light_bar.py` | Generic roof light bar accessory |
| `accessories/<id>.json` | Accessory records (mount, dimensions, seat tolerance, product placeholders `brand`/`sku`/`partner_url`/`disclosure_text`) |
| `recipes/<id>.json` | `birco-truck-recipe/1` |
| `assemble.py` | Recipe -> game-ready GLB + build report with every check |

Rules: the base mesh is never edited by a recipe (hash check); accessory and recipe versions are pinned;
nothing goes to the game without the release approvals. Tests: `python tests/truck_pilot_test.py [--sweep]`.
Pilot write-up: `docs/TRUCK_PILOT_01.md`.
