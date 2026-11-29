# Release review: Claude, Gemini and OpenAI

2026-11-29T05:33:25.877Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Mud Crawler | ready, 7/10 | fix first, 3/10 | ready, 9/10 | fix first |

### Mud Crawler (`ccc_crawler`)

Pictures: ccc_crawler_v2.jpg, ccc_crawler_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): ready, 7/10. The Mud Crawler reads clearly and charmingly in game. The wheels sit centred and grounded under the shelves, the snorkel, mirror, light bar, bumper, winch and lamps are all in place, and nothing is floating or poking through. The only visible flaw is faceted, plank-like shading on the crowned mudguard shelves, which is worth smoothing in a later pass but doesn't block release.
- minor: Mudguard shelves (in-game file): The crowned shelf tops shade as a row of flat strips with visible lines between them, on the front and rear shelves and along the side edge. They read like separate planks or decking rather than one smooth pressed panel. The crown needs more segments or smoothed normals.
- minor: Roof rack cargo (in-game): With the game's gun and missile mounts fitted, the jerry can and rolled tarp are hidden or barely readable. The rack looks sparse from the side.
- minor: Cab rear glass (in-game rear view): The rear window is a very wide, shallow slot sitting close under the roof line. It looks slightly heavier and less tidy than the framed side glass.

**Gemini** (gemini-3.8-flash): fix first, 3/10. Cannot release in this state. The left wing mirror is floating detached in mid-air, the mudguard geometry triggers unsightly black seam lines across the fenders under the game shader, the headlights are reduced to flat blank discs, and the game build pipeline has stripped almost all detail from the v2 pass. Fix the floating mirror, unify the fender mesh to avoid shader seam artifacts, restore proper headlight lenses, and ensure intended v2 mesh detailing carries through to the in-game export.
- major: left side wing mirror: The wing mirror on the driver/left side is detached and floating in mid-air in the model render, and sits on an awkward, disconnected stem in-game.
- major: mudguard shelves: The polygon topology on the mudguard shelves is segmented and non-planar, causing the in-game cel/edge-detection shader to draw harsh black transverse seam lines across every polygon edge, making the fenders look like slatted decking. The shelves also appear wafer-thin and completely unsupported.
- major: front headlights: In the game build, the headlights have lost their 3D housing, reflectors, and glass lenses, showing up as flat, lifeless yellowish discs protruding from the front panel.
- major: body detailing / game build pipeline: The game-ready build strips out virtually all intended v2 detail pass assets (winch, tow rings, rear access ladder, mud flaps, wipers, tread plates, door seams, and hinges), leaving the vehicle looking unfinished and severely degraded compared to the source model.
- minor: roof rack / weapon mount: The missile launcher assembly on the roof rack clips directly through the light bar and rack frame, while the rear bomb tray awkwardly intersects the rear bumper tube.

**OpenAI** (gpt-4.1): ready, 9/10. This model is clean, bold, and visually robust, perfectly fitting the game's style and the Mud Crawler's intended look. All major features are present and well-proportioned, with no visible floating parts, holes, or major geometry issues. The in-game version is simplified as described, but nothing essential is missing or broken. Good to go!

