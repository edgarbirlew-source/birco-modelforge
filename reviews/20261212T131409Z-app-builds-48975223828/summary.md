# Release review: Claude, Gemini and OpenAI

2026-12-12T13:14:50.072Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Futuristic Glass Tower | fix first, 4/10 | fix first, 4/10 | ready, 8/10 | **needs correction** |

### Futuristic Glass Tower (`job-20261212T124034Z-bc22b2`)

File sha256: cf6fee15e69e359aee510eb5e6cd06357f9d6304094f924712e5cb3806093f67

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 4/10. The model is clean in silhouette and symmetric, but it reads as a pedestal table or planter rather than a building: the crown is a thin tabletop disc with tick marks and there are no architectural cues. Texture noise also needs cleaning, including speckled rib edges, a spotty crown underside and glitchy faceted interiors visible through the base slots. Rework the crown and add building-scale detail before it goes into the library.
- major: [1. RENDER 1: three quarter] Overall form / architectural read: There is no entrance, floor banding, mullioned glazing, or other building-scale detail. The thin disc top with its two small white tick marks reads as a tabletop, and the slatted foot reads as a furniture base, so the object looks like a stool or side table rather than a tower. (evidence: none)
- major: [1. RENDER 1: three quarter] Crown (top disc): The crown is a very thin overhanging plate with two stray white dash marks on its surface. It does not read as a building crown or roof. (evidence: none)
- minor: [1. RENDER 1: three quarter] Base slot openings: The interior seen through the base slots shows broken, faceted, bright shard-like texture and dark voids instead of a clean interior or glazing. (evidence: none)
- minor: [2. RENDER 2: front] Underside of crown and top of shaft: There are scattered dark speckles and noisy texture patches on the underside of the crown and on the flare at the top of the ribs. (evidence: none)
- minor: [3. RENDER 3: side left] Vertical ribs and shaft edges: Rib edges are ragged, with dark and white speckle fringing. Blue colour bleeds unevenly off the horizontal bands, giving the surface a noisy, scan-like look. (evidence: none)
- minor: [1. RENDER 1: three quarter] Crown rim: The rim of the disc has chipped, uneven white texture noise along its edge on the right side. (evidence: none)
- minor: [3. RENDER 3: side left] Base flare: There are stray blue texture blotches on the lower-left base flare. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model resembles a pedestal table more than a 40m tower, compromised by blue texture bleeding across the upper shaft ribs and noisy rim geometry.
- major: [all renders] upper shaft: texture bleeding and artifacting along horizontal bands (evidence: blue color bleeding irregularly across rib intersections)
- minor: [Render 1] top crown: surface artifacts and noisy edges (evidence: faint stray dash marks on surface and rough rim edge)
- minor: [all renders] base: low-resolution baked texture and indistinct framing (evidence: blurry shading inside lower openings)

**OpenAI** (gpt-4.1): ready, 8/10. The model presents a clean, slender tower with a convincing glass and metal look, a broad base, and a flat crown. There are no visible major defects, floating parts, or holes. The proportions and surface details are consistent with the intended futuristic architectural style.

