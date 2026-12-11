# Release review: Claude, Gemini and OpenAI

2026-12-11T03:08:10.461Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Bank Vault Door | fix first, 5/10 | fix first, 5/10 | fix first, 6/10 | **needs correction** |

### Bank Vault Door (`job-20261211T023223Z-8eaf31`)

File sha256: 14593e8ae8a03119827903f1fd2955d7b9a2e8c91496e3d6448c66045a234131

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; OpenAI: missing reference: Source photos of the real subject (bank vault door and frame))

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The overall shape is a recognisable round vault door with bolts and a hinge in a square frame. However, the side faces are covered in speckle artefacts, the ring edges are ragged, and the frame does not look like concrete. Clean the texture noise and edges and give the frame and steel proper concrete and polished stainless materials before it goes into the library; please also render a true rear view.
- major: [2 (labelled front, actually a side view) and 4 (labelled rear, actually the othe] frame side faces: Scattered white and black speckle noise across the whole side faces, especially in vertical bands near the edges. It looks like texture or bake artefacts, not a material finish. (evidence: none)
- major: [1 (three quarter) and 3 (labelled side left, actually the front view)] door outer rings and bolt ring edge: Ragged, jagged edges with dark streaks and fringing around the concentric rings, worst on the left side of the door. The geometry and texture edges are noisy instead of clean machined steel. (evidence: none)
- major: [1 (three quarter) and 3 (front)] frame: The frame is a uniform flat grey box with a recessed panel and has no concrete surface character. It reads as painted metal, not the requested painted concrete. (evidence: none)
- minor: [1 (three quarter) and 3 (front)] door steel: The steel is matte, flat grey with soft blotches and has no polished stainless reflectivity, so it does not meet the photorealistic polished stainless brief. (evidence: none)
- minor: [2 and 4 (side views)] door depth: The door projects only slightly from the frame face, so it does not read as a massive 0.6 m thick vault door. (evidence: none)
- minor: [all] render labels: The picture labels do not match the content: the 'front' render is a side, 'side left' is the front, and the 'rear' render is a side. No true rear view was rendered, so the back face cannot be checked. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 5/10. Model captures the general silhouette of a vault door, but lacks distinct materials, a locking wheel/handle, and exhibits minor mesh noise along the perimeter recess.
- major: [RENDER 1, RENDER 2] door face: Missing opening mechanism or locking wheel (evidence: Center circular face is completely blank with no handle or dial mechanism.)
- major: [all renders] materials: Uniform diffuse material across all elements (evidence: Entire asset has flat gray shading instead of polished steel and painted concrete.)
- minor: [RENDER 1, RENDER 2] outer ring rim: Meshing artifacts and non-manifold appearance (evidence: Dark jagged noise and inconsistent silhouette along the left inner recess edge.)

**OpenAI** (gpt-4.1): fix first, 6/10. The model captures the general form of a round vault door in a concrete frame, but lacks the photorealistic material detail and mechanical complexity expected for a bank vault. The absence of source photos makes it impossible to verify accuracy. Please add more realistic surface details, refine the hinge and locking mechanisms, and provide reference photos for a complete review.
- major: [RENDER 1: three quarter, as painted] vault door surface and bolts: The surface of the door and bolts appears overly smooth and lacks the fine detail, reflectivity, and sharpness expected from polished stainless steel; bolts are not clearly defined as separate locking mechanisms. (evidence: none)
- major: [RENDER 2: front, as painted] hinge and locking mechanism: The hinge and locking mechanism are blocky and lack the intricate detail and realism typical of a bank vault door; the hinge appears as a simple block rather than a robust, multi-part assembly. (evidence: none)
- minor: [RENDER 3: side left, as painted] concrete frame: The concrete frame is uniformly smooth and lacks the texture, color variation, and realism of painted or poured concrete. (evidence: none)
- major: [RENDER 4: rear, as painted] rear of vault door: No visible locking bolts or mechanisms on the rear side, which are typically present on real vault doors for realism and function. (evidence: none)
- missing reference: Source photos of the real subject (bank vault door and frame)
