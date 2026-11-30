# Release review: Claude, Gemini and OpenAI

2026-11-30T19:37:38.480Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Loading Dock Bay | fix first, 4/10 | fix first, 4/10 | fix first, 6/10 | fix first (0 of 3 ready) |
| Rusted Iron | fix first, 4/10 | fix first, 4/10 | fix first, 5/10 | fix first (0 of 3 ready) |
| Frosted Glass | fix first, 3/10 | fix first, 4/10 | ready, 9/10 | fix first (1 of 3 ready) |

### Loading Dock Bay (`job-20261130T182304Z-40eb07`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The overall layout reads as a loading dock with a seal, roll-up door, leveler and concrete bases. The garbled glyph texture on the side, the stray sliver of geometry under the base and the heavy speckle noise across the materials need fixing before this goes in the library. The concrete edge, the leveler lip and the bumper placement would also benefit from being made more convincing.
- major: Left side face of the seal/door housing: The side carries a garbled, blue-white pattern of pseudo-text glyphs instead of fabric or steel. It is very prominent in the three-quarter and side views.
- major: Ground below the model, front-left: A long, thin stray sliver or plane sticks out diagonally beneath the base. It shows in the three-quarter and side views and is not part of the dock.
- minor: Bottom corners of the concrete blocks: Small loose specks of geometry float off the lower corners in the front and rear views.
- major: Black dock seal pads and concrete blocks: The surfaces are covered in white and yellow speckle noise, which reads as texture artifacts rather than photorealistic rubber or concrete.
- minor: Leveler plate edges and top surface: Dark splotches and broken edges along the leveler perimeter make it look torn or noisy.
- minor: Concrete dock edge: The concrete is only two separate pedestal blocks rather than a continuous dock edge with the leveler set into it, so the dock does not read as a solid platform.
- minor: Dock leveler lip and hydraulic parts: No clear hinged lip is visible at the front of the leveler. The underside framing is crude and partly open.
- minor: Dock bumpers: The black bumpers sit as flat slabs on top of the concrete instead of being mounted on the dock face where a trailer would contact them.
- minor: Yellow safety striping: The striping is only thin lines on the concrete tops and is barely visible from the front.

**Gemini** (gemini-3.8-flash): fix first, 4/10. Model has significant texture mapping issues on side surfaces and requires texture replacement before library inclusion.
- major: outer left side: Severe texture corruption with garbled script pattern instead of industrial materials
- minor: base: Stray polygon edge artifact floating beneath the structure
- minor: rear frame: Flat, untextured planar backing lacking architectural depth

**OpenAI** (gpt-4.1): fix first, 6/10. The model's shapes and proportions are correct for a loading dock bay, but the materials and textures do not achieve the intended photorealistic warehouse look. The dock seal and floor textures are especially weak, and the overall asset appears flat and artificial. Improve all material maps and add realistic surface detail to reach the required quality for in-game use.
- major: dock leveler plate and surrounding floor: Surface appears unnaturally flat and has visible speckling/noise, lacking realistic metal or concrete texture.
- minor: dock bumpers: Material is too smooth and uniform, not reading as rubber; lacks wear or realistic surface detail.
- major: dock seal (fabric surround): Texture on the left side is low resolution and repetitive, not convincingly fabric or weathered.
- minor: yellow safety striping: Stripes are faint and lack crispness; appear faded and not like painted safety lines.
- major: overall materials: All surfaces (concrete, metal, rubber, fabric) lack realistic roughness, reflectivity, and detail; model looks more like a CAD render than a photorealistic asset.

### Rusted Iron (`job-20261130T183234Z-4911ba`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The material roughly suggests rusty metal, but it shows a clear texture seam down the sphere and pinching at the pole. The clean grey base looks more like painted plastic with rust stickers than corroded iron. Fix the seams and pole distortion and add wear and variation to the base metal before it goes into the library.
- major: sphere, front view vertical centre line: A hard UV seam runs top to bottom. The rust patches are cut off and mismatched across it, so the texture does not tile or wrap seamlessly.
- major: sphere top pole (three-quarter and front views): The texture pinches and smears into radial streaks at the pole, which is visible spherical-projection distortion.
- major: base metal areas on sphere and plane: The grey iron between the patches is a flat, uniform, almost plastic grey. It has no pitting, staining, roughness variation or oxidation gradient, so it does not read as aged iron.
- minor: rust patch edges: The patches look like separate polygonal decals laid on top of the metal. Their hard cut edges and dark faux-thickness rims do not blend into the surrounding metal.
- minor: plane: The same rust shapes repeat in an obvious tiling pattern across the plane.
- minor: sphere lower area (side and front views): Soft, blurry orange smudges around the patch borders look like low-resolution bleeding rather than rust runoff.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The material shows severe mapping seams, polar distortion, and an unconvincing distribution of rust flakes over a featureless base.
- major: material mapping: prominent vertical UV seam and severe polar pinching on the sphere
- major: surface layers: unnatural sharp plate boundaries with blurry depth transitions over a plain grey base

**OpenAI** (gpt-4.1): fix first, 5/10. The material has a strong seam and the rust pattern is too repetitive and artificial for a realistic rusted iron look. Improve the texture mapping to eliminate the seam and vary the rust shapes and distribution for a more natural appearance. Consider blending the rust edges better into the iron base for added realism.
- major: sphere (front view): There is a very visible vertical seam where the texture does not align, breaking the illusion of a continuous surface.
- major: material overall: Rust patches are too uniform in shape and spacing, making the material look artificial and repetitive rather than natural.
- minor: material overall: Rust appears to float above the surface rather than blend naturally with the iron base, lacking convincing depth or edge blending.

### Frosted Glass (`job-20261130T183324Z-ed7e9a`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. This material does not read as frosted glass. It is an opaque, cracked mosaic-like surface with no translucency or soft diffusion. Visible UV seams, including a bright yellow seam artifact, and pole pinching on the sphere also need fixing before it goes into the library.
- major: Overall material: Shows no translucency, light diffusion or milky softness; the surface is opaque and reads as tiled or crazed ceramic, not frosted glass.
- major: Surface pattern: A strong cellular crack network dominates the surface, where frosted glass should have a fine, even grain; the material does not match the requested subject.
- major: Sphere, front view centre: A vertical UV seam runs down the middle, with cells cut off and misaligned across it.
- major: Sphere, side-left and rear views: Bright yellow-orange line artifacts appear along a seam, at the centre-right in the side view and the upper-left of centre in the rear view.
- minor: Sphere top pole: Cells pinch and converge toward the pole, which is visible in the three-quarter view.
- minor: Cell edges on sphere and plane: Cell borders look dotted, noisy and aliased instead of clean.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The material fails to convey frosted glass, appearing instead as cracked voronoi tiles with a visible UV seam.
- major: surface material: Resembles a cracked or mosaic cell pattern rather than uniform frosted glass
- minor: sphere surface: Noticeable vertical texture seam across the surface

**OpenAI** (gpt-4.1): ready, 9/10. The frosted glass effect is visually convincing, with a consistent pattern and appropriate surface qualities. The material appears evenly applied across both the sphere and the ground plane, with no visible seams, stretching, or texture misalignment. There are no obvious defects or missing elements. This asset is ready for release.

