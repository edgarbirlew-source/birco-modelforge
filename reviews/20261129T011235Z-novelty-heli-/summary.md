# Release review: Claude, Gemini and OpenAI

2026-11-29T01:14:05.881Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Groovy Van v3 | fix first, 6/10 | no answer (HTTP 404) | no answer (HTTP 429) | incomplete |
| Shaggy Dog Van v3 | fix first, 5/10 | no answer (HTTP 404) | no answer (HTTP 429) | incomplete |
| Hot Dog Car v3 | ready, 8/10 | no answer (HTTP 404) | no answer (HTTP 429) | incomplete |
| Stone Age Roller v3 | ready, 8/10 | no answer (HTTP 404) | no answer (HTTP 429) | incomplete |
| Gunship Helicopter v3 | fix first, 6/10 | no answer (HTTP 404) | no answer (HTTP 429) | incomplete |

### Groovy Van v3 (`ccc_groovy_van`)

Pictures: ccc_groovy_van_v3.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The van is charming and well built, with good proportions, a solid chrome trim set, a clean roof rack, ladder and whitewalls, and it reads clearly as the Groovy Van. In the game, though, the whole rear face renders navy blue instead of the teal/green paint, which looks like a wrong material or paint-slot assignment and must be fixed. While fixing that, clean up the green paint bleed at the A-pillar and even out the front wheel's position in its arch.
- major: Rear face / twin rear doors: In the in-game rear 3/4 shot the whole rear face (doors and upper panel) renders flat navy blue. The studio render shows it teal below and green above like the rest of the body. The rear faces look assigned to the wrong material or paint-shop slot, so the back of the van does not match the body.
- minor: Belt crease at the A-pillar / cab door, both sides: Where the green upper paint meets the teal just behind the front wheel arch and below the mirror, jagged green streaks bleed into the teal and the orange stripe tapers raggedly. This is clearly visible in the in-game front and side shots and looks like texture bleed, not a hard crease.
- minor: Front wheel arch: The front wheel sits noticeably lower in its arch than the rear wheel does in its own. This leaves a large black gap above the front tyre in the side views, so the wheels look inconsistently placed.
- minor: Curb-side cargo door: A horizontal panel line runs from the lower handle across the door and cuts through a flower decal. It reads like a drawer seam and makes the door outline look busy rather than a clean single door.
- minor: Windscreen / see-through cab: In-game, the windscreen and cab side glass read as opaque reflective blue. The seats and dash that are visible in the studio render can barely be seen, so the see-through cab feature is mostly lost.

**Gemini**: no answer (HTTP 404)

**OpenAI**: no answer (HTTP 429)

### Shaggy Dog Van v3 (`ccc_shaggy_dog`)

Pictures: ccc_shaggy_dog_v3.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The van body, wheels, glass, lamps, chrome handles, nose, tongue and tail are all in place and fit well. The fur is the problem: it looks like spiky brown scales, leaves big bare paint patches on the lower body and front, and the ears are flat slabs. Thicken and soften the coat, cover the bare areas, and give the ears a floppy shape before release.
- major: Fur locks (whole body): In game the locks render as flat, hard-edged diamond cards with dark outlines and pointed tips. They look like faceted shards or scales hanging off the van, not soft shag carpet.
- major: Fur coverage, lower sides, wheel arches and front fascia: The coat is patchy and leaves large areas of bare orange paint. The lower door and rocker panels, the area round both wheel arches, the front corners and between the headlamps are all bare, so the van looks half-dressed rather than fully carpeted.
- major: Ears: The ears are flat, rigid brown slabs standing beside the windscreen pillars. They read as open panels or doors, not floppy dog ears, and the ear tufts are just a few sparse spike cards stuck on the flat surface.
- minor: Roof edge fringe: The fur along the roof perimeter sticks out horizontally as a thin, flat thatch overhang that shows clearly against the sky in side and rear views.
- minor: Fur colour: The 'three tan tones' read in game as fairly dark brown, with heavy dark edges against the bright orange paint. The coat looks muddy rather than a clean tan shag.
- minor: Nose: The nostrils are hard to read. The nose still looks like a mostly uniform black blob from the front three-quarter view.
- minor: Rear: The rear doors have only scattered fur, and the bare painted area round the tail lamps and plate looks unfinished.

