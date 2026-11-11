# F-350 v2 evidence (not approved, not released)

| Check | v1 (780afc9) | v2 | Source |
|---|---|---|---|
| Outline overlap, real photo 2024-11 | 92.0% | 91.2% | photo_fit*.json |
| Feature placement, 13 hand-marked points (camera re-solved on them) | median 12.8 cm, max 30 cm | median 7.6 cm, max 30 cm | landmarks_v*.json |
| Panel waviness (median 12 cm patch residual; clean dome 0.14 mm) | 2.1 mm | 0.69 mm | qc_v*.json |
| Unintended part penetrations | 5 (bumper 12 cm into tailgate, mirrors through glass) | 0 | qc_v*.json |
| Acceptance test (tests/recon_loft_test.py) | n/a | 17/17 | loft_test_results.json |

v2's own camera solve reached 89.6% (a worse local optimum); the 91.2% uses v1's solved camera. Both are kept.
Photo points are marked by eye (about 3 px); only one real photo was usable, so width-type corrections are unresolved.
