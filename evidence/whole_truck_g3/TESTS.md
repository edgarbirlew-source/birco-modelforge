# G3 test results (2026-11-03)

`tests/whole_truck_test.py --g3 --regression`: **15 pass, 1 fail, 3 reported.** Full log: `whole_truck_test_log.txt`,
machine-readable: `whole_truck_test_results.json`. No threshold was changed.

| Test | Result | Measured |
|---|---|---|
| T1 synthetic recovery, two-view median <= 2 cm | **FAIL** | 4.39 cm median, 13.0 cm max (one-view 10.35 cm); 100% within 2.5 sigma |
| T1 one-view points carry larger stated uncertainty | PASS | 25.5 vs 7.9 cm |
| T1 characterisation (reported, not a pass) | REPORTED | zero noise 0.82 cm; 20 seeds p10/median/p90 3.30/4.89/7.67 cm; 0 of 20 meet 2 cm; 3.43 cm after removing shift and size |
| T2 real-photo hold-outs inside predicted 90% region | PASS | 81/81 informative (100%), 3 uninformative; median miss 1.8 cm; worst bed_rail_front_top in B, 26 cm, inside its 90% region |
| T3 shared interface curves <= 2 mm | PASS | 45 interfaces, max 0.94 mm |
| T3 touching panels share a named curve | PASS | 63 touching pairs, 45 named, the rest corner-only contacts (listed) |
| T3 no penetration > 4 mm | PASS | none |
| T4 hood edit validation (5 checks) | PASS | +1.5 mm accepted; +5 cm refused naming hood/fender_R and hood/cowl; neighbours unmoved |
| T5 two-view reprojection <= 1.5 cm median per photo | PASS | A 0.71 cm, B 0.53 cm |
| T5 one-view marks reported separately | REPORTED | they fit themselves; zero is not evidence |
| T6 COLMAP CPU control | PASS | synthetic only, not real-truck validation: 30/30, 0.27 px |
| T7 configuration checklist | PASS (owner review pending) | every item present, traced or marked inferred/unknown |
| T7 configurations kept apart | PASS | shell only in 2024; chrome 2024 / black 2026 rims; tyre radius front 40.5/41.6 cm, rear 41.5/44.4 cm |
| T8 no new regression | PASS | every earlier suite passes or fails exactly as on origin/main |
| T8 pre-existing failures on main | REPORTED | `recon_loft_test.py` 15/17 (V1 defects), `photo_room.test.mjs` 61/62 (cluttered stress room); both identical on main |

T8 suites: hull 14/14, workflow 8/9 + 1 known defect, inference mock 13/13, hood bench 8/8, studio 16/16, arch room 37/37,
ppm design 45/45, loft 15/17 (pre-existing), photo room 61/62 (pre-existing).

G1 path still works unchanged (`whole_truck_test.py` without `--g3`): 13 pass, 1 fail (T1 2.73 cm, as in PR #8),
2 reported; T8 not run in that check.

Workbench browser check (`tests/workbench_check.js`): 24/25 pass, 1 known defect (in-browser carve of vehicle sheets
does not split wheels; unchanged), 0 failed. Includes owner-review steps for G3 on photos A and B and G2 on photo A.
