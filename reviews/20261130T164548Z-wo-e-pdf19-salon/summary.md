# Release review: Claude, Gemini and OpenAI

2026-11-30T16:51:10.639Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Dental Delivery Unit | fix first, 5/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Salon Styling Chair | fix first, 6/10 | fix first, 5/10 | fix first, 6/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Salon Backwash Unit | fix first, 5/10 | fix first, 3/10 | fix first, 4/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Salon Styling Station | fix first, 4/10 | fix first, 4/10 | fix first, 4/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Salon Hood Dryer Chair | fix first, 5/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Salon Reception Desk | fix first, 2/10 | fix first, 2/10 | fix first, 4/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Restaurant Double Booth | fix first, 5/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Restaurant Host Stand | app error 403 | | | |

### Dental Delivery Unit (`job-20261130T032741Z-06078b`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The overall layout is right for a dental delivery unit: instrument head, hanging handpieces and hoses, and a cabinet base. However, the surfaces carry scan-like blotches and speckle noise, most visibly on the cabinet top and front edge. The material set lacks the enamel, brushed aluminium and silicone distinction requested, so clean up the textures and assign proper materials before library release.
- major: Cabinet top and front edge (three-quarter view): Grey and dark blotchy patches and speckle texture artifacts across the top surface and down the front-right vertical edge. These read as scan noise or baked dirt rather than clean white enamel.
- major: Overall materials: Everything is a near-uniform grey and white. There is no readable brushed aluminium, no distinct silicone tubing colour, and no glossy enamel, so the photorealistic multi-material brief is not met.
- minor: Hoses and handpieces: The tubing surfaces are grainy and speckled, with noisy, uneven shading. The handpiece tips are lumpy and poorly defined.
- minor: Cabinet front control panel: Display and knob labels are blurry and smeared, with illegible text texture.
- minor: Hose loops at base (front-left): Hoses drape onto or through the floor area and the base outline. Some loops appear to pass into each other and possibly into the cabinet base.
- minor: Swing arm: The arm reads as a thick plumbing-pipe U-loop with soft, blobby elbows rather than an articulated swing-arm with joints. The form is unconvincing.
- minor: Casters: The dark caster blocks are crude, rounded lumps with little wheel definition.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset resembles an uncleaned photogrammetry scan with softened, fused details and absent PBR materials. Requires retopology and proper surfacing before operatory use.
- major: handpieces and hoses: Melted, distorted geometry with fused intersections
- major: overall materials: Lacks photorealistic PBR materials; appears as untextured scan mesh with baked artifacts
- minor: support arms and base: Uneven surfaces and messy scan noise on planar faces

**OpenAI** (gpt-4.1): fix first, 5/10. The model's overall form and component placement are correct, but the lack of realistic materials and visible shading artifacts make it unsuitable for photorealistic architectural visualization. Improve the materials to convincingly represent enamel, brushed aluminum, and silicone, and address the geometry and shading issues for a professional finish.
- major: all surfaces: Materials are flat and lack the required photorealistic qualities for enamel, brushed aluminum, and silicone; surfaces appear dull and plastic-like.
- major: top tray and control panel: Visible texture and shading artifacts, especially around the control panel and tray edges, which break the clean, high-quality look expected in a dental operatory asset.
- major: tubing and hoses: Tubing appears unnaturally stiff and lacks the subtle translucency or silicone sheen; some hoses intersect or clip through each other unnaturally.
- major: handpieces: Handpieces lack metallic or realistic finish; they appear as a single dull material and do not visually differentiate between metal and plastic parts.
- minor: general geometry: Some edges and curves are faceted rather than smooth, especially on the swing arms and tubing bends.

