# Release review: Claude, Gemini and OpenAI

2026-12-12T04:25:57.326Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Wheeled Inspection Robot | fix first, 5/10 | fix first, 4/10 | ready, 8/10 | **needs correction** (technical gate failed; visual review still ran) |

### Wheeled Inspection Robot (`job-20261212T040029Z-3555cd`)

File sha256: 82c733049f3c3af06f90cef617e5186758f36b4bdf23ef3ab8ff3ea2e0828038

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The robot reads well overall: a clean boxy body, solid wheels and a nice sensor head. However, the mast makes it roughly twice as tall relative to its length as the brief asks. The two claw arms and the deck around them are lumpy and speckled with hole-like artifacts. Shorten the mast and clean or remodel the arms and deck before this goes into the library.
- major: [3. RENDER 3: side left] Overall proportions / sensor mast: The mast puts total height at roughly 1.8 times the body length. The brief's 0.8 m long by 0.7 m tall implies height slightly less than length, so the mast is about twice as tall as specified relative to the body. (evidence: none)
- major: [1. RENDER 1: three quarter] Two claw arms on top deck: Arm geometry is lumpy and melted-looking, with blobby joints and undefined claw shapes. Black specks, likely small holes or broken texture, are scattered over the arm surfaces. (evidence: none)
- major: [1. RENDER 1: three quarter] Top deck around the arm bases: Scattered black and white speckle artifacts and small apparent holes on the deck surface near and in front of the arms. (evidence: none)
- minor: [1. RENDER 1: three quarter] Top deck surface: Faint wavy ridges and streaks on what should be a flat painted metal panel. (evidence: none)
- minor: [2. RENDER 2: front] Sensor head: Small dark speckles and slightly soft, uneven edges on the camera housings. (evidence: none)
- minor: [4. RENDER 4: rear] Underbody around wheel mounts: Thin, ragged-looking brackets and speckled dark edges under the body near the wheels. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. The asset displays significant mesh distortion and noise, particularly on the top-mounted mechanical arms and sensor head.
- major: [RENDER 1] manipulator arms: Melted and distorted geometry (evidence: Lumpy, poorly defined surfaces on both arms)
- minor: [RENDER 1] sensor mast head: Asymmetrical and blobby details (evidence: Irregular sensor openings and wavy contours)
- minor: [RENDER 1] chassis top deck: Mesh surface noise (evidence: Pitted artifacts across the top plate)

**OpenAI** (gpt-4.1): ready, 8/10. This model clearly represents a wheeled inspection robot and fits the intended description. The overall shape, proportions, and major components are correct. Some minor issues with the arm detail and surface finish are present, but nothing major is visibly broken or out of place.
- minor: [RENDER 1: three quarter, as painted] robot arms/grippers: The arms/grippers on top of the body appear somewhat lumpy and lack mechanical detail, making them look less functional and more organic than expected for a robot. (evidence: RENDER 1: three quarter, as painted)
- minor: [RENDER 1: three quarter, as painted] body surface: There are visible texture artifacts or surface imperfections on the top of the body, which detract from the clean, painted metal look expected for a machine. (evidence: RENDER 1: three quarter, as painted)
