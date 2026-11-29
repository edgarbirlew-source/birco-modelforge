# Release review: Claude, Gemini and OpenAI

2026-11-29T07:48:28.844Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Track Pony GT | fix first, 6/10 | fix first, 5/10 | ready, 9/10 | fix first |

### Track Pony GT (`ccc_trackgt`)

Pictures: ccc_trackgt_mf20.jpg, ccc_trackgt_mf20_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The car reads well overall: good stance, the wheels sit properly in their arches, the bronze rims and the honeycomb front end look strong, and the window trim is clean. The rear quarters still show a crease and lumpy surfacing behind the doors and around the tail, which spoils the polished look, and the wing placement and mirror stalks need tidying. Fix the rear bodywork before release.
- major: Rear quarter / C pillar side (side view): A dark vertical slot and fold sit just behind the door shut line above the rear arch, and the panel around it bulges unevenly. It reads as a crease or tear in the skin rather than a clean quarter vent.
- major: Rear deck and tail corners (side and rear 3/4 views): The tail volume is lumpy, with a raised hump behind the rear wheel and a boxy, wavy transition into the rounded rear corners. The surface lacks the crisp, smooth flow of the front fenders.
- minor: Rear wing (side view): From the side the wing reads as a small black box on a thin stalk perched at the very tail edge. It is not as far forward or as low as the brief asks.
- minor: Mirrors (top view): The mirror stalks stick out as long thin dark rods well beyond the body sides at the A pillars, which looks like loose geometry from above.
- minor: Front bumper corners and splitter (front 3/4 and front views): The white outer bumper corners are blocky and faceted around the corner intakes. The black splitter blade reads as a separate dark plate under the nose rather than tapering flush.
- minor: Tail lamps (rear 3/4 view): The outer tail lamp bars wrap onto the side corner and look slightly detached from the mesh panel between them.
- minor: Licence plate: The plate is a plain white, featureless rectangle that looks like a placeholder.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The model has solid proportions and clean front/rear styling passes, but it cannot be approved due to a broken roof mesh/normals in the top projection and missing door shut lines on the bodyside.
- major: Roof panel / Top projection: In the top-down orthographic view, the entire roof section renders as an empty black void/hole, whereas in all perspective renders the roof is solid white bodywork. This points to inverted normals, missing geometry, or backface culling issues.
- major: Doors / Side panels: The vehicle completely lacks rear and bottom door shut lines; the door surface seamlessly merges into the rear quarter flare with only a door handle floating on the smooth flank.
- minor: Taillights: The tri-bar LED taillight clusters are asymmetrical in the rear view. The right cluster bars are heavily slanted while the left cluster bars are nearly vertical rather than symmetrically mirrored.
- minor: Rear fascia / Light bar: The design brief specifies a red light bar joining the two tail lamp clusters, but the panel between them is entirely black honeycomb mesh with no connecting light bar.
- minor: Front wheels / Tires: In the front straight-on view, the front tires exhibit noticeable distortion and awkward camber/wobble along the outer and lower tread profiles.
- minor: Side windows: The side glass runs in a single unbroken pane from the A-pillar to the C-pillar without a B-pillar or division line for the door glass.
- minor: Rear bumper / License plate: The license plate area is an untextured blank white rectangle, and the lower exhaust port tunnels have inconsistent, messy geometry inside.

**OpenAI** (gpt-4.1): ready, 9/10. This model is clean, polished, and matches the design brief and reference well. All major surfaces are smooth, edges are crisp, and the details like the window trim, vents, and lights are well-executed. The wheels are properly seated and sized, and the paint and rim colours are vibrant and readable. No floating parts, holes, or misalignments are visible. This is ready for release.

