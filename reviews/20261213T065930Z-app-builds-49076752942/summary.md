# Release review: Claude, Gemini and OpenAI

2026-12-13T07:00:03.314Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Construction Warning Sign | ready, 7/10 | fix first, 4/10 | ready, 8/10 | **needs correction** |

### Construction Warning Sign (`job-20261213T062912Z-d4dba7`)

File sha256: 16d72eb486c2e1d6f5e173356f84749df53dd66e6ae7f820c5c1126681fb9763

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): ready, 7/10. The sign reads clearly as a blank diamond construction warning sign on a single post. Its proportions are plausible, the panel is firmly attached by two brackets, and nothing is floating or broken. The panel edges carry noisy, speckled and partly smeared texture, and the base plate has stray flecks, so a texture cleanup of the rim would improve it for close trackside views. Re-rendering with correct labels and a true rear view would also allow the back face to be checked.
- minor: [1. RENDER 1: three quarter] Panel rim / edge thickness (upper right and lower right edges): The edge band has scan-texture noise: scattered black and white speckles and blotches break up the yellow rim, most visibly along the right-hand edges and near the lower corner where it meets the post. (evidence: none)
- minor: [2. RENDER 2 (labelled front, actually a side profile) and 4. RENDER 4 (labelled ] Panel edge, lower half: The edge texture turns from bright yellow to a dull olive about halfway down, with horizontal smeared streaks and dark flecks. This looks like stretched or poorly projected texture on the panel thickness. (evidence: none)
- minor: [1. RENDER 1: three quarter] Base plate: Small yellow and dark speckles are baked into the white base plate. (evidence: none)
- minor: [2. RENDER 2, 3. RENDER 3, 4. RENDER 4] Render set labelling: The labels do not match the images: picture 2 'front' is a side profile, picture 3 'side left' is the front, and picture 4 'rear' is a side profile. No straight-on view of the back of the panel was rendered, so the back face itself was not inspected. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model has an excessively thick panel that incorrectly fuses into the support post, alongside noisy texture wear along the sign perimeter.
- major: [side left] sign panel and post: excessive panel thickness and non-physical geometry merger (evidence: the diamond board is unrealistically thick, and the bottom corner fuses directly into the front of the post despite mounting brackets also appearing behind it)
- minor: [three quarter] sign edge: noisy edge texture artifacts (evidence: rough, noisy dark speckling and edge bleeding along the yellow bevel)
- minor: [front] base: poorly defined base plate (evidence: the mounting base appears melted and rounded rather than crisp hardware)

**OpenAI** (gpt-4.1): ready, 8/10. The model clearly reads as a construction warning sign and is suitable for game use. There are some minor surface and edge artifacts, and the panel is a bit thick, but these do not impact its function or recognizability. No major issues are visible; the asset is ready for release.
- minor: [RENDER 1: three quarter, as painted] sign panel edges: Surface shows some unevenness and minor texture artifacts along the edges, giving a slightly rough appearance. (evidence: RENDER 1: three quarter, as painted)
- minor: [RENDER 3: side left, as painted] sign panel thickness: Panel appears slightly thicker than typical real-world signs, but this is minor and may be intentional for stylization or durability in-game. (evidence: RENDER 3: side left, as painted)
