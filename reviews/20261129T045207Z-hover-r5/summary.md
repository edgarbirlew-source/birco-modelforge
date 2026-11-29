# Release review: Claude, Gemini and OpenAI

2026-11-29T04:54:12.379Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Hover Racer | fix first, 6/10 | fix first, 4/10 | ready, 9/10 | fix first |
| Mud Crawler | ready, 7/10 | fix first, 6/10 | ready, 9/10 | fix first |
| Tri-Raider | ready, 7/10 | fix first, 5/10 | ready, 9/10 | fix first |
| Sky Hopper | ready, 7/10 | ready, 9/10 | ready, 9/10 | all three ready |

### Hover Racer (`ccc_hover`)

Pictures: ccc_hover_v2.jpg, ccc_hover_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The hovercraft itself is well built: the hull, rub rail, skirt, canopy and twin fans all read cleanly and look finished. The weapon mount empties need fixing before release, because the missiles clip the canopy and their bracket floats off the hull side instead of sitting on the hump pad. Also tone down the paint gloss and saturation in the game file and check that the tail and head lamps show.Ref: in-game paint is far more magenta than the purple workbench renders.
- major: Missile mount (mount_missiles_rear): In-game the missile sits on the side deck right beside the canopy instead of on the engine-hump pad behind the cockpit. In the side and front-3/4 views the missile body overlaps the canopy edge and windscreen mirror, and the hump pad is left empty.
- major: Missile bracket: The grey and olive bracket plates under the missile hang down past the deck edge and float against the hull side, clearly visible in the front-3/4 and side shots. They look detached and poking out rather than mounted.
- minor: Rear weapon on transom: The green bomb and black bracket stick well out past the transom and fan rudders and look cantilevered in mid-air with no visible attachment to the hull.
- minor: Hull paint: In-game the paint reads as bright, glossy neon magenta with blown-out highlights on the deck, not the near-matte game purple the brief describes. The upper hull loses its shape in the side view.
- minor: Tail lamps: Only a single small red lamp is visible on the transom in-game. The v2 tail light bar across the transom does not read.
- minor: Headlamps / DRLs: The nose lamps show only as small purple-tinted slots in-game and do not read as headlamps.
- minor: Gun mount (mount_gun_front): The gun pedestal appears offset toward one side of the bow rather than sitting on the centred bow hatch shown in the workbench top view.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The in-game build suffers from severe smoothing artifacts across the bow, heavily faceted fan shrouds, blown-out hull materials, and a missile hardpoint that clips straight into the cockpit canopy glass rather than sitting on the intended engine hump pad.
- major: side missile mount / canopy: The side missile bracket is improperly positioned and clips directly into the clear canopy glass and frame next to the cockpit instead of utilizing the intended rear hump mount.
- major: front bow deck: Severe vertex normal smoothing issues cause ugly, uneven specular pinching and a melted, lumpy appearance across the nose and front deck chamfers.
- major: thrust fan shrouds: The outer rims of the large ducted fan cowlings show noticeable low-poly faceting, and the housings clip into the rear deck and engine hump without visible mounting pylons.
- minor: engine hump: Lacks the crisp edges, intake louvres, and definition present in the workbench model, appearing as a featureless, mushy pill shape.
- minor: hull material / color: The in-game shader material is blown-out, hypersaturated neon magenta with unnatural specular hotspots that obliterate surface details compared to the workbench purple finish.

**OpenAI** (gpt-4.1): ready, 9/10. The in-game model looks clean and polished, with all major features present and well-proportioned. The skirt, fans, canopy, and weapon mounts are all correctly placed and there are no visible floating, missing, or broken parts. The paint and materials suit the game's style. This is ready for release.


### Mud Crawler (`ccc_crawler`)

Pictures: ccc_crawler_v2.jpg, ccc_crawler_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): ready, 7/10. The crawler is clean and well proportioned, and I found no major defects in the in-game shots: tyres sit centred under the shelves and touch the ground, the cab, snorkel, light bar, bumpers and lamps are all in place, and the weapon mounts sit sensibly. The shelves look like slatted planks rather than smooth steel, and the paint reads a bit pale yellow in bright light. Both are worth tidying but neither blocks release.
- minor: Mudguard shelves (in-game): The shelves render as rows of separate slats with visible dark gaps between them, so they read as wooden decking rather than flat steel mudguard shelves. This contradicts the 'no seams' game-file spec. It is most visible in the rear three-quarter and side shots.
- minor: Paint (in-game): In the front three-quarter shot the body reads as a pale butter yellow rather than expedition sand, while the rear shot reads properly tan. The paint value may be slightly too light or too glossy under bright game lighting.
- minor: Wheel hubs (in-game, angled views): Seen at an angle, the hubs look like a deep chrome ring around an empty dark hole, with the star hub barely visible. The wheels look hollow in three-quarter views.
- minor: Roof rack load (in-game): The jerry can, tarp and rack slats are largely hidden by the game's weapon mounts, so the roof reads as just a thin rail. This is acceptable, but the rack detail does little in game.

