# Release review: Claude, Gemini and OpenAI

2026-11-30T16:38:49.017Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Dental Operatory Chair | fix first, 5/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Dental Operatory Light | fix first, 5/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Dental Operator Stools | fix first, 4/10 | fix first, 3/10 | ready, 9/10 | fix first (1 of 3 ready) (technical gate failed; visual review still ran) |
| Dental Cabinetry Console | fix first, 4/10 | fix first, 3/10 | fix first, 6/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Dental Delivery Unit | app error 502 | | | |
| Dental Consultation Desk | fix first, 4/10 | fix first, 3/10 | fix first, 5/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Teal Clinic Armchair | fix first, 6/10 | fix first, 5/10 | ready, 9/10 | fix first (1 of 3 ready) (technical gate failed; visual review still ran) |

### Dental Operatory Chair (`job-20261130T024327Z-d139cc`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The chair's shape and proportions read clearly as a modern dental chair, with headrest, armrests, base and foot pedal all present and attached. However, the requested photorealistic materials are entirely missing, and several surfaces show speckled, noisy texture and lumpy details. Assign proper upholstery, white powder-coat and brushed aluminium materials, and clean up the noisy surfaces and the pedal cable before library release.
- major: Whole model materials: Everything is one uniform mid-grey. The requested seamless upholstery, white powder-coated base and brushed aluminium are missing, so the upholstery, frame and metal parts look the same.
- major: Seat underside / column between seat and base (three-quarter view): A blotchy, speckled grey patch that looks like a noisy or unfinished texture, not a clean surface.
- minor: Backrest spine, rear seat shell and base (front and rear views): Scattered dark speckles and pitting across the surfaces, like scan noise or dirty texture baking.
- minor: Foot control pedal and cable (left of base plate, three-quarter and side views): The pedal cable is thin, wobbly and lumpy and lies irregularly on the floor plate. The pedal itself is a crude flat disc and does not read as a proper foot control.
- minor: Base plate edges (side view): Uneven, bumpy edges with small chips along the floor plate outline.
- minor: Headrest handle bar and armrest posts: Slightly lumpy, rough surfaces with small blemishes. The headrest handles are darker than the other parts for no clear reason.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Model lacks finished materials and exhibits soft, scan-like topology artifacts around mechanical parts and the base.
- major: overall asset: Missing required textures and materials; rendered in flat grey clay.
- major: base and foot pedals: Melted, low-fidelity scan-like geometry with poorly defined edges.
- minor: mechanical joints and headrest: Lacks crisp mechanical seams and articulation definition.

**OpenAI** (gpt-4.1): fix first, 6/10. The model has the correct overall shape and features for a dental operatory chair, but the surfaces are too rough and the materials are not realistic or differentiated. For PDF 19 Architectural Specialty Interiors, the chair needs smoother, more refined forms and clear, photorealistic materials for upholstery, metal, and plastic. Address these issues before release.
- major: upholstery surfaces (seat, backrest, headrest): Surfaces appear lumpy and faceted rather than smooth and seamless as described; lacks realistic material definition.
- major: base and foot pedal: Base and pedal lack the appearance of white powder-coated metal and brushed aluminium; materials are flat and undifferentiated.
- minor: armrests: Armrests are blocky and lack detail, with visible seams and no clear material separation.
- major: general material/texture: No visible texturing or material separation between upholstery, metal, and plastic components; overall look is monotone and not photorealistic.

