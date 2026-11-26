# Working in ModelForge without Claude: gap analysis and plan (2026-11-26)

Edgar asked (2026-11-26 05:26Z): *"When will the ModelForge software be ready for me to work directly in ModelForge
instead of wasting credits here?"* This is the honest answer, checked against the code on `main` (be9350f, plus the scenery pilot #238 and the vehicle recipes #239 that merged after) and a
phone-sized click-through of the app. No completion percentages; dates marked **estimate** can move.

**Short answer.** Editing, restyling, versions and rollback of models that are already in ModelForge work in the app
today with no Claude and no cost. **Making a new model** and **sending it to Cross Country Chaos** still go through
Claude threads. The first of those (Make a 3D model) is already built and only needs one owner setting to switch on.
The goal "Edgar makes and ships a new vehicle himself" is reachable in four steps; the last planned step has an
estimated first testable build of **2026-12-05**. Scenery kits follow the same route (props estimate 2026-12-10).

## 1. What works in the app today (no Claude, no cost)

App: https://modelforge-web-production.up.railway.app (password sign-in, installable on the phone).

| What you can do | Where | Checked 2026-11-26 |
|---|---|---|
| Sign in on the phone, browse the Library by category (7 characters, 9 vehicles, 3 scenery kits) | Models | Phone-size browser run (iPhone 13 size): PASS |
| Turn, zoom, spin, six views, download the GLB | Models, Workbench | Phone run: viewer and buttons present, 0 page errors |
| **Edit with instructions**: type or dictate a change ("make the windshield see-through and make the grille chrome") | Models, Workbench | Phone run: edited copy made and checked for tears, loose pieces and overlaps; PASS |
| Accept an edit as a new version, go back to any version or the original | same dialog | Phone run: version saved, "Go back to the original" offered and used; PASS. Engine tests 7/7 |
| **Tap a part** to change colour, finish (chrome, satin, matte), see-through, tint, or hide it; save looks as colour options | Models, Workbench | Tests 5/5 (host/test-appearance.mjs) |
| Upload photos and files for a job | Uploads | Tests (host/test.mjs): upload, list, read back, no HTML served |
| Truck kit pilot: paint, lift, wheels, accessories on the HD dually | Kit | Page served (host/test.mjs) |
| See status and QC | Status | Public page |

All six host test suites pass on `main` (test, edit, corrections, appearance, gen, connect).
The live server could not be reached from this cloud session (network block), so the click-through ran on a local
copy of the same `main` code; the live deploy serves the same commit after each merge.

## 2. What still needs a Claude thread, and why

