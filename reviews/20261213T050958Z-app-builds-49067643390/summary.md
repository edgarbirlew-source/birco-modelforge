# Release review: Claude, Gemini and OpenAI

2026-12-13T05:10:35.254Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Safety Warning Sign | fix first, 7/10 | fix first, 5/10 | fix first, 6/10 | **needs correction** |

### Safety Warning Sign (`job-20261213T044009Z-f58baf`)

File sha256: f4d244a4739a4b0616d8357810e200b4bf4f260eefe0a10518c657090c2db6b8

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; Anthropic: missing reference: A true rear render of the sign panel. The pictures labelled front, side left and rear show the face and the two thin edges, so the back face of the panel and the post joint from behind were never show; OpenAI: missing reference: Source photos of the real sign or a reference image of the intended real-world object)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 7/10. The sign reads clearly as a blank rectangular warning panel on a single post. The visible shape is clean apart from dark speckle noise on the panel edges and post. No rear view was provided, so the back of the panel and the post joint could not be checked, and a proper rear render is needed to complete the review.
- minor: [1 (three quarter), 3 (front), 2 and 4 (edges)] Panel rim and edges: Scattered dark black specks and pits along the top edge, right edge and side faces of the panel, which look like scan or texture noise rather than intended wear. (evidence: none)
- minor: [1 (three quarter), 3 (front)] Post surface and base: Small light and dark specks run along the post. The bottom of the post shows a slight bulge and uneven shading near the base. (evidence: none)
- minor: [2, 3, 4 (labelled front, side left, rear)] Render set: The attached views do not match their labels. Picture 2 is an edge-on view, picture 3 is the face, and picture 4 is the opposite edge, so no rear view of the panel was supplied. (evidence: none)
- minor: [3 (front)] Panel proportions: The panel reads slightly narrower and taller than the requested roughly 0.6 × 0.75 m ratio. It is still plausible as a warning sign. (evidence: none)
- missing reference: A true rear render of the sign panel. The pictures labelled front, side left and rear show the face and the two thin edges, so the back face of the panel and the post joint from behind were never show

**Gemini** (gemini-3.8-flash): fix first, 5/10. The model has an excessively thick sign slab and structural inconsistencies between the face bolts and the post mount.
- major: [RENDER 1, 3] sign panel: Unrealistic panel thickness and mounting placement. (evidence: Panel resembles a thick slab; bolts appear on the face despite the post connecting only at the bottom rim.)
- minor: [RENDER 1, 3] post base: Uneven surface pinching. (evidence: Distortion and uneven diameter near the base of the post.)

**OpenAI** (gpt-4.1): fix first, 6/10. The model has the correct overall shape and proportions for a roadside safety warning sign, but there are visible surface artifacts and an unusually thick panel, which detract from its quality. The post-to-panel connection also lacks detail. Please provide reference photos and address these issues for a more accurate and clean asset.
- major: [RENDER 1: three quarter, as painted] panel surface and edges: Numerous small black specks and surface artifacts are visible, giving the sign an unclean or damaged appearance, which may not be intentional or suitable for a standard prop. (evidence: none)
- major: [RENDER 3: side left, as painted] panel thickness and post junction: The panel appears unusually thick for a typical roadside sign, and the junction between the post and the panel is visually abrupt, lacking any mounting detail or transition. (evidence: none)
- missing reference: Source photos of the real sign or a reference image of the intended real-world object
