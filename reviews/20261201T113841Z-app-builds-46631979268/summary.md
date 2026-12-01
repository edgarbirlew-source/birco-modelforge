# Release review: Claude, Gemini and OpenAI

2026-12-01T11:39:24.606Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Multideck Dairy Case | fix first, 3/10 | fix first, 3/10 | fix first, 5/10 | fix first (0 of 3 ready) |

### Multideck Dairy Case (`job-20261201T110025Z-1bcb09`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. The basic form is right: a white open-front case on a black base with five shelves and a base deck. However, the end panels and shelves are covered in severe speckle or z-fighting noise, and the case looks far shorter than the specified 3.7 m length. Fix the overlapping surfaces and materials, correct the length, and add visible LED strips before it goes into the library.
- major: Both end/side panels (tall narrow views): The entire side surfaces are covered in dense black and white speckle noise. This looks like z-fighting between overlapping panels or a broken glass/end-panel material. The interior shows through in a muddy, semi-transparent way.
- major: Shelf tops (three-quarter view, upper two shelves especially): Black blotchy patches across the shelf surfaces suggest z-fighting or coincident faces between the shelf and a duplicate plane.
- minor: Shelf front edges and right-hand shelf ends (front view): The edges are noisy and speckled, and the right ends look jagged and uneven where they meet the side wall.
- minor: Back wall and well interior (three-quarter view): Large dark smeared reflection blobs on the back panel and deck read as broken environment reflections rather than painted steel.
- major: Overall proportions (front view): Length is only about 1.1 times the height, where it should be roughly 1.75 times (3.7 m vs 2.1 m). The case reads as a short single unit rather than a long multideck run.
- minor: Upper left interior (front view): Unexplained round circular shapes near the top-left corner look like stray or misplaced geometry.
- minor: Canopy and shelf undersides: The requested LED light strips are not clearly visible. No emissive strips can be seen under the canopy or shelves.
- minor: Side panel outer face (three-quarter view): The right end panel shows scattered black pixel noise and faint recessed rectangles, which is inconsistent with clean painted steel.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The asset suffers from severe rendering noise/texture corruption on the sides and harsh artifacting and unrealistic mirror materials on the interior shelves. Proportions also do not match the specified length-to-height ratio.
- major: render / textures: Catastrophic noise and firefly artifacts covering the side panels in side views, indicating unconverged rendering or a corrupted texture map.
- major: shelves / interior: Severe black speckling, z-fighting artifacts, and distorted chrome-like mirror reflections instead of standard white painted/powder-coated metal.
- minor: overall dimensions: The overall aspect ratio is nearly 1:1 in front elevation, falling well short of the requested 3.7 m length by 2.1 m height (which should be visibly wide, roughly 1.76:1).
- minor: side panel base: Unintended irregular geometry protrusion visible at the lower corner seam above the kick plate.

**OpenAI** (gpt-4.1): fix first, 5/10. The overall shape and proportions are correct for a grocery store dairy case, but the materials and textures are not photorealistic and are marred by heavy noise and speckling. The glass should be much clearer, and the shelves need realistic materials and visible LED strips. Address these issues for a professional, photorealistic asset.
- major: shelves (all): Texture and material are noisy and speckled, lacking the clean, smooth, reflective look of real glass or painted steel. The shelves also appear to have inconsistent transparency and roughness, which breaks realism.
- major: side panels: Heavy noise and speckling on the glass and painted surfaces, which looks like a rendering or texture issue rather than intentional material detail.
- major: front and rear glass: The glass is overly opaque and noisy, not reading as clear glass. This reduces realism and makes it hard to see the interior.
- major: lighting: No visible LED light strips on the shelves, which are a key feature for photorealism and the intended use.
- major: overall materials: Painted white steel and black base lack realistic surface detail, with the white steel especially looking flat and noisy rather than smooth and reflective.
