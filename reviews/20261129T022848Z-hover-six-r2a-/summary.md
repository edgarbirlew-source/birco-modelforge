# Release review: Claude, Gemini and OpenAI

2026-11-29T02:30:26.463Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Sky Hopper | app error 502 | | | |
| Hover Racer | app error 502 | | | |
| Bubble Hover Car | fix first, 5/10 | fix first, 5/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Tri-Raider | fix first, 6/10 | ready, 8/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |

### Bubble Hover Car (`ccc_bubble_car`)

Pictures: ccc_bubble_car_v2.jpg, ccc_bubble_car_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The Workbench model is clean and charming and matches the brief, but the in-game file is not ready. The bubble renders opaque, which hides the whole cabin, and the rear missile mount drives the weapon into the canopy and fin. Fix the glass transparency in the game export and move mount_missiles_rear, then check the pad glow, headlamps and tail lights.
- major: Glass bubble canopy (in-game): In all three in-game shots the bubble draws as an opaque, solid pale-blue dome. The cream cabin, red seats, wheel and dash cannot be seen, so the car's signature feature reads as a blank blob. The glass material or transparency is not surviving the --game export.
- major: Rear missile mount (mount_missiles_rear): The game's missile rack sits too far forward and high. In ingame_rear34 the missile and its rack cut into the bubble, and in ingame_side the rack overlaps the red fin. The empty needs moving back or up so the weapon clears the canopy and fin.
- minor: Hover pads (in-game): The four pads render as plain chrome pucks with no visible glow, unlike the glowing pads in the brief and the Workbench render. Their housings also read as separate discs hanging under the dark hull rather than built into it.
- minor: Headlamps (in-game): In ingame_front34 the left headlamp shows as a blotchy white smudge on the rim rather than a clean round lamp.
- minor: Equator crease and outline (in-game): The outline along the equator and canopy sill draws as broken, wobbly dashes in the side and rear views. This makes the rim look lumpy rather than one crisp crease.
- minor: Nose bumper (in-game): The chrome bumper loop sticks out well ahead of and below the nose and reads as a detached hoop. Its three stays are not visible.
- minor: Tail light bar (in-game): The wrap-round red tail light bar is not visible in the in-game rear three-quarter view.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The model has great retro-space styling in the source renders, but the in-game export breaks the transparent canopy shader and places the rear missile mount where it clips straight into the bubble canopy.
- major: bubble canopy: In the game build, the bubble canopy material is completely opaque cyan instead of transparent glass, entirely hiding the cockpit interior, seats, steering wheel, and any seated character.
- major: mount_missiles_rear / missile launcher: The missile launcher mount position causes the missile rack geometry to clip directly through the rear surface of the canopy bubble.
- minor: headlamps and nose perimeter: The in-game headlamps render with severe blown-out white shading and jagged dark outline artifacts breaking through the surrounding bodywork.
- minor: front bumper: The tubular nose bumper sits at an awkward downward angle and appears detached from the hull on the sides in the in-game view.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Tri-Raider (`ccc_triraider`)

Pictures: ccc_triraider_v2.jpg, ccc_triraider_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The Workbench model is clean and well detailed, with no floating parts, and the wheels sit properly in the arches. The in-game file has two issues to fix before release: the rear missile mount crowds or clips into the pusher prop duct, and the paint is glossy navy rather than the specified charcoal near-matte, with no carbon-black mudguards or underside. Fix the mount clearance and the game-file materials, then re-check.
- major: mount_missiles_rear / pusher prop duct: In ingame_front34 and ingame_rear34 the game's missile, hung from the rear cage hoop, runs back beside the stern and its finned tail overlaps the lower left of the orange prop duct and pylon area. It appears to clip into the duct ring and sits right against the rudder vanes. The mount needs to move 
- major: Paint / material (game file): The spec calls for charcoal near-matte paint, but in game the hull and mudguards render as glossy dark navy with strong mirror-like reflections. This does not match the intended satin or near-matte look.
- minor: Mudguards, underside, lower nose, rear engine deck: The spec says these should be carbon-black in the game file. In all three in-game shots the mudguards are the same glossy blue as the hull, and the lower nose and underside show no carbon-black split either.
- minor: Hull sides: With the stripe, seams and intakes removed in the game file, the hull side reads as a large flat featureless slab in ingame_side. The raked bow and chines barely show, so the body looks plain next to the detailed cage and wheels.
- minor: Rear lift fan: In game the rear deck fan is almost completely hidden under the missile and the green bomb. The front-and-rear lift-fan identity is lost from most angles.

**Gemini** (gemini-3.8-flash): ready, 8/10. Solid, functional asset that translates cleanly from workbench to game engine. Ground contact, wheel centering, and integration with the game's weapon attachment points are all well executed.
- minor: mudguards: Noticeable pinching and faceted specular shading highlights along the curved contours of the wheel arches in the in-game shader.
- minor: front bumper lights: Bumper spotlight lenses appear flat and dull compared to the clean workbench render.
- minor: lift fan recesses: The front deck fan well renders as a flat black fill without visible internal fan blades or hub depth.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)
