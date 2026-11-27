# School bus (recon/bus/bus_g1.py)

Procedural Blender build of the Cross Country Chaos school bus, the hot rod / police / monster truck way: clean analytic
surfaces, real separate parts, baked ambient occlusion, no textures, no photo pixels, no badges. Needs `pip install bpy scipy`
(gates also trimesh rtree networkx). A rebuild is byte-identical.

## Measured from the game bus (car-game school bus = host/public/models/data/ccc_school_bus.glb, AI scan, 2026-11-25)

| | value (Blender frame: +Y nose, +Z up, metres) |
|---|---|
| wheel centres | front (+-1.383, 4.145, 0.641), rear duals (+-1.396, -3.42, 0.639) |
| body box | rear wall -5.08, front (windshield) wall 3.72, half width 1.385, skirt 0.54, roof crown 3.58, hatch top 3.78 |
| nose | hood 2.17 at the cowl to 1.94 at the face (y 4.90), fenders +-1.32, bumper face 5.22 |
| glass | side windows z 2.24-2.96, windshield 2.25-2.98 |

Outline against the scan: side 0.934, front 0.931, top 0.967. The scan is wider and longer in wheelbase than a real bus
(gate VG12 flags w/l 0.31 and wb/l 0.72); the build keeps the game's size and wheel positions on purpose.

## How it is built

- Body box: one ring section (flat slab side, a 9 degree fold at the sill crease z 2.17, the glass band leaning 3 degrees, a
  tight roof edge, crowned roof) lofted along the bus. The ends are rounded by an exact convex inset (`inset_ring`, so corners
  tighter than the 10 cm end radius never fold) and closed by concentric rings (a fan cap smeared shade streaks).
- Openings are real holes: `open_holes` bisects the skin along each window/door/windshield rectangle and deletes the inside, so
  you look into the bus. Wheel wells are a boolean cut; the cut walls stay as the well liner. Do NOT boolean the windows: on a
  closed skin a difference leaves a black box behind every window.
- Overlapping cutters in one boolean (door + front arch) wipe the whole skin: cut in groups that do not overlap.
- Parts laid on the side use `on_side`, which places every vertex at its own height, so tall parts follow the crease.
- Nose: same loft with a front-only rounding; grille, headlamps and turn lamps from `recon/kit/lampkit.py`.
- Long parts (rails, floor, frame, ceiling, exhaust) come in pieces no longer than 1 m (Perceptifx PFX-M01 stretched slivers).
- After the AO bake the shade on the body and nose skins is relaxed (`relax_shade`): the cut end walls had blotchy AO that read
  as wrinkles.

## Builds

| use | command | triangles |
|---|---|---|
| Workbench master v2 (ccc_school_bus_v2.glb, no plow) | `python3 recon/bus/bus_g1.py out.glb --noplow` | 95,910 (under the 100k game budget) |
| Workbench master + game LOD0 v3 (ccc_school_bus_v3.glb, snow plow) | `python3 recon/bus/bus_g1.py out.glb` | 98,320 |
| game Low v3 | `python3 recon/bus/bus_g1.py out.glb --q=0.6` | 68,567 |

## v3 snow plow (2026-11-27, Edgar: "put a snow plow on the front")

`build_plow()`: straight blade 3.04 m wide, cutting edge 0.81 m ahead of the front bumper and 20 cm off the ground, top under
the headlamps. Curved moldboard (one closed sheet, quadratic profile curling forward), bolted steel cutting edge, five back
ribs, two cross rails, end plates, A-frame from push plates on the frame horns, lift tower with a hydraulic ram, orange
blade-end markers. Materials mech_plow_black / mech_plow_steel / mech_marker_orange (mech_ so Perceptifx M04 does not count
them as unpainted body). The plow adds 0.81 m: overall length 11.303 m (recipe spec and the game's L updated so the bus is not
shrunk to the old length). Gates v3: self-review 18/20 (same two notes), Perceptifx pass, outline vs the old bus 0.919/0.895/0.925
(the plow is new).

## Gates (evidence/bus_g1)

- Self-review (engine/vehicle): 18 of 20 pass. Known: VG12 proportions (game size kept), VG06 interior 10% (a look through a
  side window crosses the open cabin above the seats and leaves through the far window).
- recon/sedan/gates.py vs the scan: size, outline, paint, tris PASS. Smooth/overlap/orphan are sedan seam-list checks; there is
  no bus seam list yet (folds it reports are at the window cut edges under the surrounds).
- Perceptifx: M01, M02, M04, M05 pass.
