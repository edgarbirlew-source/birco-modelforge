# Police Interceptor v3: black and white (2026-11-26)

Edgar on v2: "Looks good but needs to look more like a police car and I prefer black and white instead of navy blue."

The sedan base is unchanged (same body skin, glass, lamps, grille, mirrors, wheel positions). Changes are in the police kit:

- Black paint (`paint_body`, recolourable) with a white livery laid 2 mm over the doors and roof (`kit_livery_doors`,
  `kit_livery_roof`, material `paint_livery_white`). The door panels end under the door gap grooves. The colour picker
  (workbench/gt40.html) skips materials named *livery*, so a recolour changes the black and keeps the white.
- POLICE on the rear doors and unit number 17 on the roof (`kit_livery_lettering`, glyph outlines from DejaVu Sans Bold,
  free DejaVu fonts licence); gold seven-point star on a black roundel on the front doors (`kit_livery_star*`).
- Chrome dog-dish wheel covers on the black steel wheels (kit option in `wheel()`).
- Already in v2 and kept: red/blue light bar, push bar, A-pillar spotlight, antenna pucks.
- A trunk whip antenna was tried and left out: at 72 cm it pushes the overall height 21 cm past the game car (size gate).
- Triangle trims to stay under 100k: tyre tread rows 26 -> 14, grille bar points 40 -> 30, mirror glass corners, door panel grid.

Build: `python3 recon/sedan/sedan_g1.py out.glb` (livery = SPEC `livery: 'bw'`, unit number SPEC `unit`).

| Gate | Result |
|---|---|
| Size | wheel centres within 6 mm (the chrome covers shift the wheel box centre), overall within 4.2 cm: PASS |
| Outline vs the game car | side 0.944, front 0.907, top 0.960: PASS |
| Smooth paint skin | 62,744 edges, 0 creases over 20 degrees: PASS |
| Overlap / orphan | PASS (new livery seams and approved small pieces in engine/fuse/integrity_seams_sedan.json) |
| Triangles | 96,593 (gate counts 96,701 incl. quads split): PASS |
| Textures | none: PASS |
| Perceptifx (local) | M01, M02, M04 (worst 1.0% unpainted), M05 ok; M07 AI review runs in CI |

The game still uses v1 until Edgar approves. v2 (navy) is archived as `ccc_police_v2`.