| Job | Why it still needs Claude today |
|---|---|
| **Make a new model from photos** | The button exists (Models > Make a 3D model, Rodin Gen-2 on Replicate, cost shown and confirmed, $10 cap). It cannot run: `REPLICATE_API_TOKEN` is **not set** on the Railway service (checked 2026-11-26: variable names are MF_INBOX_KEY, MF_PASSWORD, MF_SECRET and Railway's own). The screen says so and the Start button stays off. Earlier runs were made from Claude sessions. |
| **Finish a raw model for the game** (separate spinning wheels, paint-shop class, triangle budget; rig + moves for characters) | Blender scripts (engine/ai3d/run_vehicle.sh, run_character.sh) run in a Claude session. The vehicle script also needs the axle positions and wheel size read off renders by hand. |
| **New vehicle built the clean way** (hot rod, police car) | Each was a Python build script written by Claude (recon/hotrod/hr_g7.py, recon/sedan/sedan_g1.py). Since #239 every game vehicle has a recipe (recipes/vehicles: type, spec, livery, builder) with 17 automatic gates and a batch queue, but recipes are files Claude writes and the batch runs in a Claude session; the sedan SPEC is profile curves in metres, not something you can type into a form. |
| **Ship to Cross Country Chaos** | Needs a pull request on `car-game` (GLB, low-detail copy, entry in src/vehicles.js) and its tests. Game code changes go through the game's PR process. |
| **Approve for the game** | Your approval is a message in a Claude thread, then Claude merges. There is no "Approve" button tied to a version. |
| **Scenery** (trees, rocks, roadside, buildings) | The pilot kits (trees, rocks, roadside; PR #238, docs/SCENERY_PLAN.md) are in "Map and world pieces", but each kit is a build script run by Claude (recon/scenery/scn_g1.py) and the game copy is a preview behind a switch until you approve it. Buildings and the rest of the plan's list are not built. |
| Hard photo-matched rebuilds (GT40, F-350) and new edit words the app does not know | Research work; stays in threads. |

## 3. Each gap: the work, the running cost, the smallest path to a button

| # | Gap | Work to make it a button | Running cost | Needs from Edgar |
|---|---|---|---|---|
| A | Make a 3D model | Nothing to build. Add the key, then one test run. | About **$0.80 per run** (Rodin Gen-2, Replicate), refused past the $10 cap (owner rule 2026-11-23). At least $1.60 is already counted. | Paste a Replicate API token into Railway > modelforge-web > Variables as `REPLICATE_API_TOKEN` (or a Replicate account first). |
| B | Finish for the game | "Finish for game" button on a model: server queues a job, a GitHub Actions run does the Blender finish (CPU) and sends the GLB back as a new version. Add **automatic wheel finding** so nobody reads axle positions by hand. | **$0**: GitHub's free Actions minutes (about 2,000 a month on this private repo; runs stop, not bill, when used up). A finish is minutes of CPU. | A GitHub fine-grained token (this repo only, Actions + Contents write) saved in Railway as `MF_GITHUB_TOKEN`. Free. |
| C | New vehicle from a base | "New vehicle" form: pick a base (sedan now; roadster from the hot rod next; pickup later), type length, width, height, wheelbase, pick paint and kit parts. The form writes a vehicle recipe (recipes/vehicles, #239) with the base's profiles scaled to your sizes; the same Actions route runs the batch with its 17 gates and phone-size self-review; the result lands in the Library with the gate summary. | **$0** (same Actions route). | Nothing beyond B. |
| D | Send to Cross Country Chaos + Approve | "Approve for game" button records your approval against the exact version (rule R6). "Send to game" opens a `car-game` pull request with the GLB, the low-detail copy and a vehicle entry. One-time game change: the game reads new vehicles from a data file, so later cars need no code. Merging the PR is the release. | **$0**. | The token in B also needs `car-game` (Contents + Pull requests). One approval of the one-time game change. |
| E | Scenery kits | "New scenery kit" form on top of recon/scenery/scn_g1.py (pick family, sizes, finishes; near and far versions built and checked against the plan's budgets), same free Actions route; one-off props from Make a 3D model (Object) + a scenery finish (real size, on the ground, low-detail copy). Send to game as in D. | Kits: $0. One-off props: $0.80 per run (same as A). | Your look review of the pilot kits (SCENERY_PLAN.md §4). |
| F | Edit with instructions understands any wording | Optional: send the sentence to a hosted AI model to turn it into the same edit steps; the free word reader stays the default. | About **$0.001 to $0.01 per edit** (hosted AI). | Approve a small monthly cap, or keep it off. |

Paid GPU (RunPod, about $0.05 to $0.25 per run, $10/month cap approved 2026-11-03) is not needed for A to E.

## 4. Roadmap to "Edgar makes and ships a new vehicle or scenery asset himself"

| Step | Done when | First testable build |
|---|---|---|
| 1. Make a 3D model switched on (A) | You make a model from your own photos on the phone, it appears under "Made on this screen", you can edit and restyle it | **The day the key is set** (the code and its offline test pass today) |
| 2. Finish for game button (B) | One tap turns a raw vehicle into a game-ready car (wheels split, paint class, under budget) saved as a new version, no Claude | **2026-12-01 (estimate)**; the free parts start in this thread now |
| 3. New vehicle from a base (C) | You type sizes and pick paint/kit on the phone and get a clean sedan in the Library | **2026-12-03 (estimate)** |
| 4. Approve and send to game (D) | You press Approve, then Send; a `car-game` PR appears; you merge it and the car is in the game | **2026-12-05 (estimate)**; depends on the one-time game change |
| 5. Scenery kits (E) | You make a tree/rock/roadside kit variant in the app and send it like a vehicle | **2026-12-10 (estimate)**; after your look review of the pilot |

Until a step ships, that job stays in a Claude thread. Every step keeps the existing rules: nothing goes to the game
without your approval (R6), every change is a new version with rollback, and no paid run starts without the on-screen
cost confirm and the cap.

## 5. Decisions for Edgar

1. **Turn on Make a 3D model**: add `REPLICATE_API_TOKEN` to Railway (about $0.80 a run, $10 cap stays). Recommended.
2. **Allow the app to start free GitHub builds**: create the fine-grained token (birco-modelforge + car-game) and save it
   in Railway as `MF_GITHUB_TOKEN`. Needed for steps 2 to 4. Recommended.
3. **Scenery**: your look review of the pilot kits (trees, rocks, roadside) in Map and world pieces, so they can go to the game.
4. Optional: hosted AI for any-wording edits, with a small cap.
