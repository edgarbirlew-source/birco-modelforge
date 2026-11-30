# Release review: Claude, Gemini and OpenAI

2026-11-30T21:15:09.581Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Green Reptile Skin Scales | fix first, 3/10 | fix first, 3/10 | fix first, 3/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Human Skin Close-Up | fix first, 3/10 | fix first, 3/10 | fix first, 3/10 | fix first (0 of 3 ready) |
| Brown Leather | ready, 7/10 | fix first, 4/10 | fix first, 4/10 | fix first (1 of 3 ready) |
| Woven Linen Fabric | fix first, 2/10 | fix first, 4/10 | fix first, 4/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Poured Concrete Wall | fix first, 2/10 | fix first, 3/10 | fix first, 5/10 | fix first (0 of 3 ready) |
| Red Brick Wall | fix first, 5/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |

### Green Reptile Skin Scales (`job-20261130T095140Z-a7d261`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. The material renders cleanly on the preview shapes, but it is green-and-white pixel noise rather than reptile scales. It needs a proper scale pattern with defined, overlapping or cellular shapes, darker grooves between the scales, consistent green colouring and some bump or normal depth before it is usable as a reptile skin.
- major: Surface pattern (sphere and plane, all views): There is no scale structure. No overlapping, tiled or cell-shaped scales are visible, only random high-frequency pixel noise with no defined shapes or edges.
- major: Colour (sphere and plane, all views): Bright white and grey speckles are mixed evenly with saturated green. The result looks like static rather than natural reptile colouring, with no darker crevices between scales and no lighter scale centres.
- major: Surface relief (sphere silhouette and shading, front, side and rear views): There is no visible bump or normal relief. The sphere edge is perfectly smooth and the shading is flat apart from the speckle, so the skin has no raised scale depth.
- minor: Texture scale (sphere, front, side and rear views): The noise is so fine that it aliases and shimmers into a moiré-like grain at this viewing distance. At normal viewing distance it would blur to a flat grey-green.
- minor: Shine and highlights (sphere, all views): There is no specular variation that would suggest the slightly glossy, keratinous surface of scales.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The texture lacks depth and realistic reptilian scale patterns, displaying noisy procedural speckling over basic primitives.
- major: material: Pattern appears as flat, pixelated static noise rather than articulated reptile scales
- major: surface: Lacks normal, height, or displacement definition for scale structure
- minor: mesh: Model consists solely of primitive presentation shapes without an actual reptile asset

**OpenAI** (gpt-4.1): fix first, 3/10. The model does not visually communicate reptile skin scales. The texture is random and noisy, lacking the distinct, organized pattern of scales. Please revise the texture to show clear, scale-like shapes and consider improving the material properties to better mimic reptilian skin.
- major: sphere and plane (all views): Texture appears as random green and white speckles, not as scales. No visible scale pattern, structure, or reptilian detail.
- major: material (all views): Surface is completely matte and lacks any specular or subsurface qualities typical of reptile skin.

