# Fifties Cruiser v2 evidence (cruiser_g1, 2026-11-27)

| file | tris | size | outline side/front/top | smooth | overlap | orphan | self-review |
|---|---|---|---|---|---|---|---|
| library master `ccc_chevy_v2.glb` | 165,537 | PASS | 0.94 / 0.92 / 0.98 | PASS | PASS | PASS | READY |
| game LOD0 (`--q=0.45 --qbody=0.5 --qring=1`) | 98,615 | PASS | 0.94 / 0.92 / 0.98 | PASS | PASS | PASS | READY |
| low (`--q=0.35 --qbody=0.5 --qring=1`) | 94,146 | PASS | 0.94 / 0.92 / 0.98 | PASS | PASS | PASS | READY |

The master's only FAIL is the triangle count, which applies to the game file (as for the monster truck master).
Outline is measured against the v1 AI-scan car it replaces, not against photos.

- `before_after.jpg`: v1 (left) and v2 (right), four views.
- `gates_*.json` and outline images: recon/sedan/gates.py.
- `review_master/`, `review_lod0/`: engine.vehicle.self_review (VG01-VG22) with phone views.
- `*.features.json`: the declared crisp feature lines the smooth gate allows.

## Game ship (not done: waits on Edgar's OK)

In car-game, slot `04_classic_chevy`:
1. Build LOD0 and low with the commands above; copy to the slot's model and modelLo files.
2. Set `maxTris` to at least 100000 so the game does not decimate it (decimation speckles glass and chrome).
3. Give the vehicle a newer `modelDate` so an older loaded file is set aside on start-up.
4. Part names follow the game rules: only the four wheels contain "wheel" (steering is `interior_steering`); only glass is named glass.
