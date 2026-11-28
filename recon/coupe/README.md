# '70 Muscle Coupe builder (coupe_g1.py)

Clean procedural build of the Cross Country Chaos muscle coupe (library id `ccc_mopar`, recipe `recipes/vehicles/ccc_mopar.json`),
replacing the cleaned AI scan (v1, `host/public/models/data/ccc_mopar.glb`, still the game's file).

    pip install bpy scipy trimesh rtree networkx
    python3 recon/coupe/coupe_g1.py out.glb --q=1.0 --qbody=1.5 --game   # v3: library file = game file (~226k, body 197k)
    python3 recon/coupe/coupe_g1.py out.glb --q=0.6 --qbody=0.75 --game  # game light model for rivals (~95k)
    python3 recon/coupe/coupe_g1.py out.glb                               # v2 library master (~158k, thicker shut lines)

`--game` = fine shut lines (1.5 mm, 0.4 mm off the paint): thicker ones read as white tear lines in the game (Perceptifx PFX-M11).

Measured from the v1 game file (x right, y nose, z up, metres): bumpers at +-2.45 (length 4.90), body half width ~1.00-1.02
(hip kick over the rear wheel), roof 1.36, belt ~0.97, windshield base y 0.77, roof y 0.25 to -0.45, fastback backlight down to
y -1.70, wheel centres (+-0.847, 1.513) and (+-0.848, -1.288), tyre radius 0.35. The scan's wheel centre heights were lopsided
(rear 0.374 left, 0.332 right); the build and the recipe use the left/right means. Default paint is the scan's purple
(texture mean ~(88, 32, 168), paintHue 265).

Same machinery as the monster truck (recon/monster/monster_g1.py): superellipse sections with a sharp body crease, a greenhouse
rising out of the shoulder, square end turn-overs, parts laid on the skin by ray casts, lamp and grille kit from recon/kit/lampkit.py.
Part names follow the car-game rules: nothing but wheels has "wheel" in its name; black surrounds are `trim_surround_black`.
Gates: `MF_FEATURES=out.features.json MF_SEAMS=engine/fuse/integrity_seams_coupe.json python3 recon/sedan/gates.py out.glb
host/public/models/data/ccc_mopar.glb gates.json` and `python -m engine.vehicle.self_review out.glb --lod lod0.glb --recipe recipes/vehicles/ccc_mopar.json --out DIR`.