### Salon Styling Chair (`job-20261130T050532Z-58c99e`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 6/10. The shape and proportions of this styling chair are good, and all requested parts are present and attached, including the headrest post, pump base, footplate, armrests and footrest. However, the textures carry heavy baked speckle noise and white bleed across the chrome tubes, the armrest pads and the backrest top. The base also looks like matte white plastic rather than chrome. Clean up and re-bake the materials before adding this to the library.
- major: Chrome armrest frames and footrest: Chrome texture is speckled with black dots and blotches along the tubes, most visible on both armrest loops and the footrest bar in the three-quarter and side views. It looks like baked noise or dirt rather than polished chrome.
- major: Backrest upper edge and left side: Bright white/grey speckled patches and smears on the black vinyl along the top edge and left shoulder of the backrest. They look like texture bleed from the chrome.
- major: Armrest pads (top surfaces): White streaks and spots are baked into the black armrest pads, especially the right armrest in the three-quarter view.
- minor: Pump base column and footplate: The base reads as matte white/grey plastic, not chrome, and the footplate rim has dark smudges. This does not meet the 'round chrome footplate' and photorealistic material request.
- minor: Seat underside / footrest attachment: Black speckle noise along the seat underside edge where the footrest tubes join. The join itself reads loosely defined.
- minor: Pump lever: Dark speckles on the pedal lever surface.

**Gemini** (gemini-3.8-flash): fix first, 5/10. The asset captures the basic form of a salon chair well, but the metallic textures suffer from noticeable noise artifacts and unconvincing material properties.
- major: armrests and footrest: Heavy speckled noise and baked artifacts across metallic surfaces
- minor: hydraulic base: Flat, matte white and gray shading lacking proper chrome reflectance
- minor: seat and backrest cushions: Soft edge definition and missing vinyl surface detail

**OpenAI** (gpt-4.1): fix first, 6/10. The overall shape and proportions are correct and the model is recognizable as a salon styling chair. However, the chrome materials are not convincing and the speckled artifacts and smudges on both metal and vinyl surfaces are distracting and unrealistic. Improve the chrome and vinyl materials, fix the texture artifacts, and add subtle details like seams or stitching for a more photorealistic result.
- major: chrome armrests and base: Chrome material appears flat and heavily speckled, lacking realistic reflections and depth; the speckling looks like a texture error or excessive wear that is not believable for a salon chair.
- major: backrest (top corners) and armrest tops: Visible black smudges or artifacting on the vinyl and metal, which look like texture or baking errors rather than natural wear.
- minor: seat and back padding: Vinyl material is too matte and lacks the subtle gloss and surface variation typical of real black vinyl upholstery.
- minor: overall model: No visible seams or stitching details on the vinyl, which reduces realism for a photorealistic asset.

### Salon Backwash Unit (`job-20261130T050625Z-0e6e08`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The overall layout and proportions read correctly as a salon backwash chair with a cabinet and a bowl. The surfaces are noisy and lumpy, though: the bowl looks speckled and dented instead of clean glossy ceramic, and the spray hose and tap lack chrome and clear shape. Clean up the textures, smooth the bowl and give the fittings proper metal materials before this goes in the library.
- major: Shampoo bowl interior and rim: Dense dark speckle and splotch artifacts across the inner basin and rim, especially visible in the three-quarter and front views. It reads as dirty or broken texture rather than glossy ceramic.
- major: Shampoo bowl surface: The bowl is lumpy and wavy, with uneven walls and a dented rim. There is no clean ceramic finish or gloss.
- minor: Bowl pedestal/neck: The neck between the bowl and the cabinet shows horizontal ridged striations that look like scan or reconstruction banding.
- major: Spray hose and tap: The hoses and tap are matte grey or black with no chrome reflectivity. The tap in the bowl is a dark blob with no clear mixer or spray head shape.
- minor: Rear hoses: The two grey hoses on the rear end abruptly in mid-air partway down the cabinet back and do not connect to anything.
- minor: Chair upholstery and cabinet: Scattered white and grey speckle noise appears across the black vinyl backrest, seat and cabinet panels in the front and rear views. There are also white smudges along the cabinet edges in the side view.
- minor: Backrest/bowl junction: Dark smeared patches appear where the bowl rim meets the backrest top in the three-quarter view, which looks like texture bleed between the parts.
- minor: Bowl neck cutout: The front neck cutout has a rough, noisy edge, and the black neck rest is covered in white speckle.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The asset resembles a salon backwash unit in overall silhouette, but suffers from raw 3D scan artifacts including melted/blobby fixtures, severe surface speckling, lumpy bowl geometry, and disconnected floating rear hoses.
- major: shampoo bowl / fixtures: The faucet and spray head are amorphous, melted black blobs lacking defined geometry and chrome materials.
- major: plumbing hoses: The two supply hoses extending from the back of the basin hang unsupported and terminate abruptly in mid-air instead of connecting cleanly into the cabinet.
- major: ceramic basin: The sink bowl geometry is lumpy and deformed, accompanied by heavy black speckling and texture noise artifacts typical of an uncleaned 3D scan.
- minor: materials: Materials lack realistic physical properties; the ceramic lacks gloss/specular highlights, chrome is entirely missing, and the upholstery has baked noise.

