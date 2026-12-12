# Release review: Claude, Gemini and OpenAI

2026-12-12T15:36:21.647Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Desktop Workstation | fix first, 5/10 | fix first, 4/10 | fix first, 5/10 | **needs correction** |

### Desktop Workstation (`job-20261212T141509Z-0a213c`)

File sha256: a3a6c60a7b55b5b87b6b6a0a6a623c2747d73b6fcc76c4419313fc5e0c3ac484

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; OpenAI: missing reference: Source photos of the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The overall shapes and arrangement of the monitor, stand, keyboard and tower are convincing and suit the brief. However, the keyboard, monitor stand foot and cable carry heavy speckled texture noise that looks broken up close, and the tower edges show white fringing. Clean up these textures, and ideally give the keyboard real key definition, before release.
- major: [1. RENDER 1: three quarter] keyboard: The keyboard surface is a noisy black-and-white speckled smear. Individual keys are not readable, and white stippling bleeds over the frame edge. (evidence: none)
- major: [1. RENDER 1: three quarter] monitor stand base: Scattered white speckle artefacts cover the dark stand foot and the area between the stand and the keyboard. This looks like texture bleed or stray geometry fragments. (evidence: none)
- major: [4. RENDER 4: rear] monitor cable and stand foot: The cable has a blotchy black-and-white mottled texture instead of a clean material. The stand foot edge also shows white speckle fringing. (evidence: none)
- minor: [2. RENDER 2: front] tower case silhouette edges: White pixel fringing and speckles run along the tower's outer edges and corners, which suggests texture seam bleed. (evidence: none)
- minor: [2. RENDER 2: front / 3. RENDER 3: side left] render labelling: The picture labelled front actually shows a side view of the tower, and the picture labelled side left shows the front. The view labels do not match the images. (evidence: none)
- minor: [3. RENDER 3: side left] tower front panel ports: The lower front I/O area is smeared and noisy, without crisp port detail. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. Model exhibits noticeable generative scan artifacts, especially on the melted keyboard and poorly defined chassis ports.
- major: [RENDER 1] keyboard: severe mesh distortion and lack of discrete key geometry (evidence: melted, uneven surface topology across the keyboard body)
- minor: [RENDER 3] cable and stand: crude connection and irregular geometry (evidence: rough, distorted cable segment bridging the monitor base)
- minor: [RENDER 1] tower front panel: blurry and collapsed surface detailing (evidence: indistinct port and bay shapes on the front bezel)

**OpenAI** (gpt-4.1): fix first, 5/10. The model is clearly meant to be a desktop workstation, but several major issues reduce its suitability for the library. The keyboard and monitor stand are lumpy and lack definition, and the tower case is missing key details. Please provide source photos and improve the clarity and realism of the components.
- major: [RENDER 1: three quarter, as painted] keyboard: Keyboard is poorly defined, with lumpy, indistinct keys and an overall melted appearance. (evidence: none)
- minor: [RENDER 1: three quarter, as painted] monitor: Monitor screen and bezel are overly smooth and lack detail such as buttons, ports, or branding; the screen appears flat and textureless. (evidence: none)
- major: [RENDER 2: front, as painted] tower case: Front panel details are blurry and indistinct, with unclear drive bays and ports; lacks realism for a machine asset. (evidence: none)
- major: [RENDER 3: side left, as painted] monitor stand: Monitor stand appears overly thick and lacks clear separation from the keyboard, making the base look merged or melted. (evidence: none)
- major: [RENDER 4: rear, as painted] rear of tower case: Rear panel is missing expected details such as ports, power supply, and ventilation grilles; surface is overly plain. (evidence: none)
- missing reference: Source photos of the real subject
