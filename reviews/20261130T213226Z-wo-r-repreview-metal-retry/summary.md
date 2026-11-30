# Release review: Claude, Gemini and OpenAI

2026-11-30T21:33:50.987Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Copper Sheet | fix first, 3/10 | fix first, 3/10 | fix first, 4/10 | fix first (0 of 3 ready) |
| Polished Brass | fix first, 2/10 | fix first, 3/10 | fix first, 4/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Fallen Autumn Leaves On The Ground | fix first, 5/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) |
| Brown Bear Fur | fix first, 3/10 | fix first, 3/10 | fix first, 4/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |

### Copper Sheet (`job-20261130T154204Z-16e3b1`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. This is a copper-coloured cobblestone material on a preview sphere and plane, not a copper sheet. It lacks the smooth, reflective metal look and also shows UV pinching at the pole and a texture seam. Replace the texture with a proper metallic copper material (smooth, brushed or hammered) before it goes into the library.
- major: Overall material on sphere and plane: The surface pattern is rounded cobblestones with dark mortar-like grooves. Copper sheet should be smooth or lightly brushed or hammered metal, so the asset reads as reddish paving stone.
- major: Overall shading: The material looks matte and diffuse, with no metallic reflections, specular sheen or anisotropic highlights expected from copper.
- minor: Sphere top (pole): The texture pinches and compresses into tiny stones at the top pole, a visible UV mapping distortion in the three-quarter and front views.
- minor: Sphere front, vertical centre line: A visible vertical texture seam runs down the middle of the sphere in the front view, where the cobble pattern breaks.
- minor: Plane: The plane has zero visible thickness from the side views, so it does not read as a sheet with any edge. The pattern also tiles visibly at this scale.
- minor: Sphere/plane contact: The bottom of the sphere sinks slightly into the plane, with an intersection visible at the ground line in the side views.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The asset does not visually match a copper sheet, appearing instead as brown stone paving. It also suffers from severe UV projection issues including polar pinching and a conspicuous vertical seam.
- major: material texture: The texture pattern represents cobblestones or pebble masonry with dark mortar grooves rather than rolled or hammered copper sheet metal.
- major: sphere UV mapping: Prominent vertical texture seam visible down the center of the sphere.
- major: sphere UV mapping: Heavy texture distortion and pinching around the top and bottom poles.

**OpenAI** (gpt-4.1): fix first, 4/10. The model does not visually represent a copper sheet. The texture and material properties are incorrect for copper, appearing instead as a bumpy, stone-like surface. Please revise the texture to be smooth and metallic, and adjust the material to better reflect copper's appearance.
- major: all surfaces: The texture appears as irregular pebbles or stones, not as a smooth or typical copper sheet surface. The material does not convincingly read as copper due to both the color and the lack of metallic reflectivity.
- major: all surfaces: There is no visible metallic sheen or specular highlight expected from copper; the surface is matte and organic-looking.

### Polished Brass (`job-20261130T154207Z-1228b4`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 2/10. This material does not read as polished brass. It looks like a pebble or cracked-mosaic stone texture with bluish and dark patches, heavy bumpiness and no smooth metallic reflections. The cellular pattern and surface relief need to be removed and replaced with a smooth, uniform golden metallic shader with clean, sharp reflections before it goes into the library.
- major: Material surface (sphere and plane, all views): Instead of a smooth, continuous metallic finish, the material is broken into a cellular/Voronoi pattern of separate pebble-like chips with dark crack lines between them. Polished brass should show smooth, uninterrupted reflections.
- major: Material colour (sphere and plane): The colour is a mottled mix of pale cream, bluish-grey and dark brown/black, not the uniform warm golden-yellow expected of brass. The blue-grey patches are especially off for the subject.
- major: Material reflectance/sheen (sphere): There are no coherent specular highlights or environment reflections across the sphere. Each chip catches light independently, so the surface reads as rough and bumpy, not polished.
- major: Surface relief/normal detail (sphere, all side views): Heavy bump or normal detail makes the chips look raised and faceted, adding visible lumpiness that contradicts a polished finish.
- minor: Top pole of sphere (three-quarter view): The pattern pinches and streaks radially toward the top pole, showing visible UV/projection distortion.
- minor: Ground plane (three-quarter view): The same pebble pattern tiles densely across the plane, giving a gravel look and making it hard to judge the material as a flat metal sheet.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The material fails to represent polished brass, exhibiting a fragmented rock texture rather than a smooth metallic surface.
- major: material surface: Heavily fractured cellular pattern instead of a smooth, reflective metallic finish
- minor: sphere top/bottom poles: Severe UV pinching and texture compression

