# Release review: Claude, Gemini and OpenAI

2026-11-29T12:12:26.051Z

| Model | Claude | Gemini | OpenAI | Result |
|---|---|---|---|---|
| 911 GT3 RS (992) v5 | fix first, 3/10 | fix first, 2/10 | fix first, 5/10 | fix first |

### 911 GT3 RS (992) v5 (`gt3rs_v5`)

Pictures: gt3rs_v5_thumb.jpg, gt3rs_v5_vs_photos.jpg, gt3rs_v5_views.jpg, gt3rs_v5_side_outline.jpg

**Claude** (claude-opus-5-5): fix first, 3/10. The overall proportions and stance of the 911 are roughly right, but the scanned body is too lumpy, and the zone painting (lights, glass, black lower trim) has ragged, jagged edges everywhere. The diffuser plate floats out behind the car, the exhausts can't be seen, and the headlamps don't look like the clean fitted parts described. It needs the body smoothed or retopologised and the zones and kit parts redone cleanly before it goes into the game.
- major: Whole body surface: The Hunyuan photo-to-3D shell is wavy and dented everywhere: the bonnet, front fenders, doors and rear haunches ripple. The paint also has a speckled, noisy shading pattern. It reads as melted clay rather than smooth car panels.
- major: Headlamps: Instead of clean upright oval lamps with four-point lights, the fronts show blue blotches with jagged, frayed edges. They look painted onto the lumpy fender, not like fitted kit parts, and no four-point detail is readable.
- major: Black lower front and rear bumper zones: The zone labelling leaves sawtooth, stair-stepped edges between red and black. The front intake area is a grey smear with a crude red stripe, not a defined splitter and intakes.
- major: Glass zone: The windscreen and side window boundaries are ragged. In the top view the grey glass zone bleeds back over most of the roof, and the window outlines do not follow the cabin shape.
- major: Rear diffuser: A flat black plate sits on the ground and sticks out behind the rear bumper. It looks detached and floating under the tail (side and rear 3/4 views) rather than integrated into the bumper.
- major: Exhausts: The two centre exhausts are not readable. The rear view shows only a row of lumpy dark blobs along the lower bumper.
- minor: Rear wing: The wing is a plain flat plank on thin posts. Compared with the photos it sits too far back and too low, and lacks the swan-neck and endplate shape. Edgar's side outline also shows the wing silhouette off from the real car.
- minor: Rear light bar: The full-width light bar is present but is a wobbly red streak following the bumpy ducktail, not a crisp, straight lamp strip.
- minor: Missing details: The bonnet and front fender vents, door-top and rear-quarter intakes, and the front-wheel louvres that define the GT3 RS are missing or just mushy bumps. The wheels are plain black discs with no visible centre-lock or calipers from most angles.

**Gemini** (gemini-3.8-flash): fix first, 2/10. The model suffers from severe mesh distortion typical of raw image-to-3D AI generation, resulting in a melted, lumpy appearance across all body panels. The vehicle needs a full manual retopology to achieve crisp hard-surface car edges, properly modeled light assemblies, and clean material delineations before it is usable in the game.
- major: Body shell: Entire surface is heavily lumpy, wavy, and dented with no crisp character lines or proper hard-surface reflection flow due to uncleaned AI photo-to-3D generation.
- major: Headlights: Headlights are crude, blurry blue blobs projected or painted onto distorted fenders rather than modeled 3D headlight units with lenses and housings.
- major: Front bumper and lower intake: Lower apron is a melted, deformed mass with wavy material boundaries separating the red paint from the dark intake area; lacks modeled grilles or vents.
- major: Windows and pillars: Window borders are jagged, wobbly, and unevenly extruded into the roof and pillars rather than clean, flush glass panes.
- major: Rear fascia and light bar: Ducktail spoiler, rear light bar, and lower diffuser are warped and blobby with ragged texture seam transitions and indistinct exhaust exits.
- minor: Rear wing: Wing struts and endplates are overly simplified flat geometry slapped onto the wobbly decklid, failing to capture the distinct swan-neck aerodynamics and scale of the real car.
- minor: Side mirrors: Mirrors are distorted, asymmetrical blobs fusing into the doors without clean stalks or mirror faces.

**OpenAI** (gpt-4.1): fix first, 5/10. The model is a recognizable attempt at a GT3 RS, but the proportions, surface quality, and key details are not up to the standard for a polished arcade racer. Major shape and finish issues need to be addressed, especially around the fenders, wheels, lights, and wing. Refine the body surfaces, sharpen the details, and improve the materials for a release-ready version.
- major: Front bumper and splitter: The front bumper is overly rounded and lacks the crisp, aggressive lines and intakes of the real GT3 RS. The splitter is too soft and undefined.
- major: Headlights: Headlights are too small, too far apart, and not shaped or positioned like the real car's distinctive oval units. The four-point DRL detail is missing.
- major: Fenders and arches: Fender flares are lumpy and uneven, lacking the sharp, wide, and squared-off look of the reference. Wheel arches are not well defined and are too circular.
- major: Wheels and tyres: Wheels are too small relative to the arches, and the tyres lack the low-profile, wide look of the real car. The centre-lock detail is present but lacks definition.
- major: Side profile and roofline: The side window and roofline are too rounded and high, missing the flatter, more aggressive stance of the GT3 RS. The rear quarter window shape is off.
- major: Rear wing and supports: The rear wing is too thick and blocky, with supports that are oversized and lack the correct swan-neck shape. The mounting is not accurate.
- major: Rear diffuser and exhausts: The diffuser is very basic and blocky, missing the complex fins and cutouts. Exhausts are not clearly visible or defined.
- major: Surface quality: Body surfaces are wavy and lumpy, especially on the doors and fenders, giving an unfinished look.
- minor: Paint and materials: Paint is flat and muddy, with rough transitions between body and black zones. Glass is not reflective enough and lacks realism.
- minor: Taillights and light bar: The rear light bar is present but not crisp or bright, and the taillights lack definition.
