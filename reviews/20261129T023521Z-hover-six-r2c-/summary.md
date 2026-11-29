# Release review: Claude, Gemini and OpenAI

2026-11-29T02:36:05.506Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Sky Hopper | ready, 7/10 | ready, 9/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Hover Racer | fix first, 6/10 | fix first, 5/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |

### Sky Hopper (`ccc_skyhopper`)

Pictures: ccc_skyhopper_v2.jpg, ccc_skyhopper_v2_views.jpg

**Claude** (claude-opus-5-5): ready, 7/10. The Sky Hopper is solid: the fans sit firmly on their pylons, the wheels are seated and centred in their arches, and the body is smooth with no floating parts or visible holes. Some of the v2 detail barely reads in renders, including the cockpit behind the very dark canopy, the hidden brake calipers and the rectangular rather than C-shaped tail lights. It can ship, but lightening the canopy tint and making the calipers and tail light shape more prominent would make the detail pass pay off.
- minor: Tail lights: Rear lamps read as flat red rectangles with a thin red bar rather than the specified C-shaped light tubes; the shape is lost at game distance.
- minor: Wheels / brakes: The yellow calipers and brake discs are not visible in any view, so the wheels read as plain black multi-spoke rims.
- minor: Canopy / cockpit: The smoked canopy is so dark that the cockpit detail (seats, dash screens, yoke, roll hoop) is effectively invisible, and the glass reads as a solid black cap from most angles.
- minor: Lift fan rims: The glowing fan rims read as pale grey-white rather than clearly emissive, so they lack the intended punch.
- minor: Front canards / side markers: The canards and the amber and red side markers are tiny or hard to make out, adding little to the silhouette.

**Gemini** (gemini-3.8-flash): ready, 9/10. High-quality model that meets all design requirements. Geometry is clean and smoothly shaded, panel lines and vents are sharp, ducted fan pylons are firmly integrated into the fenders/haunches, and wheels sit correctly on the ground plane with balanced arch clearance. Ready for in-game integration.


**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Hover Racer (`ccc_hover`)

Pictures: ccc_hover_v2.jpg, ccc_hover_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The hovercraft is well built and clearly reads as the intended twin-fan racer. The Workbench render is close to ready. In the game, though, it hovers far above the track, so fix the origin or ride height first. Also tone down the glossy, over-saturated magenta paint and clean up the white vent streaks and the glow artefacts under the nose.
- major: Whole vehicle / skirt ride height (in-game): In all three in-game shots the skirt sits well clear of the asphalt, with the shadow far below. A hovercraft should ride on its skirt with only a thin cushion gap, so it reads as floating. Check the model's origin and the skirt-bottom position against the game's hover height.
- minor: Hull paint (in-game): The game file should have near-matte paint, but the paint renders as a very saturated hot magenta with strong glossy highlights and blown-out patches on the deck and nose. It drifts from the game purple of the Workbench model.
- minor: Louvred side intakes near the bow (in-game): The louvres show as thin white diagonal scratches on the magenta sides. They read like texture glitches rather than vents.
- minor: Skirt (in-game): The finger segments are barely readable. The skirt shades as a smooth, slightly lumpy black tube with soft blotchy highlights rather than distinct rubber fingers.
- minor: Nose headlamps / DRL (in-game front34): Pale triangular glow shapes appear under the nose lamps where they meet the rub rail. They look like stray geometry or a lamp-glow artefact rather than DRL strips.
- minor: Rudder hinge rods (Workbench top view): Small purple spikes poke out behind the fan ducts past the transom. They look like loose pins.
- minor: Tail light bar (in-game rear): Only two separate red lamps are visible. The tail light bar across the transom from the v2 detail pass does not read in-game.

**Gemini** (gemini-3.8-flash): fix first, 5/10. While the overall silhouette and workbench design look solid, the in-game asset suffers from severe normal shading ripples along the front fenders, deformed geometry beneath the front rub rail, and severe collision clipping between the weapon mounts and the fan shrouds.
- major: front hull shoulder / chamfer: Severe vertical shading artifacts and ribbed normal distortions along the upper curved edge forward of the cockpit, visible under track lighting.
- major: front nose under rub rail: Broken, jagged geometry and dark crumpled polygon artifacts protruding downwards between the headlights and skirt.
- major: weapon mounts / fan ducts: The side-mounted missile rack and missile body clip directly through the front rim and housing of the thrust fan ducts.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)
