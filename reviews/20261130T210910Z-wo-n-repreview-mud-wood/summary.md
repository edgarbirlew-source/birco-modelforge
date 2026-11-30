# Release review: Claude, Gemini and OpenAI

2026-11-30T21:11:26.447Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Wet Mud Dirt | fix first, 4/10 | fix first, 4/10 | ready, 9/10 | fix first (1 of 3 ready) |
| Rough Tree Bark | fix first, 3/10 | fix first, 4/10 | fix first, 4/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| White Oak Plank Flooring | fix first, 4/10 | fix first, 4/10 | fix first, 4/10 | fix first (0 of 3 ready) |
| Fallen Autumn Leaves On The Ground | app error 502 | | | |
| job-20261130T091142Z-29137b | preparation failed | | | |
| Overlapping Brown Hawk Feathers | fix first, 4/10 | fix first, 4/10 | fix first, 4/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |

### Wet Mud Dirt (`job-20261130T125450Z-c2be19`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The texture is clean and tiles reasonably on the plane, but it depicts dry cracked mud rather than wet mud. It needs a darker, more saturated albedo, low roughness or glossy areas, and ideally softer or filled cracks to read as wet. Also fix the UV pinching at the sphere pole in the preview.
- major: Overall material (sphere and plane): The surface reads as dry, sun-baked cracked earth. It is pale beige-grey, fully matte, and has no specular sheen, puddling or dark saturated tones. This contradicts the 'wet mud' brief.
- major: Roughness / specular response: There are no wet highlights or reflections anywhere on the sphere. The lighting falloff is uniformly diffuse, so nothing suggests moisture.
- minor: Sphere top pole (three-quarter view): The texture pinches and converges radially at the north pole. The cracks bunch into a starburst, a visible UV mapping artifact.
- minor: Crack detail (front and side views): The crack edges look like flat painted dark lines with little depth or displacement. On the sphere's silhouette they show as flat colour rather than real relief.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The material represents dry cracked ground instead of wet mud and exhibits severe UV pole distortion on the preview sphere.
- major: material surface: Appears dry and cracked rather than wet, lacking moisture and specular reflections.
- minor: sphere top: Severe UV pinching and texture distortion at the pole.

**OpenAI** (gpt-4.1): ready, 9/10. The material and texture work is strong, with realistic crack patterns and appropriate color for wet mud. The texture is seamless across both the sphere and the ground plane, and there are no visible mapping errors, seams, or floating components. This asset is ready for release for its intended use as a wet mud dirt material.


### Rough Tree Bark (`job-20261130T045755Z-ddd192`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. This material looks like cracked dry earth, not rough tree bark: it has polygonal plates instead of vertical furrowed ridges, and no real surface depth shows on the silhouette. It also has UV pinching at the sphere pole and visible tiling on the plane. Rework the pattern toward a directional bark structure with real relief before it goes into the library.
- major: Overall texture pattern (sphere and plane): The pattern is irregular polygonal plates separated by thin dark cracks, which reads as dried mud or cracked clay. Tree bark needs elongated, mostly vertical ridges and furrows or flaking strips with a directional grain.
- major: Sphere silhouette and surface relief: The surface looks flat and smooth. The silhouette edge of the sphere stays perfectly round in every view, and the cracks are only painted on. 'Rough' bark should show visible depth from displacement or a strong normal map.
- minor: Top pole of sphere (three-quarter and front views): The texture pinches and swirls into small, dense, distorted cells at the pole, a typical spherical UV seam artifact.
- minor: Sphere edges (front, side, rear views): Near the silhouette the texture smears into streaky, stretched grain.
- minor: Ground plane (three-quarter view): The repeating tile pattern is noticeable across the plane, and the crack scale is much smaller than on the sphere.
- minor: Plate surface detail: The fine fibrous noise inside each plate is low-contrast and looks uniform, with little colour variation such as moss, lichen or darker crevice tones.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset texture resembles dried cracked soil instead of tree bark, accompanied by standard polar UV pinching.
- major: material / texture: texture pattern represents cracked earth rather than rough tree bark
- minor: top pole of sphere: uv mapping pinch artifact at the pole

**OpenAI** (gpt-4.1): fix first, 4/10. The current material does not convincingly represent rough tree bark. The pattern and coloration are more suited to dried earth. Please revise the texture to better match the organic, vertical, and fibrous qualities of real tree bark.
- major: material/texture: The pattern is highly geometric and resembles cracked soil or dried mud, not the irregular, fibrous, and vertical texture typical of tree bark.
- major: material/texture: Color is uniform and lacks the tonal and organic variation expected in tree bark.

