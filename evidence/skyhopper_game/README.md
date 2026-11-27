# Sky Hopper game files (not shipped)

- `skyhopper.glb`: full file, 69,016 triangles (same file as the library master `ccc_skyhopper`).
- `skyhopper_lo.glb`: phone file, 35,846 triangles (`--q=0.35`, the lighter game file).

Build: `python3 recon/skyhopper/skyhopper_g2.py out.glb [--q=0.35]`. Fan rotors are `rotor_fan_fl/fr/rl/rr` (the game spins
`rotor_*` about the up axis); wheels are `wheel_front_l/r`, `wheel_rear_l/r`. Ship only after Edgar approves: copy over car-game
`assets/vehicles/skyhopper.glb` (keep the old one in a rollback folder), add `modelLo` and a new `modelDate`, run test/glb.js,
then tools/merge-pr.sh.

Gotchas: the first fan arms ran from the shoulder to the duct inside the body width and were buried; pylons now rise from the
fender top to the duct floor. Headlamps must sit on the flat nose face (y = nose + 4 mm), not behind it. A dark cabin floor
under the glass stops the painted deck reading as a white patch through the canopy.

v2 (2026-11-27): detail pass (skyhopper_g2.py). Panel gaps and vents are ray-cast onto the body (`onbody`); a cast is
rejected if it passes the centre plane, so a miss never draws a seam across the car. Seams are resampled to a fixed step,
otherwise Chaikin smoothing multiplies their triangles. Ship the lighter `skyhopper_lo.glb` as the game file.
