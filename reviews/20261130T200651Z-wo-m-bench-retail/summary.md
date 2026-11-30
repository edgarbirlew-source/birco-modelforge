# Release review: Claude, Gemini and OpenAI

2026-11-30T20:08:24.745Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Victorian Park Bench | ready, 7/10 | fix first, 4/10 | fix first, 6/10 | fix first (1 of 3 ready) |
| Checkout Counter | fix first, 4/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) |
| Gondola Shelving Unit | fix first, 3/10 | fix first, 3/10 | fix first, 5/10 | fix first (0 of 3 ready) |

### Victorian Park Bench (`job-20261130T153014Z-0ac6a0`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): ready, 7/10. The bench has a convincing, well-proportioned shape, with ornate scrolled iron ends and correctly placed slat seat and back. Nothing is floating or missing. The main weaknesses are a noisy iron texture with edge fringing, flat white bolt heads, slat texture seams and a small stray stub under each armrest; cleaning these up would raise the quality noticeably.
- minor: Inner armrest loop on both cast-iron ends (side views, the small vertical tick h: A short stub juts down from the armrest rail into the open loop. It reads as a stray fragment or casting artifact, not intentional ornament.
- minor: Cast-iron end frames, all edges: The iron texture is noisy and speckled, with dark blotches and reddish fringing along the silhouette edges and inside the openings. It looks like baked-in background or seam bleed, not chipped paint.
- minor: Bolt heads on scroll tops, armrest fronts, centre scroll and lower cross-brace: The bolt heads show as flat, bright white blobs with no metallic shading. They read as texture holes, not hardware.
- minor: Back and seat slats, near mid-length (front/back view): Several slats have dark break lines and small light gaps around the centre. These look like texture seams, not deliberate joints.
- minor: Wood slat weathering: The white wear spots are scattered as random blotches. They don't follow edges or grain, so the weathering looks less convincing.
- minor: View labels: Picture 2 is labelled 'front' but shows a side profile, and picture 3 is labelled 'side left' but shows the front/rear. These are labelling errors only, not geometry faults.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset resembles a Victorian bench but exhibits severe visibility issues in side projections and noticeable texture artifacts on the slats.
- major: wooden slats: slats disappear completely in the side orthographic views
- minor: slat textures: prominent noisy white speckling across the wood surfaces
- minor: metal frame: soft, blurry details and uneven surface definition characteristic of rough scan data

**OpenAI** (gpt-4.1): fix first, 6/10. The model captures the general form and style of a Victorian park bench, but the textures and materials need significant improvement for realism. The wood slats look artificial due to repetitive, flat texturing and odd weathering marks. The cast-iron ends are not crisp enough and appear lumpy in places. Please refine the textures for both materials and ensure all parts are properly aligned and grounded.
- major: Wooden slats (seat and back): Texture appears overly flat and repetitive, with visible tiling and unrealistic weathering marks that look like texture artifacts rather than natural wear.
- major: Cast-iron ends (side view): Surface appears lumpy and lacks the crispness expected from cast iron; some areas look slightly melted or imprecise, especially in the scrollwork.
- major: Bench assembly (front view): Some slats appear slightly misaligned or floating, especially at the left edge, breaking the illusion of a solid, well-constructed bench.
- minor: General materials: Both wood and iron lack convincing material definition—wood is too uniform and iron is too matte and lacks metallic highlights.

### Checkout Counter (`job-20261130T153117Z-8cb0b3`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The overall layout is recognisable as a checkout counter and the proportions are reasonable. However, the surfaces are covered in speckle noise, the impulse rack contents are melted blobs, and the requested raised transaction ledge is missing. Clean up the textures, rebuild the merchandise and add a proper raised ledge before this goes into the library.
- major: Side and rear panels (views 2 and 4): Heavy speckle noise of black, white and coloured dots across the white laminate, the oak top and the POS monitor. It looks like baked texture or point-cloud artifacts rather than a clean laminate finish.
- major: Impulse display rack products (right side): The merchandise on the shelves is a blobby, melted mesh with smeared, noisy colours. No individual products can be read, and the shelf edges are lumpy.
- major: Raised customer transaction ledge: There is no raised ledge above the counter top. The top is a single flat oak slab. The only addition is a thin oak rail on the front panel, which reads as a handle or bumper rather than a ledge.
- minor: POS monitor and card reader: The monitor stand and card reader are lumpy and fused when seen in side profile. The silhouettes are irregular, with noisy white flecks.
- minor: Open cubby / bagging shelf (front right of counter): The cubby interior shows a blurry, streaked texture that looks like a baked reflection rather than a defined shelf surface. The shelf divider edges are uneven.
- minor: Side panel (view 4): A blurred, blotchy patch in the panel's middle band with faint horizontal seam lines suggests texture projection errors.
- minor: Base / feet: Small dark lumps under the base read as indistinct feet or casters, and are partly fused with the floor line.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset resembles a scan or noisy reconstruction with severely degraded surface definition, noisy textures, and blobby peripheral props.
- major: POS terminal and card reader: Distorted, melted geometry and noisy silhouette
- major: impulse display rack: Melted items and unresolved shelf details with heavy noise
- major: counter body and surfaces: Extensive point-cloud noise and bake artifacts across panels

**OpenAI** (gpt-4.1): fix first, 5/10. The overall shape and layout of the checkout counter are correct, but the model falls short of photorealism due to poor surface quality, noisy textures, and indistinct details on key elements like the POS and impulse rack. Improve the material fidelity, clean up the surfaces, and add realistic detail to the accessories and products before release.
- major: POS terminal and card reader: Surfaces are lumpy and lack detail, with visible texture artifacts and poor definition, making them look unrealistic.
- major: Impulse display rack (shelves): Products on the shelves are extremely low detail and blurry, with indistinct shapes and textures, breaking photorealism.
- major: Countertop and laminate surfaces: Surface finish is inconsistent, with visible noise and speckling, especially on the side and rear views.
- major: General materials: Materials do not convincingly represent laminate or oak; colors are flat and lack realistic reflectivity or grain.

### Gondola Shelving Unit (`job-20261130T153112Z-e7f6a7`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. The model reads vaguely as store shelving, but it is not usable as a photorealistic gondola. The front and rear faces are covered in noise-like texture, there is no pegboard, the shelves are not white, and the end-cap shelves look melted. The proportions are also too long and low for a 1.8 m tall unit, so it needs regeneration or substantial cleanup before going into the library.
- major: Front and rear faces (views 2 and 4): The whole face is covered in heavy black-and-white salt-and-pepper speckle noise. It reads as a corrupted texture, not as pegboard or painted steel.
- major: Back panel: There is no pegboard. The central panel is plain grey slabs with dark seams, and no pegboard holes are visible anywhere.
- major: Overall proportions (views 1 and 3): The unit is much longer than it is tall, roughly 2:1 in the side view. It should be about 1.8 m tall and 1.2 m long, so it reads as a low counter rack, not a tall gondola.
- major: Shelves: The shelves read as thin grey rounded rails and slabs with mirror-like streaky reflections. They do not look like flat white painted metal shelves, and the 'five shelves each side' layout is not clearly readable.
- major: End cap shelves (right side in views 1 and 3): The shelf tips are lumpy and droop into tapered, melted-looking lips instead of having crisp shelf edges.
- minor: Base deck (bottom in views 1 and 3): The edges are ragged and noisy, with stray dark fragments and small coloured specks along the bottom kick plate.
- minor: End upright (view 1): The vertical post where the end cap meets the shelves has blobby, uneven joins and a speckled surface.

**Gemini** (gemini-3.8-flash): fix first, 3/10. Asset displays scan-like noise, warped geometry, and corrupted textures unsuitable for a photorealistic hard-surface prop.
- major: entire mesh: Severe surface noise, melted edges, and lack of crisp hard-surface geometry.
- major: shelves and back panels: Heavy speckled texture artifacts and missing pegboard detail.
- minor: end cap shelves: Distorted, bloated contours and irregular alignment.

**OpenAI** (gpt-4.1): fix first, 5/10. The model has the basic shape of a gondola shelving unit but falls short of photorealism and retail accuracy. The surfaces are too rough and lack the crispness and detail of real steel shelving, and the pegboard panel is missing its characteristic holes. Improve the materials, add pegboard detail, and refine the shelf shapes for a more convincing result.
- major: shelves and frame: The surfaces are overly rough and lumpy, lacking the smooth, powder-coated finish of real steel shelving. Edges are rounded and imprecise, giving a melted or stylized look rather than crisp manufactured metal.
- major: pegboard back panel: No visible pegboard holes or perforations; the back panel appears solid and does not match the typical retail pegboard look.
- major: materials and texturing: The material is uniformly gray and lacks the reflective, enamel-like quality of powder-coated steel. There is no sign of realistic wear, gloss, or color variation.
- minor: shelf alignment: Some shelves appear slightly warped or uneven, especially visible from the side and rear views.
- minor: end cap: The end cap is not clearly defined or differentiated from the rest of the unit.
