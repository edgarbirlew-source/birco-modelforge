# Release review: Claude, Gemini and OpenAI

2026-11-30T16:17:58.544Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Prairie Schooner Wagon | fix first, 5/10 | fix first, 5/10 | ready, 9/10 | fix first (1 of 3 ready) (technical gate failed; visual review still ran) |
| Saloon Bar Counter | fix first, 5/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Blacksmith Anvil Stump | fix first, 4/10 | fix first, 5/10 | ready, 9/10 | fix first (1 of 3 ready) (technical gate failed; visual review still ran) |
| Cast Iron Cook Stove | fix first, 6/10 | fix first, 5/10 | ready, 9/10 | fix first (1 of 3 ready) (technical gate failed; visual review still ran) |
| Frontier Produce Cart | fix first, 3/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Frontier Boardwalk Section | fix first, 5/10 | fix first, 4/10 | ready, 8/10 | fix first (1 of 3 ready) (technical gate failed; visual review still ran) |
| Pressed Tin Ceiling Panel | app error 502 | | | |
| job-20261130T102622Z-d53025 | preparation failed | | | |

### Prairie Schooner Wagon (`job-20261130T031216Z-063be7`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The overall shape is a convincing covered wagon and would read well at a distance in the frontier town scene. It is missing the tongue and hitch, and the canvas and running gear carry speckle and white-smear texture artifacts. Add the tongue, clean the textures, and give the iron tires and weathered wood distinct materials before it goes into the library.
- major: Front end / running gear: No wagon tongue, hounds or hitch is visible in any view. The front and rear look almost identical, so the wagon has no way to be drawn and its front is hard to tell from its back.
- major: Canvas bonnet, front and rear openings: Dense black speckle noise covers the canvas edges and puckered hems, most heavily along the top arch and sides in the front and rear views.
- major: Wheels, hubs and axles: White and silver highlight streaks are baked into the texture on the rims, spokes, hub caps and the exposed axle bar (front and rear views), so the metal reads as smeared paint instead of iron.
- major: Underside of wagon bed (side view): Loose white blobs sit at the base of the bed near the side box and below the canvas tie-downs, looking like stray geometry or texture-projection errors.
- minor: Wheel rims: The iron tires are the same dark brown as the wooden felloes, so they do not read as iron-rimmed.
- minor: Canvas side panels: Isolated dark smudge marks on each side panel, two per side in the side view, look like texture errors rather than deliberate stains or tears.
- minor: Undercarriage between axles: The bolster, kingpin and brake area look melted and blobby, with no clear hardware shapes.
- minor: Wagon bed wood: The bed wood is a flat, uniform grey-brown with very little visible grain or weathering, short of the brief's call for realistic weathered hardwood.
- minor: Spokes (side view): Some spokes look doubled or fused near the hubs, giving the wheels an irregular look.

**Gemini** (gemini-3.8-flash): fix first, 5/10. Recognizable prairie schooner silhouette, but suffers from noisy edges, fused undercarriage components, and identical front/rear detailing.
- minor: canvas cover: Unnatural dark blotches and noisy silhouette edges
- major: running gear and wheels: Melted geometry, noisy artifacts on spokes, and missing tongue assembly
- minor: wagon front/rear: Front and rear profiles are identical with no visible driver seat or distinct tailgate

**OpenAI** (gpt-4.1): ready, 9/10. This is a strong, recognizable prairie schooner wagon with good overall proportions and detail. The wood and canvas textures are generally convincing, though the bonnet texture could be improved by reducing speckling and refining the marks. Suitable for historical scenes as is, but a minor texture polish would make it excellent.
- minor: canvas bonnet (front and rear views): Some visible speckling/noise on the texture, especially along the top edge, which slightly detracts from realism.
- minor: canvas bonnet (side view): Small black marks or tears on the canvas texture may be overly stylized or repetitive.

