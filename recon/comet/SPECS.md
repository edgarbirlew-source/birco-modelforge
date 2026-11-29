# Mercury Comet two-door sedan (owner's car; year provisional, 1963 or 1964): spec sheet (comet_g1)

Owner photos: 9 parking-lot photos sent by Edgar 2026-11-28 (front, front 3/4 both sides, side, rear 3/4 both sides, rear,
hood top, deck top). The car is customised: dark navy paint, lowered, polished 10-spoke alloys with low-profile tyres and blue
brake calipers, LED halo headlamp inserts, fuzzy dice, a snake emblem on each front fender, a trunk-mounted sound system.
The photos decide what this particular car has fitted; published figures decide the size (rule R1).

## Which year the photos match (v3 update, 2026-11-29: provisional)

Edgar 2026-11-29: the car looks like a 1964 Comet **two-door**; year and trim not confirmed. His reference sheets (a 1963 S-22 and
a 1964 Caliente, private uploads) are used only to compare the grille and tail panel and to check body geometry; his own
photos decide paint, wheels, trim and stance. Findings: the car's full-width tail band (three round lenses a side in red
housings, chrome grille panels in the middle) and its fine-mesh grille match the 1964 sheet; the 1963 S-22 has a finer
bar grille and separate lamps under its fins. The model is built as a two-door (one long door, one handle a side,
continuous rear quarter). The table below is the original (v1) reading and is superseded where it conflicts.

### v3 rear deck (Edgar 2026-11-29)

Edgar: "This is not supposed to swoop up like a spoiler. It rolls down like the front hood." The fins and fin tips are gone
(the 1964 body has none); the deck is flat and its trailing edge rolls down into the tail band the same way the hood rolls
down at the nose (ZT rear end in comet_g1.py). Before/after at his circled angle: the shared project files hold
comet/comet_deck_before_after.jpg (contains private owner photos, not in the repo).

### v1 reading

Edgar calls it a 1963. The photos agree:

| Feature in the photos | 1963 Comet | 1964 Comet | Source |
|---|---|---|---|
| Four headlamps, side by side, in a full-width grille | yes (four headlamps; the Falcon had two) | grille restyled "similar to the Lincoln Continental"; stacked lamps came in 1965 | Wikipedia "Mercury Comet"; oldride.com 1963 Comet |
| Canted rear fins over the tail lamps | "stubby tail fins" | "gone were the stubby tail fins" | curbsideclassic.com 1964 Comet article |
| Three round tail lamps a side (six) | S-22 had "six bullet-shaped taillights"; lamps protrude from the rear deck panel | new rear | Wikipedia; oldride.com |
| "Comet" script moved to the rear quarter | from 1961 on | | Wikipedia |

So the photos match a **1963 Comet** (four-door sedan, likely Custom trim with S-22-style six tail lamps). This is a reading of
written descriptions; no source gave a front/rear photo comparison, so treat the year as "photos consistent with 1963".

## Size

| Item | Value used | Status | Source |
|---|---|---|---|
| Wheelbase | 114 in (2.896 m) | published | oldride.com chassis table ("Comet" sedan 114 in; wagon 109.5 in); curbsideclassic ("114 inch wheelbase") |
| Overall length | 194.8 in (4.95 m) | published | oldride.com chassis table |
| Width | 70.5 in body (1.79 m) | published 70.4 in (classicdecoder), 1788 mm (carsales), 70.6 in (conceptcarz) | |
| Height | 52.1 in (1.323 m) as built (v2; v1 was 53.7 in) | published stock 54.5 in; this car's figure is a **photo estimate** | carsales 1384 mm and classicdecoder 54.5 in (neither names the four-door); the car is lowered, and the front/rear photo outlines put v1 about 3% too tall, mostly in the greenhouse (Edgar 2026-11-29: "cab too tall") |
| Track | 55.5 in (1.41 m) | **estimate** | not published in the sources read |
| Tyres | 235/45R18 size on 18 in alloys (r 0.335 m) | **photo estimate** | stock was 6.00 x 13 (oldride.com); this car runs aftermarket wheels |
| Headlamps | 4 x 5-3/4 in round sealed beams | common for US quad lamps of the period | Boss 429 spec sheet (same lamp size) |
| Shipping weight | 2,644 lb (Comet 4-dr sedan) | published, not used in the model | oldride.com |

Sources:
- https://en.wikipedia.org/wiki/Mercury_Comet
- https://www.oldride.com/library/1963_mercury_comet.html
- https://uniquecarsandparts.com.au/specifications/mercury/1964_mercury_comet.htm
- https://www.carsales.com.au/research/mercury/comet/1963/custom
- https://classicdecoder.com/research/1963-mercury-comet
- https://curbsideclassic.com/uncategorized/curbside-classic-1964-mercury-comet-to-the-moon-and-back

## Parts (photo authority unless noted)

- Body: four doors, thin B pillar, chrome-framed door glass, near-flat roof, upright rear window, long flat deck between
  canted fins, sharp belt crease.
- Front: quad lamps in chrome cups, full-width fine mesh grille, ribbed chrome fender tips, "Comet" script on the hood lip
  (car's left), rectangular park lamps in the bumper, plain wraparound chrome bumper, plate in the centre.
- Side: three chrome hash marks behind each front arch, chrome spear with a dark insert and C O M E T letters on each rear
  quarter, rocker moulding, door mirrors at the front door corners, antenna on the left front fender, oval fender emblem
  (the owner's snake badge, kept generic).
- Rear: three round red lamps a side in a horizontal band under the fins, ribbed chrome centre panel, "Comet" script on the
  deck (car's right), deck emblem, plate on the bumper, wraparound chrome bumper.
- Wheels: polished 10-spoke (five split pairs) alloys, low-profile tyres, discs and blue calipers.
- Interior: black front and rear bench seats, black dash, steering wheel, fuzzy dice from the windshield header.
- Not modelled: the trunk speaker box, the driver, maker badges other than the Comet script and letters.
