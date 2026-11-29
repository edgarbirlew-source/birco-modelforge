# Truck customization pilot 01 (issue #91, owner directive 2026-11-09)

**Status: PILOT, NOT APPROVED, NOT IN THE GAME. Owner verdict (Edgar, 2026-11-09 21:29Z): REJECTED for a sold game; OK for temporary use only.** Edgar: "I will not approve a truck that looks like that because that truck does not look like my truck. I will use that truck temporarily but I will not sell a game where the vehicles end up looking like that." See "Owner verdict and the gap to a truck that looks like Edgar's" at the end.

**Status: PILOT, NOT APPROVED, NOT IN THE GAME.** A customizable crew-cab dually built from an existing base. It is not a certified F-350 replica and is not measured against the replica gates (silhouette >= 0.95, spec within 1 %). Those gates are unchanged; this pilot does not claim them.

## Approach change (Edgar, 2026-11-09)
- **Common production vehicles:** start from a suitable existing base model of the right family, cab, bed, body and wheel layout. Photos guide paint, clean decals, wheels and visible accessories. A skin cannot fix a wrong body: use compatible parts or a better base.
- **Unusual custom vehicles, and ModelForge's scanning of objects, buildings and houses:** the from-scratch reconstruction path stays as it is. Nothing in `recon/`, `engine/gen3d/`, `engine/fuse/`, `engine/hardsurface/` or `domains/arch/` was changed or narrowed.
- New code lives only in `engine/customize/` (Blender as a library, no new geometry kernel).

