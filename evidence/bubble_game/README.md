# Bubble Hover Car game files (not shipped)

- `bubble_car.glb`: full file, 37,816 triangles (same file as the library master `ccc_bubble_car`, data/ccc_bubble_car_v2.glb, v2 detail pass).
- `bubble_car_lo.glb`: lighter game file, 13,540 triangles (`--q=0.35`).

Build: `python3 recon/bubble/bubble_g2.py out.glb [--q=0.5]`. Ship only after Edgar approves: copy over car-game
`assets/vehicles/bubble_car.glb` (keep the old one in a rollback folder), add `modelLo` and a new `modelDate` on `63_bubble_car`,
run test/glb.js, then tools/merge-pr.sh. The game build is flagged as another studio's style; this one is an original design.
