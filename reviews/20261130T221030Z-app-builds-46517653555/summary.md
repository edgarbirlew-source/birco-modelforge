# Release review: Claude, Gemini and OpenAI

2026-11-30T22:11:17.189Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Painted Drywall | fix first, 3/10 | fix first, 3/10 | fix first, 5/10 | fix first (0 of 3 ready) |
| Semi-Gloss Red Paint | fix first, 2/10 | fix first, 4/10 | fix first, 4/10 | fix first (0 of 3 ready) |

### Painted Drywall (`job-20261130T213250Z-6ac9f3`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. This material does not read as painted drywall. It looks like streaked marble or wood, with large swirling colour bands instead of a flat paint finish. There is also an obvious texture seam down the front of the preview sphere and pinching at the pole. Rework it toward a uniform paint colour with fine, low-contrast surface texture that tiles seamlessly.
- major: Overall material appearance (sphere and plane): Strong directional streaks and contrasting blue/beige bands look like marble, sand ripples or wood grain. Painted drywall should read as a near-uniform single paint colour with only subtle roller or orange-peel texture.
- major: Sphere, front view, vertical centre line: A hard texture seam runs top to bottom. The pattern and colour break abruptly between the warm left half and the bluish right half.
- minor: Sphere, top pole (three-quarter and side views): Streaks pinch and converge into a point at the pole, showing visible texture stretching.
- minor: Ground plane: Large-scale diagonal banding with blotchy blue patches gives no sense of a flat painted wall surface. Colour variation is far too strong for paint.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The material fails to represent painted drywall and exhibits clear UV mapping seams and distortion on the preview sphere.
- major: surface texture: Appears as banded, swirled marble instead of painted drywall surface
- major: sphere UV mapping: Noticeable vertical texture seam and pinching at the pole

**OpenAI** (gpt-4.1): fix first, 5/10. The current material and texture do not convincingly represent painted drywall. The streaky, stretched appearance and visible seam on the sphere are major issues. Add more realistic drywall surface detail and fix the texture mapping to better match the intended subject.
- major: sphere and plane surfaces: Texture appears stretched and unnatural, with visible directional streaks that do not match typical painted drywall. The pattern looks more like marbled or brushed metal than drywall.
- major: sphere and plane surfaces: No visible surface detail or bumpiness typical of drywall (such as subtle roughness or stippling). The surfaces are overly smooth.
- major: texture seam: A visible seam is present on the sphere, breaking the illusion of a continuous surface and further reducing realism.

### Semi-Gloss Red Paint (`job-20261130T213251Z-0cd0a5`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 2/10. This material does not read as semi-gloss red paint. It looks like a grey surface with red marble swirls. There is also a visible texture seam down the front of the sphere and noisy streak edges. The base colour should be replaced with a uniform red and given an even, moderate gloss, and the seam should be fixed before this goes into the library.
- major: Overall material colour (sphere and plane): The base colour is mostly mid-grey with only partial red streaks. Semi-gloss red paint should be a solid, even red coat. The material does not match the requested subject.
- major: Sphere, front view, vertical centre line: A hard vertical texture seam runs from top to bottom. The red streaks break and shift sideways across it.
- minor: Sphere top pole (three-quarter view): The streaks converge and pinch at the pole, which shows UV pole distortion.
- minor: Red streak edges on sphere and plane: Streak edges are noisy and speckled, with pink and white fringing that looks like threshold or aliasing artefacts rather than clean paint.
- minor: Ground plane: The pattern on the plane is stretched vertically and does not match the sphere's scale or direction, so the tiling looks inconsistent.
- minor: Sheen: The highlights appear only inside the red streaks, in a wet, patchy way. There is no consistent semi-gloss response across the surface.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset does not match the requested solid semi-gloss red paint, displaying an irregular red swirl on gray with noticeable UV mapping artifacts.
- major: material: texture shows red streaks over gray rather than solid semi-gloss red paint
- major: mapping: harsh vertical UV seam and pinching visible at the pole

**OpenAI** (gpt-4.1): fix first, 4/10. The material does not convincingly represent semi-gloss red paint. The red appears as irregular streaks instead of a uniform coating, and a visible seam disrupts the texture. The surface also lacks the expected glossiness. Consider reworking the texture for seamlessness, uniformity, and appropriate reflectivity.
- major: sphere (all views): The red paint appears as streaks or stripes rather than a uniform or realistic paint coverage. This gives a marbled or veined effect, not a painted surface.
- major: sphere (front view): A visible seam runs vertically down the center, breaking the continuity of the pattern and making the texture mapping obvious.
- major: overall material: The surface lacks the characteristic semi-gloss reflectivity and smoothness expected of painted surfaces. The finish appears matte and flat.
