# Exotics: Corvette and Ferrari look-alikes, real concept supercars (CCC)

Seven cars from one builder: `c8` (mid-engine C8-style), `c2` ('63 split-window style), `f40`, `f458`, `cx75` (Jaguar C-X75),
`gt90` (Ford GT90), `stratos0` (Lancia Stratos Zero). Look-alikes carry no logos or badges. Sizes and sources: SPECS.md.

- Build: `python3 exotic_g1.py out.glb --car=c8` (about 35 s). Game copy: add `--q=0.62 --qbody=0.70`, or the car's
  `game_lod` in cars.py (F40 0.55/0.64, C-X75 0.62/0.73) to stay under 100k triangles with the smooth gate passing.
- Colours: `--paint=r,g,b` and `--nolivery`. Gulf blue with an orange stripe is the default. Keep AO on: `--noao` renders grey.
- Gates: `MF_SEAMS=engine/fuse/integrity_seams_exotic.json MF_FEATURES=out.features.json python3 recon/sedan/gates.py out.glb out.glb g.json`.
  The build declares its crisp lines (Kamm tail lip, cowl, greenhouse foot and buttress edge, nose outline) in out.features.json.
- Profile fit (v2): `python3 fitprof.py REF.glb --car=c8 fit.json [--flip] [--plot=sheet.png]`, then build with `--spec=fit.json`.
  The reference only gives shape; it is scaled to the published size first (R1).

## Real cars from Edgar's photos
- `gt3rs`: Porsche 911 GT3 RS (992). Shape traced from Edgar's photo sheets (recon/gt3rs/), sizes and sources in
  recon/gt3rs/SPECS.md. Its own kit pieces: `head_ovals` (911 upright oval headlamps with four-point lights), wing
  `kind='swan'` (swan-neck uprights + upper flap), `fb_sig` (fender crown width; 911 fenders stand above the front lid).