**Gemini** (gemini-3.8-flash): fix first, 6/10. The amphibious crawler has great proportions and chunky arcade appeal, but the left wing mirror is floating completely unattached in mid-air and must be welded back to the cab pillar before release.
- major: Left side mirror: The mirror assembly and its mounting arm are completely disconnected and floating in mid-air off the cab's left A-pillar with a visible gap.
- minor: Front fascia (left headlight): An orphaned black peg/tab artifact is sticking out asymmetrically beside the left headlight on the in-game model.

**OpenAI** (gpt-4.1): ready, 9/10. This model is clean, bold, and reads instantly as a rugged amphibious crawler. All major features are present and well-proportioned, and the in-game version looks crisp and visually coherent. No floating or missing parts, holes, or major geometry issues are visible. It's ready for release.


### Tri-Raider (`ccc_triraider`)

Pictures: ccc_triraider_v2.jpg, ccc_triraider_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): ready, 7/10. The Tri-Raider is solid and readable. The wheels sit properly in their arches and touch the ground, and nothing obviously floats or breaks, so it can go in as it is. When convenient, tidy up the prop pylon passing over the rear fan duct, and consider adding some depth to the fan wells and the plain in-game hull sides.
- minor: Prop pylons / rear lift fan (in-game rear 3/4): The angled black pylon strut runs down right across the rear lift-fan duct. At this angle it looks as if it touches or grazes the orange ring rather than clearing it.
- minor: Hull sides and rear deck (in-game): Without the seams, stripe and small lamps, the hull reads as a large flat dark slab, especially the transom and lower sides. It is clean, but plain next to the detailed cockpit.
- minor: Steering wheel (Workbench front 3/4): The wheel sits up near the windscreen with no clearly visible column or dash connection, so it reads as slightly floating.
- minor: Lift-fan wells (in-game): With the guards removed, the fan centres read as flat black discs with no visible blades or depth. This is acceptable, but the fans look less like fans.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The amphibious buggy concept fits the arcade theme, but it cannot be released with completely detached running gear: both the wheels and mudguards float in mid-air with zero axles, suspension, or mounting struts connecting them to the main boat hull.
- major: running gear / axles: All four wheels completely float detached in mid-air away from the hull. There are no axles, suspension arms, or drive linkages visible connecting the wheels to the chassis, leaving wide open empty space visible from front, rear, and top views.
- major: mudguards: The mudguards float unsupported over the tyres without any visible mounting struts or brackets securing them to the hull or wheel hubs.
- minor: lift fans: In the game build, the horizontal lift fan housings contain no visible fan blades, hub, or duct depth, reading as solid flat black caps inside the orange rims.
- minor: side bodywork: Stripping the panel seams and accent stripe for the game file leaves the flanks looking like featureless, flat grey slabs.

**OpenAI** (gpt-4.1): ready, 9/10. The Tri-Raider model is clean, well-proportioned, and fits the game's style. All major elements are present and correctly placed, with no visible floating parts, holes, or geometry errors. The wheels are properly aligned in their arches, and the overall silhouette is crisp and appealing. This is ready for release.


### Sky Hopper (`ccc_skyhopper`)

Pictures: ccc_skyhopper_v2.jpg, ccc_skyhopper_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): ready, 7/10. The body, fans, lights, louvres, splitter and diffuser are clean, well proportioned and sit properly on the car. The wheels sit nicely in their arches, and nothing floats or flickers. The car can go in as is, but the see-through canopy exposes a cockpit that reads as empty, the calipers are invisible, and the game's weapons are not landing on the model's mount points, so these are worth a follow-up pass.
- minor: Cockpit under see-through canopy (in-game): With the canopy now transparent, the interior reads only as flat grey shapes. The bucket seats, lit dash screens, yoke and roll hoop listed in the brief cannot be made out from any in-game angle, so the cabin looks nearly empty.
- minor: Wheels / brakes: The yellow brake calipers and discs are not visible in any render or in-game shot. The ten-spoke wheels read as solid black discs in game, so the wheel detail is lost.
- minor: Weapon placement vs model empties (in-game): The gun sits on the roof rather than at the hood mount, and the side missile's rail and grey mount plate cut into the canopy glass. The rear bomb rack hangs off the back past the bumper rather than sitting on the rear deck. Either the game ignores mount_gun_front and mount_missiles_rear, or the empt
- minor: Canopy frame: In game the canopy tint and roof read light blue, and the black canopy frame is barely distinguishable. The smoked look from the studio renders is mostly lost.
- minor: Lift fans: The top guards read well, but the nine rotor blades and stator vanes are hard to see through the dense grille at game distance.

**Gemini** (gemini-3.8-flash): ready, 9/10. Excellent upgrade over v1. The body topology, panel lines, detailed ducted fans, lighting clusters, and interior cockpit elements translate cleanly into the game engine with no major mesh errors, clipping, or smoothing artifacts.
- minor: side mirrors: Mirror mount stalks appear somewhat frail compared to the heavy-duty reinforced aesthetic of the lift fans and chassis.

**OpenAI** (gpt-4.1): ready, 9/10. This model is a strong fit for the game's style and requirements. The bodywork is clean and smooth, with well-defined panel gaps, louvres, and all intended details present. The cockpit is visible and appropriately detailed. All fans, wheels, and accessories are well-placed and proportioned, with no floating, clipping, or missing parts. Colours are vibrant and consistent. Ready for release.

