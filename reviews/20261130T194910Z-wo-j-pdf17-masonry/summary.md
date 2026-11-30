# Release review: Claude, Gemini and OpenAI

2026-11-30T19:51:14.516Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Poured Concrete Wall | fix first, 2/10 | fix first, 3/10 | fix first, 5/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Red Brick Wall | fix first, 5/10 | fix first, 5/10 | fix first, 5/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Fieldstone Wall | fix first, 3/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Polished White Marble | fix first, 4/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Polished Granite | fix first, 6/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |

### Poured Concrete Wall (`job-20261130T110101Z-ac9d73`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 2/10. This candidate is a concrete material preview sphere on a plane, not a poured concrete wall. The concrete texture itself looks reasonable, but the geometry needs to be rebuilt as a vertical wall slab with proper thickness and edges before it can go into the library.
- major: Overall geometry: The main object is a sphere, not a wall; there is no flat vertical slab, thickness, edges or wall proportions anywhere in the views.
- major: Ground plane: The only flat element is a thin horizontal plane under the sphere, which reads as a floor or preview surface rather than a standing wall.
- minor: Missing wall features: There are no typical poured-concrete wall cues such as formwork tie holes in a grid, board or panel seams, or chamfered edges. The texture on its own does not establish the subject.
- minor: Sphere surface texture: The concrete material looks plausible, with pores and staining. However, it looks like a material-preview ball, which suggests the asset is a shader test rather than a model.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The model displays a concrete shader preview sphere instead of the requested poured concrete wall geometry.
- major: entire model: Asset is a material test sphere rather than a poured concrete wall structure.

**OpenAI** (gpt-4.1): fix first, 5/10. This asset does not visually represent a poured concrete wall. The model needs to be reworked to show a wall structure with appropriate form lines and wall details. Please update the geometry and texture to match the intended subject.
- major: overall model: The asset is just a sphere and a flat plane, not a wall form or structure. There are no visible wall features such as seams, form lines, or edges typical of poured concrete walls.
- major: material/texture: The texture is uniform and lacks the characteristic horizontal or vertical lines, panel marks, or tie holes seen in poured concrete walls.
- major: presentation: The use of a sphere as the main object is misleading for a wall asset; walls should be represented as flat, vertical surfaces.

### Red Brick Wall (`job-20261130T113858Z-2ee0d5`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The brick and mortar material looks convincing in colour and detail, but the front view shows an obvious seam where the brick courses don't line up, so it won't tile cleanly on a wall. Fix the horizontal tiling and consider lightening the mortar lines before adding it to the library.
- major: Sphere, front view, vertical line through the centre: A hard texture seam runs top to bottom. Brick courses and mortar lines break and shift across it, so the texture does not tile seamlessly from its left edge to its right edge.
- minor: Sphere, top pole (three-quarter and front views): Bricks pinch and smear into a swirl at the pole from spherical mapping. This is mostly a preview artifact but looks messy.
- minor: Mortar joints across all views: Many joints read as near-black cracks rather than grey mortar, and the bricks are uneven and slanted. The wall looks crumbling rather than like clean brickwork with mortar.
- minor: Ground plane vs sphere: Brick scale and contrast differ noticeably between the plane and the sphere, so the material's appearance is inconsistent between previews.
- minor: Overall deliverable: No actual wall object is present, only a material on preview primitives. If a wall mesh was intended, it is missing.

**Gemini** (gemini-3.8-flash): fix first, 5/10. Presents a believable brick and mortar texture, but exhibits an unblended vertical tiling seam and pole distortion.
- major: sphere front center: Prominent vertical texture seam with misaligned bricks and lighting discontinuity
- minor: sphere poles: Pinching and UV distortion at the top and bottom caps

**OpenAI** (gpt-4.1): fix first, 5/10. The brick wall material is recognizable, but the texture seam and severe distortion at the poles are major issues for any use on curved surfaces. The color and shading could be improved for realism. Fix the seam and reduce distortion for a higher quality asset.
- major: sphere (all views): Texture seam is very visible, especially in the front view, breaking the illusion of a continuous brick pattern.
- major: sphere (top): Brick pattern is heavily distorted and pinched at the poles, making the bricks look unnatural.
- minor: material (all views): Brick and mortar colors are somewhat flat and lack realistic variation or depth, giving a cartoony appearance.

