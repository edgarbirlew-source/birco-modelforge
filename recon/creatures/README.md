# Creatures (ModelForge creature kit)

Edgar 2026-11-27: build the dinosaurs, then big animals for the other maps (roster in docs/CREATURES_PLAN.md).

- `ckit.py`: smooth signed-distance creature builder: parts with pivots, spline tubes, ellipsoids, round cones, smooth
  subtraction (eye sockets, nostrils); narrow-band marching cubes; split into rig parts; detail + game LOD; hard pieces
  (teeth, claws, horns, eyes, plates, membranes); vertex paint + AO from the shape; GLB writer.
- One script per animal (`trex_g1.py`, `longneck_g1.py`, `triceratops_g1.py`, `stegosaurus_g1.py`, `raptor_g1.py`,
  `pterosaur_g1.py`) writes `host/public/models/data/<id>.glb` (metres) and `<id>_game.glb` (game version).
- `publish.py` renders thumbnails (Cycles, `look.py`) and writes the library entries (category `creatures`).

Game contract: the T-rex and long-neck keep car-game src/dinos.js SPECIES pivots and JOINTS knee/ankle positions, and their
`_game.glb` is in rig units (the game scales by length). Nothing goes into the game until Edgar approves.
