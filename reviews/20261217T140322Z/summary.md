# Release review: Claude, Gemini and OpenAI

2026-12-17T14:06:13.319Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate town / Pickup truck v3, rework after owner review | fix first, 3/10 | fix first, 2/10 | fix first, 4/10 | **needs correction** (technical gate failed; visual review still ran) |
| Lifeucate town / Hatchback car v3, rework after owner review | fix first, 3/10 | fix first, 2/10 | fix first, 3/10 | **needs correction** (technical gate failed; visual review still ran) |
| Lifeucate town / Park bench v3, rework after owner review | fix first, 5/10 | fix first, 4/10 | ready, 9/10 | **needs correction** (technical gate failed; visual review still ran) |

### Lifeucate town / Pickup truck v3, rework after owner review (`lifeucate_pickup_v3`)

File sha256: eddd087eee0eaf3fdcabf9bbaca07e505b3e79b28d28a76bed5b1c5e457990ae

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Approved pickup truck drawing (front, three-quarter, side, back)

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check

**Claude** (claude-opus-5-5): fix first, 3/10. The body shape broadly follows the drawing. However, this file does not match its change notes: the paint is a red-and-blue patchwork with blue bleeding through, and the specks and smudges are still there. The 'neutral white' renders still carry the texture, and the front fender is lumpy, so it needs a real repaint and a surface clean-up before release.
- major: [Render 1 (three quarter, as painted) and Render 5 (side left, as painted)] Body paint, cab and front versus bed: The paint is not one clean colour. The cab, hood and doors are red, while the bed sides and rear quarters are still the original blue, so the body splits into two colours at the B-pillar and bed join. (evidence: Source photo 1 (side and three-quarter views): one uniform body colour)
- major: [Render 1 (three quarter, as painted) and Render 5 (side left, as painted)] Doors, front fender, rocker line, hood edges: Blue patches and jagged, saw-tooth blue streaks bleed through the red along the rocker line, around the door handles, the fender and the hood edges. This looks like a failed recolour rather than finished paint. (evidence: Source photo 1 (side view): clean panel colour with a straight beige lower band)
- major: [Render 3 (front, as painted) and Render 7 (rear, as painted)] Whole front and rear surfaces: Dark specks and pencil-grain noise still cover the grille, bumper, hood, tailgate, rear window and lower bumper. The notes say these were removed. (evidence: Source photo 1 (front and back views): clean flat surfaces)
- major: [Render 2 (three quarter, neutral white), Render 4, Render 6 and Render 8 (neutra] Shape-check renders: The 'neutral white' renders are not neutral. They still show blue patches, a blue bed, red tail lights, amber lamps and the texture specks, so the shape cannot be checked separately from the paint. The texture also appears baked in, not on separate materials as the notes claim. (evidence: none)
- major: [Render 5 (side left, as painted) and Render 6 (side left, neutral white)] Front fender and front door surface: The surface is wavy and dented, with wrinkled lumps and a dark hole-like spot on the front fender behind the headlight, where the drawing shows smooth panels. (evidence: Source photo 1 (side view))
- minor: [Render 5 (side left, as painted)] Rear quarter and tail light: A thin dark horizontal line still runs across the bed side at fender height towards the tail light. The notes say this line was fixed. (evidence: Source photo 1 (side view))
- minor: [Render 7 (rear, as painted)] Under the rear bumper: A dark, muddy, blotchy area is still visible under the rear bumper, where the drawing shows a neat bumper and hitch. (evidence: Source photo 1 (back view))
- minor: [Render 3 (front, as painted)] Hood front edge and A-pillar sides: The hood front edge shows as a thick, flat slab, with stretched streaky texture down the A-pillars and fender sides. (evidence: Source photo 1 (front view))

**Gemini** (gemini-3.8-flash): fix first, 2/10. The model suffers from severe texture projection failures, including heavy noise specks, comb-like tearing between paint layers, mismatched bed and cab colors, and a punctured dent on the front fender. It is not ready for release.
- major: [RENDER 1, 2, 5, 6] Front passenger-side fender: Punctured indentation / crumpled mesh defect behind the wheel arch ahead of the door seam (evidence: SOURCE PHOTO 1 shows smooth, clean fender bodywork)
- major: [RENDER 1 through 8] Body texturing and paint: Severe texture map failure: jagged comb-like projection artifacts, heavy noise specks, and torn paint layers where red/white clobbers blue (evidence: SOURCE PHOTO 1 shows clean, solid painted body panels with smooth shading)
- major: [RENDER 1, 5] Truck bed sides: Mismatched paint; the cab has been coloured red while the bed remains blue with jagged red fringe lines along the wheel arches and sill (evidence: SOURCE PHOTO 1 shows a unified two-tone color scheme across both cab and bed)
- major: [RENDER 3, 4, 7, 8] Front fascia, headlights, and taillights: Lamps, grilles, and emblems are blurry, low-resolution projected textures on flat surfaces rather than modeled 3D components or clean materials (evidence: SOURCE PHOTO 1 shows defined multi-element headlamps, inset grille bars, and distinct taillight lenses)
- minor: [RENDER 1, 2, 5, 6] Side mirrors: Mirrors are crude blocky cuboids with sharp hard edges instead of contoured aerodynamic housings (evidence: SOURCE PHOTO 1 shows rounded mirror housings)
- minor: [RENDER 1, 2, 5, 6] Door handles: Lumpy, distorted geometry around door handles with heavy projection smearing (evidence: SOURCE PHOTO 1 shows clean, discrete recessed handles)

**OpenAI** (gpt-4.1): fix first, 4/10. The model captures the overall proportions and cartoon style of the reference, but the surfaces are extremely lumpy and faceted throughout. This breaks the intended smooth, clean look of the cartoon drawing. The geometry needs to be smoothed and cleaned up before release.
- major: [RENDER 1: three quarter, as painted] Cabin and hood surfaces: Surfaces are extremely lumpy, wavy, and faceted, especially on the hood, roof, and door areas, which should be smooth per the reference drawing. (evidence: SOURCE PHOTO 1: reference)
- major: [RENDER 2: three quarter, neutral white, shape check] Cabin and hood surfaces: Lumpy and irregular geometry is even more apparent in the neutral render, with visible jaggedness and warping that is not present in the reference. (evidence: SOURCE PHOTO 1: reference)
- major: [RENDER 3: front, as painted] Front fenders and hood: Noticeable dents and warping on the fender and hood areas, which should be smooth and rounded as in the drawing. (evidence: SOURCE PHOTO 1: reference)
- major: [RENDER 4: front, neutral white, shape check] Front fenders and hood: Surface lumpiness and faceting are very clear, especially above the headlights and on the hood. (evidence: SOURCE PHOTO 1: reference)
- major: [RENDER 5: side left, as painted] Cabin and door surfaces: Wavy, uneven surfaces on the doors and roof, which should be smooth and clean per the cartoon style. (evidence: SOURCE PHOTO 1: reference)
- major: [RENDER 6: side left, neutral white, shape check] Cabin and door surfaces: Surface irregularities are highly visible, with jagged lines and non-uniform shapes. (evidence: SOURCE PHOTO 1: reference)
- major: [RENDER 7: rear, as painted] Tailgate and rear surfaces: Tailgate and rear panel are lumpy and not flat as in the reference drawing. (evidence: SOURCE PHOTO 1: reference)
- major: [RENDER 8: rear, neutral white, shape check] Tailgate and rear surfaces: Surface lumpiness and lack of smoothness are clear, especially on the tailgate and bumper. (evidence: SOURCE PHOTO 1: reference)

### Lifeucate town / Hatchback car v3, rework after owner review (`lifeucate_hatchback_v3`)

File sha256: 34ad0797b16b0e92b8328f59e46b0a98d422baa40c15461d26a143749770e332

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Approved hatchback drawing (front, three-quarter, side, back)

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check

**Claude** (claude-opus-5-5): fix first, 3/10. The silhouette and parts layout broadly follow the drawing, but the paint is still a smeared projection with torn pillars, jagged beige bands and red wedges through both bumpers. The neutral renders show the colour is still baked into the mesh rather than split into clean materials. Re-texture it with crisp flat orange and beige regions and proper lamp materials before resubmitting.
- major: [Render 1 (three quarter, as painted) and Render 3 (front, as painted)] Front pillars and windscreen surround: Paint is still torn at the A-pillars: horizontal orange and red streaks bleed out from the windscreen edge onto the pillars and roof. The brief says this was fixed. (evidence: Source 1 (front and three-quarter): clean orange pillars with a crisp dark glass edge)
- major: [Render 1 (three quarter, as painted) and Render 5 (side left, as painted)] Beige lower band and door bottoms: The orange-to-beige boundary is a jagged smear of vertical streaks along both doors and the rear quarter, not a clean line. Beige blotches also appear on the rear corner and the front fender. (evidence: Source 1 (side): a crisp horizontal split between orange body and beige sill band)
- major: [Render 3 (front, as painted)] Front bumper and headlight surrounds: Red V-shaped wedges cut across the beige bumper. Orange streak rectangles surround both headlights and the upper grille slot. (evidence: Source 1 (front): plain beige bumper and clean orange face around the round headlights)
- major: [Render 7 (rear, as painted)] Rear bumper and tail lamps: The rear bumper shows a large red V wedge through the beige band and a stepped seam at the right. Orange rectangular patches sit behind both tail lamps. (evidence: Source 1 (back): continuous beige rear bumper and clean tail lamps set in orange paint)
- minor: [Render 3, Render 5 and Render 7 (as painted)] Paint surface: Scattered black and white speckle dots cover the bonnet, bumpers and tailgate. (evidence: Source 1: smooth, clean paint on all views)
- major: [Render 2, 4, 6 and 8 (neutral white)] Shape-check material: The 'neutral white' renders still show the orange streaks, beige bands and lamp patches. Colour is baked into the base or vertex data rather than separated into materials, contrary to the brief. (evidence: none)
- minor: [Render 3 (front, as painted)] Front indicators: The bumper indicator lamps are dark slots, not the orange lamps in the drawing. (evidence: Source 1 (front): orange indicators either side of the lower grille)
- minor: [Render 5 (side left, as painted)] Side repeater: The small orange side repeater on the front fender is missing. (evidence: Source 1 (side): orange marker on the front wing)
- minor: [Render 7 (rear, as painted)] Tailgate handle bar / rear reflectors: The tailgate shows a thin wiper-like stroke instead of the dark horizontal handle bar. The red bumper reflectors are smeared rather than crisp. (evidence: Source 1 (back): dark tailgate bar above the plate area and small red reflectors in the bumper)
- minor: [Render 1 (three quarter) and Render 5 (side left)] Body shape: The body sides and front are flat and boxy with hard edges. The drawing's bonnet, fenders and roof are softly rounded and bulbous. (evidence: Source 1 (three-quarter and side): rounded cartoon bodywork)
- minor: [Render 1 (three quarter, as painted)] Body colour: The body reads saturated red, not the clean orange stated in the brief and shown on the approved sheet. (evidence: Source 1: orange body)

**Gemini** (gemini-3.8-flash): fix first, 2/10. The asset displays catastrophic texturing issues consistent with uncorrected camera projections, resulting in severe vertical and horizontal smearing across all surfaces. Furthermore, details like headlights, taillights, and side mirrors are crude primitive shapes rather than modeled geometry matching the cartoon reference sheet.
- major: [three quarter, as painted] Texturing / UV Mapping: Severe projection stretching, smearing, and comb-like jagged stripes along panel boundaries and body transitions where textures appear camera-projected rather than properly mapped. (evidence: SOURCE PHOTO 1 shows clean two-tone paint boundaries and solid colours across the vehicle body.)
- major: [three quarter, neutral white, shape check] Headlights: Headlights are crude, thin flat discs protruding awkwardly from the front fascia instead of smooth, rounded spherical enclosures embedded flush within the fenders. (evidence: SOURCE PHOTO 1 front and three-quarter views show smooth spherical headlight pods cleanly integrated into the bodywork.)
- major: [side left, neutral white, shape check] Side mirrors: Side mirrors are sharp, blocky rectangular boxes with thick planar stems rather than the rounded, organic pebble-shaped mirrors shown in the reference. (evidence: SOURCE PHOTO 1 three-quarter and side views show curved, smooth, rounded mirror housings.)
- major: [three quarter, neutral white, shape check] Roof and A-pillars: The roof and A-pillars show visible creasing, lumpiness, and faceted indentations, including a jagged depression along the front windshield frame. (evidence: SOURCE PHOTO 1 three-quarter view shows clean, smooth continuous curvature over the roofline and pillars.)
- major: [rear, neutral white, shape check] Tail lights and rear hatch: Tail lights are flat protruding discs slapped onto the rear corners, and the rear hatch completely lacks the recessed license plate housing, handle trim, and distinct bumper geometry. (evidence: SOURCE PHOTO 1 rear view shows inset tail light lenses, a recessed rectangular number plate recess, and an extruded bumper shelf.)

**OpenAI** (gpt-4.1): fix first, 3/10. The model shape and proportions are correct for the cartoon hatchback, but the textures and paint are severely broken, with tearing, streaking, and jagged edges throughout. The paint is not clean or solid as required by the brief and reference. Please fix the texture mapping and ensure all paint and trim lines are crisp and match the reference drawing before release.
- major: [RENDER 1: three quarter, as painted] body paint and textures: Severe texture tearing and streaking is visible along the window edges, pillars, and lower body, with jagged transitions and missing clean paint lines. The paint is not clean as required by the brief. (evidence: SOURCE PHOTO 1: reference (three-quarter view shows clean, solid paint and crisp edges))
- major: [RENDER 2: three quarter, neutral white] body paint and textures: Texture tearing and streaking is visible even in the neutral version, indicating a mapping or projection issue, not just a paint problem. (evidence: SOURCE PHOTO 1: reference (three-quarter view))
- major: [RENDER 3: front, as painted] front paint and headlight surrounds: Paint around headlights and bumper is jagged and streaked, not matching the clean, round shapes in the reference. (evidence: SOURCE PHOTO 1: reference (front view))
- major: [RENDER 4: front, neutral white] front paint and headlight surrounds: Texture tearing and jagged edges around headlights and bumper are visible even in neutral, showing the issue is not just colour. (evidence: SOURCE PHOTO 1: reference (front view))
- major: [RENDER 5: side left, as painted] side paint and window trim: Paint and trim lines are uneven, with streaks and tears along the window and door edges. The beige lower band is not cleanly separated from the upper body. (evidence: SOURCE PHOTO 1: reference (side view))
- major: [RENDER 6: side left, neutral white] side paint and window trim: Texture tearing and mapping issues are visible along the window and door edges, even in neutral. (evidence: SOURCE PHOTO 1: reference (side view))
- major: [RENDER 7: rear, as painted] rear paint and tail light surrounds: Jagged, streaked paint around the tail lights and bumper, not matching the clean, solid shapes in the reference. (evidence: SOURCE PHOTO 1: reference (rear view))
- major: [RENDER 8: rear, neutral white] rear paint and tail light surrounds: Texture tearing and mapping issues are visible around the tail lights and bumper, even in neutral. (evidence: SOURCE PHOTO 1: reference (rear view))

### Lifeucate town / Park bench v3, rework after owner review (`lifeucate_bench_v3`)

File sha256: 0e798b277b751db25a454ac4a91ae0ba373a2361f3ead8e92d994c87a021808c

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Approved street props drawing; the bench is the second row

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The bench has the right silhouette, slat layout and colours for the Lifeucate sheet, but the cast-iron ends still look like separate pipes. The back upright, arm post and legs meet with visible steps and gaps, and the armrest pokes through the back slats. The slat edges also show noisy, jagged artifacts, so the joints and board edges need cleaning up before release.
- major: [4. RENDER 3: side left (also 5. RENDER 4)] Back upright to rear leg joint: The back upright does not flow into the rear leg. There is a visible step and offset with a light sliver of gap where the thinner angled tube meets the top of the leg, just below the lowest back slat. The reference frame is one continuous cast piece. (evidence: 1. SOURCE PHOTO 1, bench row, third (side) view)
- major: [4. RENDER 3: side left (also 5. RENDER 4)] Front arm post to front leg: The vertical arm post and the front leg are separate tubes. They meet at the seat rail with an offset seam and a hard horizontal break rather than a single joined casting. (evidence: 1. SOURCE PHOTO 1, bench row, third (side) view)
- major: [4. RENDER 3: side left (also 5. RENDER 4)] Armrest rear end: The armrest runs straight back and its end pushes into and through the middle back slat and upright instead of joining the upright cleanly. (evidence: 1. SOURCE PHOTO 1, bench row, second and third views)
- major: [2. RENDER 1: three quarter (also 3. RENDER 2)] Wood slat edges: Every slat edge shows ragged, speckled, saw-tooth dark pixels along its length, like z-fighting or a noisy grain texture bleeding onto the edges. It looks unfinished rather than soft wood grain. (evidence: 1. SOURCE PHOTO 1, bench row, all views show clean slat edges)
- minor: [4. RENDER 3: side left] Seat side rail: The seat rail sticks out past the front leg and past the rear leg as bare tube stubs. (evidence: 1. SOURCE PHOTO 1, bench row, third view)
- minor: [4. RENDER 3: side left (also 2. RENDER 1)] Scroll ends on arm and back top: The scrolls are crude kinked tubes with visible facets rather than smooth rolled curls. (evidence: 1. SOURCE PHOTO 1, bench row, second and third views)
- minor: [2. RENDER 1: three quarter] Cast-iron ends overall: The ends are built from uniform round pipes with flat block feet. They read as a tube frame rather than the shaped, tapering cast-iron legs of the drawing. (evidence: 1. SOURCE PHOTO 1, bench row, second view)

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model fails to capture the sculpted cast-iron design of the reference bench. Instead of an elegant, continuous cast-iron side frame, it is assembled from disjointed, faceted tubular segments with misaligned joints, wavy front legs, and crude pyramidal feet.
- major: [side views] cast-iron side frame joints: The back upright cylinder does not align smoothly with the rear leg cylinder, creating an abrupt disjointed step and visible clipping where the armrest and seat rail intersect. (evidence: SOURCE PHOTO 1 (row 2, column 3))
- major: [side views and three-quarter view] side frame legs and feet: The feet are crude faceted square pyramids attached to cylindrical pipes, whereas the source reference features smoothly contoured, sculpted cast-iron legs that flare organically at the base. (evidence: SOURCE PHOTO 1 (row 2, columns 2 and 3))
- major: [side views] front leg and lower stretcher: The front vertical leg has an unnatural wavy bend, and the lower horizontal arched brace is noticeably faceted with sharp polygonal kinks rather than a smooth curve. (evidence: SOURCE PHOTO 1 (row 2, column 3))
- minor: [three-quarter view] armrest and seat rail ends: The frame members read as crude plumbing pipes with open/flat capped cylinder ends instead of the sculpted, rounded cast-iron scrollwork seen in the reference. (evidence: SOURCE PHOTO 1 (row 2, columns 2 and 3))

**OpenAI** (gpt-4.1): ready, 9/10. This is a strong match to the approved cartoon bench reference, with all main features, proportions, and colours correct. The only minor issue is that the frame tubes could be a bit smoother and rounder at the bends to better match the drawing. Otherwise, it is ready for release.
- minor: [RENDER 3: side left, as painted] frame tubes (legs and armrest): The frame tubes are slightly more angular and faceted than the smooth, rounded curves in the reference drawing, especially at the bends. (evidence: SOURCE PHOTO 1: reference: Approved street props drawing)