## Base choice
Six catalog models (PR #92) were checked; records in `evidence/truck_pilot_01/base_candidates/README.md`. The four F-350/F-250 uploads are re-uploads of other people's models (SketchUp 3D Warehouse component names inside the files) or unverified, and all carry Ford marks, so none is legally usable. The two clean CC-BY pickups are the wrong class (single rear wheels, wrong cab). The pilot uses **BIRCO's own C15** (crew cab, long bed, dual rear wheels, already in named parts) as a frozen, debadged base: `base_truck_01` v1.0.0.

## What was built

| Step | Result | Where |
|---|---|---|
| Base prep | 10 brand-mark parts removed (logged); 144 source parts merged by material into 23 body meshes + 2 per wheel; game LOD 47.0k body tris + about 6.5k per wheel (source 702k); origin midway between axles, ground y=0 | `engine/customize/prep_base.py`, `bases/base_truck_01.json`, `evidence/truck_pilot_01/base/` |
| Base corrections (logged, pre-existing in C15, found by the new clearance check) | Underside shell ran through both inner dual tyres: 247 faces removed inside the tyre envelope. Rear arch liners were 3-5 mm from the inner dual tyres: inner walls moved out to 30 mm (x-scale 1.023 about the outer edge) | `base_truck_01.base.json` `corrections` |
| Separate wheels | `wheel_FL/FR/RL/RR` nodes at the wheel centres; rear nodes carry both duals | base GLB |
| Named mounts | `mount_roof`, `mount_bed`, `mount_bumper_F`, `mount_hitch`, `mount_suspension`, `mount_hub_FL/FR/RL/RR` (found by raycasts on the base, positions in the manifest) | base GLB + manifest |
| Paint | `#282c32` metallic black with clear coat: median of mid-tone door pixels in owner photo A (highlights and shadows dropped). Flat PBR colour, no texture, nothing baked from the photo | `engine/customize/photo_guide.py`, `evidence/truck_pilot_01/photo_guide/` |
| Wheels | Photo A shows polished steel dually wheels (the C15 has black ones), so rims are set to polished steel | recipe `materials.wheel_rim` |
| Clean decals | Vector text meshes (`4X4` both bed sides at the owner truck's decal spot, `DUALLY` on the tailgate) conformed to the panel 1.5 mm proud, solid colour | recipe `decals` |
| Removable accessories | Camper shell (split from C15, on `mount_bed`); roof light bar (new, 50 in, 10 pods, on `mount_roof`, feet stretched to the roof) | `engine/customize/accessories/*.json` |
| Adjustable lift / wheels | `lift_kit_01`: lift 0-6 in, tyre 31.9-37 in, width scale, track spacers. Node transforms only. Pilot: 4 in lift, 33 in tyres | `lift_kit_01.json` |
| Product records | Each accessory JSON has empty `brand`, `sku`, `partner_url`, `disclosure_text` placeholders | `engine/customize/accessories/` |
| Recipe | `birco-truck-recipe/1`: base id + version + geometry hash, paint, materials, decals, accessories (id, version, mount, offset), lift | `engine/customize/recipes/pilot_dually_01.json`, `stock_base_01.json` |

Rebuild everything:
```
python engine/customize/prep_base.py engine/customize/bases/base_truck_01.json evidence/truck_pilot_01/base
python engine/customize/build_light_bar.py evidence/truck_pilot_01/accessories/roof_light_bar_01.glb 50 10
python engine/customize/assemble.py engine/customize/recipes/pilot_dually_01.json OUT.glb REPORT.json [--renders DIR]
python tests/truck_pilot_test.py [--sweep]
```
Needs `pip install bpy pygltflib numpy pillow` (Blender 5.2 as a Python module).

## Pass / fail for independent review (Kathy)

Build report: `evidence/truck_pilot_01/build/pilot_dually_01.report.json`. Tests: `evidence/truck_pilot_01/tests_truck_pilot.json`.

| # | Check | Limit | Result | Verdict |
|---|---|---|---|---|
| 1 | Base file and geometry hash match the recipe | exact | match (base `a7ffb8b9…`) | PASS |
| 2 | Base meshes unchanged after customization | all 31 hashes equal | 31/31 equal, in the build and after GLB re-import | PASS |
| 3 | Remove every accessory -> base back exactly (hash match) | same mesh set + hashes | equal | PASS |
| 4 | Paint carries no photo texture | 0 textures | 0 | PASS |
| 5 | Decals sit on the panel | every vertex 0.5-3 mm | 1.5 mm, 0 vertices off the panel (3 decals) | PASS |
| 6 | Light bar seated, no clipping | gap <= 2 mm, 0 intersections | 0.49 mm, 0 | PASS |
| 7 | Camper shell seated, no clipping | gap <= 10 mm (seal strip), 0 intersections | 8.0 mm, 0 (raised 10 mm in the recipe: at 0-8 mm the C15 shell clips the bed-rail caps) | PASS, see note A |
| 8 | Ride height change = lift + tyre radius change | +/- 0.25 in | expected 4.555 in, measured 4.555 in | PASS |
| 9 | Tyre clearance, straight and at the game's steering lock (25.8 deg) | no intersection, >= 10 mm | worst 20.8 mm | PASS |
| 10 | Tyre clearance at 35 deg (real-truck lock, info) | no intersection | worst 20.8 mm | PASS (info) |
| 11 | Recipe saves and reloads unchanged; two builds byte-identical | exact | yes | PASS |
| 12 | Re-imported GLB: accessories, decals, mounts, wheels present at the reported positions | <= 0.5 mm | <= 0.01 mm | PASS |
| 13 | Bad recipes rejected (lift out of range, wrong accessory version, wrong mount, other base) | refused | all refused | PASS |
| 14 | Game budgets: file, body tris, wheel tris, no Draco/KTX2, 4 wheel nodes | 15 MB, 60k, 7k | 3.84 MB, 51,509, 6,496-6,499, none, 4 | PASS |
| 15 | No brand-mark parts in the build | 0 | 0 (10 removed) | PASS |
| 16 | Loads in the game's own .glb dialog (local build, not published), races, steers, takes damage | 0 page errors, 4 spinning/steering wheels | 0 errors, 4 separate wheels, steer 0.45 rad, damage + dents register | PASS |
| 17 | Replica accuracy gates of #91 (silhouette >= 0.95, spec within 1 %) | as #91 | **not run for this pilot**; the base's C15 numbers stand (height -3.19 % FAIL, rear flare silhouette 4.04 % FAIL) | **NOT CLAIMED** |
| 18 | Legal clearance of the vehicle likeness | legal review | not done | **OPEN** |

Note A: the 10 mm seal-strip allowance is set per accessory (`seat_gap_max_mm` in `camper_shell_01.json`); the light bar keeps 2 mm.

### Lift / tyre sweep (`evidence/truck_pilot_01/lift_sweep.json`)
Same recipe with the lift kit changed. PASS = no intersection and >= 10 mm at straight and the game lock.

| Lift \ tyre | 31.9 in | 33 in | 35 in | 37 in |
|---|---|---|---|---|
| 0 in | PASS 18.7 mm | PASS 18.7 | FAIL: front bumper | FAIL: front bumper |
| 2 in | PASS 18.7 | PASS 18.7 | PASS 18.7 | FAIL: front bumper |
| 4 in | PASS 22.2 | PASS 20.8 | PASS 18.7 | PASS 18.1 |
| 6 in | PASS 11.8 (35 deg: hits underbody, see gap 3) | PASS 19.0 | PASS 22.2 | PASS 22.2 |

## Quality and game performance (pilot build `pilot_dually_01.glb`)

| Item | Value |
|---|---|
| File | 3.84 MB (stock base build 3.58 MB) |
| Triangles | 77,500 total: body 51,509 (base 47,003 + shell 1,124 + light bar 1,152 + decals 2,230), wheels 6,496-6,499 each |
| Textures | 0 (all PBR colours; no texture memory) |
| glTF primitives / materials | 43 / 35 (generic engines would issue about 43 draw calls per pass) |
| Game draw calls for the truck | car-game merges every non-wheel node into one body part and each wheel subtree into one: 1 body + 4 wheels per pass |
| Frame time | Local build, SwiftShader (software GL): median about 17 ms per frame, the same as the bundled Dually within noise. **Real phone frame rate not measured.** |
| Model quality | Debadged C15 shape, game LOD (planar dissolve + collapse). Front grille has a blank centre where the oval was. Tyre tread is coarser than the C15 master. Lifted body shows a visible gap above the axles (gap 3) |

Renders: `evidence/truck_pilot_01/with_without_accessories.jpg` (stock vs pilot, 4 views each), `photo_vs_pilot.jpg`, `renders/`. Game screenshots: `evidence/truck_pilot_01/game/`.

## Missing work to attach parts in the actual game (car-game side; not done here, needs a game PR)
1. **Runtime attach/detach.** `src/glb.js` `parseGLB` merges every non-wheel node into one body part and ignores empty `mount_*` nodes, so accessories can only be baked into one GLB per build. Needed: keep `mount_*` transforms, load an accessory GLB at a mount and draw it as its own part (also INTEGRATION_CONTRACT.md open item).
2. **Lift kit is stats only.** The garage part `sus_lift` (`src/parts.js`) changes mud grip and steering but not ride height or tyre size. Needed: apply the recipe's body offset and wheel radius at load.
3. **Suspension belongs to the body.** The base's axles and underbody move with the body when lifted, leaving a visible gap above the wheels and, at 6 in with stock tyres, an underbody contact at 35 deg lock. Needed: split axle/links into wheel-side nodes in the base profile, add lift blocks/spacers as accessory meshes.
4. **Collision box ignores the model.** The game collides with the car's spec box (`L 6.76, W 2.44`), not the GLB, and scales the model uniformly to `L`. A lifted truck is taller than its collision box; a roof bar is not hittable. Needed: collision height from the build report (`overall_height_m`).
5. **Paint swap in the garage.** Paint is a material colour here; the game repaints vertices tagged by `/paint/` material names. The recipe colour has to be passed to the game's paint system rather than baked.
6. **Recipe loader.** The game has no reader for `birco-truck-recipe/1`; for now a build is one GLB loaded through the existing .glb dialog.
7. **Release path.** `modelforge-release/1` manifest + Edgar's approval + Kathy's check; nothing here was sent to `car-game`.

## Owner verdict and the gap to a truck that looks like Edgar's (2026-11-09)

Edgar rejected this look for any sold game (temporary use allowed). The C15-based base does not look like his 2011-16 F-350 crew-cab long-bed dually. Researched the legal routes to a base that does (verified 2026-11-09, web pages read, nothing bought):

| Route | Finding | Gap |
|---|---|---|
| Free CC-BY catalog (PR #92) | No F-350 dually with a clean chain of title (base_candidates/README.md) | Nothing usable |
| Unofficial store models, e.g. RenderHub "Ford Super Duty 2016 F350 Crew Cab" ($89, 367k polys) | Marked "Editorial Use Only" (IP restricted) | Not allowed in a commercial game |
| Ford-licensed store model, TurboSquid "Ford F-350 Crew Cab 2011-2014" #759108 ($199, 500k polys; dually not stated) | "Ford License - Official Licensed Product". Games: "only personal, non-commercial use". Other commercial uses: Ford approves case by case after purchase (refund if declined). Ford terms: branding cannot be removed; vehicles may not catch fire or explode; no graphic violence | Ford's own approval is the gate; its standard terms conflict with a combat game (weapons, damage, explosions) |
| Direct Ford licence (other studios have done it, e.g. Zuuks Games 2025) | Business agreement with Ford | Needs Edgar to open a licensing conversation |

**Specific gap:** any truck that clearly looks like a Ford F-350 in a game for sale needs Ford's permission, whatever the mesh source. A better mesh alone (bought or rebuilt) does not close it. The one step that does is a licensing inquiry to Ford, which needs Edgar's go-ahead because it is an outside message.
