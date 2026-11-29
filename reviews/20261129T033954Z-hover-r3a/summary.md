# Release review: Claude, Gemini and OpenAI

2026-11-29T03:40:50.418Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Hover Racer | fix first, 6/10 | fix first, 5/10 | ready, 9/10 | fix first |
| Bubble Hover Car | ready, 7/10 | ready, 9/10 | ready, 9/10 | all three ready |
| Tri-Raider | app error 502 | | | |

### Hover Racer (`ccc_hover`)

Pictures: ccc_hover_v2.jpg, ccc_hover_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The hovercraft itself is solid: the hull, rub rail, canopy, fans and rudders all look clean and well proportioned. In game, the weapon mounts are not where the model's empties say they should be: the missiles sit beside the cockpit, the gun sits behind it, and their brackets look loose and close to the canopy. Fix the mount placement and check that the default paint comes out purple rather than hot pink before release.
- major: Missile mount (in-game, side deck beside canopy): The missile and its grey and olive bracket blocks sit on the side deck next to the cockpit, not on the hump pad where mount_missiles_rear is meant to be. The olive block hangs over the deck edge down the hull side and looks loose or clipping. In the side view the missile overlaps the canopy glass li
- major: Gun mount (in-game, behind cockpit between fans): The gun is on a post behind the cockpit firing forward over the canopy, not on the bow pad (mount_gun_front). Its barrel tip ends right at the canopy roll hoop and looks likely to clip it.
- minor: Hull paint (in-game): The default paint renders as a hot pink or magenta, not the violet game purple seen in the Workbench renders. It is also blown out, so the faceted hull, tumblehome and chamfered deck edge read as a flat glowing blob with little shading.
- minor: Headlamps / DRL strips (in-game nose face): The lamps and DRL strips take on the purple paint tint and barely read as lights. Only a single small red tail lamp shows on the transom, not the specified tail light bar.
- minor: Skirt (in-game): The finger segments soften into vague bumps under the dark material. The skirt reads as a plain rubber tube, not a segmented skirt.
- minor: Rear bomb rack (in-game, behind fans): The bomb rack and its yellow-black platform stick out well past the transom behind the rudders. It looks bolted on, with no visible attachment to the hull.

**Gemini** (gemini-3.8-flash): fix first, 5/10. While the underlying hovercraft geometry and fan assemblies are decent, the weapon mount empties cause severe clipping in-game, with both the roof gun barrel and side missile punching directly through the glass cockpit canopy.
- major: roof gun / canopy: The center-mounted machine gun barrel on the rear hump clips directly through the glass canopy and roll hoop structure.
- major: side missile launcher / canopy: The starboard missile and its mounting block penetrate straight through the canopy glass and frame.
- minor: hull deck: The in-game hull shader appears over-saturated and blown out, losing all surface definition and bevel crispness across the bow.
- minor: rear bomb rack: The rear bomb rack mount intersects the lower transom skirt line awkwardly right beneath the fan rudders.

**OpenAI** (gpt-4.1): ready, 9/10. The in-game model is clean, cohesive, and matches the intended design closely. All major features are present and well-proportioned, with no visible floating parts, holes, or major geometry errors. The paint, skirt, and fan details are crisp and appropriate for the game's style. Ready for release.


### Bubble Hover Car (`ccc_bubble_car`)

Pictures: ccc_bubble_car_v2.jpg, ccc_bubble_car_v2_views.jpg, extra ingame_front34.jpg, extra ingame_rear34.jpg, extra ingame_side.jpg

**Claude** (claude-opus-5-5): ready, 7/10. The Bubble Hover Car is a solid, original design with a clean silhouette, no holes, no z-fighting and nothing badly detached, and it reads well behind the game's weapon mounts. The in-game file loses some character: the hover pads do not glow, the nose bumper hangs awkwardly, and the tail light and nozzle detail are flat. These are polish items, so it can ship, but a quick pass on pad glow and bumper stays would lift it.
- minor: Hover pads (in-game): The pads read as plain mirror-chrome discs reflecting the sky, with no visible cyan glow like the Workbench render. Hanging well below the dark lower hull, they look more like loose pucks than glowing hover units in chrome housings.
- minor: Nose bumper (in-game): The chrome bumper sits low under the nose lip and its side returns run back along the hull as a thin rail. In side and front-three-quarter views the stays are not visible, so it reads as a hook or loop hanging off the nose rather than a mounted bumper.
- minor: Tail light bar (in-game): The wrap-round red tail light bar is not visible in the in-game rear-three-quarter view. The rear reads only as yellow nozzles and teal paint.
- minor: Nacelle nozzles (in-game): The nozzles are flat, unshaded yellow discs with no lip definition, so they look a little like stickers at close range. The body-colour trim is intentional, but some rim depth would help.
- minor: Cabin seats (in-game): Through the dome the seats render as washed-out pink blocks, and the dash and console read faintly. The interior detail is largely lost behind the glass.

**Gemini** (gemini-3.8-flash): ready, 9/10. Excellent execution of a classic retro-futuristic flying saucer car. The curvature is clean and smooth with no smoothing artifacts, the glass bubble and interior are clearly legible, and the game hardpoints for weapons mount securely to the chassis.
- minor: headlamps: The in-game headlights appear as flat, unlit body-coloured discs lacking lens material or emission, especially when contrasted with the glowing rear thruster nozzles.

**OpenAI** (gpt-4.1): ready, 9/10. The in-game model is clean, readable, and fits the intended style perfectly. All key shapes and features are present and well-proportioned, with no visible holes, floating parts, or major geometry issues. While the in-game version is simplified (missing some fine details and chrome trims from the workbench model), this is consistent with the game's style and technical constraints. It's ready for release.

