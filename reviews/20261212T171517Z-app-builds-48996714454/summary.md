# Release review: Claude, Gemini and OpenAI

2026-12-12T17:15:54.586Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Street Name Sign | fix first, 2/10 | fix first, 3/10 | fix first, 2/10 | **needs correction** |

### Street Name Sign (`job-20261212T162037Z-88c3fb`)

File sha256: e2956cb523e87b94acc895f7a1538d7545b576b602c62ed171093bc67be94169

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; OpenAI: missing reference: Source photos of a real roadside street-name sign (blade and pole))

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 2/10. This file does not match the brief. It is a thick rounded box with a tissue-style slot on top and no pole, not a thin rectangular street-name blade on a round metal pole. It needs to be rebuilt as a flat blade mounted on a pole, with a clean blank face, before it can go into the racing scenery library.
- major: [1. RENDER 1: three quarter, as painted] pole: There is no round metal pole in any view. The brief calls for a blade mounted on a pole about 2.4 m tall, and the object is only a free-standing box. (evidence: none)
- major: [1. RENDER 1: three quarter, as painted; 3. RENDER 3: side left, as painted] blade body: The blade is a deep, heavily rounded block instead of a thin flat sign plate. Its depth is roughly half its height, so it reads as a container, not a sign blade. (evidence: none)
- major: [1. RENDER 1: three quarter, as painted] top edge: The top carries a long recessed slot with dark blue-black beveled trim, like a tissue-box opening. A street sign has no such feature. (evidence: none)
- minor: [4. RENDER 4: rear, as painted] rear face: There is an oval raised or recessed panel with small marks in the centre of the back. It does not belong on a plain sign blade and looks like leftover scan or product detail. (evidence: none)
- minor: [2. RENDER 2: front, as painted] front face: A visible vertical seam or crease runs down the middle of the blank face. There are also scattered dark speckles across the painted surface. (evidence: none)
- minor: [2. RENDER 2: front, as painted; 4. RENDER 4: rear, as painted] top/bottom silhouette: The dark slot trim pokes out beyond the outline at the top and bottom centre, leaving bumps in the silhouette. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 3/10. The model fails to match the prompt. It lacks the required pole and resembles a handheld plastic enclosure rather than a roadside sign.
- major: [overall] pole: Entire mounting pole is missing (evidence: No pole structure present in any render)
- major: [overall] sign blade: Model does not resemble a street name sign (evidence: Geometry is a thick rounded box with recessed features instead of a flat sign blade)

**OpenAI** (gpt-4.1): fix first, 2/10. This model does not match the intended subject: it is a block with no pole or recognizable sign features. Please refer to real street-name sign photos and add the pole, thin blade, and mounting details.
- major: [RENDER 1: three quarter, as painted] overall model: No visible pole; the model is just a block, not a sign mounted on a round metal pole as described. (evidence: none)
- major: [RENDER 2: front, as painted] sign face: No clear sign face or mounting hardware; the surface is blank and featureless, lacking the typical look of a street sign blade. (evidence: none)
- major: [RENDER 3: side left, as painted] side profile: Blocky, thick proportions unlike a thin street sign blade; no indication of attachment to a pole. (evidence: none)
- major: [RENDER 4: rear, as painted] rear face: No mounting bracket or pole visible; rear is just a flat surface with an oval patch, not matching real sign construction. (evidence: none)
- missing reference: Source photos of a real roadside street-name sign (blade and pole)
