# Release review: Claude, Gemini and OpenAI

2026-11-29T05:39:28.179Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Hover Racer | fix first, 6/10 | fix first, 4/10 | ready, 9/10 | fix first |

### Hover Racer (`ccc_hover`)

Pictures: ccc_hover_v2.jpg, ccc_hover_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The hull, skirt, canopy and fans are clean and read well as a hover racer, and the workbench model is in good shape. In game, the rear missile mounts put the missiles beside the cockpit, where the noses clip into the canopy frame. Move that mount back onto a clearly visible hump pad before release. Brightening the lamps and giving the ducts a lip colour would also stop them reading as tyres.
- major: Missile mounts (mount_missiles_rear) vs canopy: In game the missiles sit on blocks on the side decks beside the cockpit, not on the hump pad. In the side view the missile nose runs right into the canopy frame base and appears to clip it. The rear of the missile also nearly touches the duct.
- minor: Engine hump behind canopy: In the in-game side and rear views the deck behind the canopy reads as nearly flat. The painted hump with its pad, which the brief says the game file keeps, is hard to make out, so the missiles have nothing clear to sit on.
- minor: Fan ducts (in-game): The dark, deep, glossy ducts with no lip colour read as oversized car tyres, especially in the front 3/4 view. This weakens the hovercraft read; a painted lip or a lighter liner edge would help.
- minor: Headlamps / DRLs (in-game): The nose lamps show only as thin purple slits at the bottom of the nose face. They do not read as lamps.
- minor: Tail lamps (in-game): Only one small red block is visible in the centre of the transom. The tail light bar and paired tail lamps from the workbench model do not come through.
- minor: Rudders: The in-game rudders are flat, slab-like black plates hung on the duct exits. They look heavy and pasted on compared with the workbench version.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Cannot release in this state. The side missile attachment penetrates straight through the canopy glass, the engine hump is missing from the mid-deck, and the fan ducts are missing their mounting pylons/spine and clip directly into the hull.
- major: side missile mount / canopy: The side-mounted missile severely clips and penetrates directly through the transparent canopy glass.
- major: thrust fan ducts and pylons: The twin fan ducts lack the designated pylons and central spine, causing the circular duct shrouds to clip straight into the flat rear deck.
- major: engine hump: The raised engine hump between the cockpit canopy and the thrust fans is missing, leaving the mid-deck awkwardly flat.
- minor: bow deck surface: Wavy, uneven specular shading along the front deck and chamfered perimeter crease under game lighting.

**OpenAI** (gpt-4.1): ready, 9/10. This hover racer model is clean, well-proportioned, and fits the game's visual style perfectly. All major components are present and correctly placed, with no visible floating parts, holes, or geometry errors in the in-game renders. The paint and materials look good under game lighting, and the weapon mounts integrate cleanly. It's ready for release.

