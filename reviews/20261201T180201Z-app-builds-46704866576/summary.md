# Release review: Claude, Gemini and OpenAI

2026-12-01T18:02:41.290Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Hotel Reception Desk | fix first, 3/10 | fix first, 3/10 | fix first, 5/10 | fix first (0 of 3 ready) |

### Hotel Reception Desk (`job-20261201T173553Z-40a91c`)

Pictures: three quarter, front, side left, rear

**Claude** (claude-opus-5-5): fix first, 3/10. This model does not match the brief: it is a near-square box with an open marble-rimmed basin instead of a long reception counter with a stone top. The interior has obvious z-fighting speckles, and the round porthole feature does not read as a logo area. Rebuild it at the correct elongated proportions with a solid marble worktop, then fix the overlapping surfaces before it goes into the library.
- major: Overall proportions / footprint: The footprint is nearly square in both profile views. The brief calls for a long, shallow counter (about 4 m × 0.9 m), so the desk reads as a box or planter rather than a reception desk.
- major: Counter top: There is no solid stone work surface. The top is an open, recessed basin with a rounded marble rim, which looks like a bathtub or planter edge.
- major: Interior floor and inner walls (three-quarter view, along the base of the back p: Heavy speckled grey and white flickering artifacts, likely z-fighting from overlapping or coincident surfaces.
- major: Logo area on back panel: The centre feature is a round, porthole-like disc with a cyan-veined marble texture. It reads as a mirror or window, not a logo or signage area.
- minor: Marble rim (three-quarter and front views): The marble texture is blotchy, low-contrast and smeared, with stretched grey patches instead of believable veining.
- minor: Brushed brass accents: Brass shows only as a flat tan plinth strip at the base. It has no metallic read, and there are no other brass details.
- minor: Marble rim (side views): Scattered dark specks across the rim surface.
- minor: Interior floor centre: Two small stray line marks sit in the middle of the recessed floor.

**Gemini** (gemini-3.8-flash): fix first, 3/10. The asset suffers from noticeable texture noise at structural seams, low-detail materials, and simplified, non-functional proportions.
- major: inner corner junction: Severe texture baking artifacts and noisy pixelation along the base of the back panel
- major: countertop and desk geometry: Lacks functional reception desk ergonomics and realistic detailing, appearing overly blocky
- minor: materials: Wood and stone surfaces lack photorealistic definition and proper texture resolution

**OpenAI** (gpt-4.1): fix first, 5/10. The model has the correct overall shape and layout for a hotel reception desk, but the materials do not achieve the required photorealism. The marble, walnut, and brass all look flat and artificial, and the logo area lacks detail. Improve the material maps, add realistic reflections and depth, and address texture tiling and stretching before resubmitting.
- major: marble countertop: Texture appears flat and lacks realistic marble veining and reflectivity; edges look unnaturally uniform and plastic-like.
- major: wood paneling (front and back wall): Wood texture is repetitive and lacks depth; surface appears too smooth and artificial for photorealistic walnut.
- major: logo area (circular inset): Logo area glass/marble is too flat and lacks realistic depth or reflection; looks like a simple colored circle rather than a logo feature.
- major: lower base: Brushed brass effect is not visible; base looks like plain brown with no metallic or reflective qualities.
- major: general surfaces: Visible texture tiling and stretching, especially on the inner wall and countertop edge; some areas show noise or artifacting.
