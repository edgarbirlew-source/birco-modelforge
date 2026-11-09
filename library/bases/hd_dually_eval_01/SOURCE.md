# Base hd_dually_eval_01: source and license record

**Status: EVALUATION ONLY. Provenance unverified. Not for game distribution, not for customer exports.**

| Field | Value |
|---|---|
| Source | Sketchfab model `642f8d3c610343be9935e0f71decbf3b`, "Ford F350 STATE POLICE- Dually" |
| URL | https://sketchfab.com/3d-models/ford-f350-state-police-dually-642f8d3c610343be9935e0f71decbf3b |
| Uploader | David_Holiday (https://sketchfab.com/David_Holiday) |
| Published | 2021-04-01 |
| Listed license | CC Attribution 4.0 (Sketchfab label; also "by" in the Objaverse index used by PR #92) |
| How we got it | Objaverse mirror on Hugging Face, fetched once by a GitHub Actions runner (branch `mf-base-fetch`), $0. Only this file and two other shortlisted Super Duty files were downloaded; no bulk catalog download. |
| Source file sha256 | `08c673f6556ca750c776d93d5357d57a10c14c0ecf251a6b4cc57df94a4b8f43` (21,780,724 bytes, 701,356 faces) |
| Derived base | `base.glb` sha256 in `base.json` (`glb_sha256`) |

## What the listed license would allow (if it were valid)
CC BY 4.0 allows commercial use, modification and redistribution (including inside a game and in ModelForge exports), on condition of
attribution: "Ford F350 STATE POLICE- Dually" by David_Holiday, CC BY 4.0, modified (scaled, retopologised, re-materialed, wheels replaced,
badges/lettering removed). CC BY grants no trademark rights.

## Why we do NOT rely on it (provenance concerns)
1. The source textures are a Ford blue-oval logo, Ford interior press photographs and a Texas licence plate. A modeller who owns those
   images is unlikely; the CC BY label probably covers material the uploader could not license.
2. The same uploader's "Ford F250 Super Duty" (2ddf67a3) carries an internal name showing it is a SketchUp 3D Warehouse re-upload, whose
   terms do not allow relicensing as CC BY. The uploader's other Super Duty models are likely re-uploads too.
3. Ford trade dress (grille, body shape, lamps) remains in the geometry even after badges are removed. CC BY cannot license that.

## What we did with it
All source textures and images dropped (0 kept). Badge, plate, police lettering geometry removed and logged in `base.json` `removed`.
Source wheels (76k triangles each) replaced by BIRCO parametric wheels (`engine/kit/parts.py`). Own flat materials only.

## To make a base shippable (owner decision pending)
Either a generic BIRCO heavy-duty dually base (no Ford trade dress, our own geometry), our own C15 F-350 body, or a written Ford licence.
See `library/bases/SHORTLIST_F350_CREWCAB_DRW.md`.
