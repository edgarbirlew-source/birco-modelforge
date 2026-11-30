# Release review: Claude, Gemini and OpenAI

2026-11-30T17:10:01.739Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Glass Partition Wall | no answer (400) | fix first, 3/10 | fix first, 6/10 | incomplete (0 ready so far) (technical gate failed; visual review still ran) |
| Ceiling HVAC Duct | fix first, 5/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Acoustic Ceiling Grid | no answer (400) | fix first, 2/10 | fix first, 4/10 | incomplete (0 ready so far) (technical gate failed; visual review still ran) |
| Break Room Casework | fix first, 3/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Office Workstation Desk | fix first, 5/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |

### Glass Partition Wall (`job-20261130T050933Z-45a8a3`)

Pictures: three quarter, front, side left, rear

**Claude**: no answer (400)

**Gemini** (gemini-3.8-flash): fix first, 3/10. The model fails to represent a glass partition wall due to fully opaque panel materials and noisy, melted geometry across the frame and hardware components.
- major: panels: Materials are completely opaque solid grey with no transparency, refraction, or reflection properties of tempered glass.
- major: door hardware: Lever handle and hinges are melted, blobby, and poorly defined rather than crisp manufactured hardware.
- major: frame: Frame profiles have irregular, rough, and wavy geometry typical of low-quality photogrammetry/generative meshes rather than clean extruded aluminum.
- minor: door bottom: Bottom frame terminates abruptly at the door opening with no clean sill, gap, or proper clearance threshold.

**OpenAI** (gpt-4.1): fix first, 6/10. The overall shape and proportions are correct for a commercial glass partition wall with a framed door, but the materials and details fall short of photorealism. The glass needs proper transparency and reflectivity, and the aluminum frames and hardware require more realistic textures and finer modeling. Address these issues for a higher-quality asset.
- major: glass panels and frames: The glass and aluminum frame materials look flat and lack realistic reflections or transparency, making the model appear cartoonish rather than photorealistic.
- major: door handle and hinges: The door hardware is blocky and lacks detail, which detracts from realism.
- minor: edges of frames: The edges of the aluminum frames show visible roughness and noise, which looks like texture or geometry artifacts.
- major: glass panels: No visible transparency or refraction in the glass, making it look like opaque plastic rather than glass.

### Ceiling HVAC Duct (`job-20261130T051000Z-422a38`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The overall arrangement of duct, hangers, flex branch and diffuser is correct and recognizable. However, the materials are flat grey with noisy speckle artifacts, the diffuser grille is a blurry texture, and the hanger rods end in knobs instead of reaching a ceiling. These need fixing before it can serve as a photorealistic exposed-ceiling asset.
- major: Main rectangular duct: Flat, uniform grey plastic-like material with no galvanized spangle, sheen or seam detail. This misses the photorealistic galvanized steel finish the brief asks for. Scattered white speckle noise also shows along the top edges and joints.
- major: Ceiling diffuser (base): The four-way louver/grille detail is a blurry, smeared baked texture rather than crisp geometry, most visibly in the front and rear views. The face is noisy and mottled, and the diffuser does not clearly read as a square four-way diffuser.
- major: Hanger rods (both trapeze sets): The rods end in rounded bulb knobs in mid-air instead of continuing as threaded rods to a ceiling anchor, so the hangers look like they support nothing. The surface is covered in dark speckle artifacts.
- minor: Flexible branch duct: It is smooth and plain, with no visible corrugation or helix texture, so it reads as a rigid bent pipe rather than flexible duct. The dark, noisy shading makes it look rough.
- minor: Duct end caps: Both ends are closed, rounded boxes with no flange, connector or open profile. That looks odd for a duct section, and the soft rounded corners suit a toy more than sheet metal.
- minor: Branch takeoff at duct underside: The joint where the branch meets the main duct is soft and blended, with no collar or takeoff fitting visible.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset lacks realistic mechanical detailing, proper hanger hardware, and correct sheet metal finishes for architectural visualization.
- major: hangers: Truncated rods with rounded ends instead of ceiling mounts
- major: diffuser: Blobby geometry lacking distinct 4-way louvers
- minor: branch duct: Smooth deformed tube lacking flexible duct corrugation
- minor: materials: Lacks galvanized steel textures and photorealistic detailing

