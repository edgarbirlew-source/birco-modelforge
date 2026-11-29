# Release review: Claude, Gemini and OpenAI

2026-11-29T03:08:19.917Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Groovy Van v3.1 | ready, 8/10 | fix first, 7/10 | no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Shaggy Dog Van v3.1 | fix first, 5/10 | fix first, 7/10 | no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Hot Dog Car v3 | ready, 8/10 | ready, 10/10 | no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Stone Age Roller v3 | ready, 8/10 | fix first, 5/10 | no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Gunship Helicopter v3 | ready, 7/10 | ready, 9/10 | no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |

### Groovy Van v3.1 (`ccc_groovy_van`)

Pictures: ccc_groovy_van_v3_1.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): ready, 8/10. The Groovy Van is in good shape: the belt-line crease is clean, the stripe now follows the front corner, and the wheels sit centred and grounded. Doors, handles, lamps, rack, ladder and spare all read well. The only issues are small: a slight ragged stripe end by the mirror and an odd horizontal chrome line across the cargo door, neither of which blocks release.
- minor: Orange belt stripe, curb-side front corner by the mirror: In the in-game front 3/4 view the stripe end at the A-pillar corner still shows a small ragged step with a teal fleck, rather than a perfectly clean wrap. It reads only up close.
- minor: Curb-side cargo door: A thin chrome horizontal line runs across the door at handle height and passes through the large flower. It reads like a stray trim or seam line rather than part of the closed door outline.
- minor: Headlamps (studio render): The headlamps blow out to flat white discs in the front studio view. In game they render properly with a chrome bezel, so this is cosmetic.
- minor: Front wheel arches: The arch interiors are quite deep and dark above the front tyres, which leaves a visible black gap. The wheels are centred and grounded, though.

**Gemini** (gemini-3.8-flash): fix first, 7/10. A vibrant, stylish cartoon van that captures the classic mystery-machine aesthetic well, but requires fixes before release: specifically repositioning the rear-arch flower so its petal doesn't float into the wheel well, cleaning up the front stripe corner transition, and adjusting the front wheel flares.
- major: Right rear wheel arch / flower applique: The small orange flower placed just forward of the rear wheel arch overhangs the arch cutout, leaving its lower petal floating in mid-air over empty space.
- minor: Front wheel arches / fender flares: The front wheel wells feature large, dark fender flares/shrouds that are completely absent from the rear arches; furthermore, the front flare hangs down so low that it encroaches awkwardly over the top of the front tyre and obscures the whitewall.
- minor: Beltline stripe / front corner transition: The orange side stripe terminates abruptly at the front cowl corner with an awkward pointed artifact instead of resolving cleanly or connecting smoothly with the horizontal orange bar on the nose.
- minor: Side cargo door seam / flower applique: The central flower applique on the side is placed directly across the functional door cut line, causing the door seam to awkwardly slice through the 3D flower petals.
- minor: Rear license plate: The rear license plate is an untextured blank white rectangle.

**OpenAI**: no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Shaggy Dog Van v3.1 (`ccc_shaggy_dog`)

Pictures: ccc_shaggy_dog_v3_1.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The dog-van concept reads well: the nose, tongue, headlamp eyes, tail placement, chrome wheels and bumpers all work, and the wheels sit correctly in the arches. However, in the game's lighting the coat looks like sharp, faceted spikes, with lots of bare paint on the front wings, cab doors, lower sills and rear doors, so it does not sell as shag carpet. Soften or round the lock shapes, fill the bare zones, and make the ears hang against the body before release.
- major: Fur coat, overall look: In all three in-game shots the locks render as flat, pointed, hard-edged triangular shards with dark outlines, so the van looks covered in spikes, scales or wood shavings rather than soft shag. The faceting is obvious at normal camera distance.
- major: Fur coverage, front fenders, cab doors and lower body: Despite the denser count, large areas of bare yellow paint still show in game: the whole front wing and cab door below the window, the area around both wheel arches, the lower sills along the full length, and the front corners beside the headlamps. It reads as patchy and unfinished, not carpeted.
- minor: Fur coverage, rear doors: The rear face is mostly bare brown paint, with only a few locks along the edges and under the window.
- minor: Ears: Each ear is a flat, stiff brown slab standing beside the A-pillar, angled out from the body. From the side it looks like an open door panel or mud flap rather than a floppy ear. There is a visible gap between the ear and the body along its length, and only a few locks sit on it.
- minor: Bonnet fur: The locks on the bonnet lie in regular overlapping rows like roof shingles. This contrasts with the hanging locks on the sides and looks mechanical.
- minor: Tail: The tail is now rooted on the rear roof edge as intended, but it is a thin, curved brown strip with a few shards stuck on. It looks sparse next to the body coat.

**Gemini** (gemini-3.8-flash): fix first, 7/10. A fun and instantly recognizable novelty van with good proportions and well-aligned wheels, but the tongue must be shortened so it does not penetrate or scrape the track surface.
- major: Front tongue: The tongue hangs too low, extending below the tire contact line in the rest pose (clearly visible in the orthographic front render). On the track, it risks dragging and clipping through the road surface during movement or suspension compression.
- minor: Floppy ears: The backside of the ears is modeled as an entirely flat, untextured brown slab, looking unfinished compared to the heavy dimensional fur on the rest of the vehicle.
- minor: Curb side fur coverage: There is an awkward, bare diamond-shaped gap in the fur tufts directly above the middle cargo door handle, exposing the plain yellow bodywork.

