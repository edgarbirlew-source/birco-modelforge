# Release review: Claude, Gemini and OpenAI

2026-11-29T02:11:52.635Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Track Pony GT | fix first, 6/10 | ready, 9/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Widebody Pony | fix first, 6/10 | fix first, 5/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |

### Track Pony GT (`ccc_trackgt`)

Pictures: ccc_trackgt_mf7.jpg, ccc_trackgt_mf7_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The overall shape, wheels in their arches, rear end, grille and louvre bay look good, and the bronze rims now read well. However, the front headlamps still do not read as lamps at all, and the top-down view shows the roof as a dark see-through block. Fix those two issues, and ideally clean up the jagged hood edge and the splitter corners, before it replaces the current game file.
- major: Headlamps: The brief calls for see-through LED lenses with polished bowls and dark projectors. In every view the headlamp is only a thin row of white dashes along the hood edge, plus a small amber marker. No lens, bowl or projector reads, so the car looks lampless from the front.
- major: Roof / cabin from above: In the top view, almost the whole roof area from the windshield header to the rear deck shows as one large dark rectangle. The roof skin either is missing or rendered see-through from above, or the rear glass spans far too much. In the rear 3/4 view the roof looks solid, so the top-down read does no
- minor: Hood front edge / nose: The leading edge of the hood above the grille is serrated. Light and dark notches alternate along it (front view and hero shot), which looks like decimation teeth rather than a crisp edge.
- minor: Front splitter corners: The dark splitter/canard ends stick out past the bumper outline as hooked shapes. This shows in the top view at both front corners and in the hero shot at the right corner, where they look loose rather than blended into the fascia.
- minor: Front fender / door surface: In the close-up, the reflections on the fender above the louvres and across the door show soft blotchy shading. This is not the smooth reflection run the brief describes.
- minor: Rear wing: The uprights are very thin for the size of the wing. In side view the wing reads as a thin post with a flat plate, which looks flimsy for an arcade hero part.

**Gemini** (gemini-3.8-flash): ready, 9/10. The model is clean and well-constructed. Window framing, A/C pillars, and glass transitions are sharp and watertight. The body creases along the fenders, hood, and hips are smooth without surface pinching or faceting, and the aero components (splitter, side louvres, wing, and diffuser) are neatly integrated. Wheel fitment, ride height, and interior details are properly aligned and ready for release.


**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Widebody Pony (`ccc_widebody`)

Pictures: ccc_widebody_mf7.jpg, ccc_widebody_mf7_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The body is now smooth and the paint and wheel colours read well. The window trim, pillars, louvre and hood scoop all look clean. The front bumper corners still have black splitter pieces poking out sideways, which looks like broken geometry and should be fixed before release. Tidying the ducktail step, the skirt ends and the plain tail panel would lift it further.
- major: Front bumper lower corners / splitter ends: Dark splitter or canard blades stick out sideways past the bumper corners on both sides. They look like loose shards in the front three-quarter and front views, and show as jagged black notches at the nose corners in the top view.
- minor: Rear deck / ducktail end (side view): A raised block or step sticks up at the very back of the deck, above the tail panel, so the rear silhouette looks chopped and boxy instead of a clean ducktail edge.
- minor: Side skirts at front wheel: The black sill piece ends abruptly and sticks out just behind the front wheel (close-up view) rather than blending into the arch.
- minor: Headlamps: The LED headlamps read only as thin white slits with tiny teeth. The new lens, bowl and projector detail is barely visible at game distance, and the orange marker squares look like flat decals stuck on the bumper.
- minor: Tail lamps / rear panel: The rear is a flat black band with small lamp blocks only at the outer ends. It looks sparse and unfinished compared with the detailed front.
- minor: Wheels / arches: The tyre sidewalls are very thin and there is a large gap between tyre and arch, especially at the front, so the car looks slightly high-riding for a widebody.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The model has an aggressive widebody stance, but it is not ready for release due to missing taillight geometry on one side, messy crumpled topology on the lower front fascia, and noticeable normal pinching below the mirrors.
- major: Rear taillights: Taillight cluster appears asymmetrical or incomplete; three vertical red bars are visible on the passenger side, while the driver's side is blank black panel.
- major: Front bumper / lower chin splitter: Severe mesh pinching, jagged edges, and crumpled topology along the lower bumper corners and front splitter.
- minor: Side mirror mounts: Noticeable shading pinch and normal artifacts on the door sheet metal directly below the side mirror stalks.
- minor: Headlights: Headlights consist of crude, untextured white block bars floating in the cavity rather than defined lenses, reflectors, or housings.
- minor: Hood scoop: The center hood scoop is a rudimentary rectangular block that lacks an opening, bevels, or clean integration into the hood surface.
- minor: Front fender vent: Wavy surfaces and pinched reflections around the vertical louvre recess behind the front wheel arches.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)