### Dental Operatory Light (`job-20261130T032117Z-0009db`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The silhouette and proportions read convincingly as a dental operatory light, and the parts connect properly with nothing floating. However, the asset has no white housing or clear lens materials, and it carries scan-like noise, specks and lumpy detail on the lamp face and mounting plate. It needs proper materials and surface cleanup before it goes into the library.
- major: Whole model materials: Everything is one uniform matte grey shader. There is no glossy white housing, no clear or transparent lens, and no LED emitter material, so it does not meet the photorealistic clinic materials brief.
- major: Lamp head lens/reflector face: The lens area is opaque grey with flat shaded wedges, and no glass or lens surface is visible. The reflector interior shows blotchy, noisy shading and banding lines.
- major: Central knob/handle on lamp face: The surface is lumpy and speckled with scattered dark and light pixel noise (visible in the three-quarter and side views), like a rough scan or bad bake.
- minor: Ceiling plate top face: A large black square region sits in the middle of the top face, with many black dots and holes scattered around it. It reads as missing or inverted geometry or unfilled holes rather than designed features.
- minor: Ceiling plate rim and yoke arms: Random black specks, nicks and scratches are scattered across the rim, the post and the right yoke arm, giving a dirty, artifact-ridden surface.
- minor: Lamp housing rim: Faint horizontal banding and streaks run across the outer housing surface (front view, side views), suggesting faceting or scan striping.
- minor: Arm articulation: The arm is a single rigid yoke attached directly to a short post. The articulated multi-segment arm in the brief is barely represented.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The asset resembles an unrefined 3D scan lacking proper materials, clear glass/lens separation, and the required articulated arm assembly.
- major: arm: missing articulated extension arm specified for ceiling mounting
- major: materials: uniform diffuse clay look lacking realistic clinic materials and transparent lens
- minor: mounting plate: surface noise, irregular pitting, and black texture bake artifacts
- minor: light head: scan-like surface roughness and melted geometry on central components

**OpenAI** (gpt-4.1): fix first, 5/10. The overall shape and proportions are correct for a dental operatory light, but the model suffers from significant surface and material issues. The black specks, pitting, and lumpy surfaces must be fixed, and the materials need to be updated for a clean, photorealistic clinic appearance. The lens should be transparent or semi-transparent with appropriate reflectivity.
- major: all surfaces: Numerous black specks and pitting visible, likely texture or scan artifacts, especially on the mounting plate, arms, and lamp housing.
- major: lamp housing and handles: Surface appears lumpy and uneven, with visible faceting and roughness, detracting from a clean, manufactured look.
- major: materials: Material is flat and lacks the gloss and reflectivity expected of a photorealistic white plastic/metal medical device; overall finish is dull and unrealistic.
- major: lens: Lens is opaque and lacks transparency or reflective qualities, which is not accurate for an examination light.

### Dental Operator Stools (`job-20261130T032129Z-db0afb`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The overall shapes of the two stools are reasonable, but the torso support arm is on the operator stool instead of the assistant stool and appears to float without a mount. The chrome surfaces are speckled and blotchy, which is not acceptable for a photorealistic clinic asset. Move a properly attached arm to the foot-ring stool and clean up the metal texturing before release.
- major: Assistant stool (right stool, with foot ring): There is no torso support arm. The brief says the assistant stool should have both the foot ring and the torso arm, but here the arm is on the other stool.
- major: Operator stool (left stool) torso arm: The arm pad is placed on the operator stool, which should not have one. In the front view it appears as a separate block beside the backrest post with no clear mount.
- major: Torso arm attachment: In both side views the arm pad ends short of the backrest post and has no visible bracket, so it reads as floating.
- major: Foot ring and base chrome: The metal surfaces have dark blue-black speckles and smears, most visible on the foot ring and the base legs in the three-quarter view. The metal reads as dirty matte white paint rather than clean chrome.
- minor: Backrest posts: The posts are patchy, with a white band and blue lower section and blurred edges where the two colours meet.
- minor: Casters: The caster wheels and housings are lumpy, with smeared edges and dark streaks along the leg undersides.
- minor: Right stool height lever: No height-adjustment lever is visible on the assistant stool, while the operator stool has one.

**Gemini** (gemini-3.8-flash): fix first, 3/10. Asset exhibits severe reconstruction issues including floating parts, irregular caster geometry, and distorted metal textures.
- major: torso support / armrest: disconnected and floating above the seat
- major: foot ring: floating with no visible spokes or connection to the central cylinder
- major: base and casters: warped geometry and blotchy texture artifacts
- minor: backrest support: mismatched texture projection and jagged transition seams

**OpenAI** (gpt-4.1): ready, 9/10. Both stools are modeled accurately for their intended use, with all key features present and realistic materials. The only minor issue is the foot ring's texture, which looks a bit more worn than the rest, but this does not detract significantly from the overall quality. Ready for library inclusion.
- minor: assistant stool foot ring: Texture appears slightly dirty or scratched, which may be intentional for realism but is more noticeable than on other chrome parts.

