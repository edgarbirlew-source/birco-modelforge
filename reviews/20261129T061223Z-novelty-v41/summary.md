# Release review: Claude, Gemini and OpenAI

2026-11-29T06:13:56.936Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Groovy Van v4.1 | fix first, 6/10 | fix first, 5/10 | ready, 9/10 | fix first |
| Shaggy Dog Van v4.1 | fix first, 5/10 | fix first, 5/10 | ready, 9/10 | fix first |
| Hot Dog Car v4.1 | fix first, 6/10 | ready, 9/10 | ready, 9/10 | fix first |
| Stone Age Roller v4.1 | ready, 7/10 | fix first, 5/10 | ready, 9/10 | fix first |

### Groovy Van v4.1 (`ccc_groovy_van`)

Pictures: ccc_groovy_van_v4_1.jpg, ccc_groovy_van_v4_1_vs_sheet.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The van is clean, well-proportioned and instantly recognisable, with good wheels, chrome, rack, ladder and lamps, and no floating or broken geometry. The main issue is the blue wave strip: it is a raised, floating band with lime beneath it and the door seam running through it, so it still reads as a stuck-on piece rather than waves rising from the sills. Rework it as flush paint or a sill-hugging shape and even out the washed-out nose colour, and it will be ready.
- major: Blue wave strip (both sides): The waves are a thick, glossy, raised extrusion sitting mid-panel on the rub strip, with a band of lime visible below them. They do not rise from the sill as the sheet and the v4 brief require. In the in-game side view the strip looks like a stuck-on block, with lumpy highlights along its peaks. Thi
- minor: Blue wave strip vs cargo door: The cargo door outline and its seam line run straight through the wave strip, so the raised wave crosses an opening door. This underlines that it is a separate piece rather than paint.
- minor: Lower body ahead of and behind the arches: Removing the end wave pieces leaves the nose sill and rear quarter as plain lime. The sheet's continuous blue lower edge is lost, so the van reads less like the reference at a distance.
- minor: Nose / front fascia: In the studio renders the nose shades to a pale, washed-out yellow, clearly different from the lime sides. The nose flower turns a gold-yellow that barely shows against it. In game it is orange and saturated, so check the material and colour consistency of the front panel.
- minor: Flowers: The flowers are fewer and smaller than on the sheet, with one very small flower near the rear on each side. They read a bit sparse against the sheet's big flowers.

**Gemini** (gemini-3.8-flash): fix first, 5/10. While the colours and overall groovy theme are immediately recognizable, the model suffers from strange mesh choices: massive black spats blocking the front wheels, chunky 3D puffy wave geometry intersected by the rub strip, and an awkward stepped snout with pinched shading on the front nose.
- major: front wheel arches: The front wheel arches are fitted with massive solid black fender spats/covers that hide the upper half of the front wheels, creating an awkward asymmetry with the open rear arches and deviating drastically from the reference van design.
- major: side wave mouldings: The blue waves are modelled as puffy, bulging 3D volumes rather than painted graphics, and the horizontal black rub strip awkwardly clips straight through the middle of the wave peaks.
- minor: front fascia and hood: The front end extends out into an elongated, stepped snout with sharp pinched triangular creases running down from the A-pillar base, rather than a proper flat cab-over van front.
- minor: flower decorations: The orange flowers are thick 3D floating badges glued over functional panel shut lines (notably across the cargo door seam) instead of being mapped textures.

**OpenAI** (gpt-4.1): ready, 9/10. This version fixes the previous issues: the blue wave pieces ahead of the front wheel and behind the rear wheel are gone, and the waves now run cleanly between the arches. The colour split, flower placement, and overall proportions match the reference well. No floating, poking, or missing parts are visible, and the wheels are well positioned. This is a polished, game-ready novelty van.


### Shaggy Dog Van v4.1 (`ccc_shaggy_dog`)

