# Vehicle recipe and first-run gates (2026-11-26)

Goal (Edgar, 2026-11-26): "I'm hoping the system learns how to make it right the first couple of runs and we can start
pulling these out." Every mistake caught on a vehicle so far is now an automatic check that runs before anything is shown.

## How a vehicle is made now

1. **Recipe** `recipes/vehicles/<id>.json` names the vehicle **type** (`recipes/vehicles/types.json`: sedan, coupe, hotrod,
   pickup, monster_truck, bus, sports) and its own data: spec size and wheel centres, kit, default livery (colours, lettering,
   badges), builder command and game-LOD command, history of versions and Edgar's words on each.
   The type supplies the base builder, windshield style, proportion ranges from real vehicles, required details
   (lamps, mirrors, grille, interior, ...), glass rules, attachment and seating tolerances, phone legibility sizes, LOD budget.
2. **Build** with the recipe's builder (local Blender, no paid GPU).
3. **Self-review** `python -m engine.vehicle.self_review MODEL.glb --recipe R --out DIR` renders six phone-size views
   (`phone_views.jpg`, 390 px wide), runs every gate and answers the checklist in plain words (`REVIEW.md`). Verdict
   READY or NEEDS FIXES. NEEDS FIXES is never shown to Edgar (rule R4).
4. **Publish**: `--served` adds VG16, which checks the library entry points at the gated file with its sha256.
5. **Batch** `python -m engine.vehicle.batch QUEUE.json --out evidence/vehicle_batch/<run>` does 2-3 for many vehicles and
   writes `SUMMARY.md`: which passed every gate and which need a human look, and why.

## The gates (engine/vehicle/gates.py, library_gates.py)

| Gate | Stops | Learned from |
|---|---|---|
| VG01 size | overall size / wheel centres off the spec (2% or 5 cm, wheels 15 mm) | GT40 R1, hot rod v1 8 cm too tall |
| VG02 one_skin_cab | cab built as a separate shell on the body, or wider than the body under it | hot rod v1 "camper shell", F-350 D006 |
| VG03 windshield | windshield missing, lopsided, not level; flat types not square | hot rod v2 |
| VG04 attached | any visible piece whose chain of touching parts does not reach the body or frame (exact distance, 10 mm) | hot rod v2 mirror, F-350 D026, police slivers |
| VG05 glass_shade | glass darkened by the shade bake, windshield darker than side glass, black glass colour | hot rod v3 |
| VG06 interior | looking in through the glass sees nothing but the inner body skin (needs 25% on seats/dash/cabin) | "glass with no interior" |
| VG07 clean_skin | textures / photo pixels; scan wrinkles (over 10% of paint edges folding > 12 deg; scans measure 40-43%, builds 2-4%) | police v1, GT40 R2 |
| VG08 palette | paint or livery colour off the recipe default (delta-E 10), livery parts missing | police v2 navy |
| VG09 legible | letters under 8 px or badges under 18 px when the vehicle spans a phone screen | police v3 |
| VG10 seated | mirror, kit or accessory not reaching the body (5 mm) or sunk into it | hot rod mirror, car-game accessory_fit |
| VG11 details | details a real vehicle of the type has (mirrors, lamps, grille, interior, kit lettering ...) | police v2 "more like a police car" |
| VG12 proportions | height / width / wheelbase / wheel size outside real vehicles of the type | camper-shell cab, any wrong type |
| VG13 game_lod | game file over 100k triangles (blocks the game release only) | R8 |
| VG14 symmetry | left/right parts not mirrored | GT40 G7 |
| VG15 laid_on_shade | glass, livery panels, lettering speckled or darkened by the shade bake | hot rod v3, police v3/v4 (found by this pipeline) |
| VG16 served | Workbench library not pointing at the gated file | police v2 (Edgar saw the old scan) |
| VG17 masters | an approved master changed or written over | standing rule |
| VG18 crisp_lines | a type whose style asks for crisp lines has no real horizontal body crease (soft rounded slab sides) | monster truck v2 "needs crisper lines" (L-MT1) |
| VG19 lamp_build | a front or rear lamp with an opaque lens, nothing behind the lens (no reflector, bulb or chrome bowl), or flatter than 4 cm (front) / 2 cm (rear) | monster truck v3 "lighting detail is a 4" (L-MT2) |
| VG20 front_depth | grille assembly less than 5 cm deep from surround to backing (a flat black slab) | monster truck v3 "front of truck is a 4" (L-MT3) |
| VG21 finish | body paint without a clear coat, or any visible non-metal part darker than base colour 0.02 (crushed toy-plastic black) | monster truck v3 "plastic mold toys" (L-MT4) |
| VG22 line_ends | a shut line, seam or reveal that stops in open paint more than 2.5 cm from another line, a part or a panel edge | monster truck v3 door ticks Edgar circled (L-MT5) |
| VG23 badge_layer | a badge, emblem, logo, brand script, grille badge or license-plate text that is not on a `badge__` node | badges have to come off before a car goes into the game |

