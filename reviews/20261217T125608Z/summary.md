# Release review: Claude, Gemini and OpenAI

2026-12-17T13:09:30.385Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate town / Bakery v1, built from the approved bakery drawing | app error 502 | | | |
| Lifeucate town / Porch house v1, built from the approved house drawing | fix first, 5/10 | fix first, 5/10 | ready, 9/10 | **needs correction** (technical gate failed; visual review still ran) |
| Lifeucate town / Food truck v1, built from the approved food truck drawing | fix first, 4/10 | fix first, 4/10 | ready, 9/10 | **needs correction** (technical gate failed; visual review still ran) |
| Lifeucate town / Pickup truck v2, rework after owner review | fix first, 4/10 | fix first, 4/10 | ready, 9/10 | **needs correction** (technical gate failed; visual review still ran) |
| Lifeucate town / Delivery van v2, rework after owner review | fix first, 4/10 | fix first, 5/10 | ready, 9/10 | **needs correction** (technical gate failed; visual review still ran) |
| Lifeucate town / School bus v2, rework after owner review | fix first, 5/10 | fix first, 4/10 | ready, 9/10 | **needs correction** (technical gate failed; visual review still ran) |
| Lifeucate town / Hatchback car v2, rework after owner review | fix first, 4/10 | fix first, 4/10 | fix first, 6/10 | **needs correction** (technical gate failed; visual review still ran) |
| Lifeucate town / Street tree v2, rework after owner review | fix first, 3/10 | fix first, 2/10 | fix first, 3/10 | **needs correction** |
| Lifeucate town / Park bench v2, rework after owner review | fix first, 2/10 | fix first, 1/10 | fix first, 5/10 | **needs correction** (technical gate failed; visual review still ran) |
| Lifeucate town / Trash bin v2, rework after owner review | fix first, 6/10 | fix first, 5/10 | ready, 10/10 | **needs correction** |
| Lifeucate town / Fire hydrant v2, rework after owner review | fix first, 4/10 | fix first, 4/10 | fix first, 6/10 | **needs correction** |

### Lifeucate town / Porch house v1, built from the approved house drawing (`lifeucate_house_v1`)

File sha256: 3c956c09ac2792595f41cf8bbddc05819fbeb3fefa20f9a9f21b6dc752355359

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Approved porch house drawing (front, three-quarter, side, back)

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The shape, layout and colour scheme follow the approved drawing well, and the roof choice matches the three-quarter view. However, the texture is covered in speckle noise and every edge is frayed, so the house looks dirty and unfinished for a kids' show. Clean up the texture and edges, close the small roof-valley gap, and tidy the shrubs, lawn path and back-door placement before release.
- major: [All renders (1 three quarter, 2 front, 3 side left, 4 rear)] Whole texture: roof, siding, trim, porch base: Dense random speckles everywhere: pale dots across the dark shingles and dark dots across the cream siding and trim. The house looks dirty, noisy and unfinished instead of clean flat cartoon colour. (evidence: Source photo 1 (approved drawing): clean, even siding and roof colours with no speckle)
- major: [All renders, clearest in 2 front and 3 side left] Silhouette edges: roof eaves, gable trim, columns, chimney, bushes: Edges are ragged and frayed, with light fringes and jagged pixel noise along every outline instead of crisp boundaries. Eave and gable trim lines look eroded. (evidence: Source photo 1 (approved drawing): crisp, clean eave, column and trim edges)
- minor: [1 three quarter] Roof valley between the front gable and the main roof, near the top centre: A dark triangular gap or opening shows where the front gable roof meets the main roof planes, so the join is not closed. (evidence: Source photo 1 (three-quarter drawing): roof planes meet cleanly)
- minor: [1 three quarter, 2 front, 4 rear] Shrubs and flower beds: Shrubs are identical speckled spheres in muddy olive and brown. The pink-flowering bushes and the soft mounded shapes of the drawing are missing. (evidence: Source photo 1 (front and three-quarter drawing): rounded green bushes with pink flowers)
- minor: [1 three quarter, 2 front] Lawn lot and front path: The lawn is a dull olive and mostly reads as a bare tan slab. The light walkway leading out from the front steps shown in the drawing is missing. (evidence: Source photo 1 (three-quarter drawing): bright green lawn with a path to the steps)
- minor: [4 rear] Back door and steps: The back door and steps sit near the centre. The drawing places the back door and steps to the right of the porch, with a single window on the left. (evidence: Source photo 1 (back drawing): door and steps offset to the right)

**Gemini** (gemini-3.8-flash): fix first, 5/10. The model has critical structural roof issues: the front and rear gables are not aligned, resulting in opposing gables awkwardly protruding through the roof ridges and leaving an open mesh hole at the front roof intersection. Furthermore, the rear porch steps lack physical 3D geometry and are simply painted flat against the foundation wall. These issues need correction before release.
- major: [Render 1, Render 2, Render 4] roof and cross-gables: The front gable is positioned in the center while the rear gable is offset to the right, causing each gable to visibly poke through the opposite roof slope as an unsightly stray peak (visible behind the ridge in Render 2 and Render 4). In addition, Render 1 shows an open hole/gap at the ridge junction where the front gable meets the main roof plane. (evidence: SOURCE PHOTO 1 (views 1, 2, 4))
- major: [Render 4, Render 1] rear porch stairs: The rear porch stairs lack 3D geometry. In Render 4 they are merely flat lines drawn onto the vertical foundation wall with zero step depth, and in Render 1 they are completely omitted. (evidence: SOURCE PHOTO 1 (views 3, 4))
- minor: [Render 2, Render 1] porch entablature / beam: The horizontal fascia beam spanning above the porch columns is modeled excessively thick and tall, appearing much heavier than the slender header beam shown in the reference drawing. (evidence: SOURCE PHOTO 1 (views 1, 2))
- minor: [Render 1, Render 2, Render 3, Render 4] shrubs: The foundation landscaping is modeled as isolated, mottled spherical balls spaced apart, leaving bare foundation wall exposed instead of forming a continuous lush hedge as shown in the source illustration. (evidence: SOURCE PHOTO 1 (all views))

**OpenAI** (gpt-4.1): ready, 9/10. The model is a strong match to the approved drawing, with all key shapes, rooflines, and details present and well-proportioned. Only minor issues are visible: the rear porch railing is incomplete, and the lanterns could be a bit larger. These do not prevent release, but could be improved in a future update.
- minor: [RENDER 4: rear, as painted] Rear porch railing (right side): The rear porch railing is missing on the right side of the house, while the reference drawing shows a full wraparound railing at the back. (evidence: SOURCE PHOTO 1: reference (back view))
- minor: [RENDER 2: front, as painted] Lanterns: The lanterns are present but appear slightly smaller and less prominent than in the reference drawing, where they are more visually dominant. (evidence: SOURCE PHOTO 1: reference (front view))

