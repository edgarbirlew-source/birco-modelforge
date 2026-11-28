# Supercar v18: clean parts where v17 was still rough

Same car as v17 (body skin from traced cross-sections). v18 replaces the spots Edgar flagged on v16/v17 with
modelled surfaces and parts. Every step moves ALL skin verts of its zone exactly onto one clean surface (no clamps),
blended out at the zone edge.

Order (glTF frame: x side, y up, z length, nose = -z):
1. Side intake: `psside.py` (P-spline side field) + `opening.py` (drawn intake outline, cut, pocket + lip parts).
2. Nose: `ssect.py` (spherical sampling, centre 0,0.45,-1.55) + `nfield.py` (P-spline) + `nose.py` (ruled fascia face,
   fascia and headlamp openings, pockets, lips, lamp units, light strip). The nose step leaves the underside (y < 0.14) alone.
3. Tail: `ssect.py` (centre 0,0.6,1.45) + `nfield.py` + `tail.py` (rear face hangs straight down below y 0.80,
   rear panel pocket, tail lamp units).
4. Engine cover channels: `dsamp.py` + `deck.py` (sampled in a frame that follows the channel, features straightened
   by a piecewise warp, median + Gaussian along the channel, closest-point projection). `cuthook.py` puts the cover
   border on the crest of the channel's outer rise.
5. Deck lip under the wing: `hf.py` + `lip.py` (median removes the scan blocks).
6. Rear and front corners: `sfield.py` + `corner.py` (side field, bottom strip rebuilt from the face above it, flat
   underside, rear wrap fitted one curve per column). Front corners run in a z-mirrored copy
   (`CZ=1.269 CY=0.395 RA=0.435 ZLO=1.62 YT=0.46 EY0=0.13 EY1=0.25 WRAP=9 XO=0.85`, YB 0.115, Z1 1.92).
7. Door top under the mirror: `psamp.py` + `mirror.py` (`PATCH=-0.86,-0.48,11,19.8`, 0.03 m along, 0.75 deg across).
8. Build: v16 pipeline with switches added in `build16.py` / `cut15.py` here: `CUT_HOOK=cuthook.py GLASS_ZMAX=0.66
   VENT_ZMAX=0 DECK_IT=0 EXTRA=extra.py EXTRA_NPZ=<parts npz> BODY_DEC=1.0` (viewer, quantized) or 0.055 (game).
   `parts16.py`: diffuser fins reach the original's rear line.

Outline vs the original game car: side 0.977, front 0.979, top 0.984. Evidence: evidence/supercar_v18.
