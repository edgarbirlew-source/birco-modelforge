# Amphibious Racer game files (not shipped)

- `amphibious.glb`: full file, 34,648 triangles (same file as the library master `ccc_amphib`, data/ccc_amphib_v2.glb, v2 detail pass).
- `amphibious_lo.glb`: lighter game file, 17,708 triangles (`--q=0.35`).

Build: `python3 recon/amphib/amphib_g2.py out.glb [--q=0.5]`. Wheel centres match `17_amphibious_racer` axles. `prop_screw` spins
(glb.js prop_*). Ship only after Edgar approves: copy over car-game `assets/vehicles/amphibious.glb` (keep the old one in a
rollback folder), add `modelLo` and a new `modelDate`, run test/glb.js, then tools/merge-pr.sh.

Gotchas: the hull section must never fold (z rises from keel to strake: np.maximum.accumulate) or the bow end face renders
black; Perceptifx PFX-M04 counts a second body colour as unpainted unless its material is `paint_livery_*`; wheel-tunnel
liners need rings across x (a 1.9 m span in one quad fails PFX-M01 stretched).
