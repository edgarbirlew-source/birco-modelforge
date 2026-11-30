# Release review: Claude, Gemini and OpenAI

2026-11-30T22:37:00.088Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Medieval Town House | fix first, 6/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) |
| Medieval Handcart | fix first, 5/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |

### Medieval Town House (`job-20261130T215952Z-fadefb`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 6/10. The overall concept of a half-timbered thatched town house comes across and the model is complete, with no holes or floating geometry. However, the thatch lacks any straw character, the jetty is barely visible, and the windows are too few, with none on the side or rear and no leaded detail. Retexture the roof, push the upper floor out over the street, add proper leaded windows, and clean up the speckle artifacts before it goes into the library.
- major: Thatched roof (all views): The thatch is a soft, rounded, blobby mass with a felt-like surface and no visible straw bundles or layered reed texture. This misses the brief's 'realistic straw textures' and reads as clay or plasticine.
- major: Upper storey jetty (side left and three-quarter views): The upper floor hardly projects past the ground floor. The lower walls also flare outward towards the base, so the 'jettied out over the street' silhouette is weak or close to inverted.
- major: Windows (front, side and rear views): There are only a few tiny dark shutter-like openings, all on the front. They show no visible leaded panes. The rear gable and left side are solid timber-and-plaster grids with no openings at all.
- minor: Front roof dormer window: The glazing under the eyebrow dormer is blurry and smeared, and its edges are poorly defined.
- minor: Left roof slope lump (side left and three-quarter views): An eyebrow-dormer-shaped thatch bulge has no window beneath it, so it reads as a stray lump in the roof.
- minor: Roof eaves and plaster panels: Dark speckled noise and ragged dark fringes run along the eave edges and appear as scattered black dots on the white plaster. These look like texture or baking artifacts rather than weathering.
- minor: Timber frame: The beams are very clean, uniform and evenly rounded, with little visible grain or weathering. They read as a regular grid rather than hand-hewn oak.
- minor: Base plinth: The brown base band blends in with the roof colour and has a soft, rounded, untextured look.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model captures the basic half-timbered structure, but the roof geometry is malformed and textures lack historical realism.
- major: roof: Unnatural geometry intersections and lack of thatch texture definition.
- minor: dormer: Poorly blended geometry with the main roof slope.
- minor: materials: Textures appear flat and lack normal mapping for wood and plaster.

**OpenAI** (gpt-4.1): fix first, 6/10. The model has the correct basic form and layout for a medieval jettied townhouse, but the textures and materials are too simple and clean for a realistic historical asset. Add wood grain, weathering, and more detailed thatch, as well as visible window and door features. Improve surface variation and realism throughout to meet PDF 15 standards.
- major: Roof: Thatched roof texture is overly smooth and uniform, lacking realistic straw detail and weathering; the small dormer is lumpy and not well integrated.
- major: Timber frame: Timber beams are too smooth and lack the grain, wear, and color variation expected of weathered oak; intersections are overly clean and uniform.
- major: Wattle-and-daub infill: Plaster infill is flat and lacks the subtle surface irregularities and stains typical of real wattle-and-daub; no visible weathering or dirt.
- major: Windows and door: Windows are very dark and lack visible leaded glass detail; door is flat and lacks plank definition or hardware.
- major: General: Overall, the model appears stylized and toy-like rather than realistic, with missing fine details and surface imperfections required for historical accuracy.

### Medieval Handcart (`job-20261130T215955Z-470647`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The overall shape of the handcart is right and works for a medieval market scene at a distance. However, the wheel spokes are messy, the surfaces are lumpy and melted, and the oak and rusty-iron materials are flat and smeared. Clean up the spokes and rebuild the textures before adding it to the library.
- major: Both wheels, spokes: Spokes are irregular in thickness, spacing and angle. Some appear doubled or crossing, and several do not meet the hub cleanly (side-left view and three-quarter view), so the wheels look tangled rather than evenly built.
- major: All wooden parts (box posts, rails, shafts, wheel felloes): The wood is a flat, uniform tan with no visible grain, splits or roughness, so it does not read as rough oak. Surfaces are lumpy and blobby, with melted-looking corners on the posts and joints.
- major: Wheel rims (iron tyres): The iron is only a thin, flat dark-maroon band on the tread, with no rust colour variation or rivets. Wood-coloured streaks bleed onto it along the edges (front and rear views), and from the side the rim reads as wood.
- minor: Box rails and posts, top edges: Dark brown speckles and patches along the edges of the rails and posts look like texture seam bleeding, not intentional wear.
- minor: Box sides: The sides are fairly tall, with two full rails, rather than the requested low slatted sides.
- minor: Bed underside / axle junction: In the front and rear views the box sits above the axle on small block supports, leaving a visible gap. The connection looks weak.
- minor: Shaft frame under bed: The shafts join through a soft, fused Y-shaped crossbar with no readable joinery. The underside looks moulded rather than built.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The cart displays noticeable structural separation between the bed and undercarriage, along with warped wheel geometry and low-clarity textures.
- major: cargo bed / frame: The upper cart bed is detached and floating above the lower axle assembly.
- major: wheels: Spokes and rims are distorted, irregular, and lack structural alignment.
- minor: textures: Surface details are blurry, muddy, and lack distinct wood and iron material definition.

**OpenAI** (gpt-4.1): fix first, 6/10. The overall form and construction of the cart are correct, but the wheels have major issues with spoke alignment and rim shape that break realism. Textures need more variation and weathering to match the intended rough oak and rusty iron. Address the wheel geometry and improve the materials for a stronger historical prop.
- major: Wheels (spokes and rim): Spokes are unevenly spaced and some are bent or intersecting unnaturally, especially visible in the side and rear views. The rim appears lumpy and not consistently circular.
- major: Wheel hubs: The hubs are not centered properly on the wheels, causing an off-balance look.
- minor: Wood texture: Texture is repetitive and lacks the rough, varied quality of real oak; some areas look blurry or stretched, especially on the handles and slats.
- minor: Iron rim texture: The iron rim is too uniform in color and lacks the rusty, weathered look described in the brief.
