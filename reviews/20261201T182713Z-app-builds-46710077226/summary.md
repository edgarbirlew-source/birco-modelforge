# Release review: Claude, Gemini and OpenAI

2026-12-01T18:27:52.378Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Laboratory Fume Hood | fix first, 4/10 | fix first, 3/10 | fix first, 4/10 | fix first (0 of 3 ready) |

### Laboratory Fume Hood (`job-20261201T180359Z-b8fea8`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 4/10. The overall layout and proportions of a fume hood with base cabinets are right, and the drawers, doors and service knobs read well. However, the glass sash and side glazing are missing, a stray green bottle texture is baked onto the hood's side panels, and heavy speckle noise covers most surfaces. These issues need fixing before this can go in the library as a photorealistic asset.
- major: Sash window (front opening): No glass sash is visible. The front opening is fully open, with only a thin black rod/frame bar across it at mid-height and a black slab near the bottom. The requested glass sash is effectively missing.
- major: Side panels of the work chamber (both sides): The side window openings are empty holes with no glass. The background shows straight through them.
- major: Hood top box, black end panels (both sides): A blurry green bottle image is baked into the black side panels, which is a stray texture artifact.
- major: All surfaces, most visible on side and rear views: Dense white speckle noise covers the black and grey panels, and black speckle noise covers the white uprights. This looks like scan or bake noise rather than enameled steel.
- minor: Work surface / worktop: The black epoxy top has large white splotch patterns that read as terrazzo rather than smooth black epoxy resin. The interior rear shelf is similarly speckled.
- minor: Base cabinet body and plinth: The cabinet sides and bottom are lumpy and bulging rather than crisp sheet-steel planes. The lower edge warps and rounds, especially at the front-right corner and rear plinth.
- minor: Hood box edges and uprights: Edges are soft and wobbly with uneven bevels, and there are dark smudges on the left upright and the inner frame.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The model has significant geometric distortion, melted details, noisy textures, and an erroneous texture artifact on the upper sides. It falls far short of photorealistic hard-surface standards and requires comprehensive remodeling.
- major: overall geometry: Wavy, softened, and warped surfaces with distorted edges throughout, resembling an uncleaned 3D scan or generative mesh rather than precision laboratory equipment.
- major: upper enclosure (both sides): A bizarre green bottle graphic/texture artifact is baked directly into the side panels of the top black housing.
- major: sash / glass window: Lacks transparent glass; sash frame and internal horizontal rail are melted, distorted, and lack proper mechanical tracks.
- major: countertop & materials: Worksurface has lumpy, warped edges and pervasive white speckle/noise artifacts across the dark epoxy resin material.
- minor: base cabinet: Handles, door seams, hinges, and bottom kickplate are uneven, melted, and asymmetric.

**OpenAI** (gpt-4.1): fix first, 4/10. The model has the correct overall shape and reads as a fume hood, but the textures are noisy, the materials are not photorealistic, and there is a major issue with a green patch on the side. The worktop and frame need cleaner, higher-resolution materials, and the details should be sharper. Please address the texture and material issues before resubmitting.
- major: all surfaces: Heavy speckling/noise on all materials, especially visible on the black and white surfaces, making it look dirty or low-resolution rather than clean and photorealistic.
- major: side panel (top section): There is a green blurry patch that looks like a misplaced or corrupted texture, not a real label or component.
- major: work surface and frame: Texture stretching and inconsistent coloration, especially on the black epoxy worktop and the vertical frame supports, breaking the illusion of real materials.
- minor: cabinet handles and edges: Handles and panel details are very soft and lack sharpness, making the model look blobby and toy-like rather than crisp and industrial.
- minor: overall geometry: Some edges and corners are overly rounded, especially on the base, which is not typical for real fume hoods and reduces realism.