### Saloon Bar Counter (`job-20261130T042321Z-fd2883`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The bar's silhouette and the carved front panels with pilasters suit an 1880s saloon. However, the textures are heavily speckled with noise, the brass rail does not look like brass, and the top has grey placeholder-like patches. The back side also looks unfinished. Retexture the wood and brass, and close off or detail the bartender side, before adding this to the library.
- major: End panels, countertop edge and plinth (front and rear views): A dense black and white speckle noise covers the surfaces. It reads as a texture or bake artifact, not as believable worn varnish.
- major: Foot rail: The rail is a flat dull tan with dark speckles and no metallic sheen or highlights. It does not read as polished brass.
- major: Countertop surface (three-quarter view): The ends of the top carry flat light-grey rectangular patches that look like missing or placeholder texture. The top is a pale mauve-brown that does not match the dark-stained oak body.
- major: Back of counter / bartender side (three-quarter view): The area behind the top is open and dark red-speckled, with grey blocks protruding. It looks unfinished rather than like back-bar shelving or a solid back.
- minor: Plinth below the foot rail on the end faces (front and rear views): A blotchy beige smear sits on the dark wood base, a visible texture artifact.
- minor: Foot rail feet: The feet are plain white-grey blobs that do not match the brass rail material.
- minor: Recessed wood inset in countertop: The bar surface is sunk inside a raised frame rather than being a continuous polished bar top, which is an odd shape for a serving counter.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The front styling matches the period concept well, but incomplete rear geometry and noisy textures require correction before library inclusion.
- major: countertop rear: Gaps, missing geometry, and unfinished cavities along the back edge
- minor: foot rail: Unrealistic symmetrical placement wrapping to the bartender side
- minor: textures: Noticeable noise and speckling artifacts across surfaces

**OpenAI** (gpt-4.1): fix first, 6/10. The model's shape and proportions are appropriate for a frontier saloon bar, but the textures and materials need significant improvement. The wood and brass both suffer from unrealistic, noisy wear patterns, and the bar top has visible texture artifacts. Rework the materials for more natural, believable wear and polish, and fix the bar top texture errors before release.
- major: wood surfaces (all views): Wood texture appears flat and lacks realistic depth or gloss; varnish wear is not convincingly rendered and looks like uniform noise rather than natural wear patterns.
- major: brass foot rail (all views): Brass material is dull and lacks the reflective, polished look; wear is represented as speckled noise rather than plausible scuffs or tarnish.
- major: top surface (three quarter view): Rectangular patches on the bar top look like texture errors or placeholder marks, breaking immersion.
- major: side panels (side/rear views): Heavy speckling/noise on the wood, especially on the sides, looks artificial and distracts from the intended worn look.

### Blacksmith Anvil Stump (`job-20261130T042524Z-6c3543`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The anvil's silhouette and placement on the stump work, but the tongs are an unreadable flat blob and the hammer handle looks like it floats. The stump reads as smooth clay rather than weathered oak, which falls short of the realistic historical brief. Rebuild the tongs, seat the hammer properly, and retexture the stump and iron before adding this to the library.
- major: Tongs on anvil face: The tongs are a flattened, melted-looking shape. In the front and rear views they read as a thin disc wider than the anvil face, not as jaws and reins.
- major: Hammer handle: In the three-quarter view the handle angles down past the anvil's waist and looks like it floats beside the body. In the side and front views it sits level over the face. Its contact with the head and the anvil is unclear.
- major: Oak stump surface: The stump has soft, rounded, clay-like vertical lobes and a flat, smeary brown texture. This does not read as realistic weathered oak bark or split wood, which the brief asks for.
- minor: Stump top: There are no end-grain growth rings or cut-wood detail. The top is a dirt-speckled flat brown, and the rear view looks almost untextured.
- minor: Stump-to-anvil proportion: The stump is very tall and wide compared with the anvil, so the anvil looks undersized for a working blacksmith setup.
- minor: Anvil iron texture: The body texture is fine-grained noise with painted-looking highlight streaks on the waist. It lacks convincing forged or scaled iron detail, and the horn's grey gradient reads as plastic.
- minor: Hammer head: The head is lumpy and blob-shaped. In the rear view its texture is washed out to light grey, which does not match the rest of the iron.

**Gemini** (gemini-3.8-flash): fix first, 5/10. Asset has stylized materials rather than realistic textures, and the tools on top are poorly integrated and clipping.
- major: tongs and hammer: Geometry is flattened and clipping directly into the anvil face.
- minor: wood stump: Shading and texturing appear stylized and clay-like rather than realistic weathered oak.
- minor: anvil base: Noticeable texture stretching and smearing along the foot edges.