A game export (`python -m engine.vehicle.badges --game IN.glb OUT.glb`, also `engine/qc/game_export.py` and `recon/boss429/game_export.py`) deletes every `badge__` node and fails if any badge layer is still in the file. The workbench Badges button shows or hides that layer. POLICE lettering, SCHOOL BUS lettering and racing numbers stay; they are the vehicle, not a maker's mark. Blank plates stay; only plate text is a badge.

## Realism build rules (every builder, `types.json` defaults `realism.build`)

Edgar 2026-11-26 on monster truck v3: "front of truck and lighting detail is a 4. This needs to be better on all vehicles.
I don't want the cars to look like plastic mold toys from china."

- **Lamps** are assemblies: housing with depth, chrome reflector bowl, bulb or LED element, and a lens you can see into
  (transmission on the Workbench master, blended alpha 0.35-0.6 in the game file). Turn signals are their own lamps, not orange patches.
- **Grille** sits in an opening: surround, bars or mesh, dark backing at least 5 cm back.
- **Bumper** is built from parts: face bar, end caps, brackets, valance or skid plate, tow hooks or plate bracket, chamfered edges.
- **Finish**: clear-coated paint; black plastics at base colour 0.02-0.05 with different roughness per family (textured trim,
  gloss seals, rubber, powder-coated steel). Pure 0.01 black on everything is what reads as moulded toy plastic.
- **Lines**: shut lines run round the panel and end in trim, glass or another line.
- The phone review sheet now ends with a **front close-up** (lamps, grille, bumper at zoomed-in size).

All lessons with Edgar's words, causes and evidence: `apprentice/defects/vehicle_review_lessons.json`.

## Honest records

- **Stored correction history** (`python -m engine.vehicle.first_run replay`, `evidence/vehicle_first_run/replay.json`):
  all 8 complaints Edgar made on the hot rod and police car are caught by the gate written for them, and all 6 rejected
  versions would have been blocked. This only shows the gates remember; the rules were written from these files.
- Gates also fire on files Edgar accepted: the approved hot rod v4 has door handles 3.5 cm off the doors and tail lamps 1.5 cm
  off the body (VG04); police v4 (pending) has no interior (VG06) and speckled white doors from the shade bake (VG15).
  These are real defects nobody called out, reported to the police thread; the hot rod master is not changed without Edgar.
- **Demonstrated improvement** is counted only on vehicles not used to write the rules (`apprentice/vehicle_first_runs.json`,
  `python -m engine.vehicle.first_run unseen ...`). The monster truck, built by a separate thread, is the first.

## Still manual

Look review by Tom and Edgar; integrity seam lists for each new base body (engine/fuse/integrity.py); photo outline match
when building from photos; see-through glass (opaque by the game contract, reported as a warning).