### Human Skin Close-Up (`job-20261130T101422Z-cc70fb`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. The asset is a material-preview sphere and plane, but the texture reads as sandstone or burlap rather than human skin. It lacks pores, fine lines, colour variation and a translucent skin response. Rework the skin texture and shading, and fix the sphere sinking into the ground plane, before adding it to the library.
- major: Surface texture on the sphere and ground plane: The pattern is fibrous, directional grain noise, like wood, sand or fabric. It has none of the features of a skin close-up: no pores, fine wrinkle lines, creases or vellus hair.
- major: Material shading across the sphere: The surface is flat and matte, with dark grainy speckle throughout. There is no soft translucent or subsurface look and no subtle sheen, so it does not read as living skin.
- minor: Overall colour: The colour is a uniform desaturated brown-tan with no redness variation, blotching or tonal shifts that would help sell a skin material.
- minor: Bottom of the sphere where it meets the ground plane (front, side and rear views: The sphere sits slightly into the plane, leaving a flattened, clipped contact patch instead of a clean tangent contact.

**Gemini** (gemini-3.8-flash): fix first, 3/10. Asset does not represent a convincing close-up of human skin, resembling only a basic sphere with simple surface noise.
- major: entire asset: Generic sphere with uniform noise texture lacks realistic human skin features such as pores, fine wrinkles, and subsurface scattering

**OpenAI** (gpt-4.1): fix first, 3/10. The model does not convincingly represent human skin up close. The texture is too uniform and lacks the fine detail and color variation expected from a skin close-up. Please improve the texture and material to better capture the complexity of real skin.
- major: sphere surface: Texture is uniform, lacks the complex detail, pores, and color variation of real human skin; appears flat and artificial.
- major: sphere surface: No visible features typical of skin such as pores, fine lines, blemishes, or translucency.
- major: material: Material appears matte and grainy, lacking the subtle gloss and subsurface scattering of real skin.

### Brown Leather (`job-20261130T102506Z-177093`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): ready, 7/10. The brown leather material applies cleanly with consistent colour and no obvious seams, holes or tiling breaks, so it is usable. It would read more convincingly as leather with a subtle glossy sheen, finer pore detail and a check of the slight stretching near the sphere's poles.
- minor: Overall surface finish (sphere and plane): The material is almost completely matte, with no visible soft sheen or highlight. It looks flat and slightly dusty, closer to suede, cork or stone than finished leather.
- minor: Grain texture scale (sphere in front and side views): The cellular crackle pattern is large and evenly busy, without the finer pebbled pores or creases typical of leather. This weakens how clearly it reads as leather at a distance.
- minor: Sphere upper and lower regions (side and rear views): Near the top and bottom, the grain appears slightly elongated in a vertical direction, hinting at mild UV stretching towards the poles.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The texture lacks authentic leather grain, normal depth, and characteristic sheen, reading closer to cork board.
- major: surface material: Grain pattern and roughness resemble cork or dry earth rather than realistic leather.

**OpenAI** (gpt-4.1): fix first, 4/10. The current material does not look like brown leather; it is too flat and lacks the distinctive features of leather such as grain, gloss, and color variation. Please improve the texture and material properties to better capture the look of real leather.
- major: material/texture: The surface does not convincingly resemble leather; it lacks the characteristic grain, gloss, and irregularity of real leather. The texture appears flat and uniform, more like a generic noise pattern than leather.
- major: material/texture: There is no visible variation in reflectivity or gloss, which is essential for a leather look.
- minor: material/texture: The color is uniform and lacks the depth or subtle tonal variation seen in real leather.

### Woven Linen Fabric (`job-20261130T103742Z-d1a575`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 2/10. This material does not look like woven linen. It reads as high-contrast random speckle noise with no weave pattern, no thread structure and the wrong colours. It needs to be rebuilt with a proper plain-weave pattern in natural linen tones, with subtle bump detail, before it goes into the library.
- major: Material pattern on sphere and plane: The texture is random black blotches on light grey, like static or terrazzo. It has no warp/weft weave structure, no thread direction, and no slub texture typical of linen.
- major: Material colour: The near-black and white contrast is far too harsh for linen, which should be soft natural beige, flax or off-white tones with subtle variation.
- minor: Texture scale and sampling on sphere surface: The pattern looks aliased and noisy. Its density shifts toward the sphere edges and poles, and there is visible pinching and stretching near the top in every view.
- minor: Ground plane (three-quarter view): The same noise pattern on the plane shimmers and aliases at grazing angles. This makes the surface look like static rather than cloth.
- minor: Surface shading: There is no visible bump or normal detail to suggest raised threads. The surface reads as perfectly smooth, with the noise only painted on.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset displays procedural black-and-white speckle noise lacking recognizable fabric weave or linen texture properties.
- major: material: texture resembles high-contrast static noise rather than woven linen threads

**OpenAI** (gpt-4.1): fix first, 4/10. The current texture does not look like woven linen fabric; it appears as a generic noise or speckle pattern. Please use a texture that shows the characteristic weave and fiber structure of linen. Add more realistic material properties to better represent fabric.
- major: all surfaces: The texture is a random speckle pattern, not a woven or linen-like structure. There is no visible weave, thread, or textile detail.
- major: all surfaces: Material lacks any fabric-like properties such as subtle color variation, thread direction, or surface roughness typical of linen.

### Poured Concrete Wall (`job-20261130T110101Z-ac9d73`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 2/10. This is a material-preview sphere on a ground plane with a concrete texture, not a poured concrete wall. The concrete material itself looks reasonable, but the wall geometry is missing entirely. Rebuild it as a wall slab with proper thickness and edges, then apply the material.
- major: Overall geometry: The model is a sphere, not a wall; there is no slab, flat faces, thickness, edges or anything resembling a poured concrete wall in any view.
- major: Base plane: A large flat textured plane sits under the sphere. It reads as a material-preview floor rather than part of a wall asset.
- minor: Concrete material: The texture shows bugholes and mottling, but it lacks visible formwork features such as form-tie holes, panel seams or board marks that would read as poured wall concrete.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The asset provides a material test sphere rather than the requested poured concrete wall model.
- major: entire mesh: Geometry is a sphere on a plane rather than a wall structure

**OpenAI** (gpt-4.1): fix first, 5/10. This submission does not match the intended subject. A poured concrete wall should be a vertical, rectangular slab with visible formwork lines or seams, not a sphere. Please remodel the geometry and improve the material to better represent a poured concrete wall.
- major: overall model: The model is a sphere and a flat plane, not a wall. Poured concrete walls are typically vertical, rectangular slabs, not spherical or circular in shape.
- major: material application: The concrete texture is generic and does not show characteristic features of poured concrete walls, such as seams, form lines, or panel joints.

### Red Brick Wall (`job-20261130T113858Z-2ee0d5`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The material clearly reads as red brick with mortar, and the colours suit the request. However, the front view shows an obvious tiling seam where brick courses and mortar lines break and misalign, which will show up as repeating lines on any wall it is applied to. Make the texture tile seamlessly, and consider a stronger normal or height map so the mortar reads as recessed, before adding it to the library.
- major: Sphere, front view, vertical line down the centre: There is a hard seam where the texture wraps around. Bricks are cut off mid-length and the mortar courses do not line up across the join, so the texture is not seamless horizontally.
- minor: Sphere, top pole (three-quarter and front views): The texture pinches and the bricks shrink into a swirl at the pole. This is expected spherical-mapping distortion, but it hides how the material really looks at the top.
- minor: Brick texture overall: The mortar joints are very dark, almost black outlines, with grey mortar only in patches. Some bricks are washed-out grey-white. It looks more like painted-on outlines than recessed mortar, with no visible depth or relief.
- minor: Ground plane, side views: The plane is paper-thin and shows only as a line in the side views. That is fine for a preview, but it gives no read of surface relief.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Material details are generally decent, but UV seam misalignments and polar distortion on the preview sphere need correction.
- major: sphere material mapping: prominent vertical UV seam down the center
- minor: sphere poles: noticeable texture pinching and distortion at the top and bottom

**OpenAI** (gpt-4.1): fix first, 5/10. The brick and mortar material is recognizable, but the texture mapping has major issues: a prominent seam and severe distortion at the poles. The tiling is also repetitive. Please fix the UV mapping to eliminate the seam and reduce distortion for a more convincing result.
- major: sphere (front view): There is a very visible seam running vertically down the center, breaking the illusion of a continuous brick pattern.
- major: sphere (top): Brick pattern is distorted and pinched at the top of the sphere, causing unnatural brick shapes.
- minor: material (general): Texture tiling is obvious and repetitive, especially on the flat plane, reducing realism.
