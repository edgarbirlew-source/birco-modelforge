# Tri-Raider game files (not shipped)

- `triraider.glb`: full file, 43,368 triangles (same file as the library master `ccc_triraider`, data/ccc_triraider_v2.glb, v2 detail pass).
- `triraider_lo.glb`: lighter game file, 25,082 triangles (`--q=0.35`).

Build: `python3 recon/triraider/triraider_g2.py out.glb [--q=0.5]`. Fan rotors: see below (the game spins
`rotor_*` about the up axis); wheels are `wheel_front_l/r`, `wheel_rear_l/r`. Ship only after Edgar approves: copy over car-game
`assets/vehicles/triraider.glb` (keep the old one in a rollback folder), add `modelLo` and a new `modelDate`, run test/glb.js,
then tools/merge-pr.sh.
Rotor nodes are `rotor_lift_front`, `rotor_lift_rear` (spun about the up axis) and `prop_rear` (spun about the length axis,
the file Z). The game car's `fly: true, air: 'heli'` handling is unchanged by the model.
