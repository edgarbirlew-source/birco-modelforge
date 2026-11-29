# Release review: Claude, Gemini and OpenAI

2026-11-29T05:09:05.625Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Groovy Van v4 | ready, 7/10 | fix first, 5/10 | ready, 9/10 | fix first |
| Shaggy Dog Van v4 | fix first, 5/10 | fix first, 5/10 | ready, 9/10 | fix first |
| Hot Dog Car v4 | fix first, 6/10 | ready, 9/10 | ready, 9/10 | fix first |
| Stone Age Roller v4 | ready, 7/10 | fix first, 8/10 | ready, 9/10 | fix first |

### Groovy Van v4 (`ccc_groovy_van`)

Pictures: ccc_groovy_van_v4.jpg, ccc_groovy_van_v4_vs_sheet.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): ready, 7/10. I found no floating parts, holes, z-fighting or misplaced wheels; the body is smooth and the wheels sit centred in their arches. The v4 colour flip and the orange wheels with black walls match the reference sheet well, and it reads instantly as the groovy mystery van. It can ship. A later pass could enlarge the waves into proper sill splashes, tidy the lone blue corner tabs, go bigger and fewer on the flowers, and pull the lime slightly greener.
- minor: Side waves: The blue waves are a short raised relief strip between the wheels only, sitting on the rub strip. They do not rise from the sills or run under the arches the way the sheet's large splash shapes do, so the side reads much plainer than the reference.
- minor: Blue corner tabs at the front and rear quarters: The small blue pieces carrying the marker lamps ahead of the front wheels and behind the rear wheels read as isolated stuck-on tabs. They are not part of a continuous wave or skirt, so they look like leftover fragments.
- minor: Flowers: The brief asks for fewer, bigger flowers, but each side still has three, and the rear-door and front-quarter ones are small. The nose flower on the reference renders reads yellow-gold and is hard to see against the yellow nose; in-game it shows orange as intended.
- minor: Lower body colour: In-game the lime body renders as a saturated lemon yellow rather than the sheet's yellow-green lime. In the reference renders the nose looks noticeably more yellow than the sides.
- minor: Lower edges and arches: The sheet has blue along the lower skirts and around the wheel openings. The model uses plain black arch flares with lime down to the sill, losing some of the two-tone framing.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The overall silhouette and retro van styling capture the cartoon mystery van vibe well, but the huge black front wheel arch covers drastically hurt the look and must be removed to match the open rear arches. Additionally, the extruded 3D wave geometry looks clunky and clips through body seams instead of behaving like clean surface livery.
- major: front wheel arches: Massive black semi-circular fender covers/spats obscure the upper half of the front wheels; they do not match the open rear arches, look mismatched, and clash with the intended design.
- major: side wave graphics: The blue waves and side graphics are modeled as bulbous 3D extruded geometry rather than surface livery/textures, awkwardly clipping through door shutlines and side rub strips, with bizarre disconnected blue blocks near the front and rear corners.
- minor: front nose and fascia: Noticeable pinching and uneven shading artifacts across the front hood and lower corners of the front bumper area.
- minor: rear license plate: The license plate is a blank untextured white rectangle.

**OpenAI** (gpt-4.1): ready, 9/10. This model is clean, polished, and matches the reference sheet and intended design very well. The proportions, colours, and details (flowers, waves, wheels) are all correct for the game's cartoon style. No floating parts, holes, or major geometry or texture issues are visible. It's ready for release.


### Shaggy Dog Van v4 (`ccc_shaggy_dog`)

