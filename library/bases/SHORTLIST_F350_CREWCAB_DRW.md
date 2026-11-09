# F-350 crew-cab dually (DRW) base shortlist, 2026-11-09

Scope: actual F-350 crew-cab dually models we could start from. Started from issue #91 and the CC-BY catalog in PR #92
(`library/open_vehicles/vehicle_library_manifest.csv`, 1,692 rows). No purchases, no charges, no bulk download.

| # | Model | Source / price | Body match | Listed license | Commercial / modify / attribution | ModelForge export + game OK? | Verdict |
|---|---|---|---|---|---|---|---|
| 1 | Ford F350 STATE POLICE- Dually (642f8d3c), 701k faces | Sketchfab via Objaverse, free | Crew cab, long bed, dually. 2008-10 front. | CC BY 4.0 | Yes / yes / credit author | Only if the license is genuine. **Provenance doubtful** (Ford logo, Ford press photos, Texas plate in textures). Ford trade dress not covered. | Best structural match. Used as **evaluation-only** pilot base. |
| 2 | 2010 Ford Super Duty (1ded9f27), 219k faces | Sketchfab via Objaverse, free | Super Duty; not a dually | CC BY 4.0 | as above | Same uploader, same doubts | Wrong wheel setup |
| 3 | Ford F250 Super Duty (2ddf67a3), 170k faces | Sketchfab via Objaverse, free | F-250, single rear wheel | CC BY 4.0 | as above | **No**: internal name shows a SketchUp 3D Warehouse re-upload | Rejected |
| 4 | Ford F250 Police-Unmarked (c27dc71d), 234k faces | Sketchfab, free | F-250, single rear wheel | CC BY 4.0 | as above | Same uploader, same doubts | Wrong wheel setup |
| 5 | Ford F-350 2011-2014 dually (TurboSquid, squir) | $199 | Crew cab dually | TurboSquid Standard + Ford-licensed product notice | Editorial / non-commercial use of the Ford likeness | **No** for a commercial game without a Ford licence | Not usable |
| 6 | Ford F-350 2016 (RenderHub, 3dacuvision) | $89 | Crew cab dually | Editorial-use only | Editorial only | **No** | Not usable |
| 7 | "Super Dually" (3dcadbrowser) | Paid account | Not stated as crew cab | Royalty-free | Commercial OK, trademark not covered | Unclear trade-dress cover; needs purchase to inspect | Not evaluated (no charges) |
| - | CGTrader generic dually listings | - | - | - | - | Pages failed to load from our network | Not evaluated |

## Finding
No shortlisted F-350 crew-cab dually is both structurally right and cleanly licensed for a commercial game. Every real F-350 model either
carries Ford's editorial-only restriction or has doubtful CC BY provenance, and none of them licenses Ford trade dress.

## Options for a shippable base (decision card in the project thread)
1. **Generic BIRCO heavy-duty dually base** (recommended): our own crew-cab dually body, no Ford grille/badges, same kit pipeline,
   mounts and recipes. Fully ours to ship. Gap: needs a body build (we already have the parts and kit engine).
2. **Our own C15 F-350 body**: ours geometrically, but its trade dress is still Ford's.
3. **Seek a Ford licence** for a real F-350 likeness: legal cost and time.
4. **Keep the evaluation base**: pilot only, never shipped.
