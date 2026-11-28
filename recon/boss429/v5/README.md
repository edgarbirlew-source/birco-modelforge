# Boss 429 v5: smooth reflections, and the shape checked against the reference photos (2026-11-28)

Edgar reviewed v4: "Still doesn't match a 69 Boss 429 and ripples in the body and glass".

## Ripples: where they came from
- v4 traced its body curves from the photo build, at 93 points (top line ZT), 149 points (greenhouse HC) and 47 points (plan HW).
  The builder interpolates through every point, so each one bent the skin and the glass laid on it.
  `make_spec.py` refits each curve as a curvature-penalised smoothing spline.
- The side crease point was snapped onto some sections and skipped on others, which left a saw-tooth in the reflections.
  With `crease_lock` the crease is one fixed ring index on every section and is shaded as a crisp line.
- The crease faded out over 12 cm at the nose and tail. Because the lower panel tucks 3.4 cm under the crease, that made a lump
  near each bumper. It now fades over 40 cm on a smoothstep (`crease_fade_len`).
- The fastback eased into the deck with a t^1.5 factor, which kinked at its start. It now uses a smoothstep.
- The windshield (from the side photos) and v4's roof met with a curvature step at the header. They are now one smoothing spline.

## The new gate: reflection stripes (`recon/sedan/ripple.py`)
- Rays are cast every 1 cm along the car: at 69 angles around the section, and at 31 heights on each side for the side glass.
- Each line of hits is one zebra stripe. The shading normal is compared with a local quadratic fitted over +-6 cm.
- Panel edges, declared crisp lines, other parts and grazing hits break the line.
- Gate: every body panel and the glass must have p99 at or under 0.35 deg and 0.3 mm.

Results:

| Part | v5 (p99) | v4 (p99) |
|---|---|---|
| Glass | 0.11 deg, PASS | 1.47 deg, FAIL |
| Quarters | 0.18 deg, PASS | 0.74 deg, FAIL |
| Front fenders | 0.15 deg, PASS | 0.65 deg, FAIL |
| Roof | 0.26 deg, PASS | |

Run it with:

```
python3 recon/sedan/ripple.py model.glb out.json model.features.json
```

## Shape against the reference photos
`camrender.py` renders the model at each photo's solved camera, next to the photo. `overlay.py` draws the side outline over
side photos 1 and 3, in the wheel frame.

Fixes:
- **Windshield foot.** v4 took the foot from the photo build (y 0.80). The side-photo overlay puts the glass foot at about y 0.60 and
  the header at about 0.08. The new windshield follows those points.
- **Plan width.** The photo build is nearly full width to the nose and the tail (half width 0.87-0.89 m at y +1.8 / -2.2). v4
  pinched both ends by 4-10 cm a side.
- **Upper body.** The photo build's fender and door tops roll in by 3-6 cm. The section exponent goes from 14 to 10, with a
  little more top tuck.
- **Quarter window.** It now ends in a point at y -0.97 (`qtr_point`).
- **Back glass.** It stops well above the deck (`bl_bottom_h`), and there is a ducktail lip on the deck lid.
- **Hood scoop.** Same published size, rebuilt as a low flat scoop whose sides roll down into the hood (`scoop_flow`), with a lip
  over a dark mouth. It is moved back so that its lip is 19 cm ahead of the front axle, as in side photo 1 (v4 had 36 cm).
- **Nose.** The grille opening is taller and wider. The inner lamps sit inside it and the outer lamps in the fender tips.
- **Tail.** Tall, narrow lenses near the panel ends, and the rear bumper tucked right under the lamp panel.

Build:

```
python3 recon/boss429/v5/make_spec.py recon/boss429/v4/spec_boss429_v4.json recon/boss429/v5/spec_boss429_v5.json
python3 recon/pony_v2/pony_g1.py out.glb --car=boss429 --q=1.5 --qbody=2.0 --spec recon/boss429/v5/spec_boss429_v5.json
```

## Checks (evidence/boss429_v5)
- **Gates.** Smooth, overlap, orphan and paint PASS. Three seams were added to `integrity_seams_boss429.json`, each with its reason.
- **Profile.** It differs from v4 at the windshield, on purpose.
- **Triangles.** 440k: a preview, not a game model.
- **Outline against Edgar's 5 photos.** These are development photos, not an independent test. Scores are 0.922-0.946,
  against v4's 0.933-0.959. The loss is mostly at the nose and chin, which stand out past the photo in the front
  three-quarter views.

## Still different from the real car
- The nose has no forward brow over deep-set lamps.
- The rear quarters lack the car's hips over the rear wheels.
- From the rear three-quarter view, the fastback reads too broad.
