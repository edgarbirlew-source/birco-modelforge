# Supercar v17: body skin rebuilt from traced cross-sections

Edgar 2026-11-28 on v16: "Needs to be cleaner. Sharper. Too many rippled areas or rough edges."

1. `sect.py`: trace the v16 shell (s16h) as 457 cross-sections, 1 cm apart, each sampled every 1 degree
   around (0, 0.55) as r(theta, z) on the right half (outer envelope).
2. `field.py 12 1.0 f12s.npz`: find the body's own lines (structure tensor of the section curvature), smooth r only
   ALONG those lines (local quadratic fit over a 12 cm Gaussian, so curvature is kept), sharpen across creases.
   Arches, the nose (z < -2.0) and tail (z > 1.95) and the underside are left out.
3. `proj19.py f12s.npz q16.npz`: put every painted/glass skin vertex exactly on the smooth section surface (bicubic),
   with fades at region edges, around vents/lamps/trim (class borders) and at the arch lips; mirror seam on the roof
   kept smooth (zero slope across x = 0).
4. Build as v16: `MFGEOM=recon/sedan BODY_DEC=1.0 python3 ../v16/build16.py q16.npz v17.glb` (viewer, quantized),
   `BODY_DEC=0.055` for the game copy.

Outline vs the original game car: side 98.2%, front 98.0%, top 99.1% (same as v16).
Not yet done: nose, tail panel, lamp, grille and vent edges (tried the same method there; it made them worse).