### Dental Cabinetry Console (`job-20261130T032131Z-75d7a7`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The overall layout and proportions of the dental console are right and immediately recognisable. However, there is a floating block under the upper cabinet, heavy speckle noise on the cabinet sides, blotchy countertop and sink texturing, and the backsplash accessories are melted shapes. Clean the textures, remove or attach the stray piece, and rebuild the small hardware and faucet with proper stainless materials before release.
- major: Under the front edge of the upper cabinet (both side views): A small rectangular block floats in mid-air below the upper cabinet's front lip with no visible connection to the cabinet or the backsplash.
- major: Cabinet side panels, upper and lower (both side views): The grey laminate is covered in dense white speckle noise that looks like texture or bake artifacts rather than a clean clinic laminate.
- major: Countertop top surface and sink basin: Large irregular dark blotches are scattered across the white top and into the sink. They read as smeared texture rather than a clean solid surface, and the sink bowl is shallow and indistinct.
- major: Backsplash accessories under the upper cabinets (front and side views): The light fixture, bone-shaped bracket, boxes and dispensers are melted and lumpy blobs with unclear form. The side views show bulging, mushy shapes against the rear panel.
- minor: Faucet: The gooseneck has an uneven, lumpy profile with a blobby valve body and a pitted surface. It does not read as stainless.
- minor: Drawer and door pulls: The pulls are rendered in the same dull grey as the casework, with no stainless metallic finish, and their surfaces are slightly bumpy.
- minor: Upper cabinet door frames and glass: Frame edges are wobbly and grainy, and the glass panes are flat opaque grey with no transparency or reflection.
- minor: Toe kick and base underside (side views): Irregular lumps protrude below the plinth, forming an uneven bottom edge.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The model suffers from characteristic AI generation/reconstruction defects including floating geometry, melted hardware on the backsplash, poorly defined plumbing fixtures, and noisy textures. It requires substantial cleanup and remodeling before it can be considered production-ready.
- major: under upper cabinet: A disconnected floating component is hovering in mid-air below the upper cabinet overhang (visible in both side profiles).
- major: backsplash: Melted, distorted geometry resembling crushed pipes and incomplete dispenser boxes merged improperly into the wall surface.
- major: faucet and sink: Blobby, distorted, and poorly defined geometry lacking clean mechanical edges expected for clinic fixtures.
- minor: side panels and overall mesh: Heavy surface speckling/noise artifacts and melted, overly soft bevels typical of rough photogrammetry or generative mesh outputs.
- minor: upper cabinet doors: Window panes are rendered as solid flat grey surfaces without realistic glass shading or internal cabinet depth.

**OpenAI** (gpt-4.1): fix first, 6/10. The overall shape and layout are correct for dental cabinetry, but the textures and materials need significant improvement. The speckling on all surfaces is especially distracting and makes the model look unclean, which is not suitable for a clinical environment. Sharpen the hardware and improve material definition for a more photorealistic result.
- major: countertop and side panels: Heavy speckling and noise in the material/texture, making the surfaces look dirty or corroded rather than clean laminate or solid-surface material.
- minor: cabinet doors and drawers: Handles and panel lines are indistinct and lack depth, making them appear flat and unrealistic.
- minor: hardware (sink, faucet, dispensers): Details are blobby and lack crispness, especially around the faucet and wall-mounted accessories.
- minor: upper cabinet glass/panels: Glass or panel surfaces are opaque and do not read as glass or translucent material.

