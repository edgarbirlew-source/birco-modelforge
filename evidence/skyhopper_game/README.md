# Sky Hopper game files (not shipped)

- `skyhopper.glb`: full file, 34,496 triangles (same file as the library master `ccc_skyhopper`).
- `skyhopper_lo.glb`: phone file, 21,300 triangles (`--q=0.5`).

Build: `python3 recon/skyhopper/skyhopper_g1.py out.glb [--q=0.5]`. Fan rotors are `rotor_fan_fl/fr/rl/rr` (the game spins
`rotor_*` about the up axis); wheels are `wheel_front_l/r`, `wheel_rear_l/r`. Ship only after Edgar approves: copy over car-game
`assets/vehicles/skyhopper.glb` (keep the old one in a rollback folder), add `modelLo` and a new `modelDate`, run test/glb.js,
then tools/merge-pr.sh.

Gotchas: the first fan arms ran from the shoulder to the duct inside the body width and were buried; pylons now rise from the
fender top to the duct floor. Headlamps must sit on the flat nose face (y = nose + 4 mm), not behind it. A dark cabin floor
under the glass stops the painted deck reading as a white patch through the canopy.
