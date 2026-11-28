# Mud Crawler game files (not shipped)

- `crawler.glb`: full file, 41,252 triangles (same file as the library master `ccc_crawler`, data/ccc_crawler_v2.glb, v2 detail pass).
- `crawler_lo.glb`: lighter game file, 27,504 triangles (`--q=0.35`).

Build: `python3 recon/crawler/crawler_g2.py out.glb [--q=0.5]`. Wheel centres match `34_mud_crawler` axles. Ship only after
Edgar approves: copy over car-game `assets/vehicles/crawler.glb` (keep the old one in a rollback folder), add `modelLo` and a
new `modelDate`, run test/glb.js, then tools/merge-pr.sh.
