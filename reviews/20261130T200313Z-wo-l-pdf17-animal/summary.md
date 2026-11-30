# Release review: Claude, Gemini and OpenAI

2026-11-30T20:04:44.072Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Brown Bear Fur | fix first, 3/10 | fix first, 3/10 | fix first, 4/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Overlapping Brown Hawk Feathers | fix first, 4/10 | fix first, 4/10 | fix first, 4/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Green Reptile Skin Scales | fix first, 3/10 | fix first, 3/10 | fix first, 3/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Human Skin Close-Up | fix first, 3/10 | fix first, 3/10 | fix first, 3/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |

### Brown Bear Fur (`job-20261130T091142Z-29137b`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. The colour is a plausible bear brown, but the material is essentially fine speckle noise. It looks like cork or sandpaper, not fur. It needs directional strands, clumping, soft edges or fuzz and a fur-like sheen before it can go in the library as brown bear fur.
- major: Material pattern (sphere and plane, all views): The texture is uniform high-frequency speckle noise with no hair strands, no flow direction, no clumping and no layering. It reads as grainy stone, cork or carpet, not fur.
- major: Sphere silhouette (front, side and rear views): The edge is perfectly smooth and hard, with no fuzz, stray hairs or soft rim. Nothing suggests pile or volume, so the surface looks painted on rather than furry.
- major: Shading/sheen (sphere surface): There is no anisotropic sheen or soft light scattering of the kind fur shows. The lighting response is flat and matte like a rough solid, with only a plain diffuse falloff.
- minor: Colour variation (whole material): The colour is a fairly appropriate brown but has no tip-to-root variation, such as lighter tips over a darker undercoat, and no larger tonal patches. The noise is so fine it may shimmer or alias at a distance.
- minor: Sphere/ground contact (bottom of sphere, front/side/rear views): The preview sphere sinks slightly into the ground plane, leaving a visible flattened intersection at the base.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The material fails to convey brown bear fur, resembling static noise or cork rather than groomed animal hair.
- major: surface material: Appears as flat procedural noise without hair strands, volume, clumping, or directional grooming
- minor: ground plane: Identical flat textured plane intersects the sphere without interaction or displacement

**OpenAI** (gpt-4.1): fix first, 4/10. The current material does not convincingly represent brown bear fur. It looks like a flat, noisy procedural texture rather than realistic fur. Consider adding more variation, depth, and directionality to the fur, and introduce subtle color changes to better mimic real animal fur.
- major: all surfaces: Fur appears extremely uniform and lacks the natural variation, clumping, and directionality of real bear fur. The texture is noisy but not realistic.
- major: all surfaces: No visible length or depth to the fur; it looks flat and procedural rather than volumetric or layered.
- minor: all surfaces: Color is monotonous and lacks the subtle color variation found in actual bear fur.

### Overlapping Brown Hawk Feathers (`job-20261130T091146Z-871965`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The material has a reasonable brown palette, but it reads as rope, wicker or bark rather than overlapping hawk feathers. It needs clear feather shapes with shafts, tips and visible layering, plus hawk-style barring and edge markings. Reduce the noisy speckle and fix the tiling scale on flat surfaces before it goes into the library.
- major: Feather pattern (sphere, all views): The scales run in diagonal, rope-like twisted rows. There are no readable individual feather shapes, central shafts (rachis), rounded tips or layered overlap, so the subject is not recognisable as feathers.
- major: Colour and markings (sphere and plane): The surface is a uniform speckled tan-brown noise. It lacks the dark barring, pale edging and rufous tones that identify hawk plumage.
- major: Ground plane tiling: On the plane the texture repeats at a very small scale and reads as gravel, carpet or pebble noise. It shows no feather structure and does not match the scale seen on the sphere.
- minor: Surface detail (sphere, plane): Very high-frequency speckle produces aliasing and shimmer, especially near the sphere's silhouette and across the plane.
- minor: Sphere top pole and silhouette edges: The pattern converges and pinches toward the top pole and compresses along the edges. This reveals the projection and breaks the overlap illusion.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The material lacks feather anatomy, reading primarily as braided textile or rope.
- major: surface texture: Appears as twisted cord or woven yarn rather than distinct overlapping hawk feathers with clear shafts and vanes.
- minor: sphere top: Visible texture pinching and swirling at the pole.

