# Release review: Claude, Gemini and OpenAI

2026-11-29T03:48:22.516Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Track Pony GT | fix first, 6/10 | fix first, 6/10 | ready, 9/10 | fix first |
| Widebody Pony | fix first, 6/10 | fix first, 5/10 | ready, 9/10 | fix first |

### Track Pony GT (`ccc_trackgt`)

Pictures: ccc_trackgt_mf10.jpg, ccc_trackgt_mf10_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The body shape, tail lamp bar, splitter, wing and wheel fitment are now solid, and the wheels sit correctly in the arches. The front lamps still barely read as headlamps and have ragged outer corners, so the car looks eyeless from the front. Fix the headlamps and tidy the small stray bits (rear markers, exhaust tips, flat hood vents) before release.
- major: Headlamps / front lamp pockets: The headlamps read only as a thin row of tiny white dots along the top edge of the bumper. The deeper lamps, see-through lenses, polished bowls and bigger projector in the brief are not visible from any angle. In the front view the outer lamp corners look jagged and broken, with small fang pieces st
- minor: Hood scoops: From above, the two hood vents are flat dark rectangles with no visible depth or opening. In the 3/4 views they look stuck on rather than cut into the hood.
- minor: Rear side markers: Small red slivers on the rear bumper corners look like loose fragments sitting proud of the surface rather than integrated reflectors. They show clearly in both rear views.
- minor: Exhausts / diffuser: The left exhaust pair pokes out sideways from the diffuser area and looks loosely placed against the fins. The tips are not cleanly set into the bumper.
- minor: Mirrors (top view): The mirror stalks show as thin black sticks projecting well outside the body line, which looks spindly and unattached.
- minor: Paint / overall colour: The flat white body with very little gloss or contrast looks plain and slightly unfinished for a colourful arcade racer. The bronze rims also look somewhat matte.
- minor: Glass proportions (top view): The rear glass is very large compared with the narrow windshield, so the roof reads oddly from above.

**Gemini** (gemini-3.8-flash): fix first, 6/10. The overall pony car proportions, roofline, ducktail, and paintwork are significantly improved, but it cannot be marked ready due to detached floating marker lights at the front and rear corners, as well as a crooked, misaligned exhaust pipe in the rear valance.
- major: Rear bumper / right-rear side marker: In the straight rear view, a red marker light on the car's right side (viewer's left) is floating entirely detached in mid-air off the bumper edge.
- major: Front bumper / left-front side marker: In the front view, an amber side marker prism on the car's left side (viewer's right) is protruding awkwardly out of the bumper seam into thin air.
- major: Exhaust pipes: In the rear cutout on the car's right side (viewer's left), an exhaust pipe is skewed downwards at a crooked angle, misaligned with the rest of the tip assembly.
- minor: Headlights: The three LED blocks in each headlight bucket look like crude, unchamfered solid cubes rather than integrated projector optics or light bars.
- minor: Rear diffuser: Diffuser vertical strakes are very chunky and faceted, lacking the thin, crisp definition expected of track-grade aero.

**OpenAI** (gpt-4.1): ready, 9/10. This model is clean, crisp, and visually striking, with all the intended design updates present and well executed. The body lines are sharp, the window trim and pillar treatment are accurate, and the lighting elements are detailed and modern. The wheels, stance, and paint all read well, and there are no visible geometry or texture issues. It's ready for release.


### Widebody Pony (`ccc_widebody`)

Pictures: ccc_widebody_mf10.jpg, ccc_widebody_mf10_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The body shape, paint, wheels, lamps and tail light bar look good, and the car is close. However, the exhaust tips and diffuser fins at the rear look loose and messy and need rebuilding as clean parts set into the bumper before release. Tidying the hood scoop, the roof-edge trim line and the busy nose profile would lift it further.
- major: Exhaust tips (rear bumper, both sides): The exhausts read as bent, tangled black tubes sticking out of the bumper corners rather than clean round tips set into the diffuser. The left one in particular looks loose and crumpled.
- major: Rear diffuser fins: The fins hang below the bumper as a row of separate black slabs with uneven spacing. From the rear and rear three-quarter views they look tacked on rather than built into the bumper.
- minor: Hood scoop: The scoop is a flat black box with a separate red plate jutting forward at its front edge. It looks stuck onto the hood instead of blended into it.
- minor: Nose in side profile: From the side, the front end is a busy cluster of grey/black protrusions (lamp fangs, splitter, intake edges) that pokes ahead of the fender line. It reads untidy compared with the clean flanks.
- minor: Roof edge / side window trim: In the side view a dark trim line runs along the roof edge from the windshield back onto the deck, well past the glass. It reads like a stray strip rather than window trim.
- minor: Front bumper corners: Small orange marker dots on the lower bumper corners look like isolated specks and do not line up with the lamp pockets.
- minor: Body panels (front fender/door): There are slight waves in the reflections across the front fender and the door front edge. A vertical crease behind the front wheel breaks the smooth surface.
- minor: Top view rear glass: The rear window is a very large flat dark slab that dominates the roof from above. The side glass shows only as thin slivers, so the roof looks mostly glass.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The widebody pony car has good general proportions, but it cannot be released due to floating vertex artifacts sticking out of the bumper corners, headlights protruding past the bodywork without enclosing lenses, and badly clipped exhaust tips inside the diffuser.
- major: front bumper / passenger side fender flare: A stray yellow polygon spike/artifact is floating in mid-air off the side corner of the front bumper.
- major: headlights: The white LED bar segments protrude directly through the fascia and float outside the lamp recesses with no outer protective lens.
- major: exhaust pipes: The exhaust tips on both sides inside the rear diffuser are misaligned, mangled, and clipping clumsily through the diffuser housing and strakes.
- minor: rear bumper / right quarter panel: There is a stray orange artifact protruding from the outer edge of the bumper corner.
- minor: rear diffuser: The vertical diffuser strakes are unevenly spaced, chunky, and exhibit irregular faceting along their lower edges.
- minor: front bumper corners: Lumpy and pinched topology around the lower side air ducts and grille perimeter causes distorted reflection highlights.

**OpenAI** (gpt-4.1): ready, 9/10. This model is cleanly built and visually polished, with crisp body edges, smooth reflections, and well-defined window and trim lines. All the fixes described in the brief are present: the glass and pillar work is tidy, the lamp housings and intakes are sharply cut, and the wheels are properly centered and grounded. No floating parts, holes, or major mesh issues are visible. It's ready for release.