### Fieldstone Wall (`job-20261130T113900Z-a33d88`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. This is a stone material preview on a sphere, not a fieldstone wall model, so it does not match the request. The sphere also has a visible texture seam down the front and pinching at the top pole. The stone texture itself looks decent and could be reused on real wall geometry with clean UVs.
- major: Overall shape: There is no wall geometry at all. The asset is a sphere and a flat square plane, not a wall of stacked fieldstones with height, length and thickness.
- major: Sphere, front view, vertical centre line: A hard texture seam runs top to bottom down the middle, and the stones and mortar lines do not continue across it.
- minor: Sphere, top pole (three-quarter view): The texture pinches and swirls into a star at the pole, where the stones are stretched and distorted.
- minor: Sphere, upper and lower bands: The stones are squashed and stretched toward the poles, so the stone scale is inconsistent with the rest of the surface.
- minor: Ground plane: It uses a different flagstone paving texture from the sphere, and from the side it is a paper-thin sheet with no thickness. It reads as a separate preview floor rather than part of a wall.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The fieldstone texture shows strong surface detail but suffers from an unaligned vertical UV seam and noticeable polar distortion on the sphere.
- major: sphere center: prominent vertical texture seam visible along the meridian
- minor: sphere top pole: texture pinching and distortion at the polar cap

**OpenAI** (gpt-4.1): fix first, 5/10. The texture and material read well as stylized fieldstone, but the visible seam is a major issue for any tiling or repeating use. Fix the texture seam and try to reduce the distortion at the poles for a more convincing result.
- major: Texture seam (front view): There is a very visible vertical seam where the texture does not align, breaking the illusion of a seamless stone wall.
- minor: Top of sphere: The stones at the top are distorted and unnaturally pinched, which looks unrealistic for a wall material.

### Polished White Marble (`job-20261130T120331Z-40d183`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. This material does not yet read as polished white marble. The vein pattern looks like a crack network with gritty brown fill, and the surface lacks the glossy reflections of polished stone. There is also an obvious UV seam down the front of the preview sphere and pinching at the pole, so the pattern and gloss should be reworked before it goes into the library.
- major: Overall pattern (sphere and plane): The veining is a cellular network of angular cracks filled with granular tan material. It looks like cracked mud or crazed plaster rather than marble's flowing, soft-edged grey or gold veins.
- major: Surface finish (all views): The surface looks matte and diffuse, with no sharp specular highlight or reflection on the sphere, so it does not read as polished.
- major: Sphere, front view, vertical centre line: A visible UV seam runs top to bottom down the middle of the sphere, where the vein pattern and shading break abruptly.
- minor: Sphere top pole (three-quarter view): The texture pinches at the pole, and veins converge radially into a starburst.
- minor: Crack fill colour: The tan, speckled fill inside the veins looks like dirt or sand. It makes the white marble read as stained or weathered.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Texture mapping shows visible seams and severe polar distortion. Surface finish appears matte rather than polished marble.
- major: sphere top pole: Severe UV pinching and texture distortion at the pole
- major: sphere center front: Prominent vertical texture seam and mirroring artifact
- minor: material surface: Lacks the high-gloss specular reflections typical of polished marble

**OpenAI** (gpt-4.1): fix first, 6/10. The material generally reads as polished white marble and the veining is convincing. However, the visible seam on the front of the sphere is a major issue for any close-up or tiled use. Please fix the texture seam to ensure seamless tiling and consistent appearance.
- major: sphere (front view): Obvious vertical seam or texture mismatch, breaking the continuity of the marble veins.

### Polished Granite (`job-20261130T120323Z-260cf5`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 6/10. The granite colour and grain pattern are convincing and work on both the sphere and the plane. However, the material has no glossy reflections or specular highlights, so it does not read as polished. Add a low roughness and clear reflections, and fix the texture pinching at the sphere's top pole, before release.
- major: Overall material (sphere and plane): No specular highlights, reflections or gloss in any view. The surface reads as matte or honed stone rather than polished granite, so it misses the key quality in the brief.
- minor: Sphere top pole (three-quarter and front views): The texture pinches and streaks where it converges at the pole, with the grains smeared into radial lines.
- minor: Sphere surface: No visible surface relief or variation in roughness, so all the grains look flat and evenly lit. This weakens the sense of a real cut stone face.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Texture lacks the specular highlights of polished granite and exhibits mirrored UV seam artifacts.
- major: surface finish: Lacks glossiness and specular reflections typical of polished stone
- major: sphere mapping: Noticeable vertical mirror seam along the center

**OpenAI** (gpt-4.1): fix first, 6/10. The granite material itself is convincing in color and pattern, but the texture mapping on the sphere is problematic. The visible seam on the front is a major issue for any polished stone material, as it ruins the realism. Please fix the texture seam and improve the UV mapping to ensure a seamless appearance, especially on curved surfaces.
- major: sphere (front view): A very prominent vertical seam is visible where the texture does not align, breaking the illusion of a continuous granite surface.
- minor: sphere (side and rear views): Texture alignment is inconsistent, with visible stretching and mismatched patterns at the poles and seams.
