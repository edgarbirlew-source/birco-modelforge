# '32 Hot Rod v2: one-skin cab (2026-11-25)

Owner correction (Edgar, in-app Request correction): "the top cab of the car looks like a camper shell set on top of the bottom body of the car and it doesn't even seam up well to the rest of the car."

Cause (v1, recon/hotrod/hr_g6.py): the cab (`cab_top`) was a separate box lofted in horizontal slices and set on a flat shelf on top of the body. Its sides were wider than the body's rounded shoulder, so it overhung the body with a dark shadow line, and its back was a near-vertical wall on the deck.

Fix (v2, recon/hotrod/hr_g7.py): the cab is part of the body skin. Each body section keeps the v1 formula below a cut on the shoulder; above it, the v1 shoulder is lifted by a height profile on straight tumblehome walls. In front the lift is the windshield and A-pillars off the cowl; at the back it rolls down into the turtle deck and rear quarters. Roof crown 1.71 m (v1 1.79 m). Glass is picked on the mesh grid and set back 12 mm. Doors run up to the drip line. A slim painted belt bead at the door top, cut at the shut lines.

What changed comes from the model only (procedural geometry). No camera estimate and no photo mask were used; no photo pixels in paint.

Protected geometry: below 1.15 m the body is the v1 surface (median 0.03 mm, 99th percentile 3.1 mm, tessellation only). Engine, chassis, grille, lamps, wheels, cabin, steering, plate: byte-identical vertices.

Gates (engine/fuse/integrity.py, run with no seam list, so every designed contact shows): integ_summary.txt, integ_v1.json, integ_v2.json.
- v1 cab_top <> body_shell: 239 crossings. v2: gone (no cab_top).
- v1 body_shell <> cabin 348 crossings, <> steering 48, cabin <> panel_lines 28: gone in v2.
- New in v2: belt_molding <> body_shell (the bead is meant to sit on the paint) .
- Shared by both (designed contacts, unchanged parts): shut lines on paint, frame/chassis under the body, lamps, plate.
- Orphans: 24 in both, all in lamp_chrome and wheel parts that this change does not touch.

Rollback: v1 file host/public/models/data/ccc_hotrod.glb (sha256 986fd5e6...) is unchanged and listed in archive.json as ccc_hotrod_v1. The game still uses v1.
