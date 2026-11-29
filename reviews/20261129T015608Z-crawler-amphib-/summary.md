# Release review: Claude, Gemini and OpenAI

2026-11-29T01:56:52.764Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Mud Crawler | fix first, 6/10 | fix first, 5/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Amphibious Racer | fix first, 5/10 | fix first, 4/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |

### Mud Crawler (`ccc_crawler`)

Pictures: ccc_crawler_v2.jpg, ccc_crawler_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The Workbench model is clean and well detailed, and the in-game silhouette, wheels, snorkel, bumpers and light bar all read well. The game file is not ready yet: the cab side glass is missing and shows as painted panels, and the tub flanks show lumpy, faceted shading. Fix those two problems and check the shelf banding, the hollow-looking wheel faces and the washed-out sand colour before release.
- major: Cab side windows (in-game): In all three in-game shots the cab side windows show only as thin outlined panels in body paint, with no dark glass. The Workbench model has glazed side windows, and the brief calls for side glass. The glass material seems to be missing or swapped for paint_body on the sides, so the cab reads as a w
- major: Tub side panels between the wheels (ingame_side): The flank of the tub has blotchy, lumpy shading with a faceted, hammered look, instead of the gentle crown described. This looks like bad normals or too much crowning on a low-density mesh, and it is very visible at the side camera angle.
- minor: Mudguard shelves (in-game): The shelves render as a row of separate strips with dark lines between them, like planks, rather than one flat slab. With seams removed from the game file this banding looks like faceting or split-normal artefacts. At the outer ends the strips step slightly unevenly.
- minor: Wheel faces (ingame_front34 / rear34): From three-quarter angles the outer face shows only a bright rim ring around a dark, empty-looking hole; the spoked hub is only visible from straight side-on. The hub is recessed too deep or culled at angles, so the wheels look hollow.
- minor: Paint colour (in-game): The default 'expedition sand' reads as pale lemon yellow in the front34 and side shots, and only as sand in the rear34 shot. The near-matte paint is washing out under game lighting.
- minor: Tyre lugs (in-game): The tread lugs read as separate small blocks studded around the tyre with dark gaps between them, rather than a continuous lugged tread. The tyres look spiked rather than mud tyres.

**Gemini** (gemini-3.8-flash): fix first, 5/10. Cannot release yet. The left wing mirror is floating completely detached from the cab, the side window panels are missing their glass material (rendered as solid yellow body paint), and the lower tub side has broken shading and faceted triangulation artifacts.
- major: left side mirror (vehicle left / viewer right in front view): The mirror stalk does not connect to the cab A-pillar; the entire mirror assembly is floating in mid-air.
- major: cab side windows: The side windows are filled with the opaque yellow body paint material instead of the glass shader used on the front windscreen and rear window.
- major: tub hull side panel: Severe diagonal faceting and broken normal shading artifacts are clearly visible across the flat vertical side wall between the wheels.
- minor: roof weapon mount / roof rack: The game-mounted missile assembly penetrates and clips straight through the roof rack bars and cargo.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Amphibious Racer (`ccc_amphib`)

Pictures: ccc_amphib_v2.jpg, ccc_amphib_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The design, proportions, wheel placement, arches and two-tone livery all read well, and the wheels sit correctly in their tunnels. However, the in-game file shows heavy vertical streaking across the teal paint that would be obvious in every race, so the normals or smoothing on the game export need fixing. Tidy the yellow bleed on the bow and the glass reflections at the same time, then it should be ready.
- major: Teal body sides and rear deck (in-game file): Strong vertical streaks run down the doors, front wings and rear quarters in all three in-game shots, like hair or stretched texture. It looks like broken or split normals or shading artifacts from the dense hull stations, not near-matte paint, and it is the most visible thing on the car.
- minor: Bow face above the front bumper (in-game): The yellow lower hull spills up into a blotchy crescent on the bow, above the black strake. The yellow-to-teal edge is soft and patchy instead of a crisp hull crease, so the nose looks smeared.
- minor: Windscreen (in-game): The glass shows large blocky, faceted reflections, so it reads as crumpled foil rather than a clean wrap-round screen.
- minor: Seats (in-game): The seats render as flat bright white with little shading or teal piping visible, so they look unfinished next to the Workbench version.

**Gemini** (gemini-3.8-flash): fix first, 4/10. While the base concept and proportions match an amphibious runabout, the in-game export suffers from critical shading bugs: the entire hull side exhibits ugly vertical normal pinching, and the windshield has broken, faceted geometry shading.
- major: hull bodysides: Severe vertex normal / smoothing artifacts create prominent dark vertical stripes and pinching along the turquoise side flanks above the chine line in-game.
- major: windscreen glass: In-game windshield displays heavily faceted polygons and broken reflection normals rather than a clean, smooth curved surface.
- minor: rear weapon rack / stern screw: The rear bomb rack mount intrudes directly into the space of the rudder and propeller assembly.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)