### White Oak Plank Flooring (`job-20261130T062858Z-cf6f9f`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The wood material has a believable white oak colour and grain, but it does not read as plank flooring. No board edges or joints are visible on the floor plane, and the texture tiles in an obvious repeating pattern. Add clear plank layout with seams and staggered end joints at a realistic board scale, and reduce the visible repetition before release.
- major: ground plane (three-quarter view): The wood texture reads as continuous grain with no visible plank seams, end joints or board widths. It does not look like plank flooring.
- minor: ground plane texture: The tiling is obvious. The same dark streak marks repeat in a regular grid across the plane, and the grain is scaled very small for floorboards.
- minor: sphere surface (front, side and rear views): Faint rectangular patches hint at planks, but the boards have no defined edges or gaps. The texture also pinches and stretches toward the top pole.
- minor: overall colour: The tone is a slightly greyish mid-tan. It is plausible for white oak but a little flat, with little grain contrast or figure such as ray fleck.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset displays insufficient plank definition for flooring and exhibits visible UV pinching on the preview sphere.
- major: material texture: Lack of defined plank seams and distinct board layout
- minor: sphere mapping: Pinching and texture stretching at the top pole

**OpenAI** (gpt-4.1): fix first, 4/10. This submission does not visually communicate 'white oak plank flooring' due to the lack of plank seams and the unrealistic mapping of the wood texture. The material is applied generically and does not capture the look of real flooring. Please revise the texture to include clear plank divisions and improve the UV mapping, especially on the sphere, to avoid stretching and distortion.
- major: floor plane: No visible plank seams or plank pattern; texture is continuous and uniform, not resembling planks.
- major: sphere: Texture stretching and visible polar distortion; wood grain is unnaturally mapped and does not match real wood behavior.
- minor: material color: Color is dull and lacks the characteristic brightness and subtle grain contrast of white oak.

### Overlapping Brown Hawk Feathers (`job-20261130T091146Z-871965`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The material is a coherent brown tiling texture, but it does not read as overlapping hawk feathers. It looks like bark or rope, with no feather shapes or hawk markings. Rework it with distinct, layered feather shapes with shafts and barred brown colouring, and fix the tiling scale and noise on the plane.
- major: Overall texture pattern (sphere, all views): The repeating elements are thin diagonal streaky lobes with no visible feather shape. There is no central shaft, no rounded or pointed vane tips and no clear shingled overlap, so the surface reads as rope or bark rather than feathers.
- major: Colouration: The colour is a uniform speckled grey-brown. It lacks the barring, rufous tones and pale edges typical of hawk plumage, so the subject is not identifiable.
- major: Ground plane: The texture is tiled at a very small scale and becomes high-frequency noise that looks like gravel or carpet. Its scale also clearly differs from the sphere.
- minor: Sphere top pole (front, side and rear views): The texture pinches and compresses toward the top pole, and the strands bunch into a smeared swirl.
- minor: Sphere silhouette edges: The texture smears into a dark noisy rim at grazing angles, which makes it look aliased and busy.
- minor: Texture detail: The image is noisy and over-sharpened, with visible repetition of the same diagonal strands across the sphere.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The material reads as coarse textiles or rope rather than feathered plumage.
- major: surface material: Appears as woven or braided fibers rather than distinct overlapping hawk feathers.
- minor: pattern alignment: Diagonal spiraling layout fails to represent natural plumage growth and layering.

**OpenAI** (gpt-4.1): fix first, 4/10. The current texture does not convincingly represent overlapping hawk feathers. There are no visible feather shapes or layering, and the pattern is too repetitive and generic. Consider redesigning the texture to include distinct feather forms, edges, and natural variation, and ensure proper mapping to avoid stretching and obvious tiling.
- major: sphere and plane (entire texture): The texture appears as a repetitive, wavy brown pattern with no clear feather shapes, edges, or layering. There is no visible overlap or distinction between individual feathers, which is essential for the intended subject.
- major: sphere (texture mapping): The texture is stretched and distorted at the poles of the sphere, further reducing the believability of feather detail.
- major: plane (texture tiling): The tiling is very obvious and repetitive, breaking immersion and realism.