**OpenAI** (gpt-4.1): fix first, 4/10. The current texture does not convincingly represent overlapping brown hawk feathers. It lacks the definition, structure, and detail expected for feathers, and instead looks like a generic organic pattern. Consider revising the texture to include clear feather shapes, edges, and layering for a more realistic result.
- major: sphere and plane (all views): Texture does not clearly depict individual feathers or the characteristic overlapping feather structure; instead, it appears as a repetitive, abstract pattern.
- major: sphere and plane (all views): No visible feather edges, shafts, or variation in feather size or orientation, which are essential for a feathered look.
- minor: sphere (all views): Texture stretching and distortion is visible, especially at the poles of the sphere, further reducing realism.

### Green Reptile Skin Scales (`job-20261130T095140Z-a7d261`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. The material shows only random green-and-white noise with no scale shapes, darker gaps or surface relief, so it does not look like green reptile skin. Rebuild it with a clear scale pattern (e.g. Voronoi or hex cells), a darker green crevice colour, and bump or normal detail at a larger, readable scale.
- major: Overall surface pattern (sphere and plane, all views): There is no scale structure. No overlapping, hexagonal or rounded scale cells are visible, only random pixel-level speckle noise, so the material does not read as reptile skin.
- major: Colour (sphere and plane): About half the surface is pale grey/white speckles mixed with saturated green. The result looks washed out and salt-and-pepper rather than a coherent green reptile hide with darker crevices between scales.
- major: Surface relief (sphere silhouette and shading, front/side/rear views): No visible bump or normal depth. The sphere silhouette is perfectly smooth and the shading shows no raised scales or grooves, so the material looks flat.
- minor: Texture scale (plane in three-quarter view, sphere edges): The pattern is very high-frequency and shimmers or aliases into noise at grazing angles near the sphere rim and across the plane. The tiling scale is far too small for scales to be readable.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The material lacks anatomical reptile scale features and presents as high-frequency procedural noise on primitive shapes.
- major: surface texture: Appears as noisy green-and-white static without distinct reptile scale definition, variation, or depth
- minor: geometry: Presented purely on a primitive sphere and plane with noticeable UV pinching at the poles

**OpenAI** (gpt-4.1): fix first, 3/10. The current texture does not resemble reptile skin scales and instead looks like random noise. Consider using a more organic, scale-like pattern and adding surface detail with bump or normal maps. The model needs significant improvement to match its intended purpose.
- major: sphere and plane (all surfaces): Texture appears as random green and white noise, not as scales; lacks the characteristic pattern, shape, and relief of reptile skin.
- major: sphere and plane (all surfaces): No visible bump, normal, or displacement mapping to give the illusion of scale depth or surface variation.
- major: sphere and plane (all surfaces): Uniformity of the pattern makes it look artificial and not organic or natural like reptile skin.

### Human Skin Close-Up (`job-20261130T101422Z-cc70fb`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. The geometry and preview setup are clean, but the material itself does not look like human skin. It reads as a fine sandy or fibrous surface, with no pores, no wrinkles, no subsurface scattering and no natural colour variation. Rework the texture maps and shader for skin before this goes into the library.
- major: Surface texture (sphere and plane): The pattern is a fine, directional, fibrous grain like wood or brushed sand. It has no skin features such as pores, fine wrinkles, creases or vellus hair, so it does not read as human skin at close range.
- major: Shading across the sphere: The surface looks dry, matte and flat-lit, with no subsurface scattering or warm translucency at the terminator and edges. There is also no subtle oily specular sheen, so it looks like stone or cardboard rather than flesh.
- major: Colour (whole material): The colour is a uniform muted grey-brown with no natural skin tone variation, such as redder areas, blotches or slight blue and yellow undertones. This makes it look lifeless.
- minor: Texture scale (sphere and plane): The noise is so fine and even that it becomes visual grain and looks almost the same from every view. There is no larger-scale structure to suggest a close-up skin surface.
- minor: Ground plane: The plane uses the same texture as the sphere, so the preview has no neutral contrast. It also makes the material harder to judge at the grazing angle of the side views.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The model is a basic textured sphere rather than an actual close-up representation of human skin.
- major: entire model: Primitive sphere rather than a realistic human skin close-up structure or macro patch
- major: material: Appears as uniform noise texture lacking skin features like pores, wrinkles, and subsurface scattering

**OpenAI** (gpt-4.1): fix first, 3/10. The model does not convincingly represent human skin in close-up. The texture is too uniform and lacks the detail and complexity of real skin. Consider adding high-resolution textures with pores, subtle color variations, and appropriate material properties to better mimic human skin.
- major: sphere surface: Texture is too uniform and lacks the fine detail, pores, and color variation characteristic of human skin.
- major: sphere surface: No visible features such as pores, hair follicles, or subtle color shifts that are typical in a human skin close-up.
- major: material/texture: Material appears matte and flat, without the subsurface scattering or slight sheen expected of skin.
