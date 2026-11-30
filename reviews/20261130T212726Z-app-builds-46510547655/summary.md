# Release review: Claude, Gemini and OpenAI

2026-11-30T21:28:53.474Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Hospital Headwall Unit | fix first, 4/10 | fix first, 4/10 | fix first, 4/10 | fix first (0 of 3 ready) |
| Rubber Floor Mat | fix first, 3/10 | fix first, 2/10 | fix first, 6/10 | fix first (0 of 3 ready) |
| Matte Plastic | fix first, 4/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) |

### Hospital Headwall Unit (`job-20261130T203217Z-a8cec5`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The layout and set of components match a patient-room headwall well, but the mesh has stray geometry poking out of the back and noisy speckled surfaces everywhere. The medical equipment is blobby and discolored, falling short of photorealism. Clean the rear intrusions and the texture noise, and rebuild the flowmeter and canister before this goes into the library.
- major: Rear of panel (behind flowmeter/canister area): A magenta rod on a white cylindrical base and a yellow-green lump protrude out of the back face of the panel. This stray geometry sticks through what should be a flat wall-mounted back.
- major: Whole model surface (most visible in side views): Dense white speckle and pixel noise covers every surface, including the panel, rail and equipment. It reads as a broken or noisy texture rather than a clean material.
- major: Flowmeter and suction canister (center rail): Both are lumpy and melted-looking with irregular, wobbly outlines. The canister has blotchy yellow and brown discoloration and the flowmeter lacks crisp form, which falls well short of photorealistic.
- minor: Reading light (upper center): The diffuser face has smeared orange and brown blotches instead of a clean lit lens.
- minor: Electrical outlets and gas outlets on rail: Faceplates are soft and blurry, so the outlet slots and labels can't be read clearly. Red receptacles look like smudged decals.
- minor: Panel border edges: The panel rim is bumpy and uneven, with small nicks along the top and bottom edges.
- minor: Overall panel proportions: The panel reads as much wider than tall (about 2.4:1), noticeably squatter than the requested 2.4 m × 1.6 m headwall.
- minor: Wood panel material: The panel reads as flat tan or khaki with no visible maple grain.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The asset displays low photogrammetric fidelity with noisy textures, melted functional components, and uncleaned geometry on the rear.
- major: medical gas fixtures and canister: Melted, low-fidelity geometry with scanning noise and deformed components.
- major: rear surface: Extraneous mesh artifacts and discolored geometry protruding from the back.
- minor: overall panel and switches: Soft, indistinct edges and noisy, baked surface textures.

**OpenAI** (gpt-4.1): fix first, 4/10. The model has the correct general layout and recognizable elements for a hospital headwall, but the execution is too rough for use in photorealistic hospital scenes. Surfaces need to be smoothed, details refined, and textures improved to achieve the intended quality. Please address the major shape and texture issues before resubmitting.
- major: all surfaces: Surfaces are lumpy and faceted, lacking the smoothness expected for medical equipment and wall panels.
- major: medical gas outlets and canister: Shapes are blobby and indistinct, making it hard to clearly identify the components (e.g., flowmeter, canister, and valves).
- major: textures/materials: Textures are noisy, blurry, and have visible artifacts, especially on the canister and panel edges. Photorealism is not achieved.
- major: panel edges: Edges are uneven and not crisp, which detracts from the realism and manufactured look of the unit.
- minor: rear view: Rear view is not cleanly modeled and shows rough, unfinished geometry.

