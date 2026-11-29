# Release review: Claude, Gemini and OpenAI

2026-11-29T06:50:37.125Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| Track Pony GT | ready, 7/10 | fix first, 6/10 | ready, 9/10 | fix first |
| Widebody Pony | fix first, 6/10 | fix first, 5/10 | ready, 9/10 | fix first |

### Track Pony GT (`ccc_trackgt`)

Pictures: ccc_trackgt_mf17.jpg, ccc_trackgt_mf17_views.jpg

**Claude** (claude-opus-5-5): ready, 7/10. The Track Pony GT now reads as a clean, coherent Mustang-style track car: window trim, pillars, grille, vents, wing and tail mesh all look tidy, with no floating parts or holes. Remaining issues are cosmetic: slightly soft rear quarter reflections, rounded rear bumper corners, slightly small tyres and headlamps that don't show their detail. It is fine to ship, and these can be tidied in a later pass.
- minor: Rear quarters / hips: Reflections behind the door and around the rear flare look slightly wavy and soft compared with the crisp front fender, so the surface reads a little lumpy in the rear three-quarter view.
- minor: Rear bumper corners: The lower rear corners and the tail edge are rounded and blobby, with a soft, slightly melted look around the exhaust and diffuser area rather than a clean crease.
- minor: Wheels / arches: The tyres look a touch small for the arches, leaving a visible gap above the rear wheel in the side view, so the car sits a little high and undertyred for a track build.
- minor: Headlamps: The head lamp strips read as thin dark slots with a small white dot. The see-through LED lens, bowl and tri-bar fang detail barely shows at normal viewing distance.
- minor: Rear wing: In the side view the wing sits far back and high on thin stalks with a boxy endplate, which looks a bit disconnected from the deck. It reads acceptably from other angles.

**Gemini** (gemini-3.8-flash): fix first, 6/10. The overall silhouette and aggressive proportions work well for Cross Country Chaos, but the unfinished, lensless hollow headlight pockets and extremely flat, low-detail wheel rims prevent it from being release-ready.
- major: Headlight assemblies: The front light pockets appear as raw, hollow geometry cutouts with floating LED bars and no outer clear lens or detailed housing, giving the nose an unfinished look.
- major: Wheels: The five-spoke gold rims are excessively flat with no barrel depth, bead lip, or center hub detailing, making them look like basic extruded polygons.
- minor: Front bumper and fender transition: Visible shading pinch lines and uneven smoothing where the front bumper wraps around the wheel arch and meets the front fascia corners.
- minor: Rear wing uprights: The rear spoiler stanchions are very blocky, sharp-edged flat extrusions that look unrefined compared to the curved decklid.
- minor: License plate: The rear license plate area is an untextured blank white rectangular card.

**OpenAI** (gpt-4.1): ready, 9/10. This model is cleanly built and matches the intended design closely, with crisp edges, smooth surfaces, and all key features present and well-placed. The glass, trim, and body lines are sharp and consistent, and the wheels sit properly in their arches. No floating, missing, or misplaced parts are visible. It is ready for release into the game.


### Widebody Pony (`ccc_widebody`)

Pictures: ccc_widebody_mf17.jpg, ccc_widebody_mf17_views.jpg

**Claude** (claude-opus-5-5): fix first, 6/10. The front half is strong: clean grille, intakes, splitter, headlamps and well-seated silver wheels, with good red paint. The rear fascia still has visibly rippled, lumpy surfacing, and the tail lamps lack the promised lens depth, so the back looks unfinished next to the front. Smooth the tail panel and give the lamps real depth, and it should be ready.
- major: Rear fascia / tail panel: In the rear close-up the tail panel shows wavy, rippled reflections across the area between the lamps and above the plate. The surface reads lumpy and slab-like rather than a crisp bowed tail, and the lower corners bulge unevenly.
- minor: Tail lamps: The lamp pockets read as flat red blocks with three black bars. There is no visible see-through lens depth, bowl or projector, so the described LED lens work does not come across.
- minor: Rear wing: In the side and top views the wing and its endplates overhang past the tail. The swan-neck uprights sit right at the deck edge, so the wing looks perched behind the car rather than mounted on the deck.
- minor: Rear quarter / C pillar side: The side view shows extra vertical crease lines on the rear quarter behind the door. They read like stray seams rather than a single clean door shut line.
- minor: Front bumper corners: Reflections around the lower intakes and bumper corners are slightly uneven and soft. The front edges are not fully crisp.
- minor: Rear glass (top view): From above, the rear glass is a very large flat black rectangle covering most of the deck. It looks like a painted panel rather than shaped glass.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The model has solid muscle car proportions and detailed front grilles, but the rear end is broken and asymmetrical—the taillight housings and lower exhaust cutouts do not match between the left and right sides. Fix the rear symmetry before release.
- major: Rear bumper / exhaust: Severe asymmetry between left and right sides: the driver's side (viewer's right) has dual circular exhaust tips set in a bezel, while the passenger's side has an open, hollow rectangular cavity with no exhaust pipes.
- major: Taillights: The taillight housings are mismatched and asymmetrical: the driver's side features a wide, prominent black surround, whereas the passenger's side has a different shape and barely any outer bezel.
- minor: Door and rear quarter panels: Visible faceting and wavy surface pinching along the door flanks and lower rocker area in the side profile view.
- minor: Rear wing: The rear spoiler blade and mounting struts are very blocky with thick, blunt cross-sections and no aerodynamic profile.
- minor: License plate: Appears as a blank, stark white placeholder rectangle with no texture or frame integration.

**OpenAI** (gpt-4.1): ready, 9/10. This model is cleanly built and matches the intended design closely, with crisp edges, smooth reflections, and well-defined details throughout. The window trim, lamp housings, and body panel lines are all sharp and properly aligned, with no visible floating pieces, holes, or geometry errors. The wheels are centered and sit well in their arches, and all surfaces are smooth and polished. This is ready for release.

