# Pony and muscle cars v2 (pony_g1.py)

Clean procedural builds of the Cross Country Chaos pony cars, replacing the MF-PONY2 sculpted models the game uses today
(car-game `assets/vehicles/<car>.glb`). One builder, one spec and parts set per car (`--car=`):

| --car | library id | game slot | game file |
|---|---|---|---|
| fastback70 | ccc_fastback70 | 70_fastback_70 ('70 Fastback, Edgar's favourite) | fastback70.glb |

Forked from the '70 Muscle Coupe builder (recon/coupe/coupe_g1.py): superellipse sections with a sharp body crease, a
greenhouse rising out of the shoulder, square end turn-overs, parts laid on the skin by ray casts, lamps and grille from
recon/kit/lampkit.py. New here: a boolean recess in the nose for a set-back grille (its walls take `mech_grille_recess`),
side marker lamps built with the lamp kit, brake discs and calipers behind the wheels, per-car hood, front, rear, stripes and
accessories (shaker, sport slats). Part names follow the car-game rules: nothing but wheels has "wheel" in its name; black
surrounds are `trim_surround_black`; stripes are `paint_livery_black` (the game paint shop keeps livery colours).

    pip install bpy scipy trimesh rtree networkx
    python3 recon/pony_v2/pony_g1.py out.glb --car=fastback70                          # library master (~175k triangles)
    python3 recon/pony_v2/pony_g1.py out.glb --car=fastback70 --q=0.6 --qbody=0.7      # game LOD0 (~98k, under 100k)

Measured from the game file (x right, y nose, z up, metres), '70 Fastback: body nose +2.40 / tail -2.408, bumpers +2.468 /
-2.418, body half width 0.885-0.912 (hip over the rear wheel), hood 0.84-0.88, deck 0.98-1.01, roof 1.285 at y -0.25,
windshield base y 0.64, backlight foot y -1.91, wheel centres (+-0.75, 1.45) and (+-0.75, -1.29), tyre radius 0.335,
grille opening z 0.53-0.78 x +-0.71, tail lamps z 0.66-0.83 to x +-0.61. Paint = the game car's orange (0xee8212).

Gates (same as the coupe):

    MF_FEATURES=out.features.json MF_SEAMS=engine/fuse/integrity_seams_pony.json python3 recon/sedan/gates.py out.glb GAME.glb gates.json
    python -m engine.vehicle.self_review out.glb --lod lod0.glb --recipe recipes/vehicles/ccc_fastback70.json --out DIR
    python3 recon/pony_v2/outline.py out.glb GAME.glb outline.png       # quick silhouette overlay
    python3 recon/pony_v2/compare.py GAME.glb out.glb sheet.jpg          # game car and new build side by side (Cycles)
