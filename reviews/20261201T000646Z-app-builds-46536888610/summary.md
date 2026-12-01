# Release review: Claude, Gemini and OpenAI

2026-12-01T00:07:25.767Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Textile Mill | fix first, 5/10 | no answer (HTTP 402 402: Your prepayment credits are depleted. Please go to AI Studio at https://ai.studio/projects to manage your project and billing. Learn more at https://ai.google.dev/gemini-api/docs/billing#prepay. ) | fix first, 5/10 | incomplete (0 ready so far) |

### Textile Mill (`job-20261130T232729Z-790f76`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 5/10. The overall massing and the long-side facade are convincing for an 1850s mill: four storeys of arched windows, string courses, the stair tower with cupola, and the chimney. However, the end walls, chimney and cupola carry heavy speckle noise and blurry texture, and a stray slab artifact sits on the roof by the tower. Clean up the textures, remove the artifact, and add proper brick and slate detail before this goes into the library.
- major: Gable end walls, chimney and cupola (front and rear views): The texture is covered in dense white and dark speckle noise and looks smeared and low-resolution. Window bars and brick read as mush.
- major: Roof behind the stair tower (three-quarter view): A flat, slab-like panel with a mottled blue and white texture sticks up from the roof. It reads as a projection artifact, not a real chimney stack or parapet.
- minor: Rear gable, left edge (rear view): A thin pipe or post rises beside the gable and looks loosely attached and unfinished.
- minor: Smokestack: The shaft is a smooth brown gradient with no visible brick coursing, so it reads more as plaster or metal than brick.
- minor: Roof: The roof is a flat grey with no visible slate courses, which falls short of the slate texture in the brief.
- minor: Several middle-floor windows on the long facade: Patches of blown-out white are baked into the glass, so these panes look washed out and don't match the other windows.

**Gemini**: no answer (HTTP 402 402: Your prepayment credits are depleted. Please go to AI Studio at https://ai.studio/projects to manage your project and billing. Learn more at https://ai.google.dev/gemini-api/docs/billing#prepay. )

**OpenAI** (gpt-4.1): fix first, 5/10. The overall shape and composition are correct for an 1850s textile mill, but the textures are very noisy and artifacted, especially on the smokestack and cupola. Window detail is too blurry for close-up or medium-range use. Clean up the textures, sharpen window details, and fix visible seams for a more professional result.
- major: all surfaces: Texture is extremely noisy and speckled, with visible artifacts and inconsistent coloration, especially on the smokestack and cupola. This gives the model a grainy, low-quality appearance.
- major: windows: Window textures are blurry and lack definition, making it hard to distinguish individual panes and reducing realism.
- major: rear wall (behind tower): Texture stretching and visible seams are present, especially on the rear wall behind the stair tower, breaking immersion.
- minor: general geometry: Edges and corners are slightly lumpy and imprecise, particularly on the cupola and smokestack, which detracts from the intended crisp industrial look.
