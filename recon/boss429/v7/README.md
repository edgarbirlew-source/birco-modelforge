# Boss 429 v7: identity pass, feature by feature (2026-11-28)

Edgar on v6: "This looks good but isn't a 69 boss 429". v7 checks each signature feature of the real car against published
descriptions and Edgar's reference photos, fixes what the builder can fix, and lists what still differs.

## Sources
- Wikipedia, "Boss 429":
  - the hood scoop is "fully functional", "the largest factory hood scoop ever installed on a production Mustang", "body color";
  - the only external identification is "Boss 429 decals on the front fenders";
  - it "lacked both the spoiler and window louvers";
  - dual colour-keyed racing mirrors.
- HowStuffWorks, "1969 Ford Mustang Boss 302 & 429": Boss 429s "wore no striping but carried a black spoiler and grille".
  HowStuffWorks, "1969-1970 Ford Mustang":
  - "vee'd" hood and grille;
  - high beams at the grille ends, low beams in the "sugar scoops";
  - "newly peaked front fender lines";
  - a simulated quarter scoop "faired into the hop-up".
- CJ Pony Parts, "The Boss 429 Mustang": "slight chin spoiler"; scoop "painted body color"; decklid spoiler and window louvres
  "available as options".
- MyCarQuest:
  - "chrome 15x7 Magnum 500 wheels";
  - "color keyed dual racing mirrors";
  - "no stripes or other flashy graphics";
  - front spoiler shallower than the Boss 302's.
- Supercars.net spec table:
  - wheelbase 108.0 in, length 187.4 in, width 71.8 in, height 50.4 in;
  - track 59.5 in front and rear;
  - F60x15 tyres.

## Feature table
Compared on `camrender.py` side by sides and the `overlay.py` side outline (photos 2 and 4).

| Feature | Real car (source) | v6 | v7 |
|---|---|---|---|
| Length, wheelbase | 187.4 in, 108 in | 4.754 m, 2.743 m | same (matches) |
| Width | 71.3-71.8 in (sources differ) | 1.81 m sheet metal (71.3 in) | same (matches) |
| Height | 50.4 in Boss (Supercars); 50.5-51.3 in other '69s | 1.296 m (51.0 in), from the photos | same; 0.6 in over the Boss figure |
| Track | 59.5 in (one source only) | 1.49 m (58.7 in), from the photos | kept at the photo fit; listed as unconfirmed |
| Grille | black, vee'd, high beams at its ends | black egg-crate, chrome ring, inner lamps at the ends | same |
| Outer lamps | in the fender "sugar scoops" | in pockets under the brow | same |
| Front fender line | "peaked front fender lines" | round fender tops | **new: a raised ridge along each fender top, from the cowl to the tip** |
| Hood | "vee'd", body-colour functional scoop | flat hood, scoop at published size | **new: soft centre crown**; scoop unchanged |
| Hood pins | none in any source | none | none (the coordinator's list had them; no source supports it) |
| Side body line | runs from the nose back, slightly downward, ends at the door | level crease | **new: starts 5 cm higher at the fender tip and slopes down to the door** |
| Quarter | hop-up with a simulated scoop | hop-up and scoop | same |
| Roof, C-pillar | SportsRoof fastback; no louvres on Boss 429 | narrowed fastback, no louvres | same |
| Tail | three lamps a side on a black panel | three tall lamps a side | same |
| Stripes | none ("wore no striping") | none | none |
| Decals | "Boss 429 decals on the front fenders" | none | **new: BOSS / 429 on both front fenders, behind the wheel (white)** |
| Wheels | chrome Magnum 500, 15x7 | thin five-spoke | **new: broad flat Magnum-style spokes** |
| Tyres | F60-15 | F60-15 size | same |
| Mirrors | dual colour-keyed racing mirrors | driver's side only | **new: both sides** |
| Chin spoiler | black, shallow | black | same |

## Still differs
- No running-horse emblem in the grille. Photos 1 and 5 show one. HowStuffWorks says only "black grille", and no source
  describes the emblem.
- The decal is plain white lettering. The car's lettering is an outlined block face.
- The Magnum 500 is approximated: broad spokes on a dark dish. The real wheel has painted windows and a different hub.
- Height is 0.6 in over the published Boss 429 figure. Track is 0.8 in under the one published figure. Both are kept at the
  values fitted to Edgar's photos.

## Builder changes (`recon/pony_v2/pony_g1.py`)
- `fender_peak`: fender ridge and hood crown. It lifts the top of each section ahead of the cowl.
- `crease_front`: the body line rises towards the nose.
- `cl_angw`: angle weight of the crease-locked resample. 0.06 keeps enough ring points on the flat side below the raised
  line; at 0.30 the left front fender showed a 27-degree fold.
- `decal_text`: fender decals.
- Mirrors on both sides.
- Brow faces are assigned to the nose panel.
- The lamp-pocket feature lines are denser.

v5 still rebuilds byte for byte.

## Checks
- Ripple: PASS (worst 0.34 deg p99, fenders and quarters).
- smooth: 0 edges over 20 deg.
- overlap and orphan: PASS. The decal letters are on the approved small-parts list.
- Triangles: 450k, preview.