**OpenAI** (gpt-4.1): fix first, 4/10. The model's overall shape and proportions are correct for a salon backwash unit, but the severe surface and texture issues make it unsuitable for photorealistic use. The black speckling and lumpy bowl geometry are especially distracting. Please address the texture artifacts, improve material realism, and smooth out the bowl geometry before resubmitting.
- major: shampoo bowl (white): Surface is extremely lumpy and faceted, with visible polygonal artifacts and unrealistic shading. Black speckling and dirt-like artifacts are present throughout.
- major: chair upholstery (black): Black speckling and noise cover the entire chair, breaking the illusion of clean vinyl and making the surface look dirty or corrupted.
- major: overall materials: Materials lack photorealism: the bowl does not look like ceramic, and the chair does not convincingly read as vinyl. Both are flat and lack proper reflectivity/specularity.
- minor: shampoo bowl rim and rear: Visible seams and rough geometry around the rim and rear of the bowl, with inconsistent thickness and some jagged edges.

### Salon Styling Station (`job-20261130T050625Z-4f5100`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The overall layout of mirror, counter, open shelf and side tool holder is there, but surfaces are covered in speckle noise and the walnut and laminate materials are not photorealistic. The drawers lack handles, the hair tools are melted blobs, and the unit stands on legs instead of being wall-mounted. It needs cleanup of the textures, clearly defined drawers and tool holders, and a corrected mounting before it goes into the library.
- major: Cabinet sides and back, mirror edges: Heavy speckle noise covers the side and rear surfaces and the mirror frame edges. White, black and brown dots and blotchy baked patterns appear instead of clean matte white laminate.
- major: Vanity counter: It reads as a floor-standing box on stubby cylindrical legs rather than a wall-mounted counter. The legs reach the ground and the cabinet is very deep compared with the mirror.
- major: Drawers: The front only has two large plain panels split by a seam. There are no handles or clear drawer fronts, so the drawers barely read as drawers.
- major: Open shelf interior (front left cubbies): The upper cubby shows a distorted reflective or mirror-like texture with stretched streaks. The lower cubby has blotchy speckled walnut and flecks of white noise.
- major: Tool holder (lower left cubby and right side): The dryer or iron in the lower cubby is a melted chrome blob that pokes through the cubby floor and hangs below the cabinet. The right-side holder and cable are lumpy and poorly defined. Neither clearly reads as a dryer or iron holder.
- minor: Mirror panel: The mirror panel has wavy, uneven side edges and dark speckles on its face. It looks like a matte grey slab rather than reflective glass in a frame.
- minor: Mirror/cabinet junction: The mirror sits behind the top of the cabinet with a rough, speckled seam. It is not cleanly integrated with the counter.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Model exhibits scan-like distortions, melted edges, and unconvincing materials requiring comprehensive geometry cleanup and proper shading.
- major: mirror: Warped borders and non-reflective material
- major: vanity base: Melted topology and corrupted geometry inside shelving
- major: tool holder: Malformed, blobby geometry fused to the side panel
- major: materials: Missing walnut veneer definition and photorealistic shaders

**OpenAI** (gpt-4.1): fix first, 4/10. This model has major issues with material realism, surface quality, and overall proportions. The mirror is not flat or reflective, and the counter lacks convincing laminate or wood textures. Tool holders and shelf details are imprecise. Please address the surface artifacts, improve the materials, and refine the shapes for a more photorealistic and accurate salon station.
- major: mirror: Surface is wavy and irregular, with visible artifacts and speckling; lacks the flatness and reflectivity of a real salon mirror.
- major: vanity counter: Material appears flat and plastic-like, not resembling matte laminate or walnut veneer; lacks any wood grain or realistic surface detail.
- major: open shelf and drawers: Interior surfaces are rough and unfinished, with visible texture artifacts and inconsistent coloring.
- major: tool holders: Forms are blobby and lack crisp definition; appear melted or imprecise, not like real metal or plastic holders.
- major: overall proportions: Proportions are boxy and awkward, with the mirror looking too thick and the counter too blocky for a modern salon station.
- major: rear and side surfaces: Significant speckling and noise across all surfaces; looks like scan artifacts or poor texture baking.

