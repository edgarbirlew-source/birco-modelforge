# Release review: Claude, Gemini and OpenAI

2026-11-30T16:31:52.979Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Frontier Coat Stand | fix first, 5/10 | fix first, 5/10 | fix first, 5/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Frontier General Store | fix first, 3/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Frontier Clock Tower | fix first, 5/10 | fix first, 5/10 | fix first, 6/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Pressed Tin Ceiling Panel | fix first, 3/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Victorian Gas Lamp Post | fix first, 6/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) |

### Frontier Coat Stand (`job-20261130T113931Z-df4075`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The overall arrangement of hat, duster and coat stand reads correctly for a frontier clothing display. However, the textures are covered in speckle and blotch artifacts, the front coat edges are ragged, and the stand looks like rusty metal rather than turned wood. Clean up the texture bake and redo the materials before adding it to the library.
- major: Entire coat surface (all views, worst on the lower skirt and sleeves in the side: Dense black and light speckle noise is scattered across the canvas. This looks like texture-bake or projection artifacts, not fabric wear.
- major: Coat front opening edges and inner lining (front and three-quarter views): The lining edges are jagged and torn-looking, with blotchy light and dark patches. The coat edge reads as a ragged, broken surface, not a finished hem or facing.
- minor: Cuffs and collar underside: There are heavy dark pixel clusters and smearing in the cuff and collar creases, like the inside of the cuff openings in the front view.
- major: Coat stand legs and hooks: The texture is mottled reddish-brown with pale chip spots. It reads as rusted or chipped painted metal, not turned wood, and no wood grain is visible.
- minor: Hat brim edges: Light beige chip-like spots line the brim edges and band. The felt also shows speckle noise, not a soft felt nap.
- minor: Hat brim (side views): The brim drops steeply on one side and turns up on the other, so the hat looks warped rather than naturally rolled.
- minor: Coat material overall: The coat looks like a smooth, thick, rigid shell with soft molded sleeves fused to the body. It lacks waxed-canvas sheen and drape, and the hem reads like a solid block over the stand legs.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The asset captures the frontier theme well, but the coat hangs unnaturally stiffly and severe speckling artifacts mar the textures.
- major: coat sleeves and body: Drape appears rigid as if worn by an invisible mannequin rather than hanging naturally from a rack
- major: entire model surfaces: Heavy speckled render noise and baking artifacts along edges and seams
- minor: materials: Textures lack defined fabric weave, leather, and wood grain definition

**OpenAI** (gpt-4.1): fix first, 5/10. The overall form and proportions are correct, and the model reads as a frontier-era clothing display. However, the black speckling on every surface is a major visual defect that ruins the realism and makes the materials look corrupted or dirty. Please fix the texture maps or material settings to remove this speckling and re-upload for review.
- major: hat, coat, stand (all surfaces): Heavy black speckling/noise across all materials, making the textures look dirty or corrupted rather than realistic.
- major: coat interior and cuffs: Black speckling is especially dense, making these areas look damaged or moldy rather than worn fabric.
- minor: coat stand base: Wood texture is obscured by speckling, reducing the realism of the turned wood effect.

### Frontier General Store (`job-20261130T134508Z-586f27`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. The overall silhouette reads as an 1880s false-front general store, and the porch, windows and doors are in sensible places. However, the building has no roof and is hollow, the sign text is garbled, the textures are speckled with noise, and there is an odd frame sticking out at the back. Add a tin roof, close the top, fix the sign and textures, and replace the vertical boards with horizontal clapboard before this goes into the library.
- major: Roof / top of building: There is no roof at all. The three-quarter view looks straight down into an empty hollow box, and the interior faces of the walls are visible. The requested tin roof is missing.
- major: Sign board above the porch: The lettering is illegible, garbled text ('6EPIPEAL MEKSENRDES s SOPPLBSS') rather than a clean painted 'General Merchandise & Supplies' sign.
- major: All exterior surfaces (front, side, rear): The textures are covered in black and white pixel speckle noise, most visible in the front and rear views. This reads as a texture or bake artifact rather than aged wood.
- major: Rear of building (left edge of side view): A thin inverted-L frame sticks out behind the back wall. It does not read as any real structure and looks disconnected.
- minor: Interior wall behind the false front (three-quarter view): Large dark smeared blotches on the inner wall look like baked shadow or texture stretching.
- minor: Porch awning: The awning has orange and wood stripes instead of a tin roof, and the ends of the slats look soft and blurry.
- minor: Side and rear walls: The walls show vertical board-and-batten or corrugated grooves rather than the horizontal pine clapboard that was requested. The ends of the false-front parapet stick up as thin posts in the side view.
- minor: Porch props (barrels and crates): The barrels and crates are lumpy, blurry and low detail, and they blend into the shadow under the porch.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model represents the frontier style well but is incomplete due to an entirely missing roof and garbled signage text.
- major: roof: Roof geometry is completely missing, leaving the structure open to the interior
- minor: signboard: Text is distorted and illegible
- minor: interior walls: Texture stretching and pinching visible from the open top

**OpenAI** (gpt-4.1): fix first, 6/10. The overall shape and layout are correct for a frontier general store, but the textures and sign need significant improvement for realism. The signboard must be legible and the wood and roof textures should show more age and variation. Consider adding more detail to the windows and rear façade for a convincing historical asset.
- major: Signboard: Text is blurry and difficult to read, reducing realism and period accuracy.
- major: Wood textures (all sides): Textures are flat and repetitive, lacking convincing weathering or variation expected for aged pine clapboard.
- major: Porch roof: Striped pattern looks artificial and lacks realistic tin or wood texture; appears too clean and uniform.
- minor: Windows: Glass appears opaque and lacks any reflection or depth, making them look flat and unrealistic.
- minor: Rear door and windows: Rear side is very plain, missing period-appropriate details like trim, steps, or weathering.

### Frontier Clock Tower (`job-20261130T134523Z-f45ec1`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The silhouette and structure are right for a frontier clock tower, and the roof and belfry louvers read well. However, the clock faces are smeared and distorted with illegible numerals, and the brick looks like woven fabric. Regenerate or clean up the clock dial and brick textures, and remove the speckle noise, before adding this to the library.
- major: Clock faces (all four sides): Painted clock face textures are blurry, smeared and distorted: Roman numerals are warped and illegible, hands are malformed or doubled, and the rear face reads as a lumpy, irregular oval rather than a clean circle.
- minor: Clock faces, hand positions: Each face shows a different, inconsistent time with mismatched hand shapes, which looks like baked noise rather than designed clock dials.
- major: Brick infill panels: The brick texture reads as fine fabric or burlap weave rather than weathered brick. There are no visible brick courses or mortar at normal viewing distance.
- minor: Lower panels, front and rear: The diagonal brace appears only on the left and right sides. The front and rear lower panels are plain, flat expanses that look unfinished.
- minor: Roof eaves: Shingle edges at the eaves are wavy and lumpy, with speckled noise, white flecks and dark specks across the roof texture.
- minor: Timber frame and roof surfaces: Scattered white and dark speckle artifacts are visible on the beams and posts, for example near the belfry base in the three-quarter view and on the side posts.
- minor: Base: The tower ends abruptly at the bottom, with no plinth, foundation or door visible.

**Gemini** (gemini-3.8-flash): fix first, 5/10. Overall structure matches the frontier concept well, but blurry AI-style clock dial textures and inconsistent structural framing require revision before approval.
- major: clock faces: Distorted Roman numerals and messy hand dial graphics with visible texture artifacts
- minor: lower wall panels: Brick texture lacks depth and realistic brick pattern, appearing as a generic low-resolution grid
- minor: timber bracing: Diagonal brace is applied inconsistently to only one face of the tower
- minor: roof eaves: Lower edge of shingle roof has wavy, uneven silhouette

**OpenAI** (gpt-4.1): fix first, 6/10. The model has the correct overall shape and layout for a frontier clock tower, but the textures and material work fall short of the intended realistic, weathered look. The brick, wood, and clock faces all need more detail, variation, and realism. Address these issues for a higher quality, more convincing asset.
- major: brick surfaces: The brick texture is very flat, repetitive, and lacks the depth, color variation, and weathering expected for realism. It appears more like a grid pattern than real brickwork.
- major: wooden beams and roof: The wood and shingle textures are also flat and lack convincing weathering, grain, or material variation. The roof ridge is especially uniform and the seams are too pronounced.
- major: clock faces: The clock faces are blurry and painterly, with inconsistent line work and no visible glass, depth, or frame detail. The hands are indistinct and the faces look pasted on.
- minor: general surfaces: There are visible speckles/noise and some artifacts on all surfaces, which detracts from realism and clarity.
- minor: timber/brick joinery: The intersection between the timber frame and brick infill is too clean and lacks any sense of construction or wear.

### Pressed Tin Ceiling Panel (`job-20261130T102610Z-e1d7e8`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. The floral medallion pattern looks period-appropriate, but the asset is a textured cube rather than a thin pressed-tin ceiling panel, and the surface reads as stone instead of painted tin. Rebuild it as a flat panel with real embossed relief and a raised molding edge, and use an aged painted-metal material. Also clean up the smudge and the seam lines in the texture.
- major: Overall form: The model is a full cube rather than a thin, flat square ceiling panel section. A ceiling tile should be a shallow sheet, but this reads as a building block.
- major: All six faces: The identical panel texture is repeated on every face, including the sides and back, where a ceiling panel would show only thin edges or a plain metal back.
- major: Material on all faces: The surface reads as off-white carved stone or plaster. There is no metallic sheen and no sign of aged paint over tin, such as chipping, rust or oxidation.
- major: Crown molding edge and medallions: The molding border and floral embossing are only painted into a flat texture. There is no real relief or raised molding profile, so the silhouette and edges are perfectly flat.
- minor: Left side face, right border near mid-height (also visible on the vertical corne: A dark smudge or streak artifact sits in the border band and stands out as a texture flaw.
- minor: Face borders, top center and bottom center: A visible vertical seam or discoloured line runs through the outer border at the midpoint of each face.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The asset is a primitive cube with a ceiling tile texture applied to all sides instead of a flat pressed-tin architectural panel with volumetric molding and relief.
- major: overall geometry: Constructed as a solid cube rather than a thin architectural ceiling panel section.
- major: surface: Embossing and moldings lack actual geometric relief or depth, appearing completely flat.
- minor: texture mapping: Visible artifact markings and repetitive projection across identical cube faces.

**OpenAI** (gpt-4.1): fix first, 6/10. The model captures the basic layout and motif of Victorian pressed tin ceiling tiles, but the textures are too blurry and the material does not look like aged tin. The visible seams and lack of metallic qualities are major issues for historical realism. Improve texture resolution, add metallic reflectivity, and address the seams for a more convincing asset.
- major: all faces: Texture appears blurry and lacks crispness, especially in the floral details, reducing realism.
- major: all faces: Material does not convincingly read as metallic tin; it looks flat and more like painted plaster or paper.
- major: edges and seams: Visible seam lines between tiles and at the cube edges break the illusion of a continuous pressed tin panel.
- minor: all faces: Uniform dirt/grime patterning reduces believability; aging should be more varied and natural.

### Victorian Gas Lamp Post (`job-20261130T102622Z-d53025`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 6/10. The lamp post's overall form and proportions are good and clearly read as an 1880s gas street lamp. However, the green plant-like burner inside the lantern needs replacing. The ladder bar should be recoloured to match the painted iron, and the speckle noise on the iron and glass should be cleaned up before it goes into the library.
- major: Lantern interior (burner, all views): The gas burner/mantle shows as a bright green leafy blob on a dark stem. It reads as a potted plant inside the glass rather than a brass burner.
- minor: Ladder bar (left side and rear views): The bar is near-white with heavy black speckling, so it looks like a birch branch or unpainted pipe rather than painted cast iron matching the column. There is also a stray green fleck near its lower bracket.
- minor: Column, lantern frame and glass (all views): Noisy white speckle artifacts are scattered over the dark iron surfaces and the glass panes, giving a grainy, dirty look rather than realistic paint wear.
- minor: Lantern glass panes (three-quarter view): The glass shows horizontal streaky banding instead of clean or evenly weathered glass.
- minor: Lantern corner finials, lower knobs and support arms: Blotchy white patches look like texture bleed rather than deliberate highlights or chipped paint.
- minor: Base: The base is a plain flared pedestal with only simple rings. It lacks the ornate cast detailing the brief asks for.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The asset captures the basic silhouette of a Victorian lamp post, but flawed ladder bar modeling, messy lantern geometry, and artificial textures prevent it from meeting library standards.
- major: ladder bar: Asymmetrical design with a truncated peg on one side and an unnatural vertical pipe attached along the shaft
- major: lantern top: Wavy, uneven frame geometry and an unrefined, blotchy internal burner mesh
- minor: glass panels: Opaque, painted appearance lacking realistic glass transmission
- minor: column textures: Low-fidelity procedural edge wear and noisy texturing throughout

**OpenAI** (gpt-4.1): fix first, 6/10. The model has the correct overall shape and features for a Victorian gas lamp post, but the textures are low quality and the glass lacks realism. The green marks inside the lantern are distracting and not historically accurate. Improving the glass, iron textures, and ladder bar detail is needed before release.
- major: lantern top: Glass panels are very cloudy and lack realistic transparency or reflectivity, making them look painted rather than glass.
- major: lantern top: Green marks inside the glass look like texture artifacts or paint splatters, not realistic lamp details.
- major: column and base: Surface texture is overly noisy and pixelated, giving an unrealistic, low-resolution appearance to the cast iron.
- major: ladder bar: Ladder bar appears flat and lacks depth, with inconsistent attachment points and visible texture stretching.
- minor: overall: Painted wear and weathering is inconsistent and patchy, especially on the lantern frame and ladder bar, reducing realism.
