# Release review: Claude, Gemini and OpenAI

2026-11-29T01:41:35.600Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Track Pony GT | fix first, 5/10 | fix first, 6/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Widebody Pony | ready, 7/10 | fix first, 6/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |

### Track Pony GT (`ccc_trackgt`)

Pictures: ccc_trackgt_mf6.jpg, ccc_trackgt_mf6_views.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. From the three-quarter and side angles the car looks solid: crisp shoulder lines, a clean front fascia, well-placed louvres, and wheels sitting properly in the arches. The top view gives it away, though: the roof appears see-through to the cabin, the wing blade disappears, and the windshield shows speckled artefacts. Fix those surfaces and lift the wheel blacks before it goes in.
- major: Roof / cabin (top view): From directly above, the roof between the rear deck and windshield looks open or transparent: the dark cabin floor and seat shapes show through instead of a painted roof panel with glass.
- major: Rear wing (top view): The wing blade spanning the deck is not visible from above; only the two upright mounts show. This points to a single-sided or flipped-normal blade that vanishes from some angles.
- major: Windshield (top view): The windshield shows a speckled, crackled noise pattern from above instead of clean glass. This looks like overlapping glass and trim surfaces fighting, or a leftover decimation artefact.
- minor: Wheels: Rims and tyres are almost the same crushed black. In the side view the wheels read as flat black discs with no visible spoke or tyre separation, which goes against the brief's 'blacks lifted' note.
- minor: Body colour: The overall dark gunmetal paint is muddy and low-contrast for a colourful arcade racer. The body lines and vents get lost at gameplay distance.
- minor: Rear wing uprights: The uprights are very thin and tall for the blade. The wing looks spindly and could shimmer or alias in game.

**Gemini** (gemini-3.8-flash): fix first, 6/10. The car has great proportions and an aggressive stance, but the door skin suffers from a major shading/material assignment defect that leaves a conspicuous flat grey box across the side profile.
- major: door panel: The outer door skin has a mismatched flat matte material or broken normals/specular shading, creating an unsightly rectangular patch that fails to match the gloss metallic reflections of the adjacent body panels.
- minor: rear spoiler struts: The upright mounting struts for the rear wing appear fragile and awkwardly perched at the extreme trailing edge of the rear deck lid.
- minor: wheels and brakes: The wheels are completely pitch black with flat, featureless 5-spoke geometry and no visible brake calipers or rotors behind the wide open spokes.
- minor: door shut line: The trailing shut line of the door is barely defined and fades out completely toward the bottom rocker.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Widebody Pony (`ccc_widebody`)

Pictures: ccc_widebody_mf6.jpg, ccc_widebody_mf6_views.jpg

**Claude** (claude-opus-5-5): ready, 7/10. The body is clean in these renders: no floating pieces, holes, overlaps or misaligned window trim are visible, the wheels sit centred in the arches, and the pillars, door shut lines, louvre and ducktail look tidy. The remaining notes are styling ones: a dull monotone colour, wheels that are hard to read, and a rear deck that lacks definition from above. It is fine to ship, but a brighter livery would suit the game better.
- minor: Paint / overall colour: Single flat gunmetal grey with near-black wheels and trim reads muted and low-contrast for a colourful arcade racer; body detail is lost at distance.
- minor: Wheels: Rims and tyres are nearly the same black, so the spoke design barely reads in the side and three-quarter views.
- minor: Rear deck / rear glass (top view): The rear glass and deck read as one large flat dark rectangle from above, with little separation between the glass, C pillars and decklid.
- minor: Tail lamps: The red tail lenses are small clusters at the outer corners only, and the see-through LED lens effect is hard to make out in the rear view.

**Gemini** (gemini-3.8-flash): fix first, 6/10. While the overall silhouette, separated pillars, and clean ducktail edge are improvements, the model cannot be approved due to noticeable topology pinching and warped surface reflections across the lower front bumper and outer intake vents. Cleaning up the front bumper mesh flow and giving the wheel materials proper response under direct lighting will make this model track-ready.
- major: Front lower bumper corners and intake vents: Severe mesh pinching, crumpled topology, and warped shading artifacts around the lower chin, front corners, and outer vent openings
- minor: Wheels / rims: In direct side profile, the wheels render as completely flat, unshaded black discs, losing all rim depth and spoke definition
- minor: Front fender vent transition: The transition where the front flare merges into the vertical side vent and rocker panel appears sharp, jagged, and awkwardly resolved
- minor: Rear window frame: The rear window sits deeply recessed within an abrupt, boxy tray rather than having a smoothly integrated windshield flush or bevel

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)
