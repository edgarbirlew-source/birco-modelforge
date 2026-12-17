# Release review: Claude, Gemini and OpenAI

2026-12-17T17:50:11.855Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate town / Pickup truck v4, rebuilt from separate parts | fix first, 3/10 | fix first, 3/10 | fix first, 5/10 | **needs correction** |
| Lifeucate town / Hatchback car v4, rebuilt from separate parts | fix first, 3/10 | fix first, 3/10 | fix first, 4/10 | **needs correction** |

### Lifeucate town / Pickup truck v4, rebuilt from separate parts (`lifeucate_pickup_v4`)

File sha256: 7eecb7736f0bb1bee3c9de267e74f64f5d6c84807e0e868fe9771de0f78504e2

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Approved pickup truck drawing (front, three-quarter, side, back)

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check

**Claude** (claude-opus-5-5): fix first, 3/10. The truck's overall layout follows the drawing, but it renders all red instead of the blue body with beige bumpers, flares and rockers described in the brief. Heavy speckle noise across the glass, lights and panels points to overlapping or flipped faces. Fender flares and the four-door details are also missing, so this version needs fixing before release.
- major: [All renders (1, 3, 5, 7)] Body colour scheme: Body, bumpers, rockers and bed are all one red. The brief says the body is blue with separate beige bumpers, flares and rocker panels, and the drawing shows that two-tone, so the separate colour parts did not come through. (evidence: Source photo 1 (all four views))
- major: [Renders 3, 4, 7, 8 (front and rear); renders 5, 6 (side, bed panel)] Glass, grille, headlights, bumpers, tailgate, bed side: Dense black and coloured speckle noise covers the surfaces, typical of overlapping coplanar faces (z-fighting) or inverted normals. It will flicker in game and makes glass and lamps read as noise. (evidence: Source photo 1 (clean flat surfaces in all views))
- major: [Renders 5, 6 (side) and 1, 2 (three-quarter)] Front and rear fender flares: There are no raised wheel-arch flares. The arches are plain cut-outs in the body, whereas the drawing has pronounced beige flares over both axles. (evidence: Source photo 1 (side and three-quarter views))
- major: [Renders 1, 2, 5, 6] Cab doors: There are no door panel lines, B-pillar shut lines or door handles. The drawing clearly shows a four-door cab with handles on each door. (evidence: Source photo 1 (side and three-quarter views))
- minor: [Renders 1, 2] Bed front corners: Tall post-like blocks stick up above the bed rail at the front corners of the bed. The drawing has a flat, continuous bed rail. (evidence: Source photo 1 (three-quarter and side views))
- minor: [Renders 5, 6] Rocker panel: The rocker is a separate flat slab that stops short at each arch and does not wrap into the flares the way the beige lower trim does on the drawing. (evidence: Source photo 1 (side view))
- minor: [Renders 1, 5] Wheels and tyres: Tyres are smooth, with no tread blocks, and the hubs are plain flat grey discs. The drawing shows chunky off-road tread and dished steel wheels. (evidence: Source photo 1 (three-quarter and side views))
- minor: [Renders 3, 4] Front fascia and hood: The nose is a puffy, rounded box with a high, bulging hood edge. The drawing has a flatter, crisper hood and a separate bumper below the grille. (evidence: Source photo 1 (front view))

**Gemini** (gemini-3.8-flash): fix first, 3/10. The model departs drastically from the approved reference sheet in geometry and styling. Proportions are blocky and toy-like, key features such as fender flares and door handles are missing, and bumpers and grilles are crude rectangular extrusions rather than correctly shaped surfaces.
- major: [three quarter and front views (renders 1, 2, 3, 4)] front bumper and grille: Front bumper is a blunt, oversized rectangular box lacking the rounded profile and styled lower intake cutouts of the reference. The grille is undersized, blocky, and inset rather than smoothly integrated into the fascia. (evidence: SOURCE PHOTO 1 (front and three-quarter views))
- major: [side and three quarter views (renders 1, 2, 5, 6)] wheel arches and fender flares: The model completely lacks the distinct contoured fender flares around the front and rear wheel arches seen in the reference; instead, it features flat cutouts and an inaccurate, slab-like lower rocker sill. (evidence: SOURCE PHOTO 1 (side and three-quarter views))
- major: [side views (renders 1, 2, 5, 6)] door handles: Exterior door handles on both the main cabin doors and rear extended cab access are completely missing from the model. (evidence: SOURCE PHOTO 1 (side and three-quarter views))
- major: [rear and three quarter views (renders 1, 2, 7, 8, 9)] cargo bed and rear bumper: The truck bed interior has odd cylindrical corner support posts not present in the design. The rear bumper is an un-sculpted rectangular block missing the central step/recess and profile from the drawing. (evidence: SOURCE PHOTO 1 (rear and three-quarter views))
- minor: [all views (renders 1-9)] side mirrors: Side mirrors are primitive rectangular boxes mounted on thin, right-angled stems rather than the sculpted, aerodynamic mirror assemblies shown in the reference sheet. (evidence: SOURCE PHOTO 1 (all views))
- minor: [side views (renders 5, 6)] cab side windows: The rear quarter window is shaped as a rounded square instead of the trapezoidal silhouette that follows the cab rear pillar rake in the concept art. (evidence: SOURCE PHOTO 1 (side view))

