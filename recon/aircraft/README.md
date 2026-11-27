# Cross Country Chaos aircraft: finish and detail pass (2026-11-27)

Edgar 2026-11-27: "the aircraft and boats are all pretty decent but might need just one dress over on the finishes and a
little extra detail ... the tr3b is great and I think the helicopter is good ... the fighter jet needs a little more detail".

Same airframes, sizes and default colours as the game today. These blueprints are the car-game blueprints
(`car-game/assets/vehicles/aircraft/param/bp_*.json`) with `"detail": 1` added. The builder is the game's own
`build_air.py`; with the flag off it builds the game's current models unchanged, so nothing in the game moves until
Edgar approves a ship.

    # from a car-game checkout (Blender as a Python module: pip install bpy==5.3.0)
    cd assets/vehicles/aircraft/param
    python3 build_air.py <birco-modelforge>/recon/aircraft/bp_jet.json out/jet.glb

| aircraft (game slot) | what the pass adds |
|---|---|
| Strike Jet (41) and Razor Interceptor (47), the fighters | flap, aileron and leading-edge flap seams; rudder outlines; seat, headrest, coaming and HUD under a see-through canopy; canopy sill rail; intakes with a raked lip, black duct and fan face; nozzles with liner, turbine face, flame-holder ring, flap seams and a rolled lip; spine access panels, speed-brake and belly bay-door outlines; blade antennas; nose probes; gun port; formation lights; red beacons; white fin-tip lights; seeker windows, bands and mid fins on the missiles; wingtip rails with short-range missiles |
| Hammerhead Attack Jet (48) | control seams, rudder outlines, seat under a see-through canopy, fan faces in both engine pods, blade antennas, belly beacon |
| Warbird (45) and Barnstormer (46) | aileron, flap, elevator and rudder seams; seat under the canopy (Warbird); radio mast with aerial wire (Warbird); pitot tube; belly beacon |
| Hornet Drone (40) | status lights under the motors |
| Flying Saucer (49) | ring of glowing portholes |
| all of the above | clear coat on the paint, smoother fuselage (120 stations instead of 52, 18 points per half section instead of 10), smoother canopies, no long sliver triangles (Perceptifx PFX-M01) |

Not touched: TR-3B Black Triangle (39) and Gunship Helicopter (42).

Triangles (game default budget 60,000 per vehicle, so none is grid-merged): jet 20,254; interceptor 18,308; attack 17,226;
warbird 15,894; biplane 15,458; drone 15,684; saucer 9,964.
