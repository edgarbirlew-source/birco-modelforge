# Release review: Claude, Gemini and OpenAI

2026-11-30T18:36:26.863Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Frozen Lake Ice | fix first, 4/10 | fix first, 4/10 | fix first, 4/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Ocean Water Surface | fix first, 3/10 | fix first, 3/10 | fix first, 5/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Copper Sheet | fix first, 2/10 | fix first, 3/10 | fix first, 4/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Polished Brass | fix first, 2/10 | fix first, 3/10 | fix first, 4/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| White Oak Plank Flooring | fix first, 3/10 | fix first, 4/10 | fix first, 4/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |

### Frozen Lake Ice (`job-20261130T134401Z-bd9a79`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. This material does not convincingly read as frozen lake ice: it looks like veined, wrinkled leaf tissue with pasted-on blue patches. It also has a clearly visible vertical seam on the sphere and pinching at the pole. Rework it toward a glossier, smoother, cracked-ice look with seamless tiling before adding it to the library.
- major: Sphere, front view, centre: A hard vertical texture seam runs from the top pole to the bottom. The vein pattern and colour break visibly on either side of it, so the texture is not tiling cleanly.
- minor: Sphere, top pole (three-quarter and front views): The texture pinches and converges radially at the pole, producing a smeared starburst.
- major: Pale-blue patches (sphere upper area in the three-quarter and side views, sphere: Leaf-shaped, brighter blue patches with jagged edges look like pasted-on decals. They do not blend with the surrounding surface and read like leaves rather than ice.
- major: Overall surface (sphere and plane): The organic vein network and wrinkled, matte, fibrous relief read as leaf or cabbage tissue. It lacks the glossy, translucent, flat cracked character expected of lake ice.
- minor: Ground plane, right edge behind sphere: There are small dark smudge artefacts near the sphere's contact area on the plane.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The material suffers from visible mapping seams, awkward layered surface geometry, and an overly organic appearance that fails to represent frozen lake ice.
- major: texture mapping: Harsh vertical seam visible across the center of the sphere
- major: surface displacement: Floating or sharply cut-off overlay patch layered unnaturally on sphere
- minor: material appearance: Pattern reads more like cellular or organic membranes than frozen lake ice

**OpenAI** (gpt-4.1): fix first, 4/10. The model has significant issues with visible seams and poorly integrated raised patches, which disrupt the illusion of a frozen lake surface. The texture mapping needs to be fixed to remove the seam, and the raised patches should be better blended or removed for a more natural appearance. Address these issues before resubmitting.
- major: sphere (all views): Very visible texture seam running vertically, breaking the illusion of a continuous ice surface.
- major: sphere (all views): Large, raised, jagged patches appear to be floating or poorly integrated with the main surface, looking unnatural and inconsistent with the rest of the ice.
- major: material (all views): Texture alignment is inconsistent, with abrupt changes in pattern and color at seams and patch boundaries.

### Ocean Water Surface (`job-20261130T135611Z-c06cdc`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. This asset does not look like an ocean surface. The texture reads as sand or lichen over teal, the plane has no wave shape, and there is no reflectivity. The preview sphere also has an obvious texture seam down its front. Rework the material to show blue, reflective water with wave displacement, and fix the seam before it goes into the library.
- major: Overall material / texture: Most of the surface is covered in dry, grainy beige patches. There are no waves, no reflections or specular highlights, no transparency, and no deep-blue water colour. It does not read as ocean water.
- major: Plane surface: The ground plane is perfectly flat with no wave displacement or ripples. From the side views it shows as a thin line, so there is no water geometry.
- major: Sphere, front view (vertical centre line): A clear vertical texture seam runs from top to bottom down the middle of the sphere, where the pattern and colour do not match across the join.
- minor: Sphere, top pole: The texture pinches and smears toward the top pole, visible in the three-quarter and front views.
- minor: Sphere vs plane: The sphere sits on top of the plane as a preview object. If it is not meant to be part of the asset, its presence is confusing. The intended deliverable seems to be the plane, which is shown poorly.
- minor: Plane texture: The plane uses the same blotchy sand-and-teal pattern with no wave structure or foam, and its large patches make the scale of the water unclear.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The asset does not look like an ocean water surface, resembling instead a textured terrain or planetary surface. It also suffers from severe UV mapping issues including a harsh seam and polar pinching.
- major: material/shader: Fails to represent an ocean water surface; features large, opaque, dry sand/rock-like structures instead of realistic water properties such as transparency, specular wave ripples, or fluid dynamics.
- major: sphere texture mapping: Severe visible vertical UV seam cutting down the center of the sphere.
- minor: sphere top pole: Noticeable texture pinching and distortion at the polar apex.

**OpenAI** (gpt-4.1): fix first, 5/10. The most significant issue is the obvious texture seam on the sphere, which is highly visible and disrupts the appearance. The texture also appears stretched at the seam and does not convincingly represent ocean water. Please fix the UV mapping and consider improving the texture for a more realistic water effect.
- major: sphere (front view): There is a very visible seam running vertically down the center, indicating a texture mapping issue or poor UV seam handling.
- major: sphere (general): Texture appears stretched and mismatched at the seam, breaking the illusion of a continuous water surface.
- minor: material/texture: The pattern looks more like clouds or sand than a realistic ocean water surface, which may not match the intended use if realism is required.

### Copper Sheet (`job-20261130T154204Z-16e3b1`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 2/10. This does not look like copper sheet. It reads as a brown cobblestone or pebble material with no metallic quality. The texture also pinches at the sphere's top pole and shows a seam down the front, so the material needs to be redone as a smooth or brushed copper metal before it can go into the library.
- major: Overall surface material (sphere and plane): The texture is a cobblestone/pebble pattern with dark grout lines instead of smooth or brushed metallic copper; there is no metallic sheen, reflection or rolled-sheet character.
- minor: Sphere and plane scale: The pebble pattern repeats much finer on the plane than on the sphere, so tiling scale is inconsistent between the two preview objects.
- minor: Sphere poles (top, visible in three-quarter and rear views): The texture pinches and compresses into tiny cells at the top pole, a visible UV pole distortion.
- minor: Sphere front, vertical centre line: A faint vertical seam runs down the middle of the sphere in the front view, where the cell pattern does not line up.
- minor: Plane (front/side/rear views): The sheet shows as a zero-thickness line edge-on, with no visible gauge or edge to read as a metal sheet.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The material fails to represent a copper sheet, appearing instead like stylized cobblestones or scales, and suffers from heavy polar pinching and visible UV seams on the preview sphere.
- major: material: Does not resemble a copper sheet; the texture depicts segmented cobblestone/pebble geometry with dark recessed grout lines rather than sheet metal.
- major: texture mapping: Severe UV pinching and distortion at the top pole of the preview sphere.
- minor: texture mapping: A noticeable vertical seam line is visible running down the front face of the sphere.

**OpenAI** (gpt-4.1): fix first, 4/10. The model does not look like a copper sheet. The surface is much too rough and uneven, and the material lacks the metallic quality expected of copper. Please revise the texture to be smoother and adjust the material to better represent copper.
- major: sphere and plane surfaces: The surface is highly irregular and bumpy, resembling cobblestones or pebbles rather than a smooth or slightly textured copper sheet. This is inconsistent with the intended use.
- major: material/texture: The color and reflectivity do not convincingly match copper; it looks matte and lacks the metallic sheen typical of copper surfaces.

### Polished Brass (`job-20261130T154207Z-1228b4`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 2/10. This material does not look like polished brass. It shows a busy cracked-cell pattern in yellow, blue and black, with no smooth reflective surface. Replace it with a uniform warm-gold base colour, full metalness, low roughness and clean reflections, and remove the cellular texture and the stretching at the sphere's top pole.
- major: Overall material (sphere and plane): The surface is broken into Voronoi-like cells separated by dark crack lines. That makes it read as cracked gold leaf, gravel or mosaic tile, not the smooth continuous surface polished brass needs.
- major: Colour (sphere and plane): The cells alternate between pale yellow, cool blue-grey and near-black, so there is no consistent warm brass/gold base colour. The blue-grey patches look more like a coloured texture than environment reflection.
- major: Reflectivity and shading (sphere): There are no broad specular highlights or clean environment reflections. Shading is chopped up per cell, so the material reads as matte and faceted instead of mirror-polished.
- minor: Sphere top pole (three-quarter view): The pattern pinches and converges radially at the pole, a visible UV-mapping artifact.
- minor: Ground plane: The plane carries the same busy cellular pattern, which makes the swatch hard to read as a metal finish.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The material completely misrepresents polished brass, displaying an inappropriate cracked cellular texture and polar UV pinching.
- major: surface material: Appears as a fragmented Voronoi pattern rather than smooth, reflective polished brass.
- minor: sphere top: Texture pinching and density distortion at the pole.

**OpenAI** (gpt-4.1): fix first, 4/10. This material does not resemble polished brass. The pattern is too irregular and organic, lacking the smoothness and reflectivity expected of metal. Please revise the texture to achieve a more uniform, metallic, and reflective brass appearance.
- major: material/texture: The surface is covered in a noisy, organic, almost stone-like pattern that does not match the smooth, reflective, and uniform appearance of polished brass.
- major: material/texture: There is no visible metallic reflection or specular highlight typical of polished brass; the surface appears matte and rough.
- major: material/texture: Color palette is inconsistent with polished brass, with too much dark and blueish tinting.

### White Oak Plank Flooring (`job-20261130T062858Z-cf6f9f`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. This looks like a wood material preview on a sphere, not white oak plank flooring. The floor texture has no visible plank joints and shows obvious tiling repeats. Rebuild the asset as a floor surface with distinct boards and seams, a non-repeating, paler white oak texture, and plank thickness if it is meant to be geometry.
- major: Overall asset / main object: The main object is a sphere rather than a floor surface. The flooring subject appears only as a flat backdrop plane, so the asset does not present as plank flooring.
- major: Ground plane texture: No plank seams, board edges or end joints are visible. The surface reads as one continuous blurry wood sheet rather than laid planks.
- major: Ground plane texture: Obvious tiling: the same small dark knot and grain marks repeat in a regular grid across the plane.
- minor: Sphere surface (front, side, rear views): Texture is stretched and pinched toward the top and bottom poles, and vertical seams and mirrored patches are visible down the middle of each view.
- minor: Overall material colour: Mid tan-brown tone with low grain contrast reads more like generic oak or a muddy veneer than the pale, slightly grey cast of white oak.
- minor: Ground plane: The plane is paper-thin with no board thickness or edge detail, visible as a single line in the front, side and rear views.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Presents as a material preview rather than modeled flooring, with noticeable UV pinching on the sphere and minimal surface depth.
- major: sphere top: pronounced UV pinching and distortion at the pole
- minor: texture mapping: plank definitions and relief details appear flat and low resolution

**OpenAI** (gpt-4.1): fix first, 4/10. The asset does not currently look like white oak plank flooring. The texture is generic wood, with no visible planks or seams, and the mapping on the sphere is unrealistic. Please update the material to show clear plank divisions and use a more accurate white oak texture.
- major: floor plane: No visible plank seams or plank structure; texture is continuous and flat, not resembling individual planks.
- major: sphere: Wood grain appears unnaturally stretched and radial, which is not how wood or flooring would appear on any real object.
- major: material/texture: Color and pattern are generic and lack the distinctive character of white oak; lacks plank definition and realism.
