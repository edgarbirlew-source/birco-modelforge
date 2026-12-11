# Release review: Claude, Gemini and OpenAI

2026-12-11T23:20:35.952Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Stone Castle Keep | fix first, 4/10 | fix first, 4/10 | fix first, 5/10 | **needs correction** |

### Stone Castle Keep (`job-20261211T230041Z-5e3cde`)

File sha256: 4fe6b82a32e34996b82a12d3e283270ec47c74a29cb0e6db5658af5e26e805fc

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 4/10. The stone texturing, machicolation band and arched doorway look good. However, the model is a shallow two-tower gatehouse, not the square keep with four corner turrets and roughly equal width and depth that was asked for. The massing needs rebuilding into a square plan with four corner turrets. After that, clean up the turret roof textures and the puffy merlons.
- major: [1. RENDER 1: three quarter] Overall footprint / turrets: Only two round towers are present, at the front-left and front-right. There are no rear corner turrets, so the building is not a square keep with four corner turrets. (evidence: none)
- major: [2. RENDER 2: front (shows a single tower edge-on) and 4. RENDER 4: rear] Depth of building: The silhouette is only about one tower diameter deep, roughly a third of the height. The brief asks for a square plan about as deep as it is wide (16 m by 16 m by 22 m tall). The model is a shallow slab rather than a keep. (evidence: none)
- minor: [2. RENDER 2: front / 3. RENDER 3: side left] View orientation: The render labelled 'front' shows a narrow tower, and the render labelled 'side left' shows the door facade. This suggests the model's front axis is rotated 90° from the expected front. (evidence: none)
- minor: [1. RENDER 1: three quarter] Turret roof tops: The roof tops of the turrets have a grassy green texture with blown-out white blotches. These read as texture artifacts rather than stone or lead roofing. (evidence: none)
- minor: [3. RENDER 3: side left] Timber door: The door is very dark and nearly black. Plank detail is barely readable, so it does not clearly read as timber. (evidence: none)
- minor: [1. RENDER 1: three quarter] Merlons: The merlons are soft, pillow-like blobs with rounded, puffy edges instead of crisp cut stone blocks. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. Model represents a flat curtain wall or gatehouse with two towers rather than the requested square four-turret keep.
- major: [all] overall structure: Asset is a thin wall section with two towers rather than a square keep with four corner turrets (evidence: Renders show a flat profile with only two towers and negligible depth instead of a 16x16 m square structure.)

**OpenAI** (gpt-4.1): fix first, 5/10. The model is well-textured and visually consistent as a gatehouse, but it does not match the required shape of a square keep with four corner turrets. Please revise the structure to fit the intended subject.
- major: [RENDER 1: three quarter] overall structure: The model is a gatehouse with two cylindrical towers and a connecting wall, not a square keep with four corner turrets as requested. (evidence: none)
- major: [RENDER 2: front] overall structure: No evidence of four corner turrets or a square footprint; only two towers are present, both at the front. (evidence: none)
- major: [RENDER 3: side left] overall structure: Side view confirms the absence of rear towers and a square plan; the model is a flat-backed gatehouse. (evidence: none)
- major: [RENDER 4: rear] overall structure: Rear view is a flat wall, not matching the description of a keep with turrets at all four corners. (evidence: none)
