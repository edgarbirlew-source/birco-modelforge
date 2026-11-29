# Release review: Claude, Gemini and OpenAI

2026-11-29T05:55:30.856Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Hover Racer | fix first, 6/10 | fix first, 5/10 | ready, 9/10 | fix first |

### Hover Racer (`ccc_hover`)

Pictures: ccc_hover_v2.jpg, ccc_hover_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The hovercraft looks good and matches the brief: the hull, skirt, canopy, hump and fans are all clean, with no holes or floating body parts. The main issue is that the missile mount ends up on the front deck next to the windscreen rather than on the hump pad, so move that empty before release. The remaining issues are small readability and clearance tweaks.
- major: mount_missiles_rear empty (in-game): The missile rack is drawn on the front deck, right beside the windscreen and mirror, not on the engine-hump pad behind the canopy as specified. It sits close to the mirror and looks misplaced and cluttered next to the bow gun.
- minor: Rear weapon / transom (in-game): The rear bomb mount hangs off the transom below and behind the fans, overlapping the rudders and sticking out past the hull. Check the mount placement against the rudder and duct clearance.
- minor: Fan ducts and pylons (in-game): Matte-black ducts read as shiny black blobs under game lighting. In the side view the pylons and spine are barely readable, so the large ducts look as if they sit straight on the deck.
- minor: Rudder hinge rods (Workbench top view): Small purple pins stick out past the rear edge of each duct and look like stray geometry.
- minor: Skirt (in-game): The finger segments are almost lost in game shading, so the skirt reads as a smooth black tube.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The hover racer has severe weapon placement and mounting issues in-game: the forward missile fin clips into the deck, the rear bomb rack clips into the fan rudders while leaving the hump pad unused, and the thrust fan ducts are completely missing their structural pylons and center spine.
- major: thrust fan mounts / spine: The painted pylons under each fan duct and the central spine between them are missing in the in-game model, leaving the ducts sitting awkwardly on the flat deck with empty space between them.
- major: starboard missile mount: The lower vertical fin of the bow-mounted missile clips straight through the purple deck surface.
- major: rear weapon mount / fan rudders: The rear bomb rack is mounted off the transom rather than the designated engine hump pad, causing its mounting bracket to visibly clip into the inner rudder of the left thrust fan.
- minor: forward deck / bow: The hull surface on the forward deck exhibits noticeable lumpiness, pinching, and wavy specular highlights under track lighting.
- minor: front weapon mount: The front machine gun mount is placed off-center to the port side rather than centered on the intended bow pad.

**OpenAI** (gpt-4.1): ready, 9/10. This hovercraft model is clean, cohesive, and fits perfectly with the game's colorful, arcade style. All major elements—hull, skirt, fans, canopy, and mounts—are present and well-proportioned, with no visible floating parts, holes, or major geometry issues. The in-game version simplifies some details as described, but nothing essential is missing or broken. Excellent work—this is ready for release.