**OpenAI** (gpt-4.1): fix first, 5/10. This model is cleanly built and reads as a cartoon pickup, but the proportions and details do not match the approved reference drawing. The cab, bed, wheel arches, lights, and windows all need to be reshaped to match the reference’s distinctive cartoon style. Please revise the overall proportions and key features before release.
- major: [RENDER 1: three quarter, as painted] Cabin and roof: Cab is too short front-to-back and too tall, making the roof much higher and more boxy than the reference. (evidence: SOURCE PHOTO 1: reference (side and three-quarter))
- major: [RENDER 2: three quarter, neutral white, shape check] Truck bed: Bed is too short and too tall, not matching the long, lower bed in the reference drawing. (evidence: SOURCE PHOTO 1: reference (side and three-quarter))
- major: [RENDER 5: side left, as painted] Wheel arches: Wheel arches are too small and too close to the wheels, lacking the exaggerated clearance and roundness of the reference. (evidence: SOURCE PHOTO 1: reference (side))
- major: [RENDER 5: side left, as painted] Front bumper and grille: Front bumper and grille are too tall and not as wide as in the reference, losing the cartoon proportions. (evidence: SOURCE PHOTO 1: reference (front and three-quarter))
- major: [RENDER 7: rear, as painted] Tailgate and rear lights: Tailgate is too tall and rear lights are too thin and tall, not matching the wide, short lights and tailgate in the reference. (evidence: SOURCE PHOTO 1: reference (rear))
- major: [RENDER 3: front, as painted] Headlights and indicators: Headlights and indicators are too small and not as square or prominent as in the reference drawing. (evidence: SOURCE PHOTO 1: reference (front))
- major: [RENDER 6: side left, neutral white, shape check] Window shapes: Side windows are too small and not as tall or rounded as in the reference, making the cab look cramped. (evidence: SOURCE PHOTO 1: reference (side))

### Lifeucate town / Hatchback car v4, rebuilt from separate parts (`lifeucate_hatchback_v4`)

File sha256: 72b97f6fc1208ba40e3abab35c957ece7b01e72985c6f4bc46d55fa664d1440d

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Approved hatchback drawing (front, three-quarter, side, back)

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check

**Claude** (claude-opus-5-5): fix first, 3/10. The basic cabin, rounded nose, headlights and tail lights follow the sheet. However, the model is solid red with no beige lower band or bumpers, has no door seams or handles, and its glass and panels are covered in z-fighting speckle that shows even in the white render. Fix the overlapping surfaces, add the beige two-tone parts and door details, and clean up the bumper corners and arches before release.
- major: [Renders 3, 4, 7 and 8 (front and rear, painted and neutral white)] Windscreen, rear window, nose, tailgate and bumpers: Dense black and grey speckle across the glass and body panels, still present in the neutral white renders. This points to overlapping coplanar surfaces (z-fighting) or shading noise, not paint, so the surfaces will flicker in game. (evidence: Source 1, front and back views: clean, flat glass and paint)
- major: [Renders 1, 5 and 7 (painted)] Lower body band and front/rear bumpers: The beige lower band and beige bumpers are missing. The whole lower body and both bumpers are the same colour as the body, so the defining two-tone look of the sheet is gone, even though the description says these are separate beige parts. (evidence: Source 1, all views: beige sills, lower doors and bumpers)
- minor: [Renders 1 and 5 (three-quarter and side, painted)] Body colour: The body is saturated red instead of the soft orange-coral on the sheet and in the description. (evidence: Source 1, all views)
- major: [Renders 5 and 6 (side)] Doors: There are no door shut lines and no door handles. The sheet shows a four-door hatch with front and rear door seams and dark handles, while the model reads as a featureless slab under the windows. (evidence: Source 1, side and three-quarter views)
- minor: [Renders 5 and 6 (side)] Front and rear bumper corners: The bumper ends are angular, faceted blocks that jut out below the body with jagged edges. On the sheet the bumpers are smooth, rounded wrap-around pieces. (evidence: Source 1, side and three-quarter views)
- minor: [Renders 5 and 6 (side)] Wheel arches: The arch edges are ragged and black-fringed rather than clean rounded openings. (evidence: Source 1, side view)
- minor: [Renders 1 and 5] Wheels: The wheels are five-lug alloy-style with exposed nuts, while the sheet shows plain silver hubcaps with a simple ring pattern. (evidence: Source 1, side view)
- minor: [Renders 1, 3 and 7] Wipers: The front windscreen wipers and the rear wiper are missing. (evidence: Source 1, front and back views)
- minor: [Renders 3 and 7 (front and rear)] Side edges: A thin black vertical stick with an orange dot pokes out at one side edge. It reads as a stray or floating piece, such as a loose side marker or antenna. (evidence: none)
- minor: [Renders 3 and 4 (front)] Door mirrors: The mirrors sit far out on long thin stalks. The sheet shows compact mirrors mounted close to the A-pillar base. (evidence: Source 1, front view)