Pictures: ccc_shaggy_dog_v4.jpg, ccc_shaggy_dog_v4_vs_sheet.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The shape, wheels, glass, lamps and dog features are in place and the van is recognisable as the Mutt Cutts style novelty. However, the coat still reads as orange paint with spiky scale-like shards, has big bald areas around the cab and sills, and does not match the even soft tan shag on the reference sheet. Cover the bare areas, soften the lock shape and tone the colour down to tan, and give the ears proper hanging volume before release.
- major: Fur coat coverage: Large areas are still bare smooth paint. This includes the whole windshield surround and A-pillars, the cab door below the window, the sills, the wheel-arch lips and the band above the front fascia. The coat stops in hard-edged patches instead of covering the body as on the sheet.
- major: Fur lock shape and shading: In game the locks show as sharp angular shards with dark outlines and bright rim edges. They read as scales or spikes, not shag, and look very busy and noisy at racing distance. The roof and rear edges look ragged and spiky.
- major: Colour: In game the coat and paint render as a saturated orange-yellow, not the even muted tan of the sheet. The rear face looks a much darker brown than the sides, so the tone is not even.
- major: Ears: The ears are flat oval plaques pressed onto the side panel with a few locks inside. They do not hang loose from the roof edge with volume and a furry outline as on the sheet. They also look smooth-rimmed and bald around the edge.
- minor: Tongue / mouth: The tongue is a flat red strip coming out of the bumper below the number-plate area, with no mouth or muzzle shaping. It looks stuck onto the bumper rather than coming from the face.
- minor: Nose: The nose is a fairly small glossy blob sitting high on a flat front. It is much less prominent than the large black nose on the sheet.
- minor: Tail: In the review renders the tail tip looks smooth and horn-like, with bare paint showing. It is fuller in game but still reads as a stubby spike rather than a fluffy tail.
- minor: Front fascia: The fur on the front ends abruptly at a hard line under the windshield and around the headlamps. This leaves a flat, unfinished-looking face.

**Gemini** (gemini-3.8-flash): fix first, 5/10. Fix first. The ears are modeled as stiff oval plaques slapped onto the side panels rather than drooping down from the roofline, and the A-pillars and windshield frame are completely bare. Furthermore, constructing the shaggy coat out of thousands of individual polygonal cones causes severe outline clutter and a spiky pinecone look under the in-game shader.
- major: ears: The ears are modeled as flat, rigid oval tablets or boards stuck vertically to the sides behind the cab doors rather than soft, floppy ears rooted at the roofline and draping naturally. Their outer rims are completely bare and flat.
- major: cab A-pillars and windshield frame: The A-pillars, windshield surround, and upper cab borders are completely bare smooth yellow paint, leaving massive bald patches that look unfinished compared to the rest of the covered body.
- major: fur mesh / coat: The fur consists of chunky, discrete polygonal wedges with bare paint exposed between them. Under the cel-shader, every individual chunk receives a harsh black outline, resulting in a scaly, pinecone-like surface rather than soft shaggy fur.
- minor: headlights: In the neutral model renders, the headlights are blank, flat white disks without bulb, reflector, or fluted lens details.
- minor: door handles and window frames: Fur spikes clip into the chrome door handles, window trim bezels, and wheel arch cutouts.

**OpenAI** (gpt-4.1): ready, 9/10. This version nails the cartoon dog van look, with the long floppy ears, dense and even tan fur, and all key features in the right place. The fur coverage is much improved over earlier versions, with no obvious gaps or floating parts, and the tail and ears are now correctly rooted. The model is clean, polished, and ready for release.


### Hot Dog Car v4 (`ccc_hot_dog`)

Pictures: ccc_hot_dog_v4.jpg, ccc_hot_dog_v4_vs_sheet.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. Colours, wheels, mirrors, chrome and overall proportions are solid, and the car looks fun in game. However, the main v4 change is not done: an orange nose ball still blocks the lower windshield and appears to cut into the glass. Remove or flatten that nose ball so the windshield fills the front as on the sheet, clean up the red nub on the rear tip, and it should be ready.
- major: Sausage nose / windshield: An orange ball protrudes at the front of the sausage and covers roughly the lower half of the windshield. In the front and three-quarter renders the windshield frame arches over it, and the ball appears to intersect the glass bubble. It reads as a leftover v3 sausage tip, not the 'windshield fills t
- minor: Sausage rear tip: A small red nub sits on the very rear tip of the sausage (in-game rear 3/4 shot and render 4). It looks like a remnant of the removed tie and should be removed or blended in.
- minor: Bun / sausage junction at nose: In the straight-on front view, the area where the sausage nose meets the bun hood and fenders shows lumpy, wavy highlights instead of a clean, smooth blend.
- minor: Bun body shape: The bun is a flat-decked vintage car body with a brown lower band. Unlike the sheet, it does not cradle the sausage sides or extend past its ends with rounded bun lips. This is acceptable as stylisation, but it reads more 'old car with sausage on the roof' than 'sausage in a bun'.
- minor: Side window frames near windshield: The side window frames near the windshield have heavy dark vertical strips where they meet the windshield bubble. These look slightly slotted or unfinished in the front view.