### Lifeucate town / Food truck v1, built from the approved food truck drawing (`lifeucate_foodtruck_v1`)

File sha256: 0e85de378418e4a01909af76d7db5004e9d0a9a796ae7a53b25ac5484bff90da

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Approved food truck drawing (front, three-quarter, side, back)

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check

**Claude** (claude-opus-5-5): fix first, 4/10. The shape fit is good: silhouette, cab, windows, grille, headlights, rear doors and tail lights all line up with the drawing. The painted texture is badly off, though: the cream areas, bumpers and wheels come out red. The awning stripes and the lit wooden serving counter also do not match the approved sheet. Fix the colour/texture bake and the awning/window paint, then clean up the speckle noise before release.
- major: [Renders 1, 3, 5, 7 (as painted)] Upper body / cream panels: All of the body that should be cream reads as a strong red/salmon. That includes the cab front, upper sides, roof edge band and rear doors. It is not the drawing's own colours, as the description claims. (evidence: Source photo 1 (all four views): cream upper body with teal lower band)
- major: [Renders 1, 5 (as painted) and 2, 6] Awning: The stripes are inverted and washed out: pale cream stripes on red (or on white in render 6). The drawing has bold red-orange and cream stripes. The striped valance looks painted flat onto the body side. (evidence: Source photo 1 (three-quarter and side): red-orange/cream striped awning projecting from the body)
- minor: [Renders 3, 4, 7, 8 (front/rear)] Awning projection: The awning shows edge-on as a plain untextured triangular slab, with no stripes, sticking out from the side. (evidence: Source photo 1 (three-quarter view))
- major: [Renders 1, 5 (as painted)] Serving window interior and counter: The window is flat and tinted red or grey. It lacks the warm amber lit interior, and the counter is not wood-brown. The condiment bottles are white or red instead of red and yellow. (evidence: Source photo 1 (side and three-quarter): warmly lit window, orange-brown wooden counter, red/yellow bottles)
- major: [Renders 1, 3, 5, 7] Front and rear bumpers, wheels: The bumpers are tinted red or pink instead of grey/chrome. The tyres and hubs are tinted dark red instead of black and silver. (evidence: Source photo 1 (front and back views): grey bumpers, black tyres, silver hubs)
- minor: [Renders 3, 4, 7, 8] Texture surface: Speckled dark and light noise dots are scattered over the body and windows. The cab front and windscreen edges look smeared and wavy. (evidence: Source photo 1 (front and back): clean flat paint)
- minor: [Renders 1, 3, 7] Roof vent: The chrome vent cap is lumpy and faceted, with red streaks, instead of a smooth round dome. (evidence: Source photo 1 (all views): smooth chrome vent)

