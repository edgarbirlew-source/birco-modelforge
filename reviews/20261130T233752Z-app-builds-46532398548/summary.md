# Release review: Claude, Gemini and OpenAI

2026-11-30T23:39:08.135Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| White Painted Wood Lap Siding | fix first, 2/10 | no answer (HTTP 402 402: Your prepayment credits are depleted. Please go to AI Studio at https://ai.studio/projects to manage your project and billing. Learn more at https://ai.google.dev/gemini-api/docs/billing#prepay. ) | fix first, 3/10 | incomplete (0 ready so far) |
| White Ceramic Floor Tile | fix first, 4/10 | no answer (HTTP 402 402: Your prepayment credits are depleted. Please go to AI Studio at https://ai.studio/projects to manage your project and billing. Learn more at https://ai.google.dev/gemini-api/docs/billing#prepay. ) | fix first, 5/10 | incomplete (0 ready so far) |

### White Painted Wood Lap Siding (`job-20261130T230033Z-c1f349`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 2/10. This material does not match the brief. It shows a grey, noisy vertical wood grain rather than white painted horizontal lap boards. The colour, plank structure and texture scale all need to be redone, and the preview shows aliasing and pinching at the sphere poles.
- major: Overall material colour (sphere and ground plane): The surface is mid-to-dark grey with dark streaks, not white paint. The base colour is wrong for the stated subject.
- major: Siding structure (sphere and ground plane): There are no horizontal overlapping lap boards, shadow lines at board edges, or repeated plank courses. The pattern is only dense, thin wood-grain striations, so the defining feature of lap siding is missing.
- major: Texture scale (sphere, all views): The grain lines are extremely fine and high-frequency, which produces shimmering, moiré-like noise, especially near the silhouette edges in the front, side and rear views.
- minor: Sphere top and bottom poles (three-quarter and side-left views): The texture pinches and turns into speckled noise at the poles, giving visible mapping artifacts.
- minor: Ground plane (three-quarter view): The plane shows the same noisy grey streaking. It reads as raw grain or brushed metal rather than painted boards, and it has strong aliasing.
- major: Paint finish: There is no sign of a painted coating, such as an opaque even colour, softened grain, or slight sheen. The surface reads as bare, weathered, greyed wood.

**Gemini**: no answer (HTTP 402 402: Your prepayment credits are depleted. Please go to AI Studio at https://ai.studio/projects to manage your project and billing. Learn more at https://ai.google.dev/gemini-api/docs/billing#prepay. )

**OpenAI** (gpt-4.1): fix first, 3/10. This asset does not visually represent white painted wood lap siding. The texture and color are incorrect, and the geometry used for preview is misleading. Please revise the texture to show horizontal overlapping boards, ensure the color is white, and use a flat wall-like surface for preview renders.
- major: sphere and plane: The texture appears as uniform vertical lines, lacking the characteristic overlapping horizontal boards of lap siding.
- major: material/texture: The color is grayish rather than white, and the surface does not have the painted wood look; it appears metallic or plastic.
- major: geometry: The use of a sphere as a demonstration object is not appropriate for siding, which is typically flat and rectangular.

### White Ceramic Floor Tile (`job-20261130T230046Z-f8dfd4`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. This material does not yet read as white ceramic floor tile: it is grey, the joints are random rectangles instead of a regular grid, and there is a visible texture seam down the sphere. Rework it as a clean, evenly spaced tile grid with white glossy glaze and sharp grout lines, and make the texture tile seamlessly before adding it to the library.
- major: Overall tile layout (sphere and ground plane): The joints form random, overlapping rectangles and stray L-shaped fragments instead of a regular grid of uniform tiles. It does not read as a ceramic floor tile layout.
- major: Base colour / material: The surface renders mid-grey with soft, broad highlights rather than bright white glazed ceramic. There is no crisp glaze reflection, so it looks more like matte concrete or clay.
- major: Texture seam, sphere centre (side left view): A visible vertical seam runs top to bottom through the middle of the sphere. Groove lines break and misalign across it, so the texture does not tile seamlessly.
- minor: Texture poles, top of sphere (three quarter and rear views): The pattern pinches and converges toward the pole into compressed, distorted slivers. This shows the mapping does not hold up on curved surfaces.
- minor: Grout/joint lines (all views): The joint edges are noisy and jagged with dark speckled fringes rather than clean, even grout lines. Some grooves end abruptly mid-tile.
- minor: Ground plane, foreground edge (three quarter view): The plane texture shows mismatched partial tiles and broken joint segments, which confirms the pattern is not a consistent repeat.

**Gemini**: no answer (HTTP 402 402: Your prepayment credits are depleted. Please go to AI Studio at https://ai.studio/projects to manage your project and billing. Learn more at https://ai.google.dev/gemini-api/docs/billing#prepay. )

**OpenAI** (gpt-4.1): fix first, 5/10. The model does not convincingly represent white ceramic floor tile due to the lack of gloss and the deep, dark grout lines. The tile pattern is also irregular, which is atypical for this material. Improve the material to add gloss and adjust the pattern and grout for a more realistic ceramic look.
- major: tiles (all views): Surface is matte and lacks the characteristic gloss and reflectivity of ceramic; appears dull and untextured.
- major: tile edges (all views): Tile gaps are overly deep and dark, making the pattern look more like carved stone or stylized concrete than ceramic tile.
- minor: tile pattern (all views): Tile layout is irregular and non-uniform, which is unusual for typical floor tiles that are usually laid in a regular grid or offset pattern.
