# Release review: Claude, Gemini and OpenAI

2026-11-30T23:19:36.739Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Brown Leather | fix first, 5/10 | fix first, 4/10 | fix first, 4/10 | fix first (0 of 3 ready) |
| Frosted Glass | fix first, 3/10 | fix first, 3/10 | fix first, 5/10 | fix first (0 of 3 ready) |
| Polished Granite | fix first, 6/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) |

### Brown Leather (`job-20261130T102506Z-177093`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The brown colour is in the right range, but the texture looks like coarse fabric or fur rather than leather. It lacks a leather grain pattern and any surface sheen. Rework the grain to a pebbled or creased leather pattern with mild glossiness before adding it to the library.
- major: Surface texture (sphere and plane): The grain is a fine, streaky, random noise with no pebbled or creased leather pattern. Up close it resembles burlap, carpet, or short hair rather than leather hide.
- major: Material shading (sphere): The surface is almost entirely matte, with no visible specular sheen or soft highlight. Finished leather normally shows some gloss, so the material looks flat and dusty.
- minor: Texture scale (sphere and plane): The grain is very small and noisy relative to the object. At distance it turns into visual static, with no readable larger-scale variation such as wrinkles, pores, or colour mottling.
- minor: Sphere base where it meets the plane (front, side and rear views): The sphere sinks slightly into the ground plane. A small bulge shows below the plane line at the bottom centre.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The material lacks convincing leather grain and surface sheen, appearing overly diffuse and noisy.
- major: surface material: Texture displays uniform noise resembling cork or sandpaper rather than natural leather grain, with flat specular response.

**OpenAI** (gpt-4.1): fix first, 4/10. The material does not convincingly represent brown leather. Consider adding a more realistic leather texture with visible grain, subtle gloss, and some color variation. The current look is too flat and rough for a leather asset.
- major: material/texture: The surface lacks the characteristic sheen, grain, and subtle color variation of real leather. It appears uniformly rough and matte, more like sandpaper or unpolished clay than leather.

### Frosted Glass (`job-20261130T183324Z-ed7e9a`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. This does not read as frosted glass. The sphere is fully opaque and covered in a cracked-glaze pattern, so it looks like crazed ceramic or cracked plaster. Rework the material with real translucency or transmission and a fine, uniform frosted roughness, and remove the crack pattern and the seam lines on the front.
- major: Sphere material (all views): Fully opaque, with no translucency, light transmission or soft blurred see-through. Frosted glass should scatter light through the surface, but this behaves like a matte painted solid.
- major: Sphere surface pattern (all views): A dense network of raised crack lines (craquelure) covers the whole surface. It reads as crazed ceramic glaze, cracked paint or plaster, not the fine uniform frosted grain glass would have.
- minor: Ground plane (three-quarter view): The plane uses the same cracked grey material as the sphere, which blurs the preview. A neutral floor would show the material more clearly.
- minor: Sphere centre (front view): Unnaturally straight vertical and horizontal lines cross near the middle of the sphere, suggesting a texture seam or tiling artifact.
- minor: Sphere colour (all views): Faint uneven beige and blue blotches make the surface look stained rather than like clean frosted glass.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The material lacks transmission and realistic roughness, failing to resemble frosted glass.
- major: Material shader: Entirely opaque with no transmission or glass refraction
- major: Surface texture: Voronoi crack pattern used instead of frosted surface roughness

**OpenAI** (gpt-4.1): fix first, 5/10. The material does not convincingly represent frosted glass; it looks more like a cracked, matte surface. For a frosted glass effect, increase translucency, add subsurface scattering, and soften the surface details. Consider adjusting the color and glossiness to better mimic real frosted glass.
- major: material/texture: Surface appears matte and cracked, more like dried clay or cracked paint than frosted glass. Lacks the characteristic translucency and light diffusion of real frosted glass.
- major: material/texture: No visible subsurface scattering or internal light diffusion, which is essential for frosted glass appearance.
- minor: material/texture: Color is flat and lacks the slight color tint or depth often seen in frosted glass.

### Polished Granite (`job-20261130T120323Z-260cf5`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 6/10. The colour palette and speckle pattern read convincingly as granite, and there are no floating or missing pieces. However, the material looks bumpy and only faintly glossy, so it doesn't deliver the polished finish requested. Flatten the normal detail, raise the gloss so the surface shows sharp reflections, and fix the texture pinching at the sphere's pole.
- major: sphere surface (all views, most visible in front and side): The normal/bump detail gives the stone visible relief and flaky, chipped-looking grains. Polished granite should be glass-smooth with flat-looking crystals under a clear coat.
- major: sphere surface reflectivity (front view highlight): There is only a weak, broad specular highlight and no crisp reflections, so the finish reads as honed or matte stone rather than polished.
- minor: top pole of sphere (three-quarter view): The texture pinches and streaks radially where it converges at the pole, a visible UV mapping artifact.
- minor: grain pattern (sphere vs. ground plane): Large angular flakes with blurry, smeared edges make it look partly like terrazzo or aggregate. The grain also appears noticeably larger on the sphere than on the plane.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Asset fails to represent polished granite due to matte roughness and prominent UV mirroring seams.
- major: material surface: texture lacks the smoothness and high specularity of polished granite, appearing rough and pitted
- major: sphere center (front): visible vertical UV seam and texture mirroring down the center
- minor: sphere top/poles: polar texture stretching and pinching

**OpenAI** (gpt-4.1): fix first, 6/10. The material does resemble polished granite, but the visible seam on the sphere is a major issue for any close-up or spherical application. The texture also tiles in a noticeable way, which could be improved for realism. Please fix the seam and consider improving the texture's tiling to enhance quality.
- major: sphere (front view): Visible seam where the texture does not align, breaking the illusion of a continuous surface.
- minor: sphere (general): Texture tiling is obvious and repetitive, reducing realism.