**Gemini** (gemini-3.8-flash): fix first, 4/10. The food truck model cannot be approved. The main service window and awning have been placed on the wrong side of the vehicle (left instead of right), the windshield geometry is warped and wavy, and the textures exhibit incorrect coloring (harsh red upper body and untextured/grayscale interior props).
- major: [three quarter (Render 1, 2), front (Render 3, 4), side (Render 5, 6), rear (Rend] serving window and awning: The serving hatch, counter, and striped awning are built on the driver's (left) side of the truck instead of the passenger/curbside (right) side as designed. (evidence: Source Photo 1 (three-quarter view and side view) clearly shows the serving window and awning on the right-hand side of the vehicle.)
- major: [front (Render 3, 4)] windshield: The windshield glass panes and surrounding rubber seals are lumpy, warped, and distorted along the bottom and outer edges instead of being clean, symmetrical rounded rectangles. (evidence: Source Photo 1 (front view) shows crisp, symmetrical, rounded rectangular windshield frames.)
- major: [three quarter (Render 1), front (Render 3), side (Render 5), rear (Render 7)] body paint / texturing: The upper body panels, hood, roof edges, rear doors, and wheels are colored bright red/pink instead of the specified retro cream color. In alternate renders (Render 2, 6), the interior appliances and condiments appear completely grayscale rather than colored. (evidence: Source Photo 1 shows a two-tone cream upper body and teal lower body, with warm wood interior finishes and colored condiment bottles.)
- minor: [front (Render 3, 4), rear (Render 7, 8)] awning end caps: The front and rear ends of the awning are flat, unmodeled open planar triangles lacking proper depth, framing, or interior lining. (evidence: Source Photo 1 (three-quarter view) shows the awning structure with visible support struts and fabric overhang.)
- minor: [rear (Render 7, 8)] taillight mounts: The vertical stacks of round taillights are mounted on rectangular backing plates that cut across the body seam, which are not present on the reference. (evidence: Source Photo 1 (rear view) shows the taillights mounted directly onto the rear body panel without rectangular backing plates.)
- minor: [front (Render 3, 4), three quarter (Render 1, 2)] side mirror mounts: The side mirrors are mounted via thick, solid horizontal blocks instead of thin tubular metal brackets. (evidence: Source Photo 1 (front and 3/4 views) shows slender tubular mounting brackets for the side mirrors.)

**OpenAI** (gpt-4.1): ready, 9/10. This is a strong, faithful recreation of the approved food truck drawing, with all key features and proportions well matched. Only minor details like the awning's edge and rear door hardware could be tweaked for even closer fidelity, but these do not affect the overall quality. Ready for release.
- minor: [RENDER 3: front, as painted] Awning (right side): The awning's right edge appears to extend further out than in the reference drawing, making it look slightly more prominent from the front view. (evidence: SOURCE PHOTO 1: reference (front view))
- minor: [RENDER 7: rear, as painted] Rear door hinges and handles: The rear door hinges and handles are slightly less pronounced and less stylized than in the reference drawing, appearing a bit more muted and less cartoonish. (evidence: SOURCE PHOTO 1: reference (back view))

### Lifeucate town / Pickup truck v2, rework after owner review (`lifeucate_pickup_v2`)

File sha256: 726348f3f1282d1c5e0390ba4b8b7e0dae2d2309f1315288cc4e41f0706c5ef6

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Approved pickup truck drawing (front, three-quarter, side, back)

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check

**Claude** (claude-opus-5-5): fix first, 4/10. The overall shape, proportions and layout of the pickup match the approved drawing well, and the bed is now properly open. However, heavy black speckle artefacts on the front and rear, a broken hood-to-fender join, smeared and torn fender texture, leftover pale patches and a stretched smear under the rear bumper mean it is not ready. Clean up the texture and the hood geometry before release.
- major: [Render 3/4 (front, as painted / neutral white)] Front and rear faces overall: Dense black speckle noise covers the hood, grille, bumper and headlamps. It also covers the whole tailgate and rear window in Renders 7/8. This looks like broken texture or z-fighting, not paint. (evidence: Source 1, front and back views (clean surfaces))
- major: [Render 3/4 (front)] Hood leading edge and front fenders: The hood front reads as a flat slab sitting over the lamp line. Thin diagonal fender slivers stick out past it at both sides, so the hood and fenders do not meet cleanly. (evidence: Source 1, front view (smooth hood blending into fenders above the grille))
- major: [Render 5/6 (side left)] Front fender behind headlamp: Dark smeared streaks and a black torn patch sit above the front wheel arch. There is also a wavy, lumpy fender surface. (evidence: Source 1, side view (clean front fender))
- major: [Render 1/2 (three quarter)] A-pillar, fender and hood edge: Stray pale and white patches remain at the base of the windshield and along the fender edge. This contradicts the claim that they were removed. (evidence: Source 1, three-quarter view)
- major: [Render 7/8 (rear)] Under rear bumper: A stretched brown wedge-shaped texture smear fills the area below the bumper. The tailgate top shows a dark bar seam. (evidence: Source 1, back view (dark hitch recess under a clean bumper))
- minor: [Render 5/6 (side left)] Bed side / rear fender: A thin dark horizontal seam line runs across the bed side and rear fender flare. The bed top rail has jagged dark stretched texture. (evidence: Source 1, side view)
- minor: [Render 3/4 and 7/8 (front/rear)] Tyres: Seen head-on, the tyres are flat-sided boxes with no tread or rounded shoulders. (evidence: Source 1, front and back views (rounded treaded tyres))
- minor: [Render 3/4 (front)] Door mirrors: The mirrors are oversized plain blocks, noticeably larger and boxier than in the drawing. (evidence: Source 1, front view)
- minor: [Render 5/6 (side left)] Roof line: The roof top edge is wavy and uneven instead of a smooth, slightly rounded line. (evidence: Source 1, side view)

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model has critical mesh defects: a visible puncture/hole in the front fender panel and an anomalous solid geometry blob obstructing the rear undercarriage beneath the bumper. These major geometry errors must be fixed before release.
- major: [side left (renders 5, 6) and three-quarter (renders 1, 2)] front fender: Severe hole and broken geometry with missing polygons penetrating through the front fender panel below the side marker emblem. (evidence: SOURCE PHOTO 1 side and three-quarter views show smooth, continuous sheet metal over the front wheel arch.)
- major: [rear (renders 7, 8)] undercarriage below rear bumper: A solid mound of floating/filled geometry spans underneath the rear bumper, blocking the clearance between the rear tires and the ground. (evidence: SOURCE PHOTO 1 rear view shows open clearance and clean empty space beneath the rear bumper.)
- minor: [three-quarter (renders 1, 2) and side left (renders 5, 6)] side mirrors: Mirrors are modelled as harsh, rectangular box blocks rather than smooth, contoured aerodynamic housings. (evidence: SOURCE PHOTO 1 shows curved, softly rounded side mirrors.)
- minor: [three-quarter (renders 1, 2) and front (renders 3, 4)] cowl / base of windshield: Dented, jagged topology and distorted edge flow along the cowl area where the hood meets the windshield. (evidence: SOURCE PHOTO 1 front and three-quarter views show a clean, flush transition from hood to cowl.)

**OpenAI** (gpt-4.1): ready, 9/10. This is a strong match to the approved cartoon reference, with all major features and proportions correct. Only minor differences in the roundness of the bumper/grille and the size of the tailgate handle are visible. Ready for release after these small notes.
- minor: [RENDER 3: front, as painted] front bumper and grille: The lower grille and bumper are slightly less rounded and more angular than in the reference drawing, which has a softer, more pillowy look. (evidence: SOURCE PHOTO 1: reference (front view))
- minor: [RENDER 7: rear, as painted] tailgate handle: The tailgate handle is less pronounced and slightly smaller than in the reference drawing, where it is more visible and cartoonishly large. (evidence: SOURCE PHOTO 1: reference (back view))

### Lifeucate town / Delivery van v2, rework after owner review (`lifeucate_van_v2`)

File sha256: 657ddf90cd8b068bc55d7ad6f524b4421f36768e19dc165b3f9b2ccf13c279ce

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Approved delivery van drawing (front, three-quarter, side, back)

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check

**Claude** (claude-opus-5-5): fix first, 4/10. The van's shape, window layout, lamps and arches follow the reference sheet well. It is not ready, though. The upper body is red instead of the sheet's yellow, and red bleeds onto the tyres, hubs, bumpers and mirrors. Speckle noise, wavy panels, a pale A-pillar sliver and an unfinished triangle under the rear bumper also remain, so please fix the texture and smooth the surface before release.
- major: [RENDER 1 three quarter, as painted; RENDER 3 front; RENDER 5 side; RENDER 7 rear] Upper body colour: The upper body is red, but the approved sheet has yellow over teal. The brief asks for colours to be judged against the sheet. (evidence: SOURCE PHOTO 1 reference (all four views))
- major: [RENDER 1 three quarter, as painted; RENDER 5 side left, as painted] Tyres and wheel hubs: The tyres are dark red and the hubs are pink-tinted. The red body texture has bled onto the wheels, which show grey and black in the neutral render. (evidence: SOURCE PHOTO 1 reference (side view: black tyres, silver hubs))
- major: [RENDER 3 front, as painted; RENDER 7 rear, as painted] Bumpers, mirrors and lower wheel faces: The bumpers and mirrors have red smears and the lower tyres are blood-red instead of dark grey. This is texture bleed, not clean paint. (evidence: SOURCE PHOTO 1 reference (front and back views: dark grey bumpers and mirrors))
- major: [RENDER 3 front; RENDER 7 rear; RENDER 8 rear, neutral white] Body texture: Black and coloured speckle noise is scattered across the tailgate, hood and lamps. The lamp and window edges are fuzzy with red fringes, and the headlights have red rims. (evidence: SOURCE PHOTO 1 reference (clean flat paint))
- major: [RENDER 2 three quarter, neutral white; RENDER 6 side left, neutral white] Roof and body sides: There are visible vertical ripples and creases across the roof and side panels, and the roof's top edge is wavy in the side silhouette. The wavy surface the rework was meant to remove is still there. (evidence: SOURCE PHOTO 1 reference (smooth panels))
- major: [RENDER 1 three quarter, as painted; RENDER 2 three quarter, neutral white] A-pillar by the mirror: A pale sliver or white streak still shows along the A-pillar between the windscreen and the door window. The colour boundary at the pillar and hood edge is ragged. (evidence: SOURCE PHOTO 1 reference (three-quarter view))
- major: [RENDER 7 rear, as painted; RENDER 8 rear, neutral white] Under the rear bumper: A large flat triangular facet fills the area under the rear bumper and looks unfinished. (evidence: SOURCE PHOTO 1 reference (back view: plain dark bumper))
- minor: [RENDER 1 three quarter, as painted; RENDER 4 front, neutral white] Windscreen wipers: The wiper edges are ragged and smeared into the windscreen frame. (evidence: SOURCE PHOTO 1 reference (front view))

**Gemini** (gemini-3.8-flash): fix first, 5/10. While the overall silhouette and proportions closely capture the reference van, the model cannot be approved due to broken/crumpled geometry at the base of the A-pillars and severe texture speckling and color bleeding across the body, wheels, and trim.
- major: [RENDER 1, RENDER 2, RENDER 3] A-pillar and cowl base: Severe mesh crumpling and tearing at the base of the A-pillars where they meet the cowl and front fenders, causing visible jagged edges and dark geometric artifacts. (evidence: SOURCE PHOTO 1 (three-quarter and front views show clean, smooth, continuous transitions along the A-pillars and cowl))
- major: [RENDER 1, RENDER 3, RENDER 5, RENDER 7] Body texture and materials: Texture map is noisy, speckled with dark artifacts, and suffers from heavy color bleeding across material boundaries (red paint bleeding onto wheel hubs, tires, and bumper trim). (evidence: SOURCE PHOTO 1 (reference illustrates a crisp, clean cartoon finish with distinct color boundaries and solid tones))
- minor: [RENDER 7, RENDER 8] Rear bumper: Two inset red reflector lamps have been modeled into the rear bumper that are not present in the design reference. (evidence: SOURCE PHOTO 1 (rear view shows a plain, uninterrupted rear bumper with no embedded reflector lamps))
- minor: [RENDER 1, RENDER 2, RENDER 5, RENDER 6] Side mirrors: Side mirror housings are blocky and sharp-edged rectangular prisms rather than the soft, rounded forms shown in the concept. (evidence: SOURCE PHOTO 1 (three-quarter and side views show softly radiused, aerodynamic mirror casings))

**OpenAI** (gpt-4.1): ready, 9/10. This is a strong match to the approved cartoon van reference, with accurate proportions and clean geometry. Only minor details like the rear handle and tail lamp shapes could be tweaked for even closer fidelity, but these do not impact the overall readiness for release.
- minor: [RENDER 7: rear, as painted] rear door handle: The rear door handle is slightly less pronounced and not as clearly separated from the door as in the reference drawing, making it less readable. (evidence: SOURCE PHOTO 1: reference (rear view))
- minor: [RENDER 7: rear, as painted] tail lamps: The tail lamps are slightly more rectangular and less rounded than in the reference drawing, which shows more circular lamps. (evidence: SOURCE PHOTO 1: reference (rear view))

### Lifeucate town / School bus v2, rework after owner review (`lifeucate_bus_v2`)

File sha256: 0745b76e460744d36038a19e566c5ce74f206678dfd9ba58a04e1d1b1ec31a38

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Approved school bus drawing (front, three-quarter, side, back)

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check

**Claude** (claude-opus-5-5): fix first, 5/10. The shape is close to the approved sheet: the box body, window layout, grille, round headlights and mirrors all read correctly, and the v1 windshield and arch issues look resolved. The textures are not release quality. They carry speckle noise, half-painted headlights and tail lights, and the red paint has bled onto the tyres, bumpers, hubcaps and glass, while the cream stripe and arch trim are missing. Clean up the texture and lamp materials, keep the dark parts dark, and tidy the ragged front edge before release.
- major: [RENDER 3, 4, 7, 8 (front and rear, painted and white)] Body texture, front and rear faces: Salt-and-pepper speckle (scattered black and white dots) over the front panel, bumper, rear panel and rear bumper. It reads as noise baked into the texture, not as a clean cartoon finish. (evidence: SOURCE PHOTO 1 (front and back views show clean flat paint))
- major: [RENDER 3 and 4 (front)] Headlights: The round lenses are split horizontally: the top half is a lit yellow lens, the bottom half is white, or red in the painted render. The reference lamps are uniformly lit lenses. (evidence: SOURCE PHOTO 1 (front view))
- major: [RENDER 7 and 8 (rear)] Tail lights: Only the top segment of each tail lamp is red. The middle is white with red speckle and the bottom is a pale empty block. The reference has fully red stacked rectangular tail lamps. (evidence: SOURCE PHOTO 1 (back view))
- major: [RENDER 1, 3, 5, 7 (painted)] Tyres, bumpers, mirrors, hubcaps: The red paint is tinted over parts that should stay dark charcoal or black (tyres, bumpers, mirror housings) and over the silver hubcaps, which now read maroon or red. That makes them muddy and hard to read against the body. (evidence: SOURCE PHOTO 1 (all views: black tyres and bumpers, grey hubs))
- minor: [RENDER 1, 3, 5 (painted)] Cream belt-line stripe and wheel-arch trim: The cream waist stripe running round the body and the cream arch outlines are missing. Only a faint pale smear remains across the front under the windshield. (evidence: SOURCE PHOTO 1 (front, three-quarter and side views))
- minor: [RENDER 5 and 6 (side)] Front corner and A-pillar silhouette: The front profile edge is ragged and stepped, with small jagged notches down the nose, instead of a smooth rounded corner. The front top edge in RENDER 1 and 2 is similarly ragged. (evidence: SOURCE PHOTO 1 (side and three-quarter views))
- minor: [RENDER 3 (front, painted)] Windshield glass: Red paint bleeds onto the glass along the right side of the windshield and near the wiper. (evidence: SOURCE PHOTO 1 (front view))

**Gemini** (gemini-3.8-flash): fix first, 4/10. While the underlying geometry captures the overall proportions of the stylized bus well, the asset fails release due to incorrect and heavily degraded texturing. The clean yellow and cream two-tone livery with the prominent beltline stripe is missing, replaced by a noisy, mottled red texture with color bleeding across trim pieces.
- major: [RENDER 1] body paint and livery: The bus is painted in an incorrect, mottled red tone instead of the bright yellow and cream two-tone scheme shown in the approved reference drawing; the distinctive cream horizontal beltline stripe around the body is completely absent. (evidence: SOURCE PHOTO 1)
- major: [RENDER 1] textures and material finish: The textures across the body, bumpers, trim, and windows are covered in heavy stippling, dirt noise, and color bleed instead of the clean, smooth, solid cartoon materials seen in the reference. (evidence: SOURCE PHOTO 1)
- minor: [RENDER 3] destination sign box: The destination sign above the windshield lacks the contrasting cream/white display insert and is filled with the same red body color. (evidence: SOURCE PHOTO 1)
- minor: [RENDER 5] windshield profile: The front windshield line bows outward awkwardly along the A-pillar instead of following the clean, flat rake shown in the reference side view. (evidence: SOURCE PHOTO 1)

**OpenAI** (gpt-4.1): ready, 9/10. This is a strong match to the approved cartoon bus reference, with all major shapes, proportions, and details present. The only minor issue is the rear lights, which could be a bit more rounded to match the drawing. Otherwise, it is ready for release.
- minor: [RENDER 7: rear, as painted] rear lights: Rear lights are slightly less rounded and more rectangular than the reference drawing, which shows more circular/oval shapes. (evidence: SOURCE PHOTO 1: reference (rear view))
- minor: [RENDER 8: rear, neutral white, shape check] rear lights: Rear lights again appear more rectangular than the reference, which shows a more oval/circular style. (evidence: SOURCE PHOTO 1: reference (rear view))

### Lifeucate town / Hatchback car v2, rework after owner review (`lifeucate_hatchback_v2`)

File sha256: bb0b7ad247c76034e1e935c58fbdd65b4116d354044f84f05490ae28e1deaf47

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Approved hatchback drawing (front, three-quarter, side, back)

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check

**Claude** (claude-opus-5-5): fix first, 4/10. The overall shape, glass, round lamps and grille now follow the approved sheet, but the car is all red and has lost the cream two-tone lower band. The geometry has torn jagged edges at the A-pillar and front corner, rippled panels, white seams around the arches and lamp slivers poking out of the silhouette, and the texture is covered in speckle noise. These need fixing before it can go into the show.
- major: [RENDER 1 (three quarter, as painted), RENDER 5 (side left, as painted), RENDER 7] Two-tone body: cream bumpers, sills and lower door band: The whole car is one red colour. The cream lower bumpers, sill band and lower door panels that define the design on the sheet are missing, so the car reads clearly differently from the approved drawing. (evidence: SOURCE PHOTO 1 (all four views))
- major: [RENDER 1 (three quarter, as painted), RENDER 2 (three quarter, neutral white)] A-pillar, front wing and front corner silhouette: The edges are ragged and torn, with jagged stepped fragments along the A-pillar, the front wing top and the front bumper corner. The silhouette breaks up instead of having the smooth rounded corners in the drawing. (evidence: SOURCE PHOTO 1 (three-quarter view))
- major: [RENDER 2 (three quarter, neutral white), RENDER 6 (side left, neutral white)] Front wing, rear quarter panel and doors: The surfaces are wavy and streaky, with vertical ripples across the front wing, the rear quarter and the lower doors where the sheet shows smooth panels. (evidence: SOURCE PHOTO 1 (side view))
- major: [RENDER 5 (side left, as painted)] Wheel arches: A thin white line or gap shows around both arch lips, so the arches are not clean. (evidence: SOURCE PHOTO 1 (side view))
- major: [RENDER 5 (side left, as painted), RENDER 6 (side left, neutral white)] Front headlamp and rear tail lamp in profile: Lamp pieces poke out past the body silhouette as flat slivers: an orange strip at the rear edge and a pale strip at the front. The front and rear ends are also cut off vertically instead of curving into the bumpers. (evidence: SOURCE PHOTO 1 (side view))
- major: [RENDER 3 (front, as painted), RENDER 7 (rear, as painted), RENDER 8 (rear, neutr] Texture across front, rear and lamps: Black and white speckle noise is scattered over the bumpers, tailgate, headlamps and tail lamps. (evidence: SOURCE PHOTO 1 (front and back views))
- minor: [RENDER 3 (front, as painted), RENDER 7 (rear, as painted)] Front indicators and rear bumper reflectors: The amber front indicators and red rear reflectors in the bumpers are pale or body-coloured rectangles instead. (evidence: SOURCE PHOTO 1 (front and back views))
- minor: [RENDER 1 (three quarter, as painted)] Door mirrors: The mirrors are hard-edged boxes with a smeared texture instead of the rounded dark mirrors in the drawing. (evidence: SOURCE PHOTO 1 (three-quarter view))
- minor: [RENDER 3 (front, as painted), RENDER 7 (rear, as painted)] Wheels seen end-on: The wheels read as dark rectangular blocks under the body, with no rounded tyre shape. (evidence: SOURCE PHOTO 1 (front and back views))

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model has significant geometric discrepancies against the approved design sheet. The side mirrors are primitive rectangular boxes rather than smooth rounded shapes, the headlights protrude awkwardly like cylindrical barrels, and there is pinching and topological distortion around the A-pillar base.
- major: [all views (visible in Renders 1, 3, 5, 7)] side mirrors: Side mirrors are modelled as sharp, boxy rectangular prisms instead of the smooth, rounded aerodynamic pods depicted across all views in the reference art. (evidence: Source Photo 1 (front, three-quarter, side, and rear views))
- major: [Renders 1, 2, 5, 6] headlights: Headlamps stick out from the front fascia like protruding cylindrical cans with flat faces, rather than following the curved form of the front fenders with rounded lens covers. (evidence: Source Photo 1 (three-quarter and side views))
- major: [Renders 1, 2] A-pillar base and front fender seam: Visible jagged stepping, pinched topology, and distorted texture stretching where the front right fender meets the A-pillar and hood. (evidence: Source Photo 1 (three-quarter view))
- minor: [Renders 5, 6] wheel arches: Irregular dark crescent geometry/clipping sits within the wheel wells above the tires rather than a cleanly cut, smooth circular fender arch. (evidence: Source Photo 1 (side view))

**OpenAI** (gpt-4.1): fix first, 6/10. The model matches the reference in overall shape and proportions, but the surfaces are too lumpy and wavy for the clean cartoon style shown in the drawing. The wheel arches, hood, and bumpers need to be smoothed and cleaned up, and the lamps should be more crisply defined. Please address these surface and detail issues before release.
- major: [RENDER 1: three quarter, as painted] front fender and hood surfaces: Noticeable wavy and lumpy surfaces on the hood and front fender, which should be smooth and clean per the reference drawing. (evidence: SOURCE PHOTO 1: reference (three-quarter view))
- major: [RENDER 2: three quarter, neutral white] front fender and hood surfaces: Surface lumpiness and visible scan artifacts are prominent, especially on the hood and above the wheel arch. (evidence: SOURCE PHOTO 1: reference (three-quarter view))
- minor: [RENDER 3: front, as painted] headlamp area: Headlamp lenses are not fully round and clean as in the reference; they appear slightly distorted and not as crisp. (evidence: SOURCE PHOTO 1: reference (front view))
- major: [RENDER 4: front, neutral white] front bumper and grille: Surface waviness and lack of crispness in the grille and bumper area, which should be smooth and flat per the drawing. (evidence: SOURCE PHOTO 1: reference (front view))
- major: [RENDER 5: side left, as painted] wheel arches and lower door area: Wheel arches and lower door surfaces show unevenness and lack the clean, rounded cartoon finish of the reference. (evidence: SOURCE PHOTO 1: reference (side view))
- major: [RENDER 7: rear, as painted] rear bumper and lamp area: Surface is lumpy and rear lamps are not as cleanly defined as in the reference drawing. (evidence: SOURCE PHOTO 1: reference (rear view))
- major: [RENDER 8: rear, neutral white] rear bumper and lamp area: Lumpy surface and lack of crispness in lamp and bumper shapes; the cartoon reference is much smoother and more defined. (evidence: SOURCE PHOTO 1: reference (rear view))

### Lifeucate town / Street tree v2, rework after owner review (`lifeucate_tree_v2`)

File sha256: 60eb7acf7900d4960055d44b19c24b1982c1ec218f3773153935d56aad17550a

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Approved street tree drawing (four views)

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 3/10. The trunk shape and the overall tiered crown footprint roughly follow the drawing. However, the new leaf-card canopy renders nearly black with ragged, torn-looking edges, so the tree no longer reads as the bright, puffy green tree on the approved sheet. Fix the leaf-card shading so the cards render the drawing's greens (check normals, double-sided rendering and alpha), tidy the lobe silhouettes, and clean the speckling on the trunk before this goes to Edgar again.
- major: [Renders 1-4 (three quarter, front, side left, rear)] Canopy colour: The foliage renders almost entirely black with only scattered yellow-green flecks. The drawing's crown is a bright, even mid-to-yellow green. This looks like broken leaf-card shading: backfaces, normals or an alpha/texture failure. (evidence: Source photo 1 (approved street tree drawing, all four views))
- major: [Renders 1-4] Canopy silhouette and lobes: The crown outline is jagged and shredded, with flat card edges sticking out like torn paper. The drawing shows ten clearly separated, rounded, puffy lobes in tiers. In the renders the lobes merge into a dark mass and their structure barely reads. (evidence: Source photo 1 (all four views))
- major: [Renders 1-4] Leaf cards: The intended pointed leaves with a midrib cannot be seen. The cards read as noisy black planes with speckles rather than layered leaves. (evidence: Source photo 1)
- minor: [Renders 1, 2 and 4 (three quarter, front, rear)] Boughs: The drawing shows several brown boughs fanning out visibly under the crown. In these renders the boughs are mostly hidden inside the canopy, with only one or two stubs showing. (evidence: Source photo 1)
- minor: [Renders 1-4] Trunk and root flare surface: The trunk is speckled with dark and white pixel dots, and white dots cluster on the root flare in render 1. This looks like texture noise or holes rather than the drawing's clean bark. (evidence: Source photo 1)
- minor: [Render 3 (side left)] Bough tips: Green-tinted stubs appear where the boughs enter the canopy, so the leaf colour is bleeding onto the bark. (evidence: Source photo 1)

**Gemini** (gemini-3.8-flash): fix first, 2/10. The rework fails to capture the bright cartoon aesthetic of the reference drawing. The canopy appears nearly black with noisy, broken-looking leaf cards and harsh silhouettes rather than soft, vibrant green rounded lobes, and the supporting branch structure is largely missing or obscured.
- major: [renders 1, 2, 3, 4] canopy foliage: Canopy texture and shading are extremely dark, noisy, and black with harsh speckled green flecks, failing to reproduce the bright, soft, vibrant stylized green foliage shown in the reference. (evidence: source photo 1)
- major: [renders 1, 2, 3, 4] canopy silhouette: The foliage silhouette is jagged, harsh, and heavily fragmented, losing the clean, rounded, cloud-like lobe volumes clearly defined in the source reference. (evidence: source photo 1)
- major: [renders 2, 3, 4] branches / boughs: The branch structure under the canopy is severely simplified, missing the multiple distinct, organic boughs that split off to support each lobe in the drawing. (evidence: source photo 1)
- minor: [renders 1, 2, 3, 4] trunk base: The base of the trunk shows noisy white speckling and an unfinished flat edge where it meets the ground. (evidence: source photo 1)

**OpenAI** (gpt-4.1): fix first, 3/10. This model does not match the approved cartoon reference in shape or colour. The foliage is too dark, angular, and faceted, lacking the bright, rounded, and fluffy look required. Please rework the foliage to be smooth, puffy, and clearly separated into lobes, and use the correct bright green palette from the drawing.
- major: [RENDER 1: three quarter, as painted] foliage/lobes: The foliage is rendered as dark, spiky, faceted clumps with visible polygon edges, rather than the smooth, rounded, fluffy lobes in the reference drawing. The silhouette is much more jagged and irregular than the soft, puffy look in the source. (evidence: SOURCE PHOTO 1: reference: Approved street tree drawing (four views))
- major: [RENDER 1: three quarter, as painted] foliage/colour: The foliage colour is very dark, almost black in large areas, with patchy yellow-green speckles, which does not match the bright, uniform, and cheerful green tones of the reference. (evidence: SOURCE PHOTO 1: reference: Approved street tree drawing (four views))
- major: [RENDER 2: front, as painted] foliage/lobes: The overall shape of the foliage is too angular and lacks the distinct, rounded lobe clusters seen in the reference. The model's lobes blend together and lose the clear separation between each puff. (evidence: SOURCE PHOTO 1: reference: Approved street tree drawing (four views))
- minor: [RENDER 2: front, as painted] trunk/roots: The trunk and roots are generally correct in placement, but the surface is rough and speckled, lacking the clean, smooth, and stylized look of the reference drawing. (evidence: SOURCE PHOTO 1: reference: Approved street tree drawing (four views))
- major: [RENDER 3: side left, as painted] foliage/lobes: The silhouette is again too jagged and faceted, with no clear, rounded lobe structure as in the reference. The cartoon tree's side view should show three distinct, fluffy lobes, but the model's are merged and angular. (evidence: SOURCE PHOTO 1: reference: Approved street tree drawing (four views))
- major: [RENDER 4: rear, as painted] foliage/colour and shape: The rear view continues the issues: the foliage is too dark, patchy, and angular, not matching the bright, soft, and rounded cartoon style of the reference. (evidence: SOURCE PHOTO 1: reference: Approved street tree drawing (four views))

### Lifeucate town / Park bench v2, rework after owner review (`lifeucate_bench_v2`)

File sha256: 50df78c335d2773241553abf3803c6e01ad9cccf1fbe493454f61d0882ee913b

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Approved street props drawing; the bench is the second row

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 2/10. The bench ends are opaque black square plates with the iron shape painted on them, so the model reads as a bench between two black boards. The ends need the iron shape cut out as real geometry, or an alpha cutout, with a clean charcoal finish and no noisy speckled edges. The slats are close to the drawing but should lose the dark painted edge bands.
- major: [2. RENDER 1: three quarter, as painted] Cast-iron bench ends: Each end is a solid square plate with a black background. The iron outline is only a picture on the plate, not a cut-out shape, so two big black rectangles box in the bench. (evidence: 1. SOURCE PHOTO 1: reference, bench row (open cast-iron ends with see-through gaps))
- major: [3. RENDER 2: front, as painted] Side plate texture: The iron silhouette is grey-brown on solid black, with grainy, speckled edges, stray red pixels and a dark dot near the lower back leg. It looks like a noisy traced image rather than smooth cast iron. (evidence: 1. SOURCE PHOTO 1: reference, bench row (clean dark charcoal iron))
- major: [5. RENDER 4: rear, as painted] Side plate texture (other end): It has the same opaque black square background, grainy edges, red specks and stray dot as the first end. (evidence: 1. SOURCE PHOTO 1: reference, bench row)
- major: [4. RENDER 3: side left, as painted] End plates seen edge-on: The ends are full-height flat boards that stick up above the backrest and down below the seat. Their tops and bottoms are notched and ragged, instead of shaped iron legs and arms. (evidence: 1. SOURCE PHOTO 1: reference, bench row front view)
- minor: [4. RENDER 3: side left, as painted] Slats: The slat edges carry dark speckled bands that read as painted-on lines and dirt, which goes against the brief of 'no painted-on lines'. The boards also look flat rather than rounded. (evidence: 1. SOURCE PHOTO 1: reference, bench row (clean warm wooden slats))
- minor: [3. RENDER 2: front, as painted] Iron end shape: The traced outline is blobby and lumpy, with a drip-like bump under the armrest and a thick pillar. It lacks the cleaner scrolled arm and leg curves of the drawing. (evidence: 1. SOURCE PHOTO 1: reference, bench row side view (third column))
- minor: [2. RENDER 1: three quarter, as painted] Slat attachment: The back and seat slats end against the black plate area, not on the iron arms and legs, so they read as floating between two boards. (evidence: 1. SOURCE PHOTO 1: reference, bench row three-quarter (second column))

**Gemini** (gemini-3.8-flash): fix first, 1/10. The model is completely broken for use in-game. The cast-iron side supports are non-transparent rectangular quads with solid black backgrounds instead of modeled or properly alpha-clipped 3D geometry.
- major: [RENDER 1] side frames: The side frames are unmasked flat rectangular cards with solid black backgrounds instead of cut-out 3D geometry, leaving giant black rectangular walls on both ends of the bench. (evidence: SOURCE PHOTO 1)
- major: [RENDER 2] side frame cutout: Negative spaces between legs, underneath the armrest, and surrounding the frame silhouette are completely opaque black instead of open space. (evidence: SOURCE PHOTO 1)
- major: [RENDER 3] side frame thickness and profile: The cast-iron ends lack 3D dimensional form, bevels, and curved footings, appearing as wafer-thin planar sheets. (evidence: SOURCE PHOTO 1)
- minor: [RENDER 1] backrest slats: The model features 3 backrest slats instead of the 2 wide slats shown in the reference drawing. (evidence: SOURCE PHOTO 1)

**OpenAI** (gpt-4.1): fix first, 5/10. The bench matches the cartoon style and proportions, but the side panels are just flat plates with painted silhouettes instead of being shaped and cut out as in the approved reference. Please model the side panels with the correct 3D shape and cutouts to match the drawing before release.
- major: [RENDER 1: three quarter, as painted] side panels (bench ends): The side panels are flat planes with the silhouette painted on, rather than being modeled in the actual cast-iron shape with cutouts and curves as in the reference drawing. (evidence: SOURCE PHOTO 1: reference: Approved street props drawing)
- major: [RENDER 3: side left, as painted] side panel (profile): The side panel is a solid flat plate with a painted outline, missing the open cutout shapes and 3D contour present in the reference drawing. (evidence: SOURCE PHOTO 1: reference: Approved street props drawing)

### Lifeucate town / Trash bin v2, rework after owner review (`lifeucate_trashbin_v2`)

File sha256: 757e573facb2c6666abd5ea09c26970f9c64ebe7193e141f302f81bd41b0d6b6

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Approved street props drawing; the trash bin is the third row

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 6/10. The v2 bin is clean and solid: the ribs, band, lid and handle are real shapes, and there are no floating parts or holes. The main mismatch is the oversized, thick base plinth, which is far wider and heavier than the thin foot rim on the approved sheet. Slim it down, move the band up under the lid and crisp up the ribs before release.
- major: [2. RENDER 1 three quarter; 3. RENDER 2 front; 4. RENDER 3 side left; 5. RENDER 4] Base ring: The bottom is a thick, wide plinth disc. It sticks out well past the tapered body on every side and takes up about an eighth of the height, so it reads as a pedestal. The drawing has only a thin foot rim, roughly the width of the body bottom. (evidence: 1. SOURCE PHOTO 1, reference sheet, third row (trash bin))
- minor: [3. RENDER 2 front; 4. RENDER 3 side left] Upper band position: The band sits noticeably below the lid, with a strip of exposed ribs between them. In the drawing the band sits close under the lid rim. (evidence: 1. SOURCE PHOTO 1, reference sheet, third row)
- minor: [3. RENDER 2 front; 5. RENDER 4 rear] Body ribs: The ribs are soft, rounded flutes that read as shading. The drawing shows more distinct, evenly spaced vertical ribs with crisper grooves. (evidence: 1. SOURCE PHOTO 1, reference sheet, third row)
- minor: [2. RENDER 1 three quarter] Overall colour: The flat colour is a warm brownish grey, while the sheet's bin is a cooler charcoal grey. (evidence: 1. SOURCE PHOTO 1, reference sheet, third row)

**Gemini** (gemini-3.8-flash): fix first, 5/10. While the fluting and general body proportions are well established, the model deviates noticeably from the approved 2D concept: the base is an oversized flat cylindrical disc instead of a rounded base rim, and the top handle is a rigid, sharp rectangular staple rather than a smooth rounded arch.
- major: [render 1, 2, 3, 4] base: the base is modeled as a wide, thick, sharp-edged cylindrical slab/plinth with a flat step, whereas the source reference shows a subtle, rounded bead/collar at the bottom that tightly contours the body (evidence: source photo 1 (row 3))
- major: [render 1, 3] lid handle: the handle is a sharp-edged, squared rectangular bracket with 90-degree corners, whereas the reference shows a smooth, rounded arched loop with curved corners (evidence: source photo 1 (row 3, all columns))
- minor: [render 2, 3, 4] handle orientation: the handle is oriented perpendicular to the front view (seen edge-on in front view render 2 and wide in side view render 3), whereas in the reference front view the handle is oriented facing forward (evidence: source photo 1 (row 3, columns 1, 3, 4))
- minor: [render 1, 2, 3, 4] lid: the lid is flat on top with a sharp chamfered edge, lacking the gentle rounded domed profile shown in the reference drawing (evidence: source photo 1 (row 3))

**OpenAI** (gpt-4.1): ready, 10/10. This rework of the trash bin is clean and accurate to the reference drawing. The ribs, bands, lid, and handle are all present and correctly shaped, with no visible defects or mismatches. It is ready for release.


### Lifeucate town / Fire hydrant v2, rework after owner review (`lifeucate_firehydrant_v2`)

File sha256: f55fdd144d8d0ce9712d6456f2fbdabd59ea5e8871051cc454ccb8e2220a71d5

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Approved street props drawing; the fire hydrant is the bottom row

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 4/10. The dome, flange, barrel and base match the drawing's proportions and flat red well. However, the front and rear caps are flat discs sitting flush with, or cutting into, the barrel instead of raised caps. In the left side view this shows as a clipped, flickering half-disc, and the edge-on nozzles read as thin plates. Rebuild the caps and nozzles as proper raised parts with centred nuts before release.
- major: [3. RENDER 2: front, as painted] Front pumper cap: The front cap is a flat disc with a flat pentagon painted or inlaid on the barrel. It has no depth. The drawing shows a raised round cap with a nut standing out from the barrel. (evidence: 1. SOURCE PHOTO 1: bottom row, first hydrant)
- major: [4. RENDER 3: side left, as painted] Disc cap on the face between the side nozzles: This flat disc is a planar shape cutting into the curved barrel. Only its edges show, as two half-moon slivers either side of the pentagon. The right half shows speckled flicker, and the cap looks broken. (evidence: 1. SOURCE PHOTO 1: bottom row, first hydrant)
- major: [3. RENDER 2: front, as painted] Left-edge nozzle silhouette: Seen edge-on, the part at the left edge is a thin vertical plate with a square block sticking out of it. It does not read as the rounded nozzle in the drawing. (evidence: 1. SOURCE PHOTO 1: bottom row, first hydrant)
- major: [5. RENDER 4: rear, as painted] Rear cap and right-edge nozzle: The rear has the same flat flush disc with a pentagon nut, and the same thin plate and block at the right edge. The drawing shows the same dimensional nozzle and cap style all round. (evidence: 1. SOURCE PHOTO 1: bottom row, fourth hydrant)
- minor: [2. RENDER 1: three quarter, as painted] Side nozzle nut: The nut on the right nozzle sits off-centre, is skewed, and its faces are oddly sliced. The drawing has a centred hex nut. (evidence: 1. SOURCE PHOTO 1: bottom row, second hydrant)
- minor: [2. RENDER 1: three quarter, as painted] Shape edges (flange, base, nozzles): Edges are ragged and speckled, and the dome steps are faceted, not smoothly rounded as in the drawing. (evidence: 1. SOURCE PHOTO 1: bottom row)
- minor: [3. RENDER 2: front, as painted] Cap outlines: Thin dark broken lines run around the disc outlines, which looks like overlap or seam artefacts. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. The front nozzle is missing its extruded cylindrical body, leaving a flat pad that intersects and clips through the barrel mesh. In addition, the dome has stepped tiers rather than a smooth rounded silhouette.
- major: [RENDER 1, RENDER 3 (Image 2, Image 4)] front pumper nozzle: The front nozzle lacks a protruding cylindrical neck/body and is collapsed into a nearly flat pad that clips directly into the curved barrel, causing visible crescent clipping artifacts across the face instead of extending outward like the side nozzles. (evidence: SOURCE PHOTO 1, bottom row, columns 2 and 3)
- minor: [RENDER 1, RENDER 2, RENDER 3, RENDER 4] bonnet / dome: The top dome is constructed with stepped cylindrical tiers and sharp concentric ledges instead of the smooth, continuously curved bell dome shown in the reference. (evidence: SOURCE PHOTO 1, bottom row, columns 1 to 4)
- minor: [RENDER 1, RENDER 3] front nozzle cap nut: The pentagonal nut and cap on the front nozzle are recessed and intersecting into the barrel surface rather than sitting cleanly atop an extruded nozzle body. (evidence: SOURCE PHOTO 1, bottom row, columns 1, 2, and 3)

**OpenAI** (gpt-4.1): fix first, 6/10. The model is recognizable and matches the cartoon style, but the nozzle placement, dome proportions, and nut size do not match the approved reference drawing. Please adjust these elements to better fit the intended design before release.
- major: [RENDER 2: front, as painted] nozzle placement and size: The side nozzles are too low and too small compared to the drawing, where they are placed higher up and are larger in diameter relative to the barrel. (evidence: SOURCE PHOTO 1: reference: Approved street props drawing)
- major: [RENDER 2: front, as painted] top dome proportions: The dome is too tall and narrow compared to the drawing, where it is shorter and more rounded. (evidence: SOURCE PHOTO 1: reference: Approved street props drawing)
- minor: [RENDER 2: front, as painted] base flange thickness: The base flange is too thick and prominent compared to the drawing, where it is much thinner and more subtle. (evidence: SOURCE PHOTO 1: reference: Approved street props drawing)
- minor: [RENDER 2: front, as painted] nut shape and size: The nuts on the nozzles are too small and not as prominent as in the drawing, where they are larger and more stylized. (evidence: SOURCE PHOTO 1: reference: Approved street props drawing)
- minor: [RENDER 3: side left, as painted] side profile of dome: The stepped dome profile looks faceted and angular, not smoothly rounded as in the drawing. (evidence: SOURCE PHOTO 1: reference: Approved street props drawing)
