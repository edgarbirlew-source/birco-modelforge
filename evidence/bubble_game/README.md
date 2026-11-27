# Bubble Hover Car game files (not shipped)

- `bubble_car.glb`: full file, 13,828 triangles (same file as the library master `ccc_bubble_car`).
- `bubble_car_lo.glb`: phone file, 8,020 triangles (`--q=0.5`).

Build: `python3 recon/bubble/bubble_g1.py out.glb [--q=0.5]`. Ship only after Edgar approves: copy over car-game
`assets/vehicles/bubble_car.glb` (keep the old one in a rollback folder), add `modelLo` and a new `modelDate` on `63_bubble_car`,
run test/glb.js, then tools/merge-pr.sh. The game build is flagged as another studio's style; this one is an original design.
