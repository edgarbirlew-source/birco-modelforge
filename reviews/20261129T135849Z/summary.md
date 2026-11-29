# Release review: Claude, Gemini and OpenAI

2026-11-29T13:59:13.975Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| 911 GT3 RS (992) v6 | fix first, 4/10 | fix first, 3/10 | fix first, 6/10 | fix first |

### 911 GT3 RS (992) v6 (`gt3rs_v6`)

Pictures: gt3rs_v6_thumb.jpg, gt3rs_v6_vs_photos.jpg, gt3rs_v6_views.jpg, gt3rs_v6_side_outline.jpg

**Claude** (claude-opus-5-5): fix first, 4/10. The model is clean and the wheels sit well, but it does not look like a 911 GT3 RS. The flat roof, long low nose, round headlamps and bulbous tail make it read as a generic mid-engine GT, and it does not match the side-photo outline. Rework the roof slope, front lid and tail, and tidy up the hanging exhausts and the protruding plate under the rear, before release.
- major: Roofline / cabin profile: In side view the roof stays high and nearly flat, then drops abruptly at the tail. The real 911 roof slopes in one continuous fastback curve to the tail, which is the key 911 identifier. The long rear glass and side window make it read like a mid-engine supercar or shooting brake, not the sloping ro
- major: Nose: The nose is long, low and blunt, with headlamps pushed out to the very front corners. It reads like a Ferrari or Ford GT. The 911 has a short, rounded front lid that falls steeply between raised fenders. The front lid height and the lamp positions do not match the photo.
- minor: Headlamps: The lamps are near-round chrome bowls, not the upright ovals sitting on top of the fenders. The four-point lights barely read.
- minor: Front lid radiator exits: These are two flat rectangular louvred boxes set into the lid. They should be the swept, sculpted exits running back from the lid centre seen in the photos.
- minor: Lower front: The three openings and splitter are grey, boxy blocks that look stuck on rather than blended into the bumper. They read as unfinished next to the smooth body.
- major: Rear end / light bar: The tail is a bulbous rounded shape. The full-width light bar is red on red and hardly visible, and a small mark in its centre looks like a badge, which the brief says not to have. The 911's tall rear deck with louvred engine lid does not read.
- minor: Rear wing: In side view the wing reads as a small box on stalks, with chunky black blocks at the endplates. It lacks the large swan-neck uprights and the wide, high profile shown in the photos.
- major: Exhausts / underbody: The two exhaust pipes hang below the rear bumper, and a flat black slab sticks out under the rear. Both look loose and detached from the body rather than set into a diffuser.
- minor: Arch exits / rear quarter intakes: The black panels behind the wheels and the side intake slash look like flat decals or slabs placed on the surface, not recessed openings.

**Gemini** (gemini-3.8-flash): fix first, 3/10. Despite improvements in mesh cleanliness, the fundamental proportions are heavily distorted. The flattened greenhouse and stretched rear deck give the car the silhouette of an unfamiliar mid-engine sports car rather than a 911, and the front and rear styling elements are crude blockouts. Needs a major proportion and fascia rework.
- major: Greenhouse and roofline: The roof profile and cabin shape completely miss the iconic 911 silhouette; the roof is excessively flat and low, and the rear glass slopes into an elongated flat rear deck resembling a mid-engine layout rather than a rear-engine 911 fastback.
- major: Front bumper and lower grille: The center intake is modeled as a crude, upright rectangular box with flat vertical slats, lacking the sculpted, faceted geometry, aero blades, and wide stance of the 992 GT3 RS front fascia.
- major: Headlamps and front fenders: Headlamps sit inside flat, simplistic oval recesses that give the front a bug-eyed, primitive look instead of cleanly integrating into the sweeping fender crowns of the 992.
- major: Rear wing and mounts: The swan-neck wing sits disproportionately far back overhanging the tail, with crude, blocky mounting struts and thick endplates that do not match the real car's aero hardware.
- minor: Bonnet radiator exits: The hood vents are rendered as shallow, flat rectangular drop-ins with generic black louvres rather than deeply sculpted aerodynamic ducts.
- major: Rear fascia and lightbar: The rear end has an odd pinched lip above an overly sparse lower bumper, and the signature continuous full-width light bar is reduced to a tiny, faint red line.

**OpenAI** (gpt-4.1): fix first, 6/10. The model is clean and stylized, but the proportions and silhouette stray too far from the real GT3 RS, especially in the nose, roofline, and rear fenders. The wing and wheel placement also need correction. Refine the body shape and details to better match the reference before release.
- major: Front overhang and nose: The front overhang is too long and the nose is too rounded and bulbous compared to the reference, making the car look less aggressive and less like the real GT3 RS.
- major: Cabin and roofline: The cabin is too wide and the roof is too flat and high, especially over the rear, losing the signature 911 roof curve and taper to the tail.
- major: Rear fenders and hips: The rear fenders are too soft and lack the pronounced hips and sharpness of the real car, making the rear look generic.
- major: Rear wing: The swan-neck rear wing is oversized and sits too high and far back, breaking the silhouette and looking out of scale.
- major: Wheels and arches: Wheels are not centered perfectly in the arches (especially rear), and the arches themselves are too round and lack the flat tops of the real car.
- minor: Front details: The headlamps are too large and the four-point lights are not clearly defined; the front vents and splitter are simplified and lack the crispness of the real car.
- minor: Rear details: The rear light bar is too thin and the exhausts are too small and widely spaced; the rear bumper is overly simplified.
