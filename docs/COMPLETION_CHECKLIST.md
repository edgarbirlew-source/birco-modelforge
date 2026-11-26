# ModelForge completion checklist

## Update 2026-11-26: vehicles right on the first run (docs/VEHICLE_RECIPE.md)
**Works (tested):** vehicle recipes for all six game vehicles (type + spec + livery + builder); 17 automatic gates; phone-size
self-review with a plain-English checklist; batch queue with a pass / needs-a-look summary; approved masters protected
(hot rod v4 sha recorded); paid GPU builders refused without approval. Replay: 8 of 8 of Edgar's hot rod and police complaints
caught, 6 of 6 rejected versions blocked (stored history, not proof). CI runs tests/vehicle_gates_test.py (26 checks).
**Missing:** no unseen vehicle measured yet (monster truck first); interiors on the sedan base; AO bake still darkens laid-on
livery (police v4); hot rod v4 has small floating door handles / tail lamps; four game cars (monster, cruiser, muscle coupe,
bus) still AI scans with no builder.
**Next actions:** gate the monster truck's first run against the frozen rules and record it; add an interior and AO exclusion
to the sedan base; write builders for the cruiser and coupe from the sedan base (--spec) and run them as a batch.
**First unseen result (2026-11-26):** monster truck v2 (PR #241) failed its first run on 5 gates: right mirror cut short, no interior, bumpers not attached, 15 cm under spec height (real); shock-spring gap (false alarm). Pass rate 0/1.
**Next testable build:** monster truck fixes on its thread, then the cruiser and coupe from the sedan base as a batch.

## Earlier checklist (2026-11-10)

ModelForge = a general tool that makes 3-D models from photos or scans of vehicles, buildings, houses and other objects.
Common production vehicles: reusable base + interchangeable parts + paint/livery. Unique vehicles and other subjects:
from-scratch reconstruction. Priority now (Edgar 2026-11-10): **look like the real vehicle**; licensing and game use later.
Ranked by visual accuracy first. Nothing below is public or in the game.

## Works (tested, private)
1. **Size and stance.** GT40 body exactly on spec (L 164.5, W 70.0, H 40.5, WB 95 in); F-350 C15 and the BIRCO HD truck at the owner's truck size.
2. **Outline match on development photos.** GT40 G13/G14 body: 16/16 fitted photos >= 0.95. F-350 C15 outline 0.92 on photo A; BIRCO truck 0.914, landmarks median 1.2 cm (not independent: same photos).
3. **Smooth GT40 body** (G14 two-piece sweep): passes the smoothness gate, no wrinkles; clean vector Gulf livery and roundels, no photo pixels.
4. **Real separate parts**: GT40 glass, wheels, lamps/vents as pockets; F-350 C15 grille, lamps, flares, bumper, steps, wheels.
5. **Kit pipeline** for production vehicles: base + paint + wheels + lift + accessories (engine/kit), owner recipes.
6. **Gates, Tom's QC loop, publish block** (CI publish_check), status page.
7. **New today (engine/trust):** change attribution (model vs camera vs mask), stable reference points, accepted-geometry lock, independence labels. Tests 20/20; findings in evidence/trust_01/REPORT.md.
8. Other subjects: room-from-photos and architectural room editor work on synthetic rooms only.

## Missing (what still keeps it from looking real)
1. **Truck looks like a toy**: flat panels, hard boxy edges (C15 and BIRCO base). TRELLIS.2 looks most like the real truck but is lumpy and 7 cm off.
2. **GT40 hold-outs**: hold-out 16 (low front) and the A-pillar/cowl region still fail; each refit trades one region for another.
3. **Scores mix shape with camera error**: cameras are re-solved every build and absorb shape changes (trust_01 shows G13's hold-out 16 pass came from its camera, not the body).
4. **No independent test exists**: every score is on development photos. Need a sealed photo set per asset.
5. Mask hashes were never recorded (from now on: manifest.json per gate run).
6. Real-photo buildings/houses/objects untested; scan input (phone LiDAR/photogrammetry) not wired in.
7. Interior, underside and true-to-real wheels are generic.

## Next actions
1. GT40 (thread "Rebuild GT40 as a clean smooth body", #76): freeze cameras on the accepted body (`G9_LR_CAM=0`), refit only the cowl/A-pillar box with the rest locked (`G14_LOCK_FROM`, `G14_EDIT_BOX`), re-gate with manifests.
2. Truck (thread "Build owner-matched truck from BIRCO base", #104/#108): Edgar's pick of generator (Tripo vs TRELLIS.2 vs both) is pending; then pull the real-looking surface onto the measured shape with the lock and reference points from C15 so the measured size and parts cannot drift.
3. Seal an independent photo set per asset before the next freeze: GT40 photos not yet used, and 2-3 new owner truck photos; register under evidence/independent_sets/ (hash, date) and never fit, solve or choose on them.
4. Record manifests on every run; attach the attribution table to every gate table on #76.
5. Keep the from-scratch path (recon/) and the kit path both tested; then one real-photo house or object.

## Next testable build
- **GT40 locked-camera cowl refit: 2026-11-11** (target; runs on the GT40 thread with the new lock).
- **Truck with real-looking surface: 2026-11-11 at the earliest**, once the generator choice is made on the truck thread.
Both go to Tom's review through GitHub Issues before Edgar sees them.

## Records and rights
Every asset keeps its source and licence record (docs/ASSET_RECORDS.md). Development continues privately; Edgar reviews the
rights for the intended uses before any public release. Nothing is called cleared or published until then.