Pictures: ccc_shaggy_dog_v4_1.jpg, ccc_shaggy_dog_v4_1_vs_sheet.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The van reads as the shaggy dog van and the wheels, glass and lamps are fine, but the ears still look like flat plaques and the rear and lower cab are visibly bald in game. The fur renders as orange spiky scales under game lighting rather than soft tan shag. Fix the rear and sill coverage, the ear shape and placement, and the in-game fur look before release.
- major: Ears: Despite the v4.1 change, both ears still read as flat oval plaques or surfboards stuck mid-side behind the cab doors, with fur tufts on the face. They do not droop from the roof edge the way the sheet's floppy ears do, and from the front view they are almost invisible.
- major: Rear panel / rear doors: In game, the area between the tail lights and around the rear window is mostly bare brown paint with fur only round the edges. The sheet shows the rear fully furred.
- major: Fur coverage – cab, sills, arch lips: In the in-game shots, large patches of smooth bare paint still show below the cab door window, along the sills, round the wheel arches and on the windshield frame, so the bald cab and sills from v4 are not fully fixed.
- major: Fur rendering in game: In game the locks render as hard-edged spiky shards with dark outlines and still look strongly orange rather than a muted tan. The renders read as soft carpet, but the in-game result looks like scales or feathers.
- minor: Tail: In the renders the tail is a thin curved horn or spike. In game it is a lumpy dark-brown shape that does not match the coat colour. The sheet's tail is a fluffy, matching tan.
- minor: Nose / mouth / tongue: The nose is a small glossy blob compared with the sheet's large nose, with no muzzle dots. The tongue is a flat red strip hanging from the bumper below the plate rather than coming out of a mouth.
- minor: Coat tone: The tail and the rear fur render noticeably darker brown than the side and front coat in game, so the coat is not one even tan as intended.

**Gemini** (gemini-3.8-flash): fix first, 5/10. While v4.1 improves overall coverage, the model needs rework before release. The ears resemble rigid oval boards with bald borders rather than floppy fur ears, the headlights are blank untextured discs, and individual geometry fur clumps react terribly with the engine's cel outline shader, reading like spiky pinecone scales instead of shaggy fur.
- major: ears: The ears look like rigid oval surfboards or foam pads slapped flat against the body panels rather than hanging soft dog ears. They have a thick, completely bald smooth rim with geometry fur clumps only stuck in the middle, looking unfinished and stiff.
- major: fur mesh / cel-shading interaction: Because the fur is modeled as thousands of individual protruding polygonal cones/clumps, the game's black cel-shading outline shader outlines every single lock. In-game, this makes the coat read as a hard pinecone, hedgehog quill armor, or dragon scales rather than soft shag carpeting.
- minor: headlights: The headlights are flat, untextured white/grey discs lacking lens refraction, fluting lines, or internal bulb housing details.
- minor: front muzzle / nose: The black nose is an undersized hemisphere stuck onto a flat wall of fur rather than forming a dimensional canine muzzle, weakening the iconic dog-face profile.
- minor: tail: The tail is rigid and facet-heavy, resembling a curved horn or chunk of crust rather than a wagging or bushy dog tail.

**OpenAI** (gpt-4.1): ready, 9/10. This version fixes the previous bald spots: the fur now covers the pillars, sills, and windshield frame, and the ears are thicker and more rounded as requested. The tan colour is less saturated and matches the reference sheet well in-game. All major features (ears, nose, tongue, tail, fur coverage) are present and well placed, with no floating or missing parts, holes, or odd geometry visible. The model is ready for release.


### Hot Dog Car v4.1 (`ccc_hot_dog`)