### Dental Consultation Desk (`job-20261130T091312Z-0a9c1d`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The overall shape and layout fit the brief: rounded pedestals, a white top, an oak modesty panel and a monitor on an arm. The textures are not ready. There is a badly smeared projected texture inside the left pedestal, and speckle noise and ghost patterns cover the oak, the arm and the top edge. Retexture these surfaces cleanly, and make the cable tray read as a distinct part, before adding the model to the library.
- major: Inner face of left pedestal (three-quarter view, under the desktop): Smeared, projected texture garbage: dark, green and grey photographic patches instead of oak veneer.
- major: Rounded pedestal end panels (both narrow end views): Heavy white and teal speckle noise and ghosted rectangular outlines, like baked-in drawer shapes, across the oak surface.
- major: Monitor arm and monitor edges (narrow end views): Arm is covered in dark and brown speckles, and the monitor bezel edge shows red tinting and a lumpy, uneven profile.
- minor: White solid-surface top edge: Edge band has a gritty, multicoloured speckle pattern instead of a clean white solid-surface finish.
- minor: Bottom of right pedestal and plinth bands (long-side view and end views): Wavy distortion near the base of the right pedestal, and noisy grey plinth strips.
- minor: Cable tray on modesty panel: Shown only as a thin grey bar on the panel face; it does not read clearly as a cable tray.
- minor: View labels: The attached views do not match their labels: the 'front' and 'rear' images show the narrow ends, and 'side left' shows the long side.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The model resembles an unrefined 3D scan or AI generation with melted hardware geometry, noisy and smeared textures, and a lack of clean, photorealistic materials.
- major: monitor arm and mount: Lumpy, organic, pipe-like geometry with soft and melted-looking joints rather than clean, manufactured mechanical hardware.
- major: inner leg / knee well: Severe texture smearing, stretching, and distortion visible on the interior side of the left pedestal leg.
- major: side pedestals: Flat, muddy textures covered in noisy speckling with strange phantom rectangular embossed artifacts baked onto the side profiles.
- minor: desktop: The perimeter edge displays rough, noisy scanning/generation artifacts rather than crisp, manufactured solid surface chamfers or fillets.
- major: materials: Fails to meet photorealistic clinic standards; lacks realistic oak wood grain, clear surface finishes, and crisp PBR detailing.

**OpenAI** (gpt-4.1): fix first, 5/10. The overall shape and proportions are correct for a dental consultation desk, and the monitor arm is well-placed. However, the materials and textures are not photorealistic: surfaces are noisy, speckled, and appear worn or dirty, which is unsuitable for a clinic setting. Please refine the materials to achieve a clean, realistic finish and fix the texture mapping issues.
- major: desk top and modesty panel: Surface materials appear heavily speckled and noisy, lacking the clean, smooth look of real solid surface and oak veneer; this breaks photorealism.
- major: monitor arm and monitor: Both show significant speckling and uneven coloration, making them look dirty or corroded rather than clean and professional as expected in a clinic.
- major: desk edges and corners: Edge wear and texture artifacts are visible, which are unrealistic for a well-maintained clinic desk.
- minor: modesty panel (front): Texture stretching or mapping issues are visible, especially on the left side, disrupting the wood grain appearance.

### Teal Clinic Armchair (`job-20261130T091434Z-3c8d53`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 6/10. The armchair's form, upholstery and sled-base layout fit the dental consultation brief, and the teal vinyl looks clean. The steel base has dark stain-like blotches and flat, speckled texturing, which spoils the photorealistic clinic look. Clean up the steel material and the seam artifacts, check the seat cushion overhang, and supply a true rear view before release.
- major: Steel sled base, front legs and bottom crossbar (front view): Dark smudges and blotches near the top of both front legs and at the lower corners of the base read as rust or grime. That is wrong for clinic-clean brushed steel.
- minor: Steel runners (side views): The runners look flat matte white or painted rather than brushed metal. They also carry stray teal specks and small dark marks along the floor rail.
- minor: Seat cushion front edge: The seat cushion pokes slightly past the front faces of the armrests. In the side views it shows as a small lump sticking out beyond the arm panel.
- minor: Seat and arm seams (three-quarter view): Thin light jagged lines and speckles run along the seat cushion edges and the inner arm joins, like texture seam artifacts.
- minor: Base-to-seat mount (side views): The base touches the seat only through a short dark plate under the front half. The rear of the seat body appears to hover with nothing visibly holding it up.
- minor: Image set: The image labelled 'rear' is actually a second side view, so the back of the chair is never shown and cannot be checked.

**Gemini** (gemini-3.8-flash): fix first, 5/10. Proportions and primary geometry match the intended design, but noticeable texture noise on the metal base and blotchy baked shadows require refinement.
- major: metal sled base: blotchy texture artifacts and noisy shading on the tubular frame
- minor: armrest interior: uneven, dark ambient occlusion shading smudges
- minor: vinyl upholstery: flat shader lacking realistic vinyl surface detail and gloss

**OpenAI** (gpt-4.1): ready, 9/10. This is a strong, photorealistic clinic armchair model with accurate materials and proportions. Minor texture and seam artifacts are present but do not detract from its suitability for visualization or asset library use. Ready for release.
- minor: steel sled base (all views): Some subtle texture tiling or banding is visible on the steel, slightly reducing photorealism.
- minor: vinyl upholstery (front and side views): Very faint seam lines or shading artifacts are visible at some edges, but these are minimal and do not break the overall realism.
