# Release review: Claude, Gemini and OpenAI

2026-11-29T04:21:29.761Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| 911 GT3 RS (992) v2 | fix first, 4/10 | fix first, 3/10 | fix first, 6/10 | fix first |

### 911 GT3 RS (992) v2 (`gt3rs_v2`)

Pictures: gt3rs_v2_thumb.jpg, gt3rs_v2_vs_photos.jpg, gt3rs_v2_views.jpg, gt3rs_v2_side_outline.jpg

**Claude** (claude-opus-5-5): fix first, 4/10. The model is clean, with no flickering or broken geometry, and the wheels sit well in their arches. However, it does not yet look like a 911: the cabin is still a flat-roofed box followed by a long deck instead of a sloping fastback. The wing is not a swan-neck, and the engine lid reads as an open black hole. Fix the roofline, wing and engine lid first, then tidy the front intakes, light bar and mirrors.
- major: Overall silhouette / roofline: The side view shows a short flat-topped cabin, a short rear window, then a long flat deck to the tail. A 911 roof slopes in one continuous fastback curve down to the tail. The v2 teardrop change is not visible, and the car still reads as a generic mid-engine coupe.
- major: Rear wing: It is not a swan-neck wing. In the rear view the plane sits on two straight posts rising from inside the deck. In side view it is small and low at the very tail, far shorter and lower than the tall, high-mounted wing in the photos. No upper flap is readable.
- major: Engine lid: The rear deck shows a large flat black recessed rectangle in the top and rear three-quarter views. It reads as an open hole or cavity rather than a louvred engine lid.
- minor: Rear light bar: The full-width light bar renders as a thin chrome or grey line with a small centre dot. It reads as trim, not a red light strip.
- minor: Nose / front overhang: The nose is bulbous and rounded down to the ground, with a long overhang. It lacks the sharp low splitter and the crisp lower intakes of the real car.
- minor: Lower front intakes: The three openings are flat grey boxes with little depth or shaping. Their grey-brown tone looks muddy next to the black parts elsewhere.
- minor: Front lid vents: The two lid vents are boxy rectangular scoops and look stuck on rather than set into the lid.
- minor: Mirrors: The mirrors are small orange-red blocks on thin stalks and look tacked on. They are also lighter than the body colour.
- minor: Lower rear diffuser plate: A thin black plate sticks out beneath and behind the rear bumper in side view. It reads as a loose separate slab.

**Gemini** (gemini-3.8-flash): fix first, 3/10. While cleanly rendered as a fictional sports prototype, the model bears almost no silhouette or design resemblance to an actual 992-generation Porsche 911 GT3 RS. Proportions, roofline, nose length, and headlight angles need to be rebuilt to match the reference profile.
- major: Roofline and Greenhouse: The cabin is far too flat, elongated, and heavily raked, completely missing the iconic curved 911 bubble roofline and upright greenhouse.
- major: Front Nose and Headlights: The nose is excessively stretched forward into a low wedge with crude, blocky rectangular grille cutouts. The headlights lie flat on the fenders instead of standing upright in traditional 911 fashion.
- major: Rear Deck and Fascia: The rear overhang is far too long and flat, turning the car into an elongated prototype/speedtail shape rather than the steep fastback tail of a 911 GT3 RS. The rear bumper and diffuser lack modern aerodynamic styling and detail.
- minor: Rear Wing Mounts: The rear wing sits on generic straight upright struts rather than the distinct top-mount swan-neck pylons of the 992 GT3 RS.
- major: Body Panels and Topology: Lumpy and wavy surface reflections across the front hood, front fender crests, and rear quarter haunches indicate pinched subdivision or uneven vertex flow.
- major: Sides and Aerodynamic Cutouts: Lacks the dramatic door reliefs, front fender cutouts, and rear quarter intake shapes characteristic of the 992 GT3 RS.

**OpenAI** (gpt-4.1): fix first, 6/10. This version is a big step forward in silhouette and proportions, but the front fenders, headlamps, and cabin shape still need work to capture the 911 GT3 RS character. The wing and wheel details are too simplified for a polished arcade racer. Address the major shape and detail issues before release.
- major: front fenders and headlamp area: The front fenders are not raised high enough above the front lid, and the headlamps are set too low and wide, losing the signature 911 'frog-eye' look. The four-point lights are missing or unclear.
- major: front lid and vents: The front lid is too flat and wide, not set down enough between the fenders. The radiator exit vents are not deep or distinct enough.
- major: side profile/cabin: The cabin does not taper enough toward the rear, and the teardrop shape is weak; the rear hips are not pronounced enough over the rear wheels.
- major: rear wing: The swan-neck rear wing is too thin and lacks the correct mounting detail; endplates are overly simplified and the upper flap is missing.
- minor: rear light bar: The rear light bar is present but not bright or distinct enough; it lacks the crisp, continuous look of the real car.
- minor: wheels: The wheels are missing the centre-lock detail and the 10-spoke design is not accurate; brake calipers are not clearly visible as yellow.
- minor: front lower intakes: The three-opening lower front is present but the shapes are too soft and lack the sharp, aggressive lines of the real car.
- minor: overall surfacing: Some surfaces, especially around the fenders and rear, are lumpy or wavy where they should be smooth and taut.
