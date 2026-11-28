# Hover Racer game files (not shipped)

- `hover.glb`: full file, 46,558 triangles (same file as the library master `ccc_hover`, data/ccc_hover_v2.glb, v2 detail pass).
- `hover_lo.glb`: lighter game file, 24,630 triangles (`--q=0.35`).
- `views_full.jpg`, `views_phone.jpg`: renders.

Ship only after Edgar approves: copy over car-game `assets/vehicles/hover.glb` (keep the old one in `assets/vehicles/hover/rollback/`),
set `modelLo: 'vehicles/hover_lo.glb'` and a new `modelDate` on `05_hover_racer` in src/vehicles.js, keep maxTris >= 46,558
run test/glb.js, then tools/merge-pr.sh.