**OpenAI** (gpt-4.1): fix first, 4/10. This material does not convincingly represent polished brass due to its irregular, mosaic-like pattern and non-brass coloration. The texture mapping also shows stretching at the poles. Please revise the texture to be smoother, more metallic, and with a consistent brass color.
- major: material/texture: The texture is overly busy, with a mosaic or cracked pattern that does not match the smooth, reflective, and uniform appearance of polished brass. The color palette includes blue and black, which are not typical for brass.
- major: sphere UVs: There is visible texture stretching and pinching at the poles of the sphere, which breaks the illusion of a seamless material.

### Fallen Autumn Leaves On The Ground (`job-20261130T062900Z-1cf6cd`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The leaf texture itself is attractive and suits autumn ground cover, with good colour variety. However, it repeats by mirroring, which leaves an obvious symmetric seam on the front of the sphere and will show as visible reflections when tiled. Make the texture truly seamless, and ideally add stronger normal or height detail, before releasing it.
- major: Sphere, front view (centre vertical line): A clear mirrored seam runs down the middle. The yellow maple leaves and surrounding leaves are reflected symmetrically on both sides, so the texture tiles by mirroring rather than wrapping seamlessly. The same mirroring will repeat across any surface it covers.
- minor: Sphere, top pole (three-quarter and front views): The leaves pinch and converge radially at the pole, smearing the texture. This is partly a preview-mesh UV artifact, but it makes the top look distorted.
- minor: Overall surface (sphere and ground plane): The material reads as a flat photo with almost no visible relief or depth between overlapping leaves. The leaves look painted on rather than lying in a layered pile.
- minor: Ground plane: A few distinctive bright yellow leaves stand out and could create noticeable repetition when tiled over large areas.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Texture preview exhibits severe mirroring seams and UV pinching, lacking actual 3D leaf models.
- major: Sphere mapping: Sharp vertical seam and mirrored texture artifact down the center
- minor: Texture mapping: Visible pinching and distortion at the top pole
- major: Geometry: Flat surface texture rather than dimensional 3D fallen leaves

**OpenAI** (gpt-4.1): fix first, 5/10. The leaf texture is colorful and seasonally appropriate, but the visible seam and repetitive patterning on the sphere are major issues for realism. Fix the seam and improve texture tiling to avoid obvious repetition. Address stretching if possible for a more natural look.
- major: sphere (front view): A very visible vertical seam runs down the center, breaking the illusion of a continuous leaf layer.
- major: sphere (all views): Texture repetition is obvious, especially with the placement of bright yellow leaves, making the pattern look artificial.
- minor: sphere (all views): Texture stretching is visible near the poles of the sphere, distorting the leaf shapes.

### Brown Bear Fur (`job-20261130T091142Z-29137b`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. This material is brown, but it looks like grainy noise, such as sand, cork or speckled stone, rather than bear fur. It needs directional hair strands, clumping, a soft fuzzy silhouette and a richer, less speckled brown palette before it can go into the library.
- major: Overall material pattern (sphere and plane, all views): The texture is uniform high-frequency static with no hair strands, flow direction, clumping or layering, so it does not read as fur at all.
- major: Sphere silhouette (front, side, rear views): The edge is perfectly smooth and hard with no fuzz, fiber breakup or volume, so the surface looks like a hard painted shell instead of soft fur.
- major: Colour (sphere and plane): The high-contrast mix of dark brown and pale beige specks looks salt-and-pepper and grainy, not like the deep brown base with lighter guard-hair tips of a brown bear coat.
- minor: Texture scale and sampling (whole surface, most visible on the plane in the thre: The pattern is so fine that it shimmers and looks noisy, with no readable larger-scale variation in tone.
- minor: Lighting response (sphere): There is no anisotropic sheen or soft light scattering typical of hair, and the shading looks flat and matte.
- minor: Sphere base contact with plane (front, side, rear views): The bottom of the sphere sinks slightly through the ground plane.

**Gemini** (gemini-3.8-flash): fix first, 3/10. Texture appears as uniform noise rather than convincing animal fur.
- major: surface material: Lacks directional hair flow, strand definition, and depth, appearing as flat high-frequency noise.
- minor: silhouette: Edge profile is perfectly sharp and lacks strand displacement or fuzz.

**OpenAI** (gpt-4.1): fix first, 4/10. The current material does not convincingly represent brown bear fur. It appears as a flat, noisy brown texture with no depth, strand detail, or natural variation. Consider using a hair/fur system or a more realistic fur texture with proper shading, directionality, and color variation.
- major: all surfaces: Fur texture appears flat, uniform, and lacks the depth, variation, and clumping typical of real bear fur. No visible directionality or layering.
- major: all surfaces: Material looks noisy and pixelated rather than resembling natural fur strands or fibers.
- major: all surfaces: No color variation or shading to suggest the natural gradation and highlights found in animal fur.
