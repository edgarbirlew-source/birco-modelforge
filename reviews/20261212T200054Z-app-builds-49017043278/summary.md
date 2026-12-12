# Release review: Claude, Gemini and OpenAI

2026-12-12T20:01:27.738Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Parking Sign | fix first, 4/10 | fix first, 4/10 | fix first, 6/10 | **needs correction** |

### Parking Sign (`job-20261212T193649Z-ffd4d3`)

File sha256: 597b949cfa5504a0f195f65b6f203df8b93ecdc75b5ee3b2f83124602532cc60

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; OpenAI: missing reference: Source photos of the real parking sign (all sides))

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 4/10. The pole, cap, blade and mounting read cleanly, and nothing is floating or broken. However, the blade is a wide landscape rectangle about 0.7 m across, not the 0.3 m wide by 0.45 m tall upright blade you asked for, so it needs reshaping. Also clean up the dark speckle and blotch artefacts on the blade edges, brackets and pole, and re-render with correctly labelled views, including a true rear view.
- major: [3 (labelled side left; actually shows the front face)] sign blade: The blade is landscape, about 1.55:1 width to height. The brief asks for a portrait blade (0.3 m wide by 0.45 m tall). Measured against a roughly 2.1 m pole, the blade comes out about 0.7 m wide by 0.45 m tall, so it is more than twice the requested width. (evidence: none)
- major: [1 (three quarter)] sign blade orientation: The three-quarter view confirms the wide landscape blade. It reads as a rectangular placard rather than a standard upright parking sign. (evidence: none)
- minor: [2 (labelled front) and 4 (labelled rear)] blade edge and mounting brackets: The blade edge and the pole clamps carry blotchy black and dark texture patches with ragged highlights. This looks like baked scan noise rather than painted metal. (evidence: none)
- minor: [1, 2, 3 and 4] pole and blade surfaces: Scattered black speckles and dots appear across the grey paint on the pole and blade face, giving a dirty, noisy texture. (evidence: none)
- minor: [2, 3 and 4] render labelling: The view labels do not match the content. 'Front' shows a side profile, 'side left' shows the front face, and 'rear' shows the other side profile. The back face of the blade is never shown. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model is cleanly constructed but fails the intended aspect ratio by using a horizontal sign blade instead of vertical, accompanied by minor edge baking artifacts.
- major: [front] sign blade: Incorrect aspect ratio (evidence: Sign blade is modeled in landscape orientation rather than the requested portrait dimensions (0.3m wide by 0.45m tall).)
- minor: [all] edges and mounting brackets: Bake noise and dark surface artifacts (evidence: Dark speckling along blade perimeter and clamp attachments.)

**OpenAI** (gpt-4.1): fix first, 6/10. The model reads as a parking sign, but the blade and pole surfaces are lumpy and uneven, which is not typical for a manufactured metal sign. The junction between the blade and pole lacks detail and appears blobby. Please refer to clear source photos and refine the geometry for a more accurate, crisp look.
- major: [RENDER 3: side left, as painted] sign blade (rectangular face): The blade appears lumpy and uneven, with visible surface artifacts and a lack of crisp, flat edges expected from a metal sign. (evidence: none)
- major: [RENDER 1: three quarter, as painted] sign blade and pole junction: The attachment between the blade and pole looks imprecise and blobby, lacking the clean, defined mounting hardware or transition typical for a real sign. (evidence: none)
- minor: [RENDER 3: side left, as painted] pole (upper section): The pole surface is visibly wavy and irregular, with inconsistent shading and what appears to be mesh distortion. (evidence: none)
- minor: [RENDER 4: rear, as painted] sign blade (rear): Surface is not flat and shows scan noise or mesh artifacts, detracting from the manufactured look of a real sign. (evidence: none)
- missing reference: Source photos of the real parking sign (all sides)
