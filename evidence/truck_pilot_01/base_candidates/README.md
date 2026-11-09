# Truck base candidates: source and license records (2026-11-09)

Shortlist taken from the open vehicle catalog in PR #92 (`library/open_vehicles/vehicle_library_manifest.csv`, Objaverse 1.0 mirror of Sketchfab, CC-BY-4.0 only) plus BIRCO's own F-350 work. Only these 6 models were downloaded (GitHub Actions run 42688531338 on branch `pilot/truck-base-fetch`; no bulk download, no purchase, no paid service). Current license and description were read from the public Sketchfab API on 2026-11-09 (`<uid>.json` in this folder). Renders of all six: `candidates_q34.png`.

The catalog's license column is what the **uploader declared** on Sketchfab. Sketchfab does not verify that the uploader made the model. CC-BY-4.0 also never licenses trademarks (CC-BY-4.0 s.2(b)(2)), so a real make and model stays a separate clearance question even when the mesh license is valid.

## What CC-BY-4.0 would require (for any candidate that passes provenance)

| Question | CC-BY-4.0 answer |
|---|---|
| Commercial use (paid game, app stores) | Allowed |
| Modify (debadge, re-part, re-material, LOD) | Allowed; we must say it was modified |
| Attribution | Author name, link to the source, license name and link, note of changes; must ship with the game (credits screen) |
| ModelForge export of a modified GLB | Allowed with attribution kept in the file extras and the credits |
| Game distribution | Allowed, with one risk to clear before store release: s.2(a)(5)(C) bars "effective technological measures" that restrict the licensed rights (app-store DRM). Get a legal read before shipping CC-BY meshes in a store build |
| Trademarks / trade dress (Ford, Super Duty, police livery) | **Not licensed by CC at all** |

## The six candidates

| # | Model (uid) | Uploader | Declared license | What it is | Provenance finding (from the file itself) | Verdict |
|---|---|---|---|---|---|---|
| 1 | Ford F350 STATE POLICE- Dually (`642f8d3c…`) | David_Holiday | CC-BY-4.0 | Crew-cab dually, 2008-10 front, police livery, Ford ovals; 701k tris, 21.8 MB, 38 parts | Uploader posts hundreds of branded vehicles; description credits no original author; materials are `3D_Text_material_*` (livery lettering) and auto-named parts. Authorship unverified | **Not usable**: chain of title unproven; Ford marks and trade dress; police livery. Structurally the closest |
| 2 | Ford F250 Super Duty (`2ddf67a3…`) | David_Holiday | CC-BY-4.0 | Crew-cab **single rear wheel** short box; 170k tris, 1,624 parts | Contains a SketchUp component named `2011 Ford F-350 Lariat Crew Cab Short Box-4WD NICE`, a 3D Warehouse model title: the uploader re-uploaded someone else's model. 3D Warehouse's license does not let a re-uploader relicense it as CC-BY | **Not usable**: not the uploader's to license; not a dually |
| 3 | 2010 Ford Super Duty (`1ded9f27…`) | David_Holiday | CC-BY-4.0 | Crew cab, weathered texture; 218k tris | SketchUp kitbash: materials `F350-Glass1`, `F250-Body1`, `Esc-Logo2`, `jvc_indash`, a phone screenshot texture and `.dds` textures (game-texture format) | **Not usable**: mixed third-party sources |
| 4 | Ford F250 Police-Unmarked (`c27dc71d…`) | David_Holiday | CC-BY-4.0 | Crew cab SRW with push bar; 232k tris, 6,463 parts | SketchUp components `1999 FORD F-150 POLICE PACKAGE` and `JPOC Optix Top-Slick` (a real light-bar product name) | **Not usable**: 3D Warehouse re-upload; brand and product marks |
| 5 | Low poly Pickup truck v3 (`de5b3f50…`) | Adityakm | CC-BY-4.0 | Generic crew-cab pickup, single rear wheels, roof lights; 8.7k tris, one fused mesh, 1.6 m model units | Description: made in Blender by the uploader; nothing in the file points elsewhere | **Legally usable with attribution.** Structurally not a heavy-duty dually: single rear wheels, wheels fused to the body, stylized low detail |
| 6 | Pickup (`8164d132…`) | glebchik20 | CC-BY-4.0 | Extended-cab off-road sport pickup with roll cage; 43.7k tris, 31 parts | XYZ School homework, original student work | **Legally usable with attribution.** Structurally wrong: extended cab, no dually, sport body |
| 7 | BIRCO C15 F-350 candidate (`evidence/f350_correction/c15/f350_candidate_C15.glb`) | BIRCO ModelForge | BIRCO-owned | Crew-cab long-box dually with camper shell, 144 named parts, 702k tris | Built in-house from curves, lofts and sweeps on the car-game parametric parts (docs/F350_C13-C15: 0 parts tagged `ai`; no third-party mesh) | **Selected for the pilot.** Owned, structurally right (crew cab, long bed, dual rear wheels), already in separate parts. Its own accuracy results stay as they were (not approved, height -3.19 %) |

**Result:** no third-party F-350 crew-cab dually in the catalog is legally usable. The two legally clean third-party pickups are the wrong body class, so a skin cannot fix them (single rear wheels, wrong cab). The pilot therefore uses BIRCO's own C15 as the frozen base, debadged. Candidate 5 is the best clean third-party pickup if a second, generic base is wanted later (it would need its wheels split from the body first).

## Options for an exact, licensed F-350 base (not pursued: purchases need Edgar's approval)

| Option | Gap |
|---|---|
| Buy a commercial F-350 dually model (e.g. TurboSquid, CGTrader) | Costs money; store licenses usually allow games but still exclude Ford's trademarks; needs Edgar's approval |
| License the vehicle from Ford | Business deal; the only way to show a real Ford F-350 with its name |
| Keep the BIRCO base, generic name | What this pilot does; legal review of trade dress still needed before a store release |
