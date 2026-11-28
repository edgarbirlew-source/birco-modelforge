# Boss 429 v4: the photo build sets the shape, published specs set the parts (2026-11-28)

Edgar reviewed v3 and said it read as a Maverick: the hand-built frame and the photo build were not being used together.

1. **Line up.** The photo build (app job 20261128T050052Z-ccfa9c, Hunyuan3D from his left and right photos, scaled to
   4.76 m) is turned into the builder's axes (`common.py`). It is then moved so that its wheels sit on the published
   wheelbase: contact patches at y +1.44 / -1.32, shifted by -0.059 m.
2. **Measure.** `dist.py model.glb` gives each skin panel's distance to the photo build in inches, leaving out the wheel
   wells and the underside. v3 was off by 5.5 in median at the cowl and 4.4 in at the tail.
3. **Refit the frame curves.** Warping the skin straight onto the photo build was tried first (`field.py`, `field2.py`). It
   copies the photo build's lumps into the panels, so it was dropped. The builder's spec curves were refitted instead:
   - `fitspec.py --overhang` moves the nose and tail to the photo build's ends, keeping the wheels fixed.
   - `fitspec.py` sets the top line and the roof line.
   - `fittop.py` (three rounds) matches the side top line every 2.5 cm. Greenhouse stations move the roof, windshield and
     fastback (HC); the other stations move the hood and deck line (ZT), measured outside the scoop and smoothed over 15 cm.

   The windshield foot is then run straight down to y 0.80 so that there is no step, and the fastback is tapered to the
   deck. Result: `spec_boss429_v4.json`. Build:
   `python3 recon/pony_v2/pony_g1.py out.glb --car=boss429 --q=1.5 --qbody=2.0 --spec recon/boss429/v4/spec_boss429_v4.json`
4. **Parts from researched specs** (`SPECS.md`, with links): F60-15 tyres, the scoop at its published size, the '69-70
   racing mirror (`mirror_style: racing`), and quad 5-3/4 in headlamps.
5. **Checks.** `sil.py` draws the side, top and front silhouettes against the photo build. `recon/boss429/v3/fit_all.py`
   (FACES=60000, REUSE=1 with v3's cameras for speed) scores the outline per photo. `recon/sedan/gates.py` runs the smooth,
   overlap and orphan checks.

Gotchas:
- The hood rear edge (`hood_y[0]`) must sit ahead of the windshield foot, or the hood shut line runs under the glass and
  the overlap check fails.
- A 1-2 cm drop to 0 at the end of HC makes a crease at the fastback tail, so taper it.
- Cutting the panels leaves 5-face slivers in the grille-recess material; `split_panels` now drops pieces of one material
  under 1 cm².
