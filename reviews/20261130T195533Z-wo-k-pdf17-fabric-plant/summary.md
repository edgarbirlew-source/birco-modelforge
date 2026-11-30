# Release review: Claude, Gemini and OpenAI

2026-11-30T19:56:55.909Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Brown Leather | ready, 7/10 | fix first, 4/10 | fix first, 4/10 | fix first (1 of 3 ready) (technical gate failed; visual review still ran) |
| Woven Linen Fabric | fix first, 2/10 | fix first, 4/10 | fix first, 3/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Fallen Autumn Leaves On The Ground | fix first, 5/10 | fix first, 5/10 | fix first, 5/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| Rough Tree Bark | fix first, 3/10 | fix first, 4/10 | fix first, 4/10 | fix first (0 of 3 ready) (technical gate failed; visual review still ran) |
| job-20261130T125450Z-c2be19 | preparation failed | | | |

### Brown Leather (`job-20261130T102506Z-177093`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): ready, 7/10. The brown leather material is usable: the colour is right and it renders consistently with no seams or major artifacts. To read more convincingly as leather, the grain could be finer, with a bit more bump depth and a soft sheen. There is also slight texture streaking near the sphere's lower edges.
- minor: Sphere surface grain (all views): The crackle-noise pattern is fairly coarse and uniform. At a glance it can read as cork, bark or dry clay rather than leather pores and creases.
- minor: Sphere lower half and silhouette edges (front, side, rear views): Faint vertical streaking appears in the texture toward the bottom and sides, suggesting mild projection stretching.
- minor: Overall shading: The surface is quite matte, with little visible bump depth. It lacks the soft satin sheen typical of finished leather.
- minor: Sphere/ground contact (front, side, rear views): The sphere sinks slightly into the plane, leaving a flattened intersection at the base. This is cosmetic for a preview.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Material texture resembles cork or particle board rather than realistic leather due to lack of distinct creasing and proper specular response.
- major: material surface: Grain appears noisy and speckled rather than distinct leather pore/crease pattern
- minor: surface shading: Lacks appropriate specular sheen and roughness breakup typical of finished leather

**OpenAI** (gpt-4.1): fix first, 4/10. The current material does not convincingly represent brown leather. The texture is too uniform and lacks the organic grain and subtle shine typical of leather. Consider using a higher quality leather texture map with appropriate normal and specular maps to achieve a more realistic result.
- major: sphere and plane surfaces: The texture lacks the characteristic grain, sheen, and subtle color variation of real leather. It appears flat and uniform, more like a basic procedural noise or sandpaper than leather.
- major: material/lighting: There is no visible glossiness or specular highlight, which are essential for a leather material. The surface is completely matte.

### Woven Linen Fabric (`job-20261130T103742Z-d1a575`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 2/10. This material does not look like woven linen. It shows harsh black-and-white random noise with no weave pattern, thread direction or natural linen colour. It needs a proper plain-weave texture with linen-toned albedo and subtle thread relief before it goes into the library.
- major: Material texture on sphere and plane (all views): The pattern is random black-and-white noise. It has no warp/weft weave structure, no thread direction, and no slub irregularity typical of linen, so it reads as granite or static instead of fabric.
- major: Colour/albedo (all views): The colour is near-pure black and light grey with extreme contrast. Linen should be a soft natural beige, oatmeal or off-white with subtle tonal variation.
- minor: Texture scale and tiling (sphere surface, front/side/rear views): The speckle size is inconsistent across the sphere: it is finer near the poles and edges, and coarser blotches cluster in the centre. This suggests a poor projection or stretching, and there is no coherent weave repeat.
- minor: Surface detail (sphere silhouette and plane): No visible bump or normal relief suggesting interlaced threads. The surface reads perfectly smooth apart from the flat noise pattern.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The material fails to represent woven linen, displaying an unrefined high-frequency noise texture instead of fabric threads.
- major: surface material: texture appears as harsh black-and-white static noise rather than a woven fabric structure
- major: material definition: lacks textile weave, thread detail, roughness variation, and realistic cloth shading

