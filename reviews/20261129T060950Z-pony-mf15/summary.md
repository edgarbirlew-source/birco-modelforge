# Release review: Claude, Gemini and OpenAI

2026-11-29T06:11:00.433Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Track Pony GT | ready, 7/10 | fix first, 6/10 | ready, 9/10 | fix first |
| Widebody Pony | fix first, 6/10 | fix first, 5/10 | ready, 9/10 | fix first |

### Track Pony GT (`ccc_trackgt`)

Pictures: ccc_trackgt_mf15.jpg, ccc_trackgt_mf15_views.jpg

**Claude** (claude-opus-5-5): ready, 7/10. The car is coherent and well finished. Nothing is floating, the wheels sit properly in their arches, there are clean black cut-outs, and the lamps, grille and diffuser read nicely. What remains is small: slight rippling on the rear corners, a slot behind the door that looks like a gap, undersized exhaust tips and a somewhat boxy tail in profile. It can go in as is, and these could be tidied in a later pass.
- minor: Rear quarter / tail corners: Reflections ripple faintly on the rounded tail corners and on the left rear bumper corner in the rear views. The surface there is not quite as smooth as the front fenders.
- minor: Rear quarter slot behind door: The dark vertical slot behind the door looks like a thin gap or split in the body rather than a shaped intake, especially in the front three-quarter view.
- minor: Exhausts: The rectangular exhaust tips are small and tucked into the bumper corners, so they don't read as one big exhaust a side as the reference intends.
- minor: Tail / wing in profile: In side view the tail is a tall, flat slab and the wing looks perched right at the back edge on one visible post. The rear looks boxy and the wing does not read as moved forward and lower.
- minor: Side doors: There are extra vertical lines and a small step near the bottom of the door in side view. The door shut lines look slightly busy rather than one clean cut.

**Gemini** (gemini-3.8-flash): fix first, 6/10. The model has good proportions and aggressive GTD styling, but it cannot be approved while the iconic tri-bar taillights are asymmetrical with a missing bar on the passenger side cluster, along with a hollow gap visible through the front nose profile.
- major: taillights: The taillights are asymmetrical: the driver side (viewer's right in rear view) has all three vertical red bars, but the passenger side (viewer's left) is missing the inner bar and only has two.
- minor: front nose / headlight cavity: In side profile, the pronounced overhanging hood/bumper brow reveals a hollow see-through gap behind the headlamp and above the grille.
- minor: license plate: The rear license plate is a stark, untextured blank white rectangle.
- minor: front upper bumper: The leading edge of the bumper directly above the upper honeycomb grille dips and appears slightly wavy in the front view.

**OpenAI** (gpt-4.1): ready, 9/10. This model is clean, crisp, and well-finished for a polished arcade racer. The body lines are sharp, the window trim is accurately aligned, and all major surfaces are smooth and intentional. The wheels are properly seated and centered, and the glass and pillar work is tidy with no visible holes or gaps. Colours are vibrant and the bronze rims stand out well. No major defects are visible—this is ready for release.


### Widebody Pony (`ccc_widebody`)

Pictures: ccc_widebody_mf15.jpg, ccc_widebody_mf15_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The front, sides, wheels and glass are in good shape now: rims read well, the window trim and pillars look clean, and the grille and splitter are tidy. The tail still needs work: the tail lamp pods stick out at the rounded corners and the rear panel reflections are lumpy. Fix those, plus the small wing and scoop details, before it goes in.
- major: Tail lamp clusters: In the straight rear view both tail lamp housings sit on the rounded rear corners like stuck-on blocks. Their black outlines cross over the body silhouette edge instead of being recessed into the panel, so they look like they poke out of the corners.
- major: Tail panel / rear corners: The rear panel and lower rear corners show wavy, lumpy reflections, most visibly at lower left around the bumper and on the right corner beside the lamp. This is not the smooth surface the polish pass describes.
- minor: Rear diffuser / exhaust: The black diffuser reads as a separate box hung under the bumper. The quad tips sit at its outer ends, partly outside the bumper line rather than integrated into it.
- minor: Rear wing: In the top and side views the wing blade and endplates overhang behind the tail. The single thin uprights look spindly against the chunky body. The uprights are also red-brown rather than matching the black blade or the body paint.
- minor: Hood scoop: The front lip of the scoop is a flat orange-red strip that reads as a separate sliver sitting in front of the scoop rather than part of it.
- minor: Side profile tail: From the side, the rear overhang looks tall and boxy, with a dark square block at the tail end. It is less resolved than the sculpted front.
- minor: Rear glass / cabin: The back window is very dark, and the rear view shows a hazy grey band behind the wing. Cabin and roof detail are hard to read there.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The car has good overall proportions and an aggressive stance, but it cannot be approved due to a broken/asymmetric taillight cluster with missing black housing materials, alongside noticeable surface pinching across the rear deck and front bumper.
- major: rear taillights: Severe asymmetry and material error between the rear light clusters: the left cluster (car's left / viewer's right) sits inside a recessed black bezel with three LED bars, whereas the right cluster (car's right / viewer's left) is missing the black housing material entirely (showing bare red body pa
- major: rear decklid / fascia: Noticeable shading pinch and uneven topology running horizontally across the rear trunk lid directly above the license plate recess.
- minor: front bumper and nose: Lumpy, pinched reflections and harsh faceting across the nose cone above the main grille and along the lower intake edges and front splitter.
- minor: hood scoop: The black hood scoop looks like a crude, blocky primitive placed on top of the hood bulge rather than an integrated vent or cleanly modeled intake scoop.

**OpenAI** (gpt-4.1): ready, 9/10. This model is polished and matches the intended design closely, with crisp edges, clean window outlines, and all major features present and well-placed. The bodywork, glass, and trim are smooth and free of visible defects, and the wheels sit correctly in their arches. Colours are vibrant and the details like the headlamps, tail lamps, and diffuser are sharp. It is ready for release.

