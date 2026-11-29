# Release review: Claude, Gemini and OpenAI

2026-11-29T15:18:02.503Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Track Pony GT | ready, 7/10 | ready, 9/10 | ready, 9/10 | release (3 of 3 ready) |
| Widebody Pony | ready, 7/10 | fix first, 5/10 | ready, 9/10 | release (2 of 3 ready) |

### Track Pony GT (`ccc_trackgt`)

Pictures: ccc_trackgt_mf23.jpg, ccc_trackgt_mf23_views.jpg

**Claude** (claude-opus-5-5): ready, 7/10. The car is well built: the window trim sits on the glass line, the grille and vent edges are crisp, the wheels sit centred in their arches and the rear is tidy with no visible holes or floating parts. Remaining issues are small: wing placement versus the brief, a quarter slot that reads like a gap, faint shoulder slivers from above, and thin headlamps. It can go in, but a brighter livery and a nudge of the wing forward would make it stronger.
- minor: Rear wing: It still sits at the very tail on tall uprights, and from above the blade overhangs past the rear bumper. This does not clearly read as 'further forward and lower' as the brief asks. In the side view it shows as a stubby black block at the tail.
- minor: Rear quarter slot: The thin vertical dark slot just behind the door, ahead of the rear arch, reads more like a panel gap or crack than a deliberate vent.
- minor: Shoulders (top view): Dark curved slivers run along both shoulders beside the cabin from above. They read as a seam or as side glass peeking through rather than a clean styling line.
- minor: Headlamps: The headlamp slits are very thin for a 'deeper' lamp. At game distance the tri-bar fangs and projector may not read.
- minor: Paint: The plain white/silver body is clean but quite bland for a colourful arcade game, and it washes out under the bright lighting.

**Gemini** (gemini-3.8-flash): ready, 9/10. Excellent cleanup and polish pass. Body surfacing is smooth with crisp feature lines, proper A and C-pillars, well-defined aerodynamic ducting, and correctly seated wheels with striking bronze rims.
- minor: rear license plate: The rear plate is currently an untextured blank white rectangle.
- minor: front bumper lower splitter: Slightly thick and flat front splitter profile compared to the sculpted front fascia.

**OpenAI** (gpt-4.1): ready, 9/10. This model is clean, crisp, and well-finished for an arcade racer. The bodywork, window outlines, and trim are all sharp and well-aligned, and the glass and pillar fixes are clearly in place. The wheels are now bright and readable, and all the vents, lamps, and intakes are cut cleanly with no floating or broken geometry visible. No major defects or unfinished areas stand out. This is ready for release.


### Widebody Pony (`ccc_widebody`)

Pictures: ccc_widebody_mf23.jpg, ccc_widebody_mf23_views.jpg

**Claude** (claude-opus-5-5): ready, 7/10. The body is clean and smooth, the window trim and pillars sit properly, the wheels are centred and grounded, and the paint and rim colours read well. Nothing is floating, broken or z-fighting, so it can go in. A later pass could make the hood scoop and exhaust tips more convincing and add a little detail to the plain rear panel.
- minor: Hood scoop: The scoop reads as a flat black box set on the hood, with a pale beige-grey front lip (front and 3/4 views). It does not look blended into the hood.
- minor: Exhaust tips: The brief asks for quad tips spaced apart, but in the rear view the tips are small dark blobs tucked at the bumper ends beside the diffuser and barely read as four exhausts.
- minor: Rear fascia: The tail panel between the lamp clusters is a large plain, slightly boxy red surface. It looks flatter and less finished than the detailed front end.
- minor: Wheels/arches: The rims look slightly small for the widebody flares, leaving a visible gap above the tyres in the side view and making the stance a little high for an arcade widebody.
- minor: Mirrors: From the top view the mirrors show only as thin red stalks at the A pillars, so they barely read from the chase camera above.

**Gemini** (gemini-3.8-flash): fix first, 5/10. Cannot be released due to an obvious modeling mismatch where one taillight cluster has a black housing surround while the opposite side is missing it, along with messy, pinched topology on the rear bumper and quarter flares.
- major: tail lights: Severe asymmetry between left and right clusters: the driver-side cluster sits inside a distinct black recessed housing, whereas the passenger-side cluster lacks the housing entirely and sits directly on the painted red fascia.
- major: rear bumper and rear quarter panels: Lumpy, pinched, and faceted topology across the rear bumper corners, above the diffuser, and along the flare transitions into the rear fascia.
- minor: side mirrors: Mirror stalks are excessively thin and the mirror housings are undersized compared to the aggressive widebody proportions.
- minor: rear diffuser and exhaust: Diffuser fins and exhaust openings are blocky and unevenly detailed.

**OpenAI** (gpt-4.1): ready, 9/10. This model is clean and polished, with crisp edges, smooth reflections, and all the intended details present and well-executed. The glass, trim, and pillar work are clean, and the body lines are sharp without any visible holes, floating parts, or geometry issues. Colours and materials read well, and the wheels are properly placed. It is ready for release.

