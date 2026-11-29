# Release review: Claude, Gemini and OpenAI

2026-11-29T03:43:18.904Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Mud Crawler | fix first, 5/10 | fix first, 6/10 | ready, 9/10 | fix first |
| Amphibious Racer | ready, 7/10 | fix first, 5/10 | ready, 9/10 | fix first |

### Mud Crawler (`ccc_crawler`)

Pictures: ccc_crawler_v2.jpg, ccc_crawler_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The Mud Crawler's overall shape, proportions and tyre fit are strong, and the Workbench model is well detailed. In the game build, though, the tub sides show faceted shading artefacts and the rear missile mount puts the weapon into the snorkel head. Fix the tub normals and move or check the weapon mounts, and ideally tidy the plank-like shelves and hollow-looking hubs, before release.
- major: Hull tub sides (in-game side view, between the wheels): The tub side shows blotchy triangular shading facets instead of a flat or gently crowned panel. It reads as lumpy, broken normals.
- major: Rear missile mount / snorkel head (in-game side and rear34): The game's missile sits forward along the right side of the rack and its nose runs into the snorkel head and mirror. mount_missiles_rear does not appear to be at the rear of the rack, or it is not clear of the snorkel.
- minor: Mudguard shelves (all in-game views): The shelves render as separate pale planks with dark gaps between them. They look like wooden decking rather than solid steel mudguards, and do not match the Workbench model's continuous shelves.
- minor: Wheel hubs (in-game front34 and rear34): From three-quarter angles the hubs read as deep empty chrome rings with no visible centre, so the wheels look hollow. The side view shows the star hub sitting very far back inside the rim.
- minor: Front gun mount area on roof (in-game front34): The weapon cluster on the rack is a confused stack of flat boxes and plates that seems to hover above the rack slats. Check that mount_gun_front sits on the rack.
- minor: Paint colour (in-game): The default paint reads as pale butter yellow rather than expedition sand, especially in the side view, and it looks washed out next to the black tyres.
- minor: Mud flaps / rear detail (in-game): Mud flaps are omitted from the game file by design. The rear tub corners look bare and unfinished behind the rear tyres.

**Gemini** (gemini-3.8-flash): fix first, 6/10. The amphibious crawler has great proportions and chunky presence, but it cannot be released with the driver-side mirror hovering unsupported in mid-air. Add a proper mounting arm connecting the left mirror to the cab pillar and resolve the shadow acne on the tub sides.
- major: Left side mirror: The mirror and its mounting stalk are floating in mid-air completely detached from the cab A-pillar. The right mirror attaches to the snorkel, but the left mirror has no bracket connecting it to the vehicle body.
- minor: Lower hull / side tub: Severe stepped shadow acne and banding artifacts appear across the flat vertical side panel between the wheels in-game.
- minor: Mudguard shelves: In the in-game build, the mudguard shelves display odd segmented transversal seams/cuts resembling loose planks, losing the solid stamped shelf look seen in Workbench.

**OpenAI** (gpt-4.1): ready, 9/10. The in-game model is clean, cohesive, and visually robust, with all major features present and well-proportioned. The wheels are properly aligned and sized, the body panels are smooth and crisp, and the overall silhouette is strong and readable. While some small details from the high-detail model are missing (as intended for the in-game version), there are no visible defects or major issues. This is ready for release.


### Amphibious Racer (`ccc_amphib`)

Pictures: ccc_amphib_v2.jpg, ccc_amphib_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): ready, 7/10. The Amphibious Racer is clean and well proportioned: the wheels are centred in their arches, the hull, strakes, windscreen, seats and nav lamps all read well, and the game's weapon mounts sit sensibly on it. The only visible faults are small yellow slivers inside the wheel arches and a rather flat cyan paint in-game, neither of which blocks release. Worth a quick touch-up of the arch roofs in a later pass.
- minor: Wheel arch roofs (in-game side view): A thin diagonal yellow sliver shows inside the top of the rear arch, and a fainter one inside the front arch. The yellow hull crease or livery appears to poke through or past the black arch-roof surface.
- minor: Body paint (in-game): Under the game lighting the near-matte teal comes out as a very saturated, flat cyan with almost no shading on the large deck surfaces. It reads more toy-like than the Workbench teal.
- minor: Wheel arch liners: The black arch liners hang well below the body line, behind and in front of each tyre, like mud flaps. This is acceptable for the squared-arch design but makes the arches look slightly detached from the hull in side view.
- minor: Stern screw and rudder (in-game rear): Under the transom, the prop and rudder read only as a small brown and black blob, and the rudder plate sits behind the game's bomb mount. It is barely legible as a boat stern.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The amphibious hull concept fits the game well, but clipping yellow hull geometry inside the wheel wells and an opaque windshield material must be fixed before release.
- major: wheel arches / inner wheel wells: Bright yellow lower-hull geometry is poking through the black inner lining of both the front and rear wheel arches.
- major: windscreen glass: The glass shader in-game is completely opaque silver/reflective, obscuring the dashboard, steering wheel, and cockpit interior from front angles.
- minor: rear deck: With all louvres, panel seams, fuel cap, and cleats removed for the game export, the rear deck appears as an unfinished, featureless flat slab.
- minor: rear transom / tail lamps: Tail lamp lenses are flat rectangular planes sitting across the cyan/yellow color split without bezels or housing geometry.

**OpenAI** (gpt-4.1): ready, 9/10. The in-game model is visually strong and fits the game's style, with all major features present and no visible errors. The wheels are well-placed and centered, the hull is smooth and clean, and the two-tone paint is crisp. All elements are cohesive and nothing appears unfinished or broken. This is ready for release.