**Gemini** (gemini-3.8-flash): ready, 9/10. Excellent cartoon adaptation of the iconic Wienermobile promo vehicle. Surfaces are smoothly shaded without faceted artifacts, wheel arches fit the four-wheel setup cleanly, and details like chrome trim, mirrors, and exhaust are properly placed and grounded. Ready for release.
- minor: windshield / sausage nose: The bulbous orange sausage tip cuts significantly into the lower center of the front windshield canopy, creating an awkward visual obstruction from the cockpit perspective.
- minor: studio render lighting: The studio front render suffers from severe exposure blowout across the front fascia, washing out the headlight bezel and lamp details (though correctly rendered in-game).

**OpenAI** (gpt-4.1): ready, 9/10. This model is cleanly built and matches the intended design from the reference sheet, with the correct yellow bun and orange sausage, and no floating or misplaced parts. The windshield fills the sausage nose as specified, and all new details (mirrors, door handles, deeper turn lamps) are present and well-integrated. Surfaces are smooth and colours are vibrant, with no visible holes, gaps, or geometry issues. It's ready for release.


### Stone Age Roller v4 (`ccc_stone_roller`)

Pictures: ccc_stone_roller_v4.jpg, ccc_stone_roller_v4_vs_sheet.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): ready, 7/10. The Stone Age Roller now matches its reference sheet: red scalloped canopy, wood bench, log chassis with rope lashings, and stone rollers that sit on the ground and read as dark stone in game. The remaining issues are small: the rear roller nearly or slightly intersects the seat base, and the canopy is glossy and a little seamy. It can ship, but tightening the seat clearance and reducing the canopy shine would polish it.
- minor: Rear stone roller / bench seat: The big rear roller rises above the frame logs, and its top sits right under the bench base. In the in-game three-quarter views, dark stone shows between the backrest and the floor planks, so the roller appears to pass into the seat box rather than clear it.
- minor: Canopy material: In game the hide canopy renders as glossy, plastic-looking red with strong specular streaks across the scallops. A hide should read more matte. In the studio renders the same canopy looks salmon-pink rather than red.
- minor: Canopy top surface: The rear three-quarter render shows visible seam lines and slight ridging across the canopy sheet, so it does not read as one smooth drape.
- minor: Front roller (studio front view): In the straight-on front render the front roller looks very pale cream, close to white. In game it shades correctly as grey stone, so this is probably lighting, but it is worth a quick check that the old lamp-material issue is fully gone.

**Gemini** (gemini-3.8-flash): fix first, 8/10. The v4 redesign is a major visual improvement, featuring clean red canopy draping, improved wood textures, and properly matte stone rollers that no longer glow. However, there is a prominent black triangular hole/flipped normal on the right side log chassis that needs patching before it is game-ready.
- major: Right chassis log: A distinct black triangular mesh artifact / inverted face / hole is visible on the outer face of the log just forward of the rear axle mount.
- minor: Driver seat base: A thin wood sliver/bracket extends forward horizontally from beneath the seat cushion into empty air without connecting cleanly to the frame or bench structure.

**OpenAI** (gpt-4.1): ready, 9/10. This model is a strong match to the reference, with all key features present: the red canopy, wood bench, log chassis, and stone rollers are all correct and well executed. The canopy drapes smoothly, the logs and ropes look solid, and the rollers are sized and placed as intended. No visible mesh, placement, or shading issues. Ready for release.

