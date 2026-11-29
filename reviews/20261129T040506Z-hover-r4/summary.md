# Release review: Claude, Gemini and OpenAI

2026-11-29T04:06:38.101Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Hover Racer | ready, 7/10 | fix first, 5/10 | ready, 9/10 | fix first |
| Mud Crawler | fix first, 6/10 | fix first, 4/10 | ready, 9/10 | fix first |
| Amphibious Racer | ready, 8/10 | ready, 10/10 | ready, 9/10 | all three ready |

### Hover Racer (`ccc_hover`)

Pictures: ccc_hover_v2.jpg, ccc_hover_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): ready, 7/10. The Hover Racer builds and draws correctly in-game: the fans, ducts, rudders, canopy and skirt are solid, with no floating parts, holes or flicker. The main weaknesses are a glossy over-bright magenta paint and some v2 details (side louvres, headlamps, tail bar) that are lost or very faint in the game file. It can ship, but tone down the paint shine and check the missile mount position.
- minor: Hull paint (in-game): The paint draws as a hot, glowing magenta-pink with strong specular hotspots on the deck and nose. It is not the near-matte game purple seen on the Workbench model, so it looks over-saturated next to the rest of the scene.
- minor: Hull sides and engine hump (in-game): The louvred side intakes and hump louvres seen on the Workbench model are not visible in the in-game side view. The hull flank and hump read as plain blank slabs, so the in-game model loses much of the v2 detail.
- minor: Nose headlamps (in-game): The headlamps show only as thin dim purple strips in the nose face, with no clear lamp lenses. From the front the nose looks blank.
- minor: Transom tail lamps (in-game): Only a small single red lamp is visible on the transom. The described tail light bar does not read in-game.
- minor: Side missile mount: The game's missile and its grey bracket sit beside the cockpit and overlap the canopy rim, not on the hump pad (mount_missiles_rear). Check the empty's position or whether the game uses it.
- minor: Whip antenna: The antenna on the fan spine, visible in the Workbench renders, is not visible in any in-game shot.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The game-ready build has lost its fan support pylons, leaving the heavy propulsion ducts floating above the hull. Additionally, the weapon placements cause severe clearance issues with the steering rudders and side mirror, and the front lights appear untextured.
- major: thrust fan ducts: In the game build, the twin fan ducts are floating in mid-air above the rear deck; the mounting pylons and connecting spine visible in the workbench render are completely missing.
- major: rear bomb mount and left thrust fan rudders: The bomb rack is mounted directly behind the left fan exhaust, blocking the airflow and physically intersecting/interfering with the rudder swing range.
- minor: headlamps: The front lighting recesses appear as dark, untextured hollows with no visible lens geometry, DRL textures, or reflectors.
- minor: side missile mount: The green weapon bracket is placed flush against the side of the canopy, clipping awkwardly into the body and completely obstructing the right wing mirror.
- minor: front deck and bow normals: Specular highlights reveal noticeable pinching and wavy shading across the chamfered deck edge and nose curve.

**OpenAI** (gpt-4.1): ready, 9/10. The in-game model is clean and visually striking, with all major features present and well-proportioned. The skirt, hull, fans, and canopy are all solid and well-integrated, and the wheels (fans) are centered and not floating. No visible holes, gaps, or floating geometry. Colours and materials look correct for the game style. Ready for release.


### Mud Crawler (`ccc_crawler`)

Pictures: ccc_crawler_v2.jpg, ccc_crawler_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The Workbench model is solid and well detailed, and the game version keeps the right silhouette, proportions and wheel placement. However, the in-game tub side shows lumpy, faceted shading, and the shelves look split into planks. Fix the hull normals and smoothing, merge the shelf surfaces, then it should be ready.
- major: Tub side panel between the wheels (in-game side view): The flat side of the tub shows blotchy, dimpled, faceted shading where it should be a clean slab. It looks like bad normals or uneven tessellation on the crowned panel, and it is very visible from the side.
- minor: Mudguard shelves (all in-game views): The shelves render as separate planks with visible cross gaps and lines. This contradicts the 'no seams' game build and reads as a broken or segmented mesh rather than a flat shelf.
- minor: Wheel hubs (in-game front34 and rear34): At three-quarter angles the rims read as empty chrome rings over a dark hollow, with the hub cap barely visible. They look unfinished compared with the Workbench wheels.
- minor: Shelves vs cab colour (in-game front34): The shelves read noticeably paler and whiter than the cab and tub, although paint_body is meant to cover all three evenly.
- minor: Rear face (in-game rear34): The rear face is a blank wall with only the tail lamps. Even without seams, the rear door shape is not readable, so the stern looks plain next to the front.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The left wing mirror is completely unattached and hovering in empty space, and the central tub hull suffers from broken surface normals causing heavy diagonal shading artifacts in-game. Fix the floating mirror mount and smooth the tub normals before release.
- major: driver-side (left) wing mirror: The mirror is floating completely detached in mid-air off the A-pillar/cab with no mounting arm or bracket connecting it to the vehicle body (visible across both Workbench and in-game renders).
- major: tub side panel: Severe normal and smoothing artifacts cause an ugly, jagged diagonal diamond/faceted pattern across the flat vertical hull between the wheels in the in-game model.
- minor: mudguard shelves: The flat horizontal mudguard shelves in the in-game model are broken into segmented planks with harsh visible seams and slits across the surface rather than being a clean continuous plate.

**OpenAI** (gpt-4.1): ready, 9/10. The in-game model is clean, crisp, and visually robust, with all major shapes and proportions correct for the Mud Crawler's intended look. The wheels are well-centered in their arches, and there are no visible floating parts, holes, or major geometry issues. The simplified game version omits small details like seams, handles, and tread plates, but this is consistent with the game's style and the provided brief. Ready for release.


### Amphibious Racer (`ccc_amphib`)

Pictures: ccc_amphib_v2.jpg, ccc_amphib_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): ready, 8/10. The Amphibious Racer is clean and well built. The wheels sit centred in their arches, the hull, windscreen, lamps, prop and rudder all sit where they should, and there are no floating parts or holes. Only small polish points remain, such as the over-bright cyan, the low-hanging arch liners and a crowded missile mount, so it is fine to ship as is.
- minor: Teal body paint (in-game): The near-matte teal looks very bright cyan under the game lighting. Large flat areas of the bonnet and rear deck lose most of their shading, so the body form reads flatter than in the Workbench render.
- minor: Wheel tunnel liners: The black arch liners hang below the yellow hull line at the rear edge of each arch, reading like stubby mud flaps. This is clearest in the side view.
- minor: mount_missiles_rear placement: The game's missile pod sits tight against the left seat back and roll-bar upright and visually crowds the cockpit. It does not clearly clip, but a little more clearance would read cleaner.
- minor: Seat backs: In side profile the seat backs stand as tall, thin white slabs that rise above the windscreen and nearly reach the roll bar, which looks slightly stiff.

**Gemini** (gemini-3.8-flash): ready, 10/10. The amphibious racer translates cleanly into the game engine. The two-tone teal and yellow hull is smooth and vibrant, wheel arches and ride height are properly aligned with all four wheels grounded, and the weapon hardpoints (machine gun on the roll bar, flank missile, and stern depth charge rack) fit neatly onto the chassis without clipping.


**OpenAI** (gpt-4.1): ready, 9/10. The in-game model is clean and visually appealing, with all major features present and no visible geometry or texture issues. Wheels are well-placed and centered, and the hull shape is smooth and consistent. The simplified game version omits some fine details from the Workbench model, but this is intentional and does not affect the overall quality for gameplay. Ready for release.

