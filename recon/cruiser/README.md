# Fifties Cruiser (cruiser_g1)

Procedural Blender build of the Cross Country Chaos Fifties Cruiser (library `ccc_chevy`, game slot `04_classic_chevy`).
It replaces the AI-scan car (v1, `ccc_chevy.glb`) with a clean model of the same identity: two-door pillarless hardtop,
no tail fins, turquoise paint, hooded round headlamps, egg-crate grille with a chrome boss, rear fender skirts,
whitewalls, chrome side spear and a dark rear-quarter flash. v3 (after Edgar rejected v2's long fastback cabin) takes the
roof, windshield, rear window, hood and trunk heights from the v1 file at every 5 cm (`HC`/`ZT` in the SPEC).

Size and stance come from the v1 game file: wheel centres (±0.749, 1.659 / -1.275, 0.368), tyre radius 0.355,
length 5.0 m, width 2.06 m, roof 1.69 m.

## Build

    python3 recon/cruiser/cruiser_g1.py out.glb --q=1.8 --qbody=2.5 --qring=2       # library master v4 (~386k tris; PFX-M01 caps masters at 400k)
    python3 recon/cruiser/cruiser_g1.py out.glb                                   # v3 density (~166k tris)
    python3 recon/cruiser/cruiser_g1.py out.glb --q=0.45 --qbody=0.5 --qring=1    # game file LOD0 (<100k)
    python3 recon/cruiser/cruiser_g1.py out.glb --q=0.4 --qbody=0.5 --qring=1     # low file
    python3 recon/cruiser/look.py in.glb sheet.jpg --views=front34,side,rear34    # Cycles contact sheet

Flags: `--q` part detail, `--qbody` body skin stations, `--qring` section ring points, `--noao` skip the AO bake.
The build is deterministic (same code, same bytes). Below `--qbody=0.5` or `--qring=1` the front arch lip creases over 20 degrees; below `--q=0.4` the mirrors lose their seat (VG10).
The shell's sliver clean-up thresholds scale with 1/sqrt(qbody*qring), and the AO bake is smoothed twice (dense-build streak fix).
After export the build re-reads its own GLB, welds it the way the orphan gate does, and stitches back or removes any loose sliver.

## Gates

    MF_SEAMS=engine/fuse/integrity_seams_cruiser.json MF_FEATURES=out.features.json \
      python3 recon/sedan/gates.py out.glb host/public/models/data/ccc_chevy.glb gates.json
    python3 -m engine.vehicle.self_review out.glb --recipe recipes/vehicles/ccc_chevy.json --out DIR

Results are in `evidence/cruiser_g1`.