### Salon Hood Dryer Chair (`job-20261130T050648Z-aad1b6`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The overall form and proportions of the hood dryer chair are right, and the parts connect properly. However, speckle noise on the hood, splotchy artifacts on the seat and base, and a grey stand instead of chrome keep it from being a photorealistic salon prop. Clean up the textures and redo the stand and vinyl materials before release.
- major: Hood dryer shell and visor: Heavy black and white speckle noise covers the whole hood in every view, which looks like a corrupted or badly baked texture rather than a real material.
- major: Seat cushion, rear edge near the backrest: Patches of white and grey splotches are smeared across the back of the seat, which is clearly visible in the three-quarter view.
- major: Base / floor area under the chair: Messy white-grey blotchy geometry or texture fills the space between the legs. The thin base frame bar looks noisy and broken up.
- major: Dryer stand pole and arm: The stand is a flat dark grey with speckles instead of the requested chrome, so it has no metallic reflection.
- minor: Hood visor: The visor's semi-transparent tinted plastic shows the internal geometry, and it reads murky and grainy rather than as clean clear plastic.
- minor: Right armrest front scroll: Small white specks and a rough smudged area are visible on the right arm roll in the front view.
- minor: Vinyl upholstery: The black upholstery is nearly flat and matte, with scattered dark specks on the arms. It lacks the sheen and seam detail of vinyl.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The overall shape represents a salon dryer chair, but the model suffers from surface noise, broken geometry at the base, and missing chrome materials.
- major: base: distorted geometry and floating mesh fragments beneath chair
- minor: seat cushion: surface noise and texture clipping artifacts
- major: hood dryer: noisy transparency and lacks photorealistic material definition
- minor: stand arm: lacks chrome material specification

**OpenAI** (gpt-4.1): fix first, 5/10. The model is recognizable as a salon hood dryer chair, but the surface quality and materials fall short of photorealism. There are major texture and mesh issues on the seat, hood, and base that need to be addressed. Improve the materials, fix the artifacts, and ensure all surfaces are smooth and realistic for a salon prop.
- major: seat cushion and armrests: Visible surface noise, artifacts, and roughness that break the smooth, padded vinyl look. The seat has irregularities and what looks like debris or texture errors.
- major: dryer hood: The hood is overly rough and noisy, with visible speckling and inconsistent transparency, making it look unrealistic and dirty rather than clean plastic or glass.
- major: base and feet: The base and feet have visible texture stretching and artifacts, with inconsistent material appearance and some floating or disconnected geometry at the bottom.
- major: overall materials: The black vinyl and chrome do not read as photorealistic; the surfaces are too matte and lack the subtle reflections and gloss expected for salon furniture.

### Salon Reception Desk (`job-20261130T050728Z-be4c0c`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 2/10. This candidate looks like a lidded chest or cooler with a handle, not a salon reception desk. It has no curved counter, no transaction ledge, no quartz top and no lit base. It needs to be remodelled from the brief rather than touched up.
- major: Overall form: The object is a closed box with a domed lid, a carry handle, side knob and hinge-like fittings. It looks like a portable chest or cooler, not a reception desk with a working side for staff.
- major: Top section / transaction ledge: There is no raised transaction ledge. The upper part is a bulky rounded lid that sits on a wider rim, and a metal carry handle runs along its top.
- major: Front panel (wide view): The front is flat with only rounded corners. There is no curved front counter.
- major: Top material: The top is a grey-white painted-metal look, scattered with rust-brown and white speckles and chipping. It does not read as a white quartz surface.
- major: Base plinth: The base is a slightly inset orange-brown band. There is no visible recess lighting or glow, so the recessed lit base is missing.
- major: Proportions (side views): The depth is nearly as large as the height and about half the width. That is far too deep and boxy for a reception counter.
- minor: Walnut and plinth surfaces (side views, lower base): Random white and grey speckle artifacts are scattered over the wood and plinth. The grain on the side panels is smeared and blurry.
- minor: End fittings (side views): A wooden knob and metal hinge or latch pieces stick out from the ends. They do not belong on a desk and add to the container look.

