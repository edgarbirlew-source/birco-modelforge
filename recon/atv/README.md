# Sport side-by-side and the first quad (recon/atv)

The current vehicle is the Baja / military side-by-side v4 (`sxs_g3.py`, Edgar: "bigger girthier off-road Baja look"); before it, the race side-by-side v3 (`sxs_g2.py`, "sportier and bigger"), and the side-by-side v2 (`sxs_g1.py`), the buggy from the game logo; Edgar rejected the first quad on 2026-11-27
("It's supposed to be a SXS atv like the logo"). `sxs_g1.py` reuses the quad's helpers (tubes, prisms, crisp-profile shells,
coil-overs, knobby wheel). Both builds are byte-identical on rebuild.

Procedural Blender build of the Cross Country Chaos sport ATV (four-wheeler quad), the hot rod / monster truck way: clean
analytic panels, real separate parts, baked ambient occlusion, no textures, no photo pixels, no badges. Original design from
Edgar's brief (2026-11-27); generic sport-quad proportions, no reference vehicle. Needs `pip install bpy scipy`.

| use | command | triangles |
|---|---|---|
| Baja side-by-side v4 full file (library `ccc_atv`, game `sxs.glb`) | `python3 sxs_g3.py out.glb` | 29,986 |
| Baja side-by-side v4 phone file (game `sxs_lo.glb`) | `python3 sxs_g3.py out.glb --q=0.5` | 23,404 |
| race side-by-side v3 (archived `ccc_atv_v3`) | `python3 sxs_g2.py out.glb` | 27,108 |
| side-by-side v2 (archived `ccc_atv_v2`) | `python3 sxs_g1.py out.glb` | 29,968 |
| quad v1 full file (archived `ccc_atv_v1`, `atv.glb`) | `python3 atv_g1.py out.glb` | 29,584 |
| quad v1 phone file (`atv_lo.glb`) | `python3 atv_g1.py out.glb --q=0.5` | 18,212 |
| review renders | `python3 render.py out.glb dir [size] [--views=a,b] [--target=x,y,z,dist]` | |

`--q` samples the same surfaces less densely (wheels, tubes, springs, body grid) and drops small detail on the phone file
(tyre shoulder blocks, beadlock bolts, lug nuts, second LED cell, two rack slats). `--paint=r,g,b` changes the default colour.
A rebuild is byte-identical.

## Shape

- Body panels are height fields over (u, y) with a fixed cross profile (`cross_z`): crowned hood, a raised crisp ridge line
  (XR = 0.205 m), the wing shelf, and a turned-down lip; extra samples hug every break so the lines stay crisp. Wings follow
  `ZF_F` / `ZF_R` in side view (kicked up at the nose and tail), plan width `W_F` / `W_R` (flared over the wheels, pointed
  nose). The nose and tail end in flat raked faces carrying the LED headlamps and the tail lamp (lampkit).
- Suspension: double A-arms at all four corners, coil-overs from the lower arm through the upper arm to the frame (rear ones
  lean forward so the exhaust can run behind them).
- Exhaust on the right: header along the right side under the side panel, up past the rear shock, silencer under the right
  rear fender, tip out the back.

## Game contract

Metres, Y up, nose -Z. Nodes: `wheel_front_l/r`, `wheel_rear_l/r` (each at its axle centre, spin about x); `body` (panels,
seat, bars, lamps), `chassis` (frame, racks, suspension, engine, exhaust); empties `mount_gun_front`, `mount_missiles_rear`,
`rider_seat`, `rider_hand_l/r`, `rider_foot_l/r`. Only `paint_body` takes the paint shop. No node other than the wheels has
"wheel" in its name; the only glass is the gauge cover. No clear coat (the game does not load KHR_materials_clearcoat).

## Gotchas

- Perceptifx PFX-M01 counts long thin triangles: tubes split straight runs under 0.3 m (`tube`, `frame`).
- PFX-M02 needs a glass material on every vehicle: the quad's glass is the handlebar gauge cover.
- PFX-M04 counts any non-paint material that is not mech_/rubber/lamp/... as unpainted body: seat materials are `mech_seat_*`.
