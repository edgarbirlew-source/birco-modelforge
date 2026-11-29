# Release review: Claude, Gemini and OpenAI

2026-11-29T03:46:22.256Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Tri-Raider | ready, 8/10 | fix first, 6/10 | ready, 9/10 | fix first |
| Sky Hopper | fix first, 6/10 | ready, 9/10 | ready, 9/10 | fix first |

### Tri-Raider (`ccc_triraider`)

Pictures: ccc_triraider_v2.jpg, ccc_triraider_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): ready, 8/10. The Tri-Raider is clean and well built. The wheels sit centred in their arches and on the ground, the hull is smooth, and all the main parts are present and placed sensibly: lift fans, pusher prop, cage, light bar, push bar and lamps. The weapon mounts on the cage also work in game. Only small polish points remain, chiefly the crowded stern where the prop duct meets the rear lift fan, so it can go into the game as it is.
- minor: Rear deck: pusher prop duct vs rear lift fan: The prop duct and its pylons sit right on top of the rear lift-fan ring. In the top view and the in-game rear 3/4 view the two orange rings almost touch, which makes the stern look cramped and slightly cluttered.
- minor: Prop pylon / rudder area (in-game rear 3/4): A black angled strut runs from the duct base down and outward past the rear lift fan. It reads as a loose stick poking out of the deck rather than a clean carbon pylon.
- minor: Hull sides (in-game): With the stripe, seams, intakes and markers removed for the game file, the hull sides are a large plain dark slab. They read flat and boxy next to the detailed cage and tyres, though this matches the stated game-file spec.
- minor: Mudguard mounting: The mudguard struts are hard to see in game. The guards look as if they are glued straight to the hull side rather than standing on struts as described.

**Gemini** (gemini-3.8-flash): fix first, 6/10. The amphibious buggy model has great overall proportions and clean lines, but the inboard mounting strut for the rear pusher fan is broken and floating in mid-air disconnected from the duct. Additionally, the horizontal lift fan ducts appear completely capped flat rather than recessed with fan blades.
- major: Rear ducted fan support strut: In the in-game model (clearly visible in ingame_rear34.jpg), the diagonal brace strut on the inboard side of the rear pusher fan is disconnected and terminates in mid-air without reaching the fan duct shroud.
- minor: Deck lift fans (front and rear): Both the front and rear orange lift fan housings are completely sealed off with flat solid black caps instead of having recessed duct wells with visible rotor blades.

**OpenAI** (gpt-4.1): ready, 9/10. The Tri-Raider looks excellent in-game, with all major features present and well-proportioned. The wheels are properly aligned and sit naturally in their arches, and the overall silhouette is crisp and appealing. The cartoonish, rugged look fits the game's style perfectly. No major defects or visible issues—this is ready for release.


### Sky Hopper (`ccc_skyhopper`)

Pictures: ccc_skyhopper_v2.jpg, ccc_skyhopper_v2_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The Sky Hopper is solid, with sound geometry, wheels seated in their arches, firmly mounted fan pylons and no floating parts. However, the canopy is so dark that the whole new cockpit is invisible. Several lighting and brake details from the detail pass also don't read in the renders. Lighten the canopy glass and strengthen the light and caliper details before release.
- major: Canopy / cockpit: The smoked canopy renders almost opaque black from every angle, including the low front three-quarter and side views. The promised bucket seats, console, dash screens, yoke and roll hoop cannot be seen; only a faint cyan line hints at a screen. Lighten or thin the tint so the interior reads.
- minor: Wheels / brakes: The yellow brake calipers and brake discs are not visible behind any wheel. The rims read as dark multi-spoke discs, and the ten-spoke design is hard to make out against the black tyres.
- minor: Headlamps: The headlamps read as plain white rectangles beside the grille. The three-cell layout and the L-shaped DRL strips do not show up at normal viewing distance.
- minor: Tail lights: The tail lights look like simple red rectangular boxes, not C-shaped light tubes. The full-width tail bar is only a thin, faint red line.
- minor: Body side panels: The doors and flanks are large flat slabs with very faint panel gaps. The raked door edge, fuel flap and chrome handles barely register, so the sides still look sparse for a detail pass.
- minor: Lift fans: The 'glowing' rims read as pale blue-white bands with no visible emission, and the nine blades and stator vanes merge into a grey mesh from most angles.

**Gemini** (gemini-3.8-flash): ready, 9/10. High-quality model that cleanly delivers the requested flying sports car concept. Topology is smooth with clean highlights, panel seams are well-defined, fan assemblies and mounting pylons are structurally sound, and wheels fit the arches properly. Ready for in-game integration.
- minor: canopy glass: The canopy tint is quite dark and reflective, obscuring much of the interior details (roll hoop, console, lit screens) unless viewed under direct bright lighting.

**OpenAI** (gpt-4.1): ready, 9/10. This model is clean, detailed, and visually striking, with all the specified features present and well-executed. The bodywork is smooth, the fans are well-integrated, and there are no visible geometry or texture issues. It is ready for release into the game.

