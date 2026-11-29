# Release review: Claude, Gemini and OpenAI

2026-11-29T01:54:30.709Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Sky Hopper | ready, 7/10 | ready, 10/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Hover Racer | fix first, 6/10 | fix first, 6/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Bubble Hover Car | fix first, 4/10 | fix first, 5/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |
| Mud Crawler | app error 502 | | | |
| Amphibious Racer | app error 502 | | | |
| Tri-Raider | fix first, 6/10 | fix first, 5/10 | no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.) | incomplete |

### Sky Hopper (`ccc_skyhopper`)

Pictures: ccc_skyhopper_v2.jpg, ccc_skyhopper_v2_views.jpg

**Claude** (claude-opus-5-5): ready, 7/10. The Sky Hopper v2 is solid: the fans are attached, the wheels sit properly in their arches, and the body is clean, with a clear increase in panel, louvre and intake detail. The main weaknesses are detail that doesn't read: the cockpit is hidden under a too-dark canopy, and the calipers, wheel spokes and C-shaped tail lights are lost. Lightening the canopy tint and brightening the calipers would make the detail pass pay off, but nothing blocks release.
- minor: canopy / cockpit: The smoked canopy is so dark that the seats, dash screens, yoke and roll hoop are almost invisible from every angle, so most of the detail-pass interior work doesn't show.
- minor: wheels / brakes: The yellow calipers and brake discs can't be seen in any view, and the black-on-black spokes read as a dark blob rather than ten distinct spokes.
- minor: tail lights: The tail lamps read as plain rectangular red blocks with a thin bar rather than the C-shaped light tubes described; the reverse bars aren't distinguishable.
- minor: front canards / side markers: The front canards and the amber/red side markers are very small or not visible at game viewing distance.
- minor: fan pylons: The pylons are short and thin under the large fan discs, so the fans look slightly perched rather than solidly mounted from the hero angle, although they do connect.

**Gemini** (gemini-3.8-flash): ready, 10/10. Excellent work. The v2 update resolves all previous detail feedback with crisp panel lines, properly centered wheels, clean ducted fan mounts, clear cockpit details, and flawless surface shading across all views. The asset is fully ready for the game.


**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Hover Racer (`ccc_hover`)

Pictures: ccc_hover_v2.jpg, ccc_hover_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The model itself is clean and on-brief, with a good hull, rub rail, skirt and fans and no holes or floating parts on the Workbench renders. In the game, though, the rear missile mount puts the weapon beside and into the left fan duct, and the craft hovers visibly too high above the track. Fix the mount empties and the ride height, and ideally the opaque canopy and over-magenta glossy paint, before release.
- major: Rear missile mount (mount_missiles_rear): In ingame_front34 and ingame_side the missile and its olive mount block sit out beside the left fan duct instead of on the hump pad. The missile body crosses in front of and into the duct ring, and the bomb at the rear corner hangs off the transom edge. The empty looks misplaced or wrongly scaled fo
- major: Ride height / skirt: In-game the whole craft hovers well clear of the road, with the shadow clearly detached under the skirt in ingame_front34 and ingame_rear34. A hovercraft skirt should sit on or just above the surface, so it reads as floating rather than riding on a cushion.
- minor: Canopy glass: In-game the canopy renders as an opaque, mirror-like grey dome. The seats, yoke and dash are invisible and the 'see-through glass' reads as solid chrome.
- minor: Paint colour and finish: In-game the hull renders as hot magenta-pink fading to purple at the transom, not the game purple seen on the Workbench. It also shows strong glossy highlights despite the stated near-matte game paint.
- minor: Gun / weapon blocks behind canopy: The yellow-green box and gun barrel above the hump and fan spine look like they sit loosely on top without a clear pad, and partly overlap the fan pylons.
- minor: Skirt shading: In close side views the skirt fingers read as soft, blobby lumps with patchy brown highlights rather than crisp finger segments.

**Gemini** (gemini-3.8-flash): fix first, 6/10. While the overall silhouette, ducted fans, and skirt read well in-game, the interior mesh clipping through the transparent canopy bubble must be resolved, and the normal shading along the front deck chamfer needs smoothing before release.
- major: canopy glass: An interior polygon (roll cage or seat frame) is clipping directly through the glass on the left/upper side of the bubble canopy, visible as an opaque dark geometric patch.
- minor: front hull deck chamfer: Severe normal smoothing artifacts and faceted vertical striations appear in the specular highlight along the forward right and left curved perimeter edges.
- minor: side weapon mount clearance: The missile launcher mount sits flush against the deck and its rear fins closely crowd or intersect the ducted fan housing.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Bubble Hover Car (`ccc_bubble_car`)

