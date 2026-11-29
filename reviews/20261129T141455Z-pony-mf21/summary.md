# Release review: Claude, Gemini and OpenAI

2026-11-29T14:15:43.277Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Track Pony GT | fix first, 6/10 | fix first, 7/10 | ready, 9/10 | fix first |
| Widebody Pony | fix first, 6/10 | fix first, 5/10 | ready, 9/10 | fix first |

### Track Pony GT (`ccc_trackgt`)

Pictures: ccc_trackgt_mf21.jpg, ccc_trackgt_mf21_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The overall car reads well, and the wheels, grille, tail light bar, diffuser and window trim all look tidy and properly seated. The main blocker is the rear quarter slot, which looks like a crack in the body. The rear quarters also still show wavy reflections, and the headlamps and hood vents lack the depth the brief describes. Fix the slot and smooth the rear quarters before release.
- major: Rear quarter slot / door rear edge (both sides): The vertical slot just ahead of the rear wheel reads as a dark crack or fold in the skin, not a designed vent. It has a bright sliver beside it in the side and rear three-quarter views, and it looks like a gap in the body.
- minor: Rear quarter panel and tail corners: Reflections on the rear quarter are wavy and blotchy in the rear three-quarter view. The tail block is very tall and slab-sided, so the rounded corners look lumpy rather than crisp.
- minor: Headlamps: The lamp slits are small and read as dark recesses. The see-through LED lens, polished bowl and projector described in the brief are not legible from normal viewing distance.
- minor: Hood scoops: The two hood vents look like flat white raised blocks with only shallow dark inserts. They lack depth and edge definition compared with the rest of the nose.
- minor: Exhausts: The rectangular exhaust tips are small and sit low at the bumper corners. They read weakly against the large diffuser and do not match the 'one big exhaust a side' intent.
- minor: Rear wing in side view: In profile the wing endplate reads as a small dark box perched above the deck, so the wing looks thin and slightly detached from its stands.

**Gemini** (gemini-3.8-flash): fix first, 7/10. The Track Pony GT has great presence, crisp wheel rims, and a strong Mustang GTD stance. However, it cannot be marked ready due to an open see-through hole behind the front bumper corner and messy polygon pinching inside the lower rear exhaust pocket.
- major: front bumper / fender corner: Large see-through gap behind the front bumper corner and headlamp area in side profile, exposing open sky/ground through the wheel well due to missing inner lining
- minor: rear bumper lower right exhaust cutout: Crumpled, jagged geometry and pinching artifacts inside the driver-side lower exhaust surround
- minor: tail lamps: Missing the red connecting light bar between the tri-bar lamp clusters specified in the design brief; currently separated by plain black mesh
- minor: hood leading edge / brow: Uneven faceting and lumpy shading across the forward overhang directly above the main grille

**OpenAI** (gpt-4.1): ready, 9/10. This model is clean, crisp, and well-finished for a polished arcade racer. All body panels and trim are tightly aligned, the glass and pillar transitions are smooth, and the details like the headlamps, tail lamps, and vents are sharply defined. The wheels are well-seated and the proportions are consistent from all angles. No floating, poking, or unfinished parts are visible. It's ready for release.


### Widebody Pony (`ccc_widebody`)

Pictures: ccc_widebody_mf21.jpg, ccc_widebody_mf21_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The front end, wheels, glass and pillars look clean, and the car reads well as a red widebody pony car. The tail is the weak spot: the promised red light bar between the tail lamps is missing, and the tail panel has wavy reflections. Fix the rear and tidy the diffuser corners and hood scoop before release.
- major: Tail lamp light bar: The brief says a red light bar joins the two tail lamp clusters, but the straight rear view shows only bare red paint between the lamps, with at most a faint line near the deck edge. The feature is missing or unreadable.
- major: Rear panel / ducktail: The large flat tail panel shows wavy, uneven reflections and faint creases along the deck-to-tail edge. It does not have the smooth, crisp surface the polish passes describe.
- minor: Rear diffuser corners: The black diffuser and exhaust pieces at the lower bumper corners look pushed out past the bodywork in the rear and rear 3/4 views, rather than sitting inside the bumper.
- minor: Hood scoop: The scoop is a flat dark block with a separate lighter strip at its front edge. It looks pasted onto the hood rather than blended into it.
- minor: Side mirrors: From above, the mirrors read as thin red pins sticking straight out from the A pillars rather than proper mirror housings.
- minor: Rear wing: In the side view, the wing reads as a small box on a thin post perched at the very tail edge. The swan-neck mounts do not read clearly from that angle.
- minor: Licence plate: The plate is a plain flat white rectangle, which looks unfinished next to the detailed lamps.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The model has great proportions and arcade muscle car attitude, but the surface topology across the rear fascia and flares is heavily pinched and lumpy, the hood scoop looks like an unfinished primitive, and shut lines are missing.
- major: Rear fascia and taillight area: The rear panel has noticeable surface waviness, faceting, and sharp pinching around the recessed taillight housings, giving the rear an unpolished, dented look.
- major: Rear quarter panels and bumper transition: Visible shading creases, pinching, and unnatural kinks occur along the lower rear fender flare where it wraps into the rear bumper and diffuser.
- minor: Hood scoop: The scoop is a sharp, primitive block geometry resting awkwardly on the hood bulge without smooth blending or a properly refined intake cavity.
- minor: Front grille: The honeycomb pattern on the upper and lower grilles stretches and curves unevenly across the openings.
- minor: Trunk and body shut lines: There are no trunk lid shut lines defined on the rear deck or ducktail, making the entire rear deck appear as a single continuous shell.

**OpenAI** (gpt-4.1): ready, 9/10. This model is polished and visually strong, with crisp edges, clean window trim, and all body parts fitting together smoothly. The glass, trim, and pillar work are clean and accurate, and the wheels are well centered in their arches. No floating, poking, or unfinished geometry is visible. The car is ready for release into the game.