**OpenAI** (gpt-4.1): fix first, 6/10. The model has the correct general shape and layout for an exposed HVAC duct section, but it falls short of photorealism. The surfaces are too smooth and lack metallic texture, the diffuser is not visually accurate, and the hanger rods are oversized. Add realistic materials, more detail to the diffuser, and refine the hardware for a convincing asset.
- major: duct and diffuser surfaces: Surfaces are overly smooth and lack the expected photorealistic galvanized steel texture; appear plastic and uniform, not metallic.
- major: hanger rods: Rods are very thick and lack detail at the attachment points; they appear stylized and not realistic for typical ceiling suspension hardware.
- major: diffuser: The diffuser is not clearly defined as a four-way grille; it looks like a simple block with no visible slots or vanes.
- minor: material transitions: Transitions between duct, branch, and diffuser are visually muddy and lack crispness; welds or seams are not clearly visible.
- minor: overall wear/detail: No visible screws, seams, or fasteners; lacks the small details that would make it photorealistic for a tenant build-out.

### Acoustic Ceiling Grid (`job-20261130T051000Z-baeb00`)

Pictures: three quarter, front, side left, rear

**Claude**: no answer (400)

**Gemini** (gemini-3.8-flash): fix first, 2/10. The asset fails to represent a suspended acoustic ceiling grid. It is an untextured, single-piece molded panel with incorrect layout, missing T-bar profiles, missing mineral fibre tile textures, and a blank recess instead of an LED troffer light.
- major: entire asset: Completely lacks materials and textures; presented in a flat untextured clay/default gray material instead of photorealistic mineral fibre and metal materials.
- major: grid structure: Modeled as a single continuous molded panel with an extruded outer rounded lip, rather than an authentic suspended ceiling assembly with interlocking metal T-bar runners and independent drop-in ceiling tiles.
- major: grid layout: Layout is a 3x3 rectangular grid instead of a 2.4 m x 2.4 m square (which would require a 4x4 array of standard 600 x 600 mm tiles).
- major: center recess / troffer light: The recessed opening lacks all details of an LED troffer light fixture, such as a housing frame, diffuser lens, or lighting material.
- minor: outer perimeter: Curled/hooked rim along the edges resembles a molded plastic tray or wall bracket rather than an architectural suspended ceiling system.

**OpenAI** (gpt-4.1): fix first, 4/10. The model has the correct basic layout and proportions for a suspended ceiling grid, but it lacks the photorealistic materials and textures required for tenant build-out visualization. The tiles and grid are too flat and uniform, and the light panel is not visually distinct. Add realistic textures, proper material properties, and make the light panel clearly different from the tiles.
- major: All tiles and grid: Surfaces appear flat and lack any visible texture or realistic material properties; no evidence of mineral fibre tile texture or T-bar metal finish.
- major: LED troffer light panel: Panel is visually indistinct from the surrounding tiles, with no clear difference in material, transparency, or illumination; does not read as a light fixture.
- minor: Grid intersections and edges: Edges are overly rounded and grid lines are not sharp or metallic, reducing realism.

### Break Room Casework (`job-20261130T051016Z-484fb7`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. The layout is right: three base cabinets with drawers, bar pulls, a sink with faucet, and a matching upper run. However, the upper cabinets are paper-thin slabs, and the faucet is mispositioned behind the backsplash with an extra stray pipe. The sink and countertop do not read as stainless or solid surface, and speckle noise covers the surfaces, so the model needs rework before it can serve as photorealistic tenant scenery.
- major: upper wall cabinets (side views): The upper unit is only a thin slab, roughly a tenth of the base cabinet depth, with handles stuck on. It reads as a door panel, not a cabinet box with real depth.
- major: gooseneck faucet: The faucet rises from behind the backsplash and its stem runs down the outside rear face of the cabinet. The spout arcs forward and the spout end and handle blob hang above the counter, not over the sink bowl, without clearly connecting to the deck.
- major: faucet / sink (three-quarter view): A second vertical pipe stands behind the faucet near the upper cabinets with no clear purpose. It looks like a stray or duplicate piece.
- minor: faucet: The surface is lumpy and blobby, and the handle is a shapeless knob rather than a crisp lever.
- major: sink: The bowl is very shallow and has a visible raised rim, so it reads as top-mount rather than undermount. It is white and matte instead of stainless steel.
- major: all surfaces, especially the side views: Heavy black and white speckle noise covers the cabinet sides, upper unit and faucet, and blotchy dark patches appear on the side panels. Black dots are also visible in the front view.
- major: materials overall: The countertop, doors, carcass and sink all share one flat white-grey material, and the faucet is dull grey. There is no visible distinction between solid surface, laminate and stainless steel, which falls short of the photorealistic target.
- minor: cabinet edges and countertop nosing: Edges are soft and wavy, giving a melted, imprecise look in place of crisp casework lines.
- minor: rear / end panels: The end panels show irregular recessed outlines and smeared shading. These look like artefacts, not intentional construction.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The asset has severe geometric flaws, particularly flat upper cabinets and blobby fixtures, alongside missing proper materials.
- major: upper cabinets: modeled as flat slabs with negligible depth instead of functional enclosed casework
- major: faucet and sink: faucet geometry is deformed, merged into the backsplash, and details appear melted
- major: materials and textures: missing specified photorealistic laminate, solid surface, and metal shaders

