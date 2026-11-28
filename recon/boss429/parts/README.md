# Boss 429 one-piece builds split into named parts (2026-11-28)

Edgar: a tap on the one-piece builds picked a jagged half of the car, and lamps, grille and body were one part.
Cause: with one part, `host/public/mf-parts.js` grows an "area" from the tap by colour and surface angle, which runs
across the whole black body. Fix: `engine/parts/split_parts.py` splits each build into named parts after the GPU build
(`tools/app_builds.mjs split`, step "Split into named parts" in app-builds.yml); the Workbench opens the split copy and
taps pick whole parts. The build as made (`model.glb`) is kept and stays selectable as "(one piece, as built)".

| build | parts | spec checks (engine/parts/specs/ford_mustang_boss429_1969.json) |
|---|---|---|
| photo build 20261128T050052Z-ccfa9c (300k) | 30 | length, width, height, wheelbase, both tracks, mirror pass |
| words build 20261128T122046Z-f62626 (400k) | 29 | width +24.5%, height +14.1%, wheelbase +5.1%, tracks +31/+33% FAIL |

Not found: words build windshield and tail lamps (dark on a dark body), photo build tail lamps (none in its texture).
Panel borders (hood/fender/door) are cut by position, not real shut lines.

Files: `boss429_tap_before_after.jpg` (Workbench, before/after taps), `*_parts.jpg` (part colours), `*_report.json`.