Pictures: ccc_bubble_car_v2.jpg, ccc_bubble_car_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 4/10. The Workbench model is attractive and on-brief, but the in-game file has real defects. These are an opaque dome with headrests poking through it, a broken-looking headlamp and nose bumper, and weapon mounts that clip the fin or sit in the wrong place. Fix the canopy transparency or cabin clearance, the lamp and bumper geometry, and the mount empties before release.
- major: Glass bubble (in-game): In-game the dome draws as solid opaque light blue, so the cream cabin, seats, dash and wheel are invisible. The bubble reads as a plain blob instead of a see-through canopy.
- major: Seat headrests / cabin vs. dome (in-game): Small red shapes appear on the dome surface at the upper rear in the rear-3/4 and side shots. They look like seat headrests poking through the canopy shell.
- major: Headlamps (in-game front 3/4): The front headlamp renders as a crumpled white, jagged patch on the hull edge, not a clean round lamp. It looks broken or z-fighting.
- major: Chrome nose bumper (in-game side and front 3/4): The bumper sticks out past the nose as a bent hook or loop, with messy geometry at the stays. It does not sit as a tidy bumper on three stays.
- minor: Equator crease / hull rim (in-game side): The crease line reads as a broken, dashed and wavy line along the side, and the outline is ragged near the nose. It is not one crisp edge.
- minor: Hover pads (in-game): The pads render as plain chrome discs with no visible glow. The front-centre pad looks detached below the hull with a visible gap.
- major: Weapon mounts (in-game): The rear missile sits over and clips into the red fin. The front gun block appears behind or on top of the dome instead of at the nose, so mount_gun_front and mount_missiles_rear look misplaced.
- minor: Paint (in-game): The finish is a very bright, saturated cyan with strong specular highlights. That clashes with the requested near-matte paint and flattens the shape.

**Gemini** (gemini-3.8-flash): fix first, 5/10. While the workbench concept and turnaround look fantastic, the in-game export suffers from a broken canopy shader with interior sorting glitches and a severely mangled front-right headlight mesh that must be fixed before release.
- major: Canopy / Cockpit: In-game, the transparent bubble canopy material renders as an opaque milky blue dome rather than clear glass, and the red seat interior has severe sorting/clipping artifacts visibly poking through the canopy geometry.
- major: Right front headlight: In the in-game front-three-quarter render, the front right headlight appears collapsed or corrupted into a crumpled, faceted polygon cluster rather than a clean round lens.
- minor: Front bumper: The front chrome nerf bar/bumper appears disjointed and awkwardly floating off the lower hull in the in-game view.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)

### Tri-Raider (`ccc_triraider`)

Pictures: ccc_triraider_v2.jpg, ccc_triraider_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The Workbench model is well built and detailed, and the shape, cage, fans, prop and wheels all sit correctly. The in-game file does not match its own spec: the paint renders glossy rather than near-matte, and the mudguards and lower hull are not carbon-black, which makes the buggy look like one shiny blob. Fix the game materials and check clearance between the missile mount and the prop duct before release.
- major: Hull paint (in-game): The game file is meant to use charcoal near-matte paint, but all three in-game shots show a high-gloss navy finish with hot specular streaks along the sides and fenders. Either the material roughness is wrong or the paint-slot default was not applied.
- major: Mudguards (in-game): The spec says carbon-black mudguards in the game file, but they render in the same glossy blue body paint. They pick up bright white highlights and lose the intended contrast against the hull.
- minor: Lower nose, underside and rear engine deck (in-game): These are meant to be carbon-black but are indistinguishable from the body paint. The hull reads as one flat glossy slab, and the raked bow and chines are hard to read.
- minor: Rear missile mount vs prop duct (in-game): In the front-three-quarter and rear-three-quarter shots, the game's missile sits right against the pusher duct and prop hub and appears to intersect the duct ring. The mount_missiles_rear empty, or its clearance to prop_rear, needs checking.
- minor: Front lift fan (in-game): The front duct shows only an orange ring around a flat dark well. No rotor blades are visible, so rotor_lift_front looks missing or buried too deep to read.
- minor: Stern rudder/pylon area (in-game side view): A flat grey untextured block sits under the prop duct beside the missile and looks like placeholder geometry rather than the carbon pylons.
- minor: Tyres (Workbench): In the front and rear views the tyres stick out noticeably past the mudguard edges, so the guards look slightly undersized for the 2.53 m width spec.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The Tri-Raider has great overall proportions and concept silhouette, but the in-game build suffers from severe shading pinching on the mudguards, floating wheels with no axles, and hardpoint clipping through the roll-cage lights. Needs cleanup before release.
- major: Mudguards / Fenders: Severe normal smoothing artifacts and pinched topology cause warped, dented-looking specular reflections across the curved surfaces in-game.
- major: Wheel assemblies / Axles: The wheels completely lack suspension arms, axles, or hub connections to the hull, leaving them floating unsupported beside the body.
- major: Front weapon mount / Light bar: The mount_gun_front hardpoint places the machine gun base directly clipping through the auxiliary spotlights on the front roll-cage hoop.
- minor: Rear wheel arches: Rear wheels are noticeably off-centre in the mudguard arches, shifted too far forward with tight clearance at the front edge.
- minor: Windscreen: Windshield glass suffers from faceted/diagonal shading errors in front three-quarter view and is completely invisible in side profile.

**OpenAI**: no answer (HTTP 429: You have no credits remaining. Add credits to continue using the API at https://platform.openai.com/settings/organization/billing/.)