**OpenAI** (gpt-4.1): fix first, 3/10. The current material does not look like woven linen fabric. It appears as a random speckle or noise pattern, with no visible weave or textile structure. Please replace the texture with one that clearly shows a woven linen pattern and adjust the scale to match real fabric.
- major: material/texture: The texture does not resemble woven linen; it lacks the characteristic weave pattern and instead looks like random noise or a leopard print.
- major: material/texture: The scale and repetition of the pattern is inconsistent with fabric and does not convey any textile structure.

### Fallen Autumn Leaves On The Ground (`job-20261130T062900Z-1cf6cd`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The leaf-litter texture has good autumn colours and convincing individual leaves, so it reads correctly as fallen leaves on the ground. However, there is an obvious mirrored seam on the front of the preview sphere, and the top of the sphere pinches into streaks. The surface also has no visible depth. Make the texture seamless before adding it to the library, and consider adding height detail.
- major: Sphere, front view, vertical centre line: A hard mirrored seam runs top to bottom. The yellow maple leaves are reflected symmetrically on either side of it, so the texture does not wrap or tile cleanly in that direction.
- minor: Sphere, top pole (three-quarter view): The leaves pinch and smear into radial streaks at the pole, a visible UV pinch point.
- minor: Ground plane and sphere surface: The leaf layer is a flat photo with no visible height or depth. Leaf edges do not lift or cast self-shadow, and the plane reads as a paper-thin sheet in the side views.
- minor: Ground plane, overall texture: The pattern is fairly uniform and repeats similar yellow leaves at regular density, which may show tiling repetition over larger areas.

**Gemini** (gemini-3.8-flash): fix first, 5/10. Texture mapping exhibits a prominent mirror seam down the center and polar distortion on the sphere preview.
- major: sphere center: visible vertical seam and unnatural texture mirroring
- minor: sphere poles: pinching distortion at the top and bottom

**OpenAI** (gpt-4.1): fix first, 5/10. The material captures the look of fallen autumn leaves, but the texture mapping has major issues: a clear seam and visible repetition make it look artificial. Fix the seam and improve tiling to achieve a more natural, seamless appearance.
- major: sphere (front view): Very visible vertical seam where the texture does not align, breaking the illusion of a continuous leaf layer.
- major: sphere (side left view): Texture repetition is apparent, making the pattern look artificial and tiled.
- minor: sphere (general): Texture stretching and warping at the poles of the sphere, distorting the leaf shapes.

### Rough Tree Bark (`job-20261130T045755Z-ddd192`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. This material looks like cracked dry mud, not tree bark: it has rounded polygonal plates instead of vertical ridges and furrows. It also looks flat, with no real roughness or depth at the silhouette, and it pinches at the sphere's pole. Rework the pattern into a directional bark structure with real height or displacement before adding it to the library.
- major: Overall texture pattern (sphere and plane): The pattern is irregular polygonal plates separated by thin dark cracks, like a dry lakebed. It lacks the elongated, directional furrows and ridges typical of tree bark, so the material does not match the subject.
- major: Sphere silhouette and surface relief: The edge of the sphere is perfectly smooth in every view, and the cracks look painted on with no displacement or parallax depth. The requested 'rough' quality is not visible.
- minor: Sphere top pole (three-quarter view): The texture pinches and converges into a dense cluster of small cells at the top of the sphere, a visible UV pole-mapping artifact.
- minor: Plate surfaces (front, side and rear views): The interiors of the plates show fine streaky, smeared grain that looks like stretched or noisy texture detail rather than a believable surface.
- minor: Ground plane (three-quarter view): The plane uses the same small-scale cracked pattern, which looks uniform and repetitive across the plane.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The asset resembles cracked earth instead of tree bark, and exhibits polar texture pinching on the test sphere.
- major: material texture: Pattern depicts dried cracked mud rather than rough tree bark
- minor: sphere pole: Severe UV pinching and distortion at the top pole

**OpenAI** (gpt-4.1): fix first, 4/10. The material does not convincingly represent rough tree bark; it looks more like cracked earth. The pattern and coloration need to be reworked to better match the intended organic, bark-like appearance. Please revise the texture and surface details to achieve a more realistic tree bark effect.
- major: material/texture: Pattern is highly regular and resembles cracked soil, not the fibrous, vertical, or irregular texture of tree bark.
- major: material/texture: Color is too uniform and lacks the tonal and textural variation typical of tree bark.
