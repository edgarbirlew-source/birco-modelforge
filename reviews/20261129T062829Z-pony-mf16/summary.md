# Release review: Claude, Gemini and OpenAI

2026-11-29T06:29:22.106Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Track Pony GT | fix first, 6/10 | fix first, 6/10 | ready, 9/10 | fix first |
| Widebody Pony | ready, 7/10 | fix first, 5/10 | ready, 9/10 | fix first |

### Track Pony GT (`ccc_trackgt`)

Pictures: ccc_trackgt_mf16.jpg, ccc_trackgt_mf16_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The car reads clearly as a GTD-style track pony, and the grille, lamps, diffuser, exhausts and bronze wheels all land well. The tail corners and the front fender corners still have visibly wavy surfacing, which is the main thing to fix. The wing position also does not yet match the 'further forward and lower' brief.
- major: Rear quarters / tail corners: In the rear and rear three-quarter views the rounded tail corners still show wavy, dented shading where the flares meet the tail panel, especially beside the tail lamps and above the exhaust corners. It reads as lumpy rather than one crisp blended surface.
- minor: Front fender-to-headlamp corners: In the front close-up the fender tops bulge unevenly around the outer headlamp corners, with a pinched, wavy highlight on the right side. The nose-to-fender transition still looks soft and uneven.
- minor: Rear wing: In the top view the wing blade sits at or slightly behind the rear edge of the deck, not visibly further forward. In profile it reads as a small blade on a tall single post, which looks fragile and does not match the brief's 'further forward and lower'.
- minor: Body sides: The profile is very slab-sided, and the door and lower body show flat, unshaped reflections. The rear quarter slot reads as a thin dark crease rather than a defined vent.
- minor: Licence plates: The rear plate is a blank bright white rectangle that looks like a placeholder.
- minor: Tyres: The tyres read light grey rather than rubber black next to the bronze rims. This slightly weakens the wheel read.

**Gemini** (gemini-3.8-flash): fix first, 6/10. The aggressive GTD styling, vents, and aero elements capture the intended track pony concept well, but low-segment tyre faceting and pinching around the nose and rear fascia need cleanup before release.
- major: wheels / tyres: The outer tyre profile is noticeably faceted with visible polygonal stepping along the circumference in the side profile view.
- minor: front nose / hood overhang: The leading edge of the hood creates an awkward, hollow undercut above the upper grille opening, leaving an unfinished gap between the hood and bumper fascia.
- minor: side door / rocker panel: The vertical door shut line cuts abruptly through the rocker sill with an unnatural black line/gap that looks like disconnected geometry.
- minor: rear bumper / diffuser cutouts: Uneven pinching and lumpy surface shading are visible around the lower rear bumper corners and the exhaust/diffuser cutouts.
- minor: rear licence plate: The licence plate area is a completely untextured, stark white blank rectangle.

**OpenAI** (gpt-4.1): ready, 9/10. This model is clean, polished, and matches the intended design closely. The body lines are crisp, the glass and trim are well-aligned, and all major features are present and well-executed. The wheels, lights, and vents are all in the correct places and proportions, and there are no visible mesh or texture defects. Ready for release.


### Widebody Pony (`ccc_widebody`)

Pictures: ccc_widebody_mf16.jpg, ccc_widebody_mf16_views.jpg

**Claude** (claude-opus-5-5): ready, 7/10. This is a clean, coherent widebody pony car. The wheels sit well in their arches, the window trim and pillars are tidy, the grille, intakes and lamps have crisp edges, and there are no floating or missing parts. The remaining issues are small: some waviness in the rear tail reflections, a wing that sits slightly far back, and fairly flat body sides. It can go in as is, with an optional touch-up on the tail surface.
- minor: Tail panel / rear deck edge: In the rear close-up, the reflections across the upper tail panel and deck-to-tail blend are slightly wavy and uneven, so the rear surface reads lumpier than the polished front and sides.
- minor: Rear wing: In plan and side view, the wing blade sits almost entirely behind the tail edge on thin uprights. From the side it reads as a small plate on a single post and looks a little detached from the deck.
- minor: Front fenders (top view): The widebody front flares bulge well past the nose, leaving a notched, recessed look at the front corners from above.
- minor: Side profile: The sides are flat and slab-like between the arches, and the tail looks tall and boxy against the low nose. There is little shoulder definition along the doors.
- minor: Tyres: The tyre sidewalls are thin and dark against the large silver rims. They read acceptably but give little sense of rubber.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The car has good overall proportions and aggressive muscle car styling, but it cannot be approved due to critical asymmetry at the rear: the driver-side taillight housing is missing its black bezel, and the exhaust tips are not mirrored on the driver side.
- major: Taillights: Severe asymmetry between left and right taillight assemblies: the passenger side has a defined dark recessed housing/bezel around the three vertical light bars, while the driver side lacks the black housing completely, leaving the red bars floating directly on the red bodywork.
- major: Exhaust / rear diffuser: Exhaust tips are asymmetrical; the passenger side features twin circular pipe tips inside the bumper cutout, whereas the driver side cutout is empty/missing defined exhaust tips.
- minor: Rear quarter panels: The widebody flare on the rear quarters transitions into the rear fascia with abrupt, faceted planar creases rather than a smooth, continuous muscular surface.
- minor: License plate recess: The rear license plate is a completely flat, unshaded white rectangle with no depth or frame texture.
- minor: Hood scoop: The hood scoop is an unrefined block geometry intersecting the hood with harsh planar transitions.

**OpenAI** (gpt-4.1): ready, 9/10. This model is cleanly built and matches the intended design closely, with crisp edges, smooth surfaces, and all key features present and well-placed. The window trim, glass, and pillar work are tidy, and the body lines and reflections are smooth and sharp where needed. No floating, missing, or misplaced parts are visible. It is ready for release into the game.