**OpenAI** (gpt-4.1): fix first, 5/10. The overall form and proportions are correct for a break room casework run, but the model falls short of photorealism due to poor material representation and low detail, especially on the faucet. Improve the materials to convincingly depict laminate, stainless steel, and solid surface, and refine the faucet and hardware for realism. Address these issues before release.
- major: all visible surfaces: The material finish is flat and noisy, lacking the photorealistic qualities of laminate, stainless steel, or solid surface. The speckled texture appears artificial and does not convincingly represent any intended real-world material.
- major: faucet: The faucet is lumpy and lacks the smooth, clean curves expected of a gooseneck faucet. It appears rough and low-detail.
- minor: cabinet doors and pulls: The cabinet doors and pulls are blocky and lack definition; the pulls do not have the metallic look or shape accuracy of real bar pulls.
- minor: sink: The sink lacks visible detail and the undermount transition is not clear; it blends into the counter unrealistically.
- minor: edges and corners: All edges and corners are overly rounded, making the model look stylized or toy-like rather than realistic.

### Office Workstation Desk (`job-20261130T051052Z-31981c`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The overall layout and proportions of the workstation are believable: the desk, screen, adjustable legs and pedestals are all present and connected. However, heavy speckle noise covers every surface, the front pedestal top looks corrupted, and the model lacks the white laminate, steel and fabric materials it was meant to have. Clean the surfaces and assign proper materials before it goes into the library.
- major: All surfaces (desktop, legs, feet, screen, pedestals): Pervasive dark and light speckle noise covers the surfaces, most visibly on the desktop edge and legs in the side views and on the T-feet in the three-quarter view. It reads as baked-in texture or shading artifacts.
- major: Top of front pedestal: The top surface has heavy mottled dark blotches and a smeared, broken-looking patch near the pen-tray area. It looks damaged or corrupted rather than like a clean laminate top.
- major: Materials overall: Everything is a near-uniform grey. There is no white laminate top, no distinct steel finish on the frame, and no fabric look on the privacy screen, so the requested photorealistic build-out materials are missing.
- minor: Rear pedestal under desk (left in front view): It shows a completely blank face toward the viewer because its drawers face the back of the desk, opposite to the front pedestal. It reads as a plain box, and the orientation is odd for a single workstation.
- minor: Privacy screen edges and brackets: The screen edges and bracket blocks look slightly lumpy and soft, with uneven outlines along the rounded top corners.
- minor: Leg columns: The telescoping leg columns have wobbly, slightly uneven silhouettes and a soft transition at the stage step, rather than crisp steel profiles.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The asset requires major mesh cleanup on the pedestal surface and proper photorealistic material application before integration.
- major: mobile pedestal top: crumpled, noisy surface geometry with visible artifacting
- major: materials: monochromatic shaded appearance lacking photorealistic PBR texturing
- minor: frame and edges: undulating and soft edges consistent with raw scanning artifacts

**OpenAI** (gpt-4.1): fix first, 6/10. The overall shape and proportions are correct for a modern office desk setup, but the materials and surface finishes do not meet photorealistic standards. The grainy, noisy appearance on all surfaces, especially the pedestal top, needs to be addressed before this is suitable for a high-quality asset library. Improve the material definition and surface clarity for a better result.
- major: desk surface and privacy screen: Surfaces appear grainy and lack realistic material definition; the finish is uniformly matte and lacks the subtle reflections or texture expected from laminate and fabric.
- major: pedestal drawer unit (top): Top surface of the right pedestal drawer unit has visible noise or artifacting, making it look damaged or dirty rather than clean and photorealistic.
- major: overall model: All visible surfaces have a speckled, noisy appearance, which detracts from realism and makes the model look low quality.
