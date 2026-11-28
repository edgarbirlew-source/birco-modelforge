# Endurance Racer v1 (clean build) evidence, 2026-11-28

- Builder: `recon/sports/sports_g1.py` (sports base, GT40 endurance spec), recipe `recipes/vehicles/ccc_endurance.json`.
- `endurance_game_vs_v1.jpg`: the game's Endurance Racer (GT40 G6 placeholder) against v1, same renderer.
- `self_review/`: vehicle self-review, READY on the Workbench master and the game LOD (`--q=0.40 --qbody=0.55`, about 89k triangles).
- Changes to the endurance spec in this pass: door glass only with a black pillar and body-colour sail panel behind (was a long
  hatchback-style side window), higher front fender crowns, magnesium-grey wheel centres (were orange), nose and exhaust tips
  set so the overall length is the 164.5 in spec, deeper tail grille slats, door shut lines run to the window surround,
  slivers left by the pocket cut dropped.
- recon/sedan/gates.py: outline 0.93 / 0.92 / 0.96 against the game file. Size and profile differ from the game file on purpose
  (rule R1: the game file is 4.31 m long, spec is 4.18 m). Overlap/orphan in gates.py use the pony seam list, which does not
  cover this builder's decals; the self-review (VG04 attached, VG16 laid on) is the gate used for the sports builder (as Supercar v9).

Not shipped to car-game: the game keeps its current car until Edgar approves.