Pictures: ccc_hot_dog_v4_1.jpg, ccc_hot_dog_v4_1_vs_sheet.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The car is attractive, well proportioned and reads instantly as the hot dog car, with good surfaces and wheels seated properly in their arches. However, the headline v4.1 fix is not fully done: orange sausage still shows under and in front of the windshield, as a dome inside the glass and a red lip below it. Push the glass right down to the bun, or trim the sausage underside, and this should be ready.
- major: sausage nose / windshield base: The v4.1 fix is meant to remove all orange from under the glass, but orange still shows there. In the studio front view an orange dome sits inside the bottom of the glass bubble. In the in-game front 3/4 and side views a red-orange lip sticks out below and in front of the windshield, like a mouth un
- minor: sausage tail vs bun rear: The sausage tail stops well short of the bun's rear deck, leaving a large bare yellow shelf behind it. On the sheet the sausage overhangs the bun at the back. This makes the rear read stubby and box-like compared with the reference.
- minor: lower body sill: A brown/red rocker band runs along the bottom of the bun. The sheet has no such band; there the bun is yellow all the way down. It reads muddy in the studio renders.
- minor: front fascia: The front bun face is a flat, plain panel with two round lamps. The sheet has a rounded bun nose with a grille smile and fog lamps, so the front looks unfinished by comparison.
- minor: windshield: The windshield is a single frameless dark bubble with no pillar or wiper detail. Seen head-on it reads like a helmet visor more than a windshield.

**Gemini** (gemini-3.8-flash): ready, 9/10. The v4.1 revision successfully resolves the previous cockpit nose and tail issues. The bubble canopy wraps cleanly to the bun, surfaces are smooth, wheel alignment and stance fit well within the arches, and the vehicle integrates cleanly into the arcade racing environment.


**OpenAI** (gpt-4.1): ready, 9/10. This model is clean, polished, and matches the game's reference sheet well. The windshield now wraps the sausage nose as required, and there are no visible floating parts, holes, or geometry errors. All key details are present and the proportions are correct for the intended cartoon style. Ready for release.


### Stone Age Roller v4.1 (`ccc_stone_roller`)

Pictures: ccc_stone_roller_v4_1.jpg, ccc_stone_roller_v4_1_vs_sheet.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): ready, 7/10. In the v4.1 renders the bench now sits clear of the big rear roller, the floor and cross log no longer cut through it, and the canopy reads matte; I can see no floating parts, holes or clipping on the model itself. The in-game pictures are still of the old v4 build, so take one fresh in-game shot to confirm the matte canopy, the seat clearance and that the front roller is not glowing pale. The narrow front roller and the seamed canopy edge are small polish items.
- minor: In-game screenshots: All three in-game shots still show the v4 build: the canopy is glossy, and the rear roller rises into the seat box (ingame_rear34 and ingame_side). None of the v4.1 fixes are confirmed in the game yet.
- minor: Front roller (front view render): The front roller looks a pale cream, almost white, much lighter than the grey rear roller. It may be lighting, but it resembles the old glowing-stone problem and should be checked in game.
- minor: Front roller width: In the front view the small front roller is clearly narrower than the frame. The sheet draws both rollers spanning the full track between the side logs.
- minor: Canopy panels (rear/side render): The canopy edge shows visible vertical seams between flat panels, so it reads as segmented boards rather than one continuous hide.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The model has made progress with the frame and roller clearance, but the front roller hangs in the air above the ground plane, a stray polygon artifact is visible on the right log, and the canopy shader remains overly glossy in-game.
- major: front stone roller: The front roller does not touch the ground plane. Because it is smaller than the rear roller but mounted on a level frame, its bottom sits noticeably above the road surface, leaving the front floating in mid-air.
- major: right side chassis log: There is a stray black triangular polygon floating on / protruding from the top surface of the log just ahead of the rear axle mount.
- minor: red hide canopy: Despite the intended matte hide finish, the material in-game exhibits intense, glossy specular highlights along every ridge and scalloped edge, reading like shiny plastic rather than leather or hide.
- minor: steering column and bench seat: Shifting the seat 0.5 m forward cleared the rear roller but positioned the steering wheel and angled column right against the front edge of the seat cushion, leaving no clearance for a driver character.

**OpenAI** (gpt-4.1): ready, 9/10. This version fixes all the major issues from the previous review: the bench is now clear of the rear roller, the floor and cross log no longer intersect the roller, and the canopy is matte as intended. The model matches the reference sheet well, with correct proportions, materials, and no visible mesh or texture errors. All parts are well-placed and nothing is floating, poking through, or missing. This is ready for release.

