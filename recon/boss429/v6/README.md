# Boss 429 v6: brow over the lamps, rear-quarter hop-up, narrower fastback (2026-11-28)

v5 left three differences from the real 1969 car: no brow over recessed lamps, no rear-quarter hips, and a fastback that read
too broad from the rear three-quarter view. v6 fixes those three and keeps v5's smooth surfaces. v5 still rebuilds byte for
byte from its own spec.

## Research (sources)
- HowStuffWorks, "1969-1970 Ford Mustang" (auto.howstuffworks.com/1969-1970-ford-mustang.htm):
  - The grille was "vee'd and made broader to cradle high-beam headlights at its outboard ends".
  - The low beams are "nestled in the flanking 'sugar scoops'" under "newly peaked front fender lines".
  - The SportsRoof "capped the sideline with a simulated scoop faired into the hop-up" over the rear wheel.
  - Most of the 3.8 in of extra length went into the front overhang.
- CJ Pony Parts, "1968 vs 1969 Mustang": one pair of lamps inside the grille and one pair outside it. The side panels went
  from concave to convex. Width 71.3 in.
- Mustang Specs, "1969 Ford Mustang": length 187.4 in, wheelbase 108 in.
- The sources disagree on width (71.3 / 71.9 in) and height (50.5-51.3 in). v6 keeps v5's size: 1.887 m wide (74.3 in over
  the mirror), 4.754 m long.
- No source gives the brow depth, the hop-up height or the backlight width. Those three are set from the reference photos
  (`camrender.py` side by sides), not from published figures.

## Changes (`make_spec.py`, new options in `recon/pony_v2/pony_g1.py`)
- **`brow`: the face sits back under the hood and fender peaks.**
  - The face is pushed back up to 8 cm in a band around the lamp line: a gaussian over height, 5 cm above the band and
    10 cm below it.
  - The fender sides stay where they are. The push fades out over the last 17 cm towards each side, which makes the walls
    of the lamp pockets.
  - The nose end plate has 24 rows instead of 7, so the pockets are smooth.
  - The chrome grille ring and the recess edge follow the pushed-back face.
  - The outer lamps move 5.5 cm inboard (x 0.645 m), so they sit wholly inside the pocket.
- **`hopup`: the rear-quarter hips.**
  - Between y -0.70 and -1.20 the side crease rises 4.5 cm (C2 smoothstep).
  - Over the same stretch the shoulder fills out: the top tuck goes from 5.5 cm to 1.5 cm.
  - The existing simulated quarter scoop sits on this rise, as on the car.
- **`gh_rear`: the fastback narrows.** The greenhouse inset grows from 13 cm at the B-pillar to 23.5 cm at the tail, so the
  roof and back glass are 21 cm narrower at the back.
- **`crease_c1`:** the crease's lean-in above the line now ends without a slope step. With the higher crease, that step had
  shown up as a reflection line on the quarters (ripple gate 0.59 deg before the fix).

## Checks
- Reflection stripes (`recon/sedan/ripple.py`): PASS on every panel and the glass. Worst is the roof at 0.25 deg p99.
- `gates.py` against v5: size, profile, outline, smooth (0 edges over 20 deg), paint, overlap and orphan all PASS.
  Triangles are 440k, the same as v5: a preview model, not a game model.
- Outline against the 5 development photos: see the library entry. These are fits to development photos, not an independent
  test.

## Build
```
python3 recon/boss429/v6/make_spec.py recon/boss429/v5/spec_boss429_v5.json recon/boss429/v6/spec_boss429_v6.json
python3 recon/pony_v2/pony_g1.py out.glb --car=boss429 --q=1.5 --qbody=2.0 --spec recon/boss429/v6/spec_boss429_v6.json
```
