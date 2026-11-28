# Fifties Cruiser v4 evidence (cruiser_g1, 2026-11-28)

v4 is v3's shape with about 2.3 times the polygons (Edgar, 2026-11-27: "needs more polygons because of the curves and cuts").
The library master is now built with `--q=1.8 --qbody=2.5 --qring=2`: 385,691 triangles (v3: 164,677), 10.0 MB, under the 400k library ceiling (PFX-M01). The game file
stays under the 100k limit (97,568). Two fixes the denser build needed: the shell's sliver clean-up thresholds now follow face size
(fixed thresholds cut real faces on the dense skin and left thin dark slits on the lower doors), and the AO bake gets two
neighbour-averaging passes. The overlap test (engine/fuse/integrity.py) now casts its rays in chunks against only the triangles
in the shared box, so it no longer runs out of memory on a 400k model; results are unchanged.

v2 (PR #271) was rejected by Edgar ("Not good"): its roof ran 0.6 m too far back as a fastback, so the cabin filled the car,
and the game car's dark rear-quarter flash and full-width grille were lost. The outline gate had still passed (side 0.94).
v3 measures the roof, windshield, rear window, hood and trunk heights off the game car at every 5 cm, and a new
`profile` gate in recon/sedan/gates.py checks that line stays within 8 cm (v2: 14 cm off, see `v2_rejected/`). Lesson L-CR1.

| file | size | profile | outline | smooth | overlap | orphan | tris | self-review |
|---|---|---|---|---|---|---|---|---|
| library master `ccc_chevy_v4.glb` (`--q=1.8 --qbody=2.5 --qring=2`) | PASS | PASS | PASS | PASS | PASS | PASS | over 100k (master only) | READY |
| game LOD0 (`--q=0.45 --qbody=0.5 --qring=1`) | PASS | PASS | PASS | PASS | PASS | PASS | PASS | READY |
| low (`--q=0.4 --qbody=0.5 --qring=1`) | PASS | PASS | PASS | PASS | PASS | PASS | PASS | READY |

Exact numbers are in `gates_*.json`. Outline and profile are measured against the v1 AI-scan car this replaces, not against photos.

- `before_after.jpg`: v1 (top), rejected v2 (middle), v3 (bottom). `v4_closeups.jpg`: v4 master close-ups.
- `review_master/`, `review_lod0/`: engine.vehicle.self_review (VG01-VG22) with phone views.
- `*.features.json`: the declared crisp feature lines the smooth gate allows.

## Game ship (not done: waits on Edgar's OK)

In car-game, slot `04_classic_chevy`:
1. Build LOD0 (`--q=0.45 --qbody=0.5 --qring=1`) and low (`--q=0.4 --qbody=0.5 --qring=1`); copy to the slot's model and modelLo files.
2. Set `maxTris` to at least 100000 so the game does not decimate it (decimation speckles glass and chrome).
3. Give the vehicle a newer `modelDate` so an older loaded file is set aside on start-up.
4. Part names follow the game rules: only the four wheels contain "wheel" (steering is `interior_steering`); only glass is named glass.