**Gemini** (gemini-3.8-flash): fix first, 2/10. The asset completely misses the functional and aesthetic concept of a salon reception desk. It resembles an industrial container or appliance with strange top-mounted hardware and exhibits severe texture artifacts.
- major: overall model: Fails the design requirements for a salon reception desk; it is a fully closed solid capsule shape lacking an interior workspace, knee space, drawers, or functional desk surfaces.
- major: top structure: Features an unexplained mechanical metal rod linkage/handle assembly on top instead of a transaction counter/desk surface.
- major: materials / textures: Severe speckling, edge artifacts, and noisy fringing on the white counter surfaces and metal components.
- minor: base: Base is a simple solid brown plinth with no recessed illuminated kickplate as requested.
- minor: countertop material: White surface appears as low-fidelity flat white painted plastic/metal with dirty noise rather than photorealistic quartz.

**OpenAI** (gpt-4.1): fix first, 4/10. The model's overall shape is close to a reception desk, but the materials and surface quality fall far short of photorealism. The quartz and wood both look artificial, and the intended lighting effect is missing. Improve materials, add realistic lighting, and clean up the geometry for a convincing salon asset.
- major: top surface and ledge: White quartz material is not photorealistic; it appears flat, noisy, and lacks realistic reflectivity or texture. Edges are rough and chipped in an unrealistic way.
- major: walnut veneer front panel: Wood material is very flat, lacks realistic grain, depth, or gloss, and has visible texture tiling and seams.
- major: base lighting: No visible recessed lighting effect at the base; the base is just a solid brown band with no illumination.
- major: overall surfaces: All surfaces have excessive speckling/noise and roughness, making the model look dirty or low-resolution rather than high-end or clean.
- minor: geometry: Some edges, especially on the top ledge, are overly rounded and lumpy, not matching the crisp lines expected in a modern salon desk.

### Restaurant Double Booth (`job-20261130T102535Z-63a547`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The layout and proportions read correctly as a double restaurant booth with tufted backs and a pedestal table. The tufted vinyl on one booth has heavy dark blotch artifacts, and the pedestal is a flat green-black with speckled texturing instead of cast iron. Clean up the textures and re-material the base before adding this to the library.
- major: Tufted backrest of the left/far booth (three-quarter view): Large dark black-green blotches and speckles across the oxblood vinyl, concentrated in the tufted channels and upper right section, read as broken or corrupted texture rather than wear.
- minor: Left booth seat cushion, front edge (three-quarter view): Dark speckled patches on the cushion surface near the front and right side.
- major: Table pedestal column and base disc: Pedestal renders a flat near-black green instead of cast iron, and the base disc has blotchy speckled artifacts.
- minor: Table top edge and underside (three-quarter view): Dark green specks and smears along the laminate edge and underside near the far end.
- minor: Outer walnut back panels of both booths (front and rear views): Scattered dark dots over the broad back panels look like texture noise rather than wood grain, and the panels read as flat brown paint, not walnut.
- minor: Bottom of the booth plinths (front and rear views): Dark green and pink speckled strips show beneath the plinth line, suggesting artifact-textured faces or geometry poking below the base.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset geometry matches the restaurant booth design well, but prominent texture noise and discoloration artifacts across the upholstery require correction.
- major: backrest upholstery: Severe texture noise and dark green speckling artifacts across the tufted folds
- minor: table and pedestal: Noticeable artifacting along table rim and pedestal base edges

**OpenAI** (gpt-4.1): fix first, 5/10. The overall shape and proportions are correct for a restaurant booth, but the materials and surface details fall short of photorealism. The black speckling on the upholstery is a major issue and must be fixed. Improving the realism of the wood, table, and metal base materials will also help bring this model up to standard for a photorealistic prop.
- major: upholstered backs and seats: Visible black speckling and artifacts on the tufted vinyl and seat surfaces, breaking the illusion of clean upholstery.
- minor: tabletop: Material appears flat and lacks realistic surface reflection or texture for laminate; edges are unnaturally sharp.
- minor: cast-iron pedestal base: Base is very dark and lacks visible detail or texture, making it look unfinished.
- minor: wooden frames: Wood material is flat and lacks grain or realistic finish, reducing photorealism.
