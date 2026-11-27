# Hover Racer game files (not shipped)

- `hover.glb`: full file, 28,316 triangles (same file as the library master `ccc_hover`, data/ccc_hover_v1.glb).
- `hover_lo.glb`: phone file, 18,928 triangles (`--q=0.5`).
- `views_full.jpg`, `views_phone.jpg`: renders.

Ship only after Edgar approves: copy over car-game `assets/vehicles/hover.glb` (keep the old one in `assets/vehicles/hover/rollback/`),
set `modelLo: 'vehicles/hover_lo.glb'` and a new `modelDate` on `05_hover_racer` in src/vehicles.js, keep maxTris >= 28,316,
run test/glb.js, then tools/merge-pr.sh.
