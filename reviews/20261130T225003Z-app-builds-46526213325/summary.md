# Release review: Claude, Gemini and OpenAI

2026-11-30T22:50:54.733Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Smooth Plaster Wall | fix first, 5/10 | fix first, 4/10 | fix first, 3/10 | fix first (0 of 3 ready) |
| Asphalt Shingle Roofing | fix first, 5/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) |

### Smooth Plaster Wall (`job-20261130T222242Z-85832a`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The color palette and fine grain read as plaster, but a sharp, clearly visible texture seam runs down the front of the preview sphere, so the material does not appear to tile seamlessly. Make the texture tileable without seams and tone down the large blotchy color swirls so it reads as an even, smooth plaster wall.
- major: Sphere, front view (center, top to bottom): A hard vertical seam runs down the middle of the sphere. Warm beige on the left meets cool grey on the right with no blending, which suggests the texture is not tileable. On a wall this would show as repeating hard edges.
- minor: Sphere, top pole (three-quarter view): The texture pinches into a starburst where the streaks converge at the top pole.
- minor: Sphere and plane surface overall: Large, high-contrast swirls and blotches of grey and beige read more like marbled or stained plaster than a smooth, even plaster finish. Across a wide wall the tiling would likely be noticeable.
- minor: Surface grain (all views): The fine speckle noise is fairly strong and slightly sandy, which works against the 'smooth' look.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model displays noticeable UV mapping artifacts, including polar pinching and a visible seam, and represents a test sphere rather than a plaster wall.
- major: sphere top pole: severe UV pinching and radial texture distortion
- major: sphere body: pronounced vertical texture seam down the center

**OpenAI** (gpt-4.1): fix first, 3/10. This asset does not match the intended use: it is a sphere, not a wall, and the texture does not resemble smooth plaster. Please remake the model as a flat wall and use a more accurate plaster material.
- major: overall model: The model is a sphere, not a wall; it does not match the intended subject of a smooth plaster wall.
- major: texture/material: The texture appears marbled and uneven, not like smooth plaster; also, the shading is inconsistent with a flat wall surface.

### Asphalt Shingle Roofing (`job-20261130T222256Z-531c42`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The material has a convincing grey granular surface and overlapping courses, so it is broadly recognisable as roofing. However, a clear seam down the front of the sphere shows the texture does not tile cleanly side to side, which will show up on real roofs. Fix the horizontal tiling, and consider crisper shingle edges with tab cutouts so it reads clearly as asphalt shingles.
- major: Sphere, front view, vertical centre line: There is a hard vertical seam where the shingle rows on the left and right halves do not line up. Course edges jump in height and the shading changes across the line. This suggests the texture does not tile horizontally.
- minor: Sphere top pole (three-quarter view): The texture pinches into concentric rings and wedge-shaped fragments at the pole, causing visible distortion at the top of the preview.
- minor: Shingle courses (all views): Course edges are ragged and wavy like torn paper, and there are no clear tab cutouts or regular vertical joints. Typical asphalt shingles have crisp edges with keyways, so the material reads more like layered slate or felt.
- minor: Sphere, side and rear views: Vertical joints between shingle pieces appear at irregular spacing and some patches look smeared or stretched. Texel density and detail are uneven around the sphere.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The material displays noticeable UV tiling seams and polar distortion on the preview sphere, requiring seamless alignment.
- major: sphere center: prominent vertical UV seam with misaligned shingle rows
- minor: top pole: texture pinching and distortion

**OpenAI** (gpt-4.1): fix first, 5/10. The model has major visible seams on the spherical preview, which will be very noticeable in use and break immersion. The shingle pattern is too regular and the tiling is obvious, making it look artificial. Please address the seam and improve the pattern variation for a more realistic result.
- major: sphere (front view): There is a very visible seam running vertically down the center, breaking the illusion of a continuous shingle surface.
- major: sphere (rear view): Another seam is visible, disrupting the shingle pattern and making the texture look artificial.
- minor: sphere (all views): The shingle pattern appears unnaturally uniform and repetitive, lacking the randomization typical of real asphalt shingles.
- minor: flat plane: The tiling on the flat plane is obvious and repetitive, which will be distracting in large-scale use.
