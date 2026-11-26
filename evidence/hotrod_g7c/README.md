# '32 Hot Rod v4: windshield glass shaded like the side windows (2026-11-26)

Edgar's note on v3: "Windshield is blacked out and not translucent like the side windows."

## Cause

The model bakes soft shading (ambient occlusion) into vertex colours. The windshield pane lies 4 mm over the painted cowl, so the bake saw it as fully shut in and gave it the darkest value (0.38). The side and rear glass are part of the body skin and got about 0.98. The material is the same `glass` material on all of them.

## Fix

In `recon/hotrod/hr_g7.py` (blueprint hr_g7c), after the bake, `windshield_glass` gets the same shade as the side and rear glass (0.98). The rear window already had it; it is unchanged.

## Where the change comes from

The change comes from the model only (one part's vertex colour). Every vertex position and every other part is byte-identical to v3.

Measured in the Workbench (outdoor sky, front 3/4 view): windshield RGB 31,46,62 before, 41,60,79 after; side glass 45,63,80.

## Gates

Overlap and orphan results are the same as v3: 39 pairs (the designed contacts), 23 loose pieces. See integ_summary_v4.txt.

## Rollback

v3 is listed in archive.json.
