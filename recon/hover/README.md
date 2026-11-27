# Hover Racer (recon/hover/hover_g1.py)

Procedural Blender build of the Cross Country Chaos Hover Racer (car-game slot `05_hover_racer`), the hot rod / monster truck /
ATV way: analytic surfaces, real separate parts, baked ambient occlusion, no textures, no photo pixels, no badges. Original
design, same footprint as the game car (4.4 x 2.3 m). Needs `pip install bpy scipy`.

| use | command | triangles |
|---|---|---|
| library master + game file (`ccc_hover`, game `hover.glb`) | `python3 hover_g1.py out.glb` | 28,316 |
| phone file (game `hover_lo.glb`) | `python3 hover_g1.py out.glb --q=0.5` | 18,928 |
| review renders | `python3 ../atv/render.py out.glb dir [size] [--views=a,b]` | |

`--paint=r,g,b` changes the default colour (game purple 123,44,191). A rebuild is byte-identical.

## Shape

- Hull: lofted cross-sections (`hull_ring`): flat bottom, flared lower side up to a crisp rub-rail crease, tumblehome upper
  side, chamfered deck edge, crowned deck; flat nose face and transom closed with concentric rings (no fan streaks).
  `deck_z(x, y)` is the deck surface used to seat every part.
- Skirt: a closed bag lofted round the smoothed plan outline, section bulging out, a crease every 27 cm (finger segments).
- Ducts: lathed (paint outside, `mech_duct_liner` inside); fans are seven twisted blades + spinner; motor pod on four flat
  stator struts; stainless intake guard; two rudders per duct on a hinge rod; pylons and a spine tie the ducts to the deck.
- Canopy: lofted trapezoid sections with tight top corners, see-through glass (alpha 0.42), sill, windscreen hoop, roll hoop.

## Game contract

Metres, Y up, nose -Z. Spinning parts: `prop_fan_l`, `prop_fan_r` (car-game glb.js spins `prop_*` about the file Z axis =
the fan axis). Empties `mount_gun_front`, `mount_missiles_rear`, `rider_seat`, `rider_hand_l/r`, `thrust_l/r`.
Only `paint_body` takes the paint shop. No node has "wheel" or "window" in its name. No clear coat.

## Gotchas

- Library kind `hovercraft` (Perceptifx treats it as a prop: car rules want four wheels).
- The vehicle self-review (engine/vehicle) has no hovercraft type yet; it was not run.