**OpenAI** (gpt-4.1): ready, 9/10. This model is visually strong and fits the intended historical context well. The iron and wood textures are realistic, and the proportions and arrangement of the anvil, stump, hammer, and tongs are appropriate. No major defects or visible issues are present; this asset is ready for use in the library.


### Cast Iron Cook Stove (`job-20261130T061928Z-1d3195`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 6/10. The stove's silhouette, layout and period details are solid and well suited to a Frontier Town 1880s scene. However, the 'nickel' trim reads as matte cream paint and the iron lacks the requested worn texture. Fix the trim material to a reflective nickel and add wear to the iron, then clean up the garbled lettering and the speckle noise on the legs before release.
- major: Trim on corner posts, door frames, knobs, hearth apron and side port rings (all : The intended nickel trim renders as flat matte cream/off-white with no metallic sheen or reflections. It reads as painted enamel rather than nickel plating.
- minor: Body panels, cooktop and stovepipe: The cast iron is a near-uniform flat dark grey with almost no visible wear, rust, casting texture or edge polish. It falls short of the requested realistic worn cast-iron look.
- minor: Decorative band below the upper-left firebox door (front view): The embossed lettering is garbled, nonsense glyphs (roughly 'UERRHICKTEIT'), and is noticeable at close range.
- minor: Two cooktop lids on the left (three-quarter view): The two rounded dark cut-outs look like open holes rather than lid-lifter slots or closed lids, which reads oddly on a cooktop.
- minor: Rear-right leg and lower trim edges (three-quarter view): Scattered white blotchy specks on the black leg and edges look like texture-bake noise rather than deliberate wear.
- minor: Round ports on both side panels: The centre is a flat, featureless grey disc with no depth or detail, so it looks unfinished.
- minor: Door panel relief: The scrollwork on the oven doors is soft and blurry, with low texture resolution visible in the front view.
- minor: Render set: The view labels do not match the images: the 'front' image is a side view and the 'side left' image is the front. No true rear view is provided, so the back of the stove cannot be checked.

**Gemini** (gemini-3.8-flash): fix first, 5/10. Recognizable vintage cook stove, but flawed by illogical door hardware layout, distorted stovetop details, and flat texturing.
- major: front doors: Duplicate and nonsensical knob placements on the right cabinet doors
- minor: cooktop: Burner lid indentations appear warped and irregularly shaped
- minor: materials: Textures appear flat with low material definition rather than worn iron and nickel

**OpenAI** (gpt-4.1): ready, 9/10. The model is visually accurate and well-proportioned, with realistic worn cast iron and nickel textures. All major components are present and correctly placed, and there are no visible defects, floating parts, or texture issues. This asset is ready for use in historical and cultural scenery.


### Frontier Produce Cart (`job-20261130T061932Z-d5e74b`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. The overall silhouette reads as a produce cart, but it has four wheels instead of two. The wheel spokes are broken, disconnected fragments, and the iron rims are missing. The potatoes look like melted orange blobs, and the wood texture is speckled and flat, so the wheels and produce need rebuilding before this goes into the Frontier Town library.
- major: Wheel layout (side left and three-quarter views): The cart has two wheels per side, four in total, so it is not the requested two-wheeled pushcart. The two left wheels nearly touch at the rims with no clearance between them.
- major: Wheel spokes (all wheels, clearest in side left and three-quarter views): The spokes are fragmented, bent and twig-like, with gaps. Many do not connect to the hub or rim, and they are streaked with stray yellow and orange texture fragments. They read as broken scan debris, not turned wooden spokes.
- major: Wheel rims: The rims are a uniform dark purple-brown with no visible iron tyre band or metallic material, so the iron-rimmed wheels are missing.
- major: Potatoes (front-right crate and top crate): The potatoes are melted, blobby lumps in an oversaturated orange-yellow. They read as cheese or dough, not potatoes.
- minor: Apples and fruit (top crate and front-left crate): The fruit is lumpy and faceted with smeared red and green colour. Several pieces intersect each other and the crate posts. Pears are mixed in, which the brief does not call for.
- minor: Bed interior, right side wall (three-quarter view): A large dark purple stain or baked-shadow patch covers the inner side board, so the colour there is wrong.
- minor: Wood surfaces (bed, crates, handles): The wood is a flat grey-brown sprinkled with black speckle noise and shows little weathered grain. The bed sides are solid planks rather than slatted.
- minor: Front-left lower crate (front view): Apples sit at bed level in front of and under the crate, where they appear to spill through or clip the crate's front face.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The asset displays heavy photogrammetry or generative mesh artifacts, particularly melted wheel spokes and blobby produce, requiring major geometry and texture cleanup.
- major: wheel spokes: Spokes are severely distorted, melted, and broken.
- major: produce: Produce geometry is blobby and fused together without distinct separation.
- minor: running gear: Configured with four wheels instead of the requested two-wheeled pushcart.
- minor: materials: Textures appear muddy and lack defined weathered PBR details.

**OpenAI** (gpt-4.1): fix first, 5/10. The overall form and intent are clear, but the wheel spokes are highly unrealistic and need to be fixed for historical accuracy. The rear panel texture seam is also a major distraction. Improving the produce shapes and refining the wood weathering will help, but the wheels and UVs must be addressed first.
- major: Wheels (all): Spokes are extremely irregular, bent, and appear melted or broken, which is unrealistic and visually distracting for a historical asset.
- major: Rear right panel: Texture stretching and visible UV seams, especially on the inner rear right panel, breaking immersion.
- minor: Produce (apples/potatoes): Some produce shapes are lumpy and indistinct, making it hard to clearly identify apples and potatoes.
- minor: Wooden slats (cart bed): Some slats appear slightly warped or uneven, which could be intentional for weathering, but the effect is inconsistent.

### Frontier Boardwalk Section (`job-20261130T091142Z-76ec27`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The boardwalk deck and hitching rail are readable and acceptably weathered. However, the water trough is far too small and pokes awkwardly off the deck edge, and the chain has no iron material at all. Rebuild the trough at proper size on the ground beside the walk, give the chain a real metal texture and clean up the stray loops before this goes into the Frontier Town set.
- major: Water trough (left end, beside the post): The trough is a small, shallow box barely wider than the post. It does not read as a wooden horse trough. It has no visible water, staves or iron bands.
- major: Water trough placement (side and rear views): The trough box hangs off the left end of the deck. Its bottom sits below the deck lip, so it looks wedged into the edge rather than standing on the ground or the boardwalk.
- major: Chain between post and first rail upright: The chain is untextured bright white/grey and lumpy. It reads as a smeared blob rather than iron links, with no rust or metal material.
- minor: Curved loops at the base of the post (front and rear views): Two thin arched pieces (rope or hose) splay from the post to the deck. They are lumpy, have no clear purpose and look like stray geometry.
- minor: Overall materials: Wood, iron and trim all share one flat greyish-brown tone. There is no visible iron texture anywhere and little colour variation for weathered wood.
- minor: Right end of deck (three-quarter and side views): A notched step juts out at the deck's far corner. It looks like an unfinished cut rather than intentional trim.
- minor: Post and rail ornament knobs: The round knobs and bolt details are soft and blobby, with uneven surfaces typical of a melted scan.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset exhibits soft, melted geometry and low-detail textures typical of raw scans. Structural elements require sharper modeling and distinct material separation.
- major: entire asset: blobby, melted geometry lacking crisp architectural edges
- major: textures: muddy, uniform brown coloring with poor material definition between wood and iron
- minor: chain/rope: poorly resolved white mass bridging post and rail
- major: water trough and post: indistinct shapes merged into boardwalk edge

**OpenAI** (gpt-4.1): ready, 8/10. The model captures the intended subject and era well, with all major features present and correctly placed. Minor improvements to plank depth, chain realism, and texture sharpness would enhance realism, but nothing major is visibly wrong. Suitable for PDF 15 historical scenery use.
- minor: Wooden planks (deck): Some plank edges and seams are overly uniform and lack depth, making the surface appear slightly flat and less realistic.
- minor: Iron chain: The chain appears a bit stiff and lacks the natural sag and irregularity of a real hanging chain.
- minor: Textures (general): Wood and iron textures are somewhat low in contrast and detail, resulting in a slightly muddy look from some angles.
