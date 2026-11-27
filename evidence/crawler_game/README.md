# Mud Crawler game files (not shipped)

- `crawler.glb`: full file, 29,416 triangles (same file as the library master `ccc_crawler`).
- `crawler_lo.glb`: phone file, 18,508 triangles (`--q=0.5`).

Build: `python3 recon/crawler/crawler_g1.py out.glb [--q=0.5]`. Wheel centres match `34_mud_crawler` axles. Ship only after
Edgar approves: copy over car-game `assets/vehicles/crawler.glb` (keep the old one in a rollback folder), add `modelLo` and a
new `modelDate`, run test/glb.js, then tools/merge-pr.sh.