**OpenAI**: no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Hot Dog Car v3 (`ccc_hot_dog`)

Pictures: ccc_hot_dog_v3.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): ready, 8/10. The Hot Dog Car is clean, colourful and well built. The wheels sit centred in the arches, and the new mirrors and door handles are visible. Bumpers, lamps, plate, exhaust and hitch are all present. The only flaw worth a quick look is the small dark piece clipping out under the sausage nose; the rest are small polish points, so it can go into the game.
- minor: Windshield base / hood under sausage nose: A small dark blue-grey flat slab sticks out from under the front of the sausage onto the bun hood. It is clearest in the in-game front three-quarter view and also shows in the studio render. It looks like the windshield glass or cowl poking through the sausage underside.
- minor: Sausage tied ends: The tied ends read only as tiny red nubs at the nose and tail. They do not look like a twisted or tied sausage end at game distance.
- minor: Tail section: The sausage overhangs the bun at the rear and its underside sits close to the rolled bun lip. Contact looks acceptable, but there is no visible seat or pad, so it reads slightly as perched rather than nestled.

**Gemini** (gemini-3.8-flash): ready, 10/10. Outstanding model that captures the iconic novelty hot dog car design perfectly for an arcade racer. The sausage curvature, bun body, and mustard ribbon have clean, smooth topology with no pinching or faceting. Chrome trim, bumpers, mirrors, door handles, and lighting fixtures are neatly mounted and accurately aligned. The cabin interior is visible through clean glass, and the wheels are properly proportioned, centered in the arches, and grounded.


**OpenAI**: no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Stone Age Roller v3 (`ccc_stone_roller`)

Pictures: ccc_stone_roller_v3.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): ready, 8/10. The v3 canopy hangs smoothly with even scallops. The logs, lashings, end grain, planks, poles and steering all join cleanly, and both rollers sit on the ground. The only issues are cosmetic: slightly faceted rollers, a stretched texture on the rear roller and a dark seat in game lighting. None of these blocks release.
- minor: Stone rollers (especially the big rear roller): The roller rims show visible straight segments in the in-game rear 3/4 and side views. The stylised stone suits this, but the faceting is noticeable up close.
- minor: Rear roller tread texture: In both in-game 3/4 views the dark streaks across the roller face look stretched and smeared diagonally, not like stone grain.
- minor: Stone seat colour in game: In game the seat reads as near-black with a bright white top slab. It looks muddier and less like stone than the grey studio render.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The overall thematic sculpt and materials fit the cartoon arcade style well, but it cannot be released due to severe geometric bugs: a broken white mesh protruding from the front roller, clipping mesh on the side of the seat, and a stray floating polygon over the side log.
- major: front roller: A large, untextured white curved polygon shell is clipping directly through the bottom and front of the front roller, protruding downward into the ground.
- major: seat bench: A flat white rectangular mesh artifact penetrates and protrudes horizontally through the side of the seat cushion.
- minor: side chassis log: A stray black triangular polygon artifact is floating just above the longitudinal log between the rear wheel and middle rope tie.

**OpenAI**: no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Gunship Helicopter v3 (`ccc_air_heli`)

Pictures: ccc_air_heli_v3.jpg, extra game_copy_4views.jpg

**Claude** (claude-opus-5-5): ready, 7/10. The v3 gunship is clean and well-proportioned. There are no floating parts, holes or misaligned skids, the canopy is see-through, and the cockpits, rocket pods, gun and lights are in place. Remaining issues are small: an undersized tail rotor, faint white blade tips, and a dark canopy on the game copy. It can go into the game, with those tweaks noted for a later pass.
- minor: Tail rotor: From every angle the tail rotor at the top of the fin reads as a small hub with stubby blades. It is easy to miss and looks undersized next to the main rotor.
- minor: Main rotor blade tips: The white blade tips are barely visible. The blades read as uniform grey in both renders.
- minor: Canopy (game copy): In the game copy the canopy glass renders as a dark, nearly opaque brown, so the seats and consoles visible in v3 are lost.
- minor: Fine detail (rivets, hinges, louvres, handles): At game viewing distance most of the added v3 detail does not read. Only the trim lines and lights stand out, so the upgrade over v1 is subtle.
- minor: Paint: The olive paint with a clear-coat sheen looks slightly washed out and drab for a colourful arcade game, though it is consistent with the existing colours.

**Gemini** (gemini-3.8-flash): ready, 9/10. The v3 upgrade delivers on all requested detailing: fully modeled tandem cockpit with clear canopies and flight controls, articulated rotor assembly, surface paneling, rocket pods, sensor turret, and chin gun. Geometry and grounding are clean with no major defects.
- minor: main rotor blades: blades appear entirely flat without aerodynamic twist or camber, though this is standard for arcade gameplay assets

**OpenAI**: no answer (HTTP 429 credit_balance_exhausted: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)
