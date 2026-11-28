# Exotics spec sheet (Corvette and Ferrari look-alikes, real concept supercars)

Rule R1: the published size wins. AI images and the app's words-only shape references are used only for shape, never for size.
Look-alikes carry no logos, badges, prancing horses, crossed flags or brand names. Gathered 2026-11-28.

| Car (builder id) | Length | Width | Height | Wheelbase | Track F / R | Tyres F / R | Notes |
|---|---|---|---|---|---|---|---|
| American Mid-Engine GT, C8-style (`c8`) | 4630 | 1934 | 1234 | 2722 | 1648 / 1586 | 245/35R19, 305/30R20 | 2020 Corvette Stingray coupe figures |
| Split-Window Sting Coupe, '63-style (`c2`) | 4453 | 1768 | 1260 | 2489 | 1435 / 1454 | 6.70-15 bias-ply (about 27 in tall) | 1963 Sting Ray coupe |
| Twin-Turbo Berlinetta, F40-style (`f40`) | 4358 | 1970 | 1124 | 2450 | 1595 / 1610 | 245/40ZR17, 335/35ZR17 | sources give 4358 or 4430 mm long; 4358 used (factory brochure figure) |
| Italian V8 Berlinetta, 458-style (`f458`) | 4527 | 1937 | 1213 | 2650 | 1670 / 1610 (estimate) | 235/35ZR20, 295/35ZR20 | track not found in our sources |
| Jaguar C-X75 concept 2010 (`cx75`) | 4647 | 2020 | 1204 | 2725 | 1700 / 1660 (estimate) | 265/30R21, 365/25R22 (estimate from show car) | real concept, kept as a concept car |
| Ford GT90 concept 1995 (`gt90`) | 4470 | 1963 | 1140 | 2946 | 1660 / 1640 (estimate) | 255/40R18, 335/35R19 (estimate) | real concept |
| Lancia Stratos Zero concept 1970 (`stratos0`) | 3581 | 1727 | 846 | 2220 | 1360 / 1360 (estimate) | 185/60R13, 225/55R14 (estimate) | real concept, wedge only 84 cm tall |

All sizes in mm. "Estimate" means no source we could reach gave the figure; it is set to fit the published width and photos.

## Sources
- C8: corvetteactioncenter.com 2020 Corvette preliminary specifications press release; en.wikipedia.org/wiki/Corvette_C8;
  guideautoweb.com 2020 Corvette technical specifications; autopadre.com 2020 Stingray tyre sizes.
- '63 Sting Ray: corvettestory.com 1963 specs; uniquecarsandparts.com.au 1963 Corvette technical specifications;
  en.wikipedia.org/wiki/Corvette_C2; over-drive-magazine.com 1963 Corvette fact sheet.
- F40: en.wikipedia.org/wiki/Ferrari_F40; cars-data.com F40 1988 specs; auto-data.net F40; rossoautomobili.com 1987 F40.
- 458: carsguide.com.au 458 dimensions; parkers.co.uk 458 coupe specs; Ferrari 458 owner's manual (manualslib, p.42).
- C-X75: en.wikipedia.org/wiki/C-X75; jaguarheritage.com 2010 C-X75 concept; carmagazine.co.uk first official pictures;
  autoevolution.com 2010 Paris show press kit; caradvice.com.au design review.
- GT90: en.wikipedia.org/wiki/Ford_GT90; autoblog.com forgotten concept 1995 Ford GT90.
- Stratos Zero: en.wikipedia.org/wiki/Lancia_Stratos_Zero; cardesignnews.com concept car of the week; domusweb.it;
  allcarindex.com Stratos Zero.

## Builder
`python3 recon/exotics/exotic_g1.py out.glb --car=<id> [--paint=r,g,b] [--nolivery] [--spec=fit.json] [--q=0.62 --qbody=0.70]`.
Every lamp, intake, scoop, wing, exhaust and wheel style is data in `cars.py`; kit code in `kit_exotic.py`.
`fitprof.py REF.glb --car=<id> fit.json` fits the profile curves to a shape reference (scaled to the published size first).
Default paint is Gulf blue with an orange centre stripe; `--paint` and `--nolivery` give the colour options.