### Rubber Floor Mat (`job-20261130T205256Z-73eaa7`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. This submission is a texture preview, a sphere on a flat plane, not a rubber floor mat model. The mat is only a zero-thickness square, it has no border or edge detail, and its wavy pattern does not look like a rubber tread. Remove the sphere, give the mat real thickness and edges, and use a recognisable rubber mat pattern before it goes into the library.
- major: Overall scene / sphere: The main object is a large textured sphere resting on the plane. A floor mat has no sphere, so the asset reads as a shader test ball rather than the requested mat.
- major: Ground plane (the mat): The only mat-like element is a flat square plane with zero visible thickness. In the front, side and rear views it shows as a hairline. It has no raised border, no bevelled or rounded edges and no rubber body.
- major: Mat surface pattern: The texture is an irregular, maze-like wavy ridge pattern similar to zebra or brain coral. It does not read as a rubber mat tread, such as ribs, coins, diamonds or a honeycomb.
- minor: Sphere front, centre vertical: A visible vertical UV seam runs down the middle of the sphere, where the texture pattern breaks and does not line up.
- minor: Sphere top and bottom poles: The texture pinches and streaks at the poles, radiating from the top in the three-quarter view, which shows stretched UV mapping.
- minor: Mat plane edges: The texture appears noisy and aliased toward the far edges of the plane. The plane edges are knife-thin with no trim.

**Gemini** (gemini-3.8-flash): fix first, 2/10. The candidate appears to be a material preview/shader ball setup rather than a standalone rubber floor mat asset. Additionally, the spherical UV mapping exhibits severe pinching at the poles and a prominent vertical seam down the front.
- major: overall asset: The model is presented as a material test sphere resting on a textured square plane rather than an actual modeled rubber floor mat with appropriate geometry, borders, or shape.
- major: sphere texture mapping: A very harsh vertical texture seam runs right down the center of the sphere.
- major: sphere poles: Extreme texture pinching and moiré distortion artifacts are visible at both the top and bottom poles of the sphere.

**OpenAI** (gpt-4.1): fix first, 6/10. The model's pattern is interesting, but the visible seam on the sphere is a major issue and the material does not convincingly look like rubber. Improve the texture mapping to hide the seam and adjust the material properties for a more rubber-like appearance. Address the repetitive tiling for better realism.
- major: sphere (front view): A very visible seam runs vertically down the center, breaking the texture continuity.
- minor: material/texture: The surface does not convincingly read as rubber; it appears matte and lacks the subtle sheen typical of rubber materials.
- minor: pattern tiling: The texture pattern is repetitive and obvious, especially on the plane, reducing realism.

### Matte Plastic (`job-20261130T205300Z-48b9ff`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The surface is properly diffuse with no shiny highlights, but the blurry pink and blue blotch print makes it look like printed fabric rather than matte plastic. The texture does not tile seamlessly and leaves a visible seam down the front of the sphere, plus pinching at the top pole. Make it a uniform plastic colour, perhaps with a very fine surface grain, and fix the tiling before it goes into the library.
- major: Sphere, front face (front view): A clear vertical texture seam runs from the top pole to the bottom. The pattern breaks and shows a thin dark line where the texture does not tile.
- minor: Sphere, top pole (all views): The texture pinches and converges into radial streaks at the pole, which shows a spherical UV projection.
- major: Overall material: The irregular two-tone blotch pattern does not read as matte plastic. Plastic is normally a uniform or subtly varied colour with a fine diffuse surface, so this looks like fabric or a decal print.
- minor: Texture detail (sphere and plane): The pattern is soft and blurry with smeared edges, so it looks low-resolution even at preview distance.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Texture exhibits significant polar distortion and visible seams, failing to present a clean matte plastic material.
- major: sphere top and bottom: severe polar texture pinching
- minor: sphere body: visible vertical UV seam

**OpenAI** (gpt-4.1): fix first, 5/10. The model has a clear seam and texture stretching on the sphere, which are major issues for a material showcase. The surface patterning also detracts from a realistic matte plastic look. Please address the seam and pole stretching, and refine the material for a more even, matte appearance.
- major: sphere (front view): Visible seam running vertically, indicating a texture or UV mapping issue.
- major: sphere (top): Texture stretching and pinching at the poles, which breaks the matte plastic illusion.
- minor: material (general): Surface does not convincingly read as matte plastic due to inconsistent roughness and visible patterning artifacts.
