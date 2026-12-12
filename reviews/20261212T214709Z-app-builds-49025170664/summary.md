# Release review: Claude, Gemini and OpenAI

2026-12-12T21:47:40.633Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Hanging Storefront Sign | fix first, 5/10 | ready, 6/10 | fix first, 6/10 | **needs correction** |

### Hanging Storefront Sign (`job-20261212T205646Z-e7fc53`)

File sha256: acbb4e37d3e63cf4ca199fe2d1e2a6aba7fbdcd5b1c811466ee26fe420b2faf2

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; Anthropic: missing reference: A true rear view of the board and bracket. The picture labelled RENDER 4 'rear' is actually an edge-on side view, so the back face of the sign was never shown.; Owner photos or a dimensioned reference of the intended sign. None were supplied, so shape can only be judged against the written brief.; OpenAI: missing reference: No source photos of the real subject were provided.)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The sign is well built: the bracket, scrolls, chains and board are all connected, and nothing floats. However, the board is much too tall for the requested 1.2 m × 0.4 m proportions and should be reshaped to roughly 3:1. Please also supply a real rear view and correctly labelled renders, and consider cleaning the speckled bracket texture.
- major: [3 (labelled RENDER 3 side left, actually the front view)] sign board proportions: The board measures about 1.6:1 width to height. The brief asks for about 3:1 (1.2 m wide, 0.4 m tall), so the board is roughly twice as tall as specified. (evidence: none)
- minor: [2 and 4 (labelled RENDER 2 front and RENDER 4 rear)] render set / labels: The renders do not match their labels. RENDER 2 'front' and RENDER 4 'rear' are both thin edge-on side views, and RENDER 3 'side left' is the front view. No view shows the back face of the board. (evidence: none)
- minor: [1 (RENDER 1 three quarter) and 3] bracket and wall plate texture: The black paint is covered in dense white speckle noise that reads as texture artefacting rather than deliberate wear. The scroll ends are washed almost fully white. (evidence: none)
- minor: [1 (RENDER 1 three quarter)] board top edge and right edge: Scattered black specks along the board's top and right edges dirty the blank painted face. (evidence: none)
- missing reference: A true rear view of the board and bracket. The picture labelled RENDER 4 'rear' is actually an edge-on side view, so the back face of the sign was never shown.; Owner photos or a dimensioned reference of the intended sign. None were supplied, so shape can only be judged against the written brief.

**Gemini** (gemini-3.8-flash): ready, 6/10. Asset matches specifications with functional bracket geometry and proper proportions. Surface irregularity along the upper board edge is minor.
- minor: [RENDER 3] Sign board: Slight surface warping along the top edge. (evidence: Visible dipping contour along the upper margin of the board.)

**OpenAI** (gpt-4.1): fix first, 6/10. The model captures the general look of a hanging storefront sign, but the top edge of the board is visibly uneven, which is a major issue for this type of object. The board surface also has some minor lumpiness. Please correct the board's top edge to be straight and ensure the surface is smooth for a more realistic and professional appearance. Source photos would help confirm details.
- major: [RENDER 1: three quarter, as painted] sign board (top edge): The top edge of the sign board appears slightly wavy and uneven, which is not typical for a painted wooden or metal sign of this type; it should be straight and flat. (evidence: none)
- minor: [RENDER 2: front, as painted] sign board (surface): The surface of the sign board shows some minor lumpiness and irregularities, which detract from the clean, flat appearance expected of a storefront sign. (evidence: none)
- missing reference: No source photos of the real subject were provided.