**Gemini** (gemini-3.8-flash): fix first, 3/10. The model departs significantly from the approved 2D reference sheet. It replaces the friendly, soft, organic curves of the source with angular, faceted bumpers and harsh transitions. Critical design features are missing, including the two-tone beige lower body, door handles, windshield wipers, and accurate rounded side mirrors and headlights.
- major: [RENDER 1] lower body and bumpers: Entire body is painted a single solid red color; the distinctive beige lower cladding and bumpers from the reference are completely missing. (evidence: SOURCE PHOTO 1)
- major: [RENDER 1, 2, 5, 6] doors and side details: Model completely lacks door cutlines and the black exterior door handles seen on the 4-door reference vehicle. (evidence: SOURCE PHOTO 1)
- major: [RENDER 1, 2, 3, 4] headlights: Headlights are crude, protruding cylinders sitting abruptly on the front fascia rather than smoothly faired into the curved fenders. (evidence: SOURCE PHOTO 1)
- major: [RENDER 1 through 8] side mirrors: Mirrors are blocky rectangular prisms mounted on straight horizontal sticks instead of the rounded, organic teardrop housings in the reference. (evidence: SOURCE PHOTO 1)
- major: [RENDER 1, 2, 5, 6] front and rear bumpers: Bumpers have aggressive, angular, faceted chins protruding outwards, clashing with the smooth, curved, bulbous form of the reference design. (evidence: SOURCE PHOTO 1)
- minor: [RENDER 1, 3, 7] windshield and rear wipers: Front windshield wipers and rear window wiper are completely omitted. (evidence: SOURCE PHOTO 1)
- minor: [RENDER 7, 8] tail lights: Tail lights are flat, boxy rectangular shapes instead of the smooth, rounded vertical light clusters shown on the reference rear view. (evidence: SOURCE PHOTO 1)

**OpenAI** (gpt-4.1): fix first, 4/10. The model is a simplified cartoon car, but it does not match the approved reference drawing in shape or proportions. The body is too boxy, the windows and arches are too square, and key details like the lights and bumpers are not accurate. Please revise the model to better follow the soft, rounded forms and details of the reference art.
- major: [RENDER 1: three quarter, as painted] overall proportions: The model is much boxier and less rounded than the reference, especially at the roof, corners, and wheel arches. The reference has a soft, pillowy look, while the model is angular. (evidence: SOURCE PHOTO 1: reference: Approved hatchback drawing (front, three-quarter, side, back))
- major: [RENDER 1: three quarter, as painted] windows and pillars: The windows are too square and the pillars are too thick and straight compared to the rounded, flowing shapes in the reference. (evidence: SOURCE PHOTO 1: reference: Approved hatchback drawing (front, three-quarter, side, back))
- major: [RENDER 3: front, as painted] headlights: The headlights are modeled as protruding cylinders, but in the reference they are smoothly blended into the body with no visible separation. (evidence: SOURCE PHOTO 1: reference: Approved hatchback drawing (front, three-quarter, side, back))
- major: [RENDER 5: side left, as painted] side profile: The model's side is flat and vertical, while the reference shows a gentle outward curve at the doors and a more pronounced arch over the wheels. (evidence: SOURCE PHOTO 1: reference: Approved hatchback drawing (front, three-quarter, side, back))
- major: [RENDER 7: rear, as painted] tail lights: The tail lights are rectangular and flat, but the reference shows them as small, round, and inset into the body. (evidence: SOURCE PHOTO 1: reference: Approved hatchback drawing (front, three-quarter, side, back))
- major: [RENDER 7: rear, as painted] bumper and lower band: The rear bumper and lower beige band are blocky and not smoothly integrated as in the reference, which shows a continuous, rounded lower section. (evidence: SOURCE PHOTO 1: reference: Approved hatchback drawing (front, three-quarter, side, back))
- major: [RENDER 1: three quarter, as painted] wheel arches: The wheel arches are squared off and not as round or pronounced as in the reference drawing. (evidence: SOURCE PHOTO 1: reference: Approved hatchback drawing (front, three-quarter, side, back))
