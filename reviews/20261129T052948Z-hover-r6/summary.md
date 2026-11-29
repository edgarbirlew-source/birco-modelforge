# Release review: Claude, Gemini and OpenAI

2026-11-29T05:30:25.429Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Hover Racer | fix first, 6/10 | fix first, 4/10 | ready, 9/10 | fix first |
| Mud Crawler | app error 502 | | | |

### Hover Racer (`ccc_hover`)

Pictures: ccc_hover_v2.jpg, ccc_hover_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The hovercraft itself is well built: the skirt, rub rail, canopy, fans and rudders all sit correctly, and nothing floats or breaks. The main issue is that the game's missiles clip into the fan ducts, so the missile mount needs relocating. The in-game paint should also be brought back to purple and less glossy, and the headlamps and missing hump and intake detail should be made readable in the game file.
- major: Rear missile mount vs fan ducts: In all three in-game shots the side missile's rear half and its grey mount block run into the side of the fan duct and pylon. The missile tail disappears inside the duct in the rear34 and side views. The mount_missiles_rear empty, or the clearance around it, needs moving so the game's missiles sit c
- minor: Paint colour in game: The paint_body default renders as saturated hot magenta/pink with strong glossy highlights on the deck, not the game purple seen in the Workbench renders, and it is not near-matte as specified. The rear deck reads purple while the bow reads pink.
- minor: Headlamps / DRLs in nose face: In game the nose shows only two small pink-tinted slits. The chrome lamp-kit headlamps and DRL strips seen in the Workbench model are not readable, so the front looks blank.
- minor: Engine hump and side intakes: The louvred engine hump behind the canopy and the louvred side intakes on the hull sides are not visible in the in-game side and front34 shots. The deck and flanks look plain and flat compared with the Workbench model, and these parts are not on the list of intentional game-file omissions.
- minor: Rear bomb bracket: The game's rear bomb mount hangs well past the transom and skirt on a long bracket behind the rudders, which looks tacked on. A mount position closer to the hull would read better.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The in-game build fails to carry over the core structural geometry of the v2 model: the engine hump, spine, and pylons are missing, causing the fans to intersect straight into a flat deck. Additionally, the hull shader appears as an over-bright neon magenta that washes out the model's form.
- major: rear deck and engine hump: The engine hump and cooling louvres from the approved model are completely absent in the in-game build, leaving the rear deck as an unfinished, featureless flat slab.
- major: fan duct pylons: Because the engine hump and central spine are missing, the twin thrust fan ducts intersect directly into the flat deck with no mounting pylons or structural support.
- major: hull material and colour: The hull material in-game renders as an oversaturated, glowing neon magenta rather than the intended arcade purple, blowing out specular highlights and obliterating surface contour definition.
- minor: side deck / missile mount: The side missile weapon mount is positioned awkwardly right next to the cockpit canopy, visually clipping and obstructing the driver's side visibility and mirror.
- minor: side cooling vents: The louvred side intakes present on the hull flanks in the Workbench sculpt are missing from the in-game mesh.

**OpenAI** (gpt-4.1): ready, 9/10. The in-game hover racer model looks polished and fits the intended arcade style well. All key elements—twin fans, skirt, canopy, and weapon mounts—are present and correctly placed. Surfaces are smooth, proportions are consistent, and there are no visible floating parts, holes, or major geometry issues. The color and material choices work well for the game environment. This model is ready for release.

