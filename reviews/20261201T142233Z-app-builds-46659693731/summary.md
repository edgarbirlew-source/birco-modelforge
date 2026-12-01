# Release review: Claude, Gemini and OpenAI

2026-12-01T14:23:09.811Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| School Desk Chair | fix first, 4/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) |

### School Desk Chair (`job-20261201T134558Z-77515b`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The overall shape and proportions of the desk-chair combo are correct and recognizable. However, there is a stray floating sliver of geometry next to the model, and several legs and rack rods are coloured white or grey instead of blue. Remove the loose fragment and clean up the texture bleed on the steel frame and glides before this goes into the library.
- major: Loose piece beside the unit (below and to the right in the three-quarter view, o: A thin white-grey vertical sliver floats separately from the model on the ground plane. It is a detached stray mesh fragment.
- major: Rear legs under the seat (three-quarter view, centre): Two of the leg tubes are rendered mostly white or grey instead of blue powder-coat, so they look unpainted or missing their texture.
- major: Book rack rods under the seat: Several rack rods show white and grey streaks with tan smears, and the rack rods look patchy and inconsistent.
- minor: Desk and chair legs, side frames and lower stretchers: Tan and white speckles and blotches are scattered across the blue steel tubes. This reads as texture bleed or baking noise rather than intentional wear.
- minor: Desktop and seat surfaces: White circular dots, likely bolt heads or texture artifacts, sit on the desktop and seat. Blue flecks appear along the desktop edge. The laminate has no visible maple grain, so it reads as flat tan plastic.
- minor: Feet / glides: Several of the white glides have noisy blue speckling. In the front view, one inner leg pair shows stacked, doubled glide shapes.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset requires cleanup of floating stray geometry, adjusted clearance for ergonomics, and texture artifact fixes before approval.
- major: floating geometry: Isolated stray mesh artifact floating beside the unit
- major: desk and chair frame: Insufficient vertical clearance between seat and desk box for functional use
- minor: materials and textures: Noticeable noise, edge bleeding, and white speckle artifacts across the metal tubing

**OpenAI** (gpt-4.1): fix first, 5/10. The model captures the general form and materials of a school desk-chair combo, but there are major issues: a floating, unrelated object below the unit, and overly distressed paint that looks unrealistic for a classroom prop. Clean up the textures and remove the extra object before resubmitting.
- major: Below the desk/chair unit: There is a floating, disconnected object that does not belong to the model.
- major: Steel frame (legs, rails, and supports): The blue paint texture is excessively chipped and worn in an inconsistent and unrealistic way, especially for a photorealistic classroom prop.
- minor: Desk and seat surfaces: Some surface details (screw heads, edges) appear blurry or lack definition, reducing photorealism.