**Gemini**: no answer (HTTP 404)

**OpenAI**: no answer (HTTP 429)

### Hot Dog Car v3 (`ccc_hot_dog`)

Pictures: ccc_hot_dog_v3.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): ready, 8/10. This is a polished, colourful novelty car. It has smooth surfaces, centred wheels sitting on the ground, and all the listed parts present: mirrors, door handles, turn lamps, tail lamps, plate, exhaust and hitch. The only things worth a quick look are the small dark sliver under the sausage nose and how the mirror arm reads. Neither blocks release.
- minor: Cowl / windshield base between sausage nose and bun: A small dark blue-grey flat piece shows in the gap under the front of the sausage, near the right side. It reads as a sliver of windshield or cowl poking out rather than a finished detail.
- minor: Sausage-to-bun contact: The sausage sits on the bun's top lip with only a soft shadow seam. In the studio rear three-quarter view the contact looks slightly perched rather than nested.
- minor: Side mirror arm: The thin chrome arm runs from the mirror head down to the bun lip at an angle and is barely readable. In side and front views the mirror head looks attached to the sausage flank rather than to the windshield corner.

**Gemini**: no answer (HTTP 404)

**OpenAI**: no answer (HTTP 429)

### Stone Age Roller v3 (`ccc_stone_roller`)

Pictures: ccc_stone_roller_v3.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): ready, 8/10. The v3 canopy now hangs smoothly with clean scallops, and the log chassis, lashings, planks, poles and steering column are all well attached, with no floating parts or gaps. The rollers sit on the ground and are centred under the logs. The remaining issues are cosmetic: the roller outlines are slightly polygonal and the stone reads quite dark in game, so it can ship, but lightening the stone colour would help it read better.
- minor: Front and rear stone rollers: The roller outlines are visibly polygonal, especially in the side render and the in-game side view. Their edges show distinct flat segments rather than a round silhouette.
- minor: Stone bench and seat back (in game): Under in-game lighting the stone reads almost black, with streaky dark texturing. The seat back becomes a flat dark slab and the stone looks muddy compared with the grey in the studio render.
- minor: Rear roller under the bench: The stone housing around the big rear roller merges into the bench as one dark mass. From the rear 3/4 view it is hard to tell the bench from the roller.

**Gemini**: no answer (HTTP 404)

**OpenAI**: no answer (HTTP 429)

### Gunship Helicopter v3 (`ccc_air_heli`)

Pictures: ccc_air_heli_v3.jpg, extra game_copy_4views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The v3 master looks convincing: there are no floating parts, the skids sit on the ground, the colours are right and the cockpit interior shows through the canopy. However, the lighter game copy that will actually fly looks much plainer than described. Its canopy is opaque with no visible cockpit, and the chin gun and cutters are hard to see. Re-export the game copy so it matches v3 apart from the rivet heads, and add the white rotor-blade tips before release.
- major: Game copy canopy: In all four game-copy views the canopy reads as opaque dark glossy segments. No seats, headrests or lit instrument screens show through it, unlike the see-through canopy with visible crew stations in the v3 render. The brief says only rivet heads were removed, so the shipping model visibly loses the
- major: Game copy nose and chin: The chin gun with its cooling shroud and the wire-strike cutters are hard to make out or missing in the game-copy side and perspective views. The nose ends in a small cone and stub, while the v3 render shows a clear forward-pointing gun.
- minor: Main rotor blade tips: The brief asks for white blade tips, but the blades are uniform grey to the ends in both the v3 render and the game copy.
- minor: Game copy paint: The top view shows camouflage patches that do not appear on the v3 master, which is a more uniform olive. The paint should be consistent between the two versions.
- minor: Tail rotor: The tail rotor is very small and thin next to the fin and barely reads from the side or rear in either version. The hub, pitch links and gearbox fairing are not legible.

**Gemini**: no answer (HTTP 404)

**OpenAI**: no answer (HTTP 429)
