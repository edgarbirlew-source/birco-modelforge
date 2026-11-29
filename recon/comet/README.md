# 1963 Mercury Comet four-door (comet_g1)

Edgar's parking-lot Comet: dark navy custom sedan, lowered, 10-spoke alloys, blue calipers, LED halo headlamps, fuzzy dice.
Spec sheet with sources: `SPECS.md` (photos match a 1963; wheelbase and length published; width, height and track estimated).

Build (procedural Blender, pip bpy; analytic one-skin body plus kit parts, AO baked to vertex colour, no textures):

    python3 recon/comet/comet_g1.py out.glb                      # master, about 200k tris (Workbench)
    python3 recon/comet/comet_g1.py out.glb --q=0.33 --qbody=0.6  # game copy, under 100k tris
    python3 recon/comet/comet_g1.py out.glb --spec p.json         # override SPEC values (paint colour etc.)

Gates:

    MF_FEATURES=out.features.json MF_SEAMS=engine/fuse/integrity_seams_comet.json \
      python3 recon/sedan/gates.py out.glb out.glb gates.json     # smooth, overlap, orphan, tris, paint (no reference car)
    MF_SEG_WEIGHTS=yolov8x-seg.pt python3 recon/comet/photo_gates.py out.glb photos_dir out_dir
                                                                  # outline overlap per photo, pass 0.90, worst first

The photo outline scores are against the photos the model was built from (development photos, not an independent test).
The owner's photos and video are private and not in the repo. Look sheets: `look.py in.glb out.jpg`.
Not modelled: trunk speaker box, driver, maker badges other than the Comet script and letters.
