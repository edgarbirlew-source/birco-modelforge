# Novelty vehicles: reference specs (research before build, 2026-11-28)

Edgar's rule (2026-11-28, research before build): look up the real vehicle and parts before assembling. These four are game
characters, so **size and colours stay the game catalog's** (car-game tools/vehicles/catalog). The references set which
parts exist and where they go. No names, logos or marks are modelled. Looks are REVIEW, not cleared.

## Groovy Van (ccc_groovy_van): sixties cartoon mystery van
| Fact | Value | Source |
|---|---|---|
| Base vehicle | Fictional. Best guess is a 1961-66 Chevy Sportvan; Hagerty says a mid-60s Chevrolet G-body panel van or a Dodge A100 | jalopnik.com/public-service-announcement-the-mystery-machine-is-not-1723185791 ; hagerty.com/media/?p=180294 |
| Front | No visible air intake, round headlights with round indicators below, large windshield | Jalopnik (above) |
| Side | Pronounced beltline | Jalopnik |
| Rear | Small round tail lamps mounted low; a pair of vertical doors that run to the floor | Jalopnik |
| Roof | A twin-bar roof rack is sometimes present | Jalopnik |
| Paint | Medium blue with green accents and orange flowers | Hagerty |
| Size | No published size (the van is fictional). Game catalog size kept: 5.10 x 2.23 x 2.27 m | game file |

Applied in v3: closed door outlines, with the cab door over the front wheel (forward-control van) and the cargo door on the curb side only. Twin rear doors run to the floor, with hinges. The handles and markers were reworked as real lamp assemblies.

## Shaggy Dog Van (ccc_shaggy_dog): shag-carpet dog van
| Fact | Value | Source |
|---|---|---|
| Base vehicle | Ford Econoline E-150 Chateau. The year is 1987 per RM Sotheby's and 1984 per SlashGear; both are listed | rmsothebys.com/auctions/af21/lots/r0467-1987-ford-econoline-mutt-cutts/ ; slashgear.com/1492651/what-kind-of-vehicle-was-dumb-and-dumber-van |
| Coat | Covered in shag carpeting, tan inside and out | RM Sotheby's ; SlashGear |
| Character parts | Floppy ears, legs, nose, whiskers, tongue, a tail that wags while underway | SlashGear ; RM Sotheby's |
| Size | Not given by either source. Game catalog size kept: 5.58 x 2.27 x 2.49 m | game file |

Applied in v3: the door handles show through the coat on escutcheon plates (cab door each side, cargo door on the curb side). The front is the dog's face, so there is no grille to build. The carpet takes no clear coat, which is noted in the recipe's not_applicable.

## Hot Dog Car (ccc_hot_dog): hot dog promo car
| Fact | Value | Source |
|---|---|---|
| Size of the real one | 27 ft (8.2 m) long, 11 ft (3.4 m) tall, just over 14,000 lb | en.wikipedia.org/wiki/Wienermobile ; gearpatrol.com/cars/a106967/... |
| Chassis | GMC W-series (2000, 2004); 2004 used Pontiac Firebird tail lamps; 1995 used Grand Am headlamps and Trans Am tail lamps | Wikipedia |
| Body | Custom fiberglass shell; inside, ketchup-and-mustard carpet, a hot-dog dash and a blue-sky ceiling | Gear Patrol |
| Game size | 6.49 x 2.30 x 2.87 m, kept. The game car is a shorter cartoon of it | game file |

Applied in v3: tall motorhome-style side mirrors on arms, door handles, and 4 cm deep turn lamps. There is no grille, because the nose is the bun.

## Stone Age Roller (ccc_stone_roller): stone-age cart
| Fact | Value | Source |
|---|---|---|
| Layout | Stone rollers front and back, on axles in shaped logs that also form the chassis | silodrome.com/flintstones-flintmobile/ |
| Seat and roof | Stone seat; a wood frame above carries a canvas roof. Early versions have one bench, the 1994 film version has two rows and a longer wheelbase | Silodrome |
| Scale kit | 1:25 kit is 7.5 x 4 x 3.75 in, which works out to about 4.8 x 2.5 x 2.4 m full size. This is an estimate from a kit | reviews.ipmsusa.org/review/flintstones-flintmobile |
| Game size | 3.85 x 2.26 x 2.12 m, kept | game file |

Applied in v3: the hide canopy is smooth and continuous (one sheet per colour band). The cart has no glass, no lamps and no grille, so those gates are marked not applicable in the recipe.

## Checker types added for these (recipes/vehicles/types.json)
- `van`: full-size 60s-80s US van. Its proportion ranges are estimates that also fit the game's chunkier vans. It needs doors, door handles, mirrors and a plate.
- `novelty`: shape cars, where the body is a character shape. Body-proportion ranges are loose, but road-car parts are still required.
- `cart`: open stone-age cart. It needs 2 rollers, a seat, a frame and a canopy.
