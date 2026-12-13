# Release review: Claude, Gemini and OpenAI

2026-12-13T02:07:26.446Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Wayfinding Sign | fix first, 3/10 | fix first, 4/10 | fix first, 6/10 | **needs correction** |

### Wayfinding Sign (`job-20261213T013355Z-f61857`)

File sha256: 66ac07a3a4f5877d10a0a54a879dc70fe40a41b9def4d84e616b656803df249a

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 3/10. The model shows two blank blades on a stub of a post, but the brief is a tall roadside post with blades near the top. The post needs to run down to the ground (about 2.2 m) with blades much smaller than the overall height. The wavy blade edges and speckled rim artifacts should also be cleaned up.
- major: [Picture 3 (front, though labelled side left) and picture 1 (three quarter)] Post: The post barely extends past the blades: a short stub above the top blade and a small cap below the bottom one. There is no tall post standing on the ground. The brief asks for a post about 2.2 m tall with the blades mounted near the top, but here the blades take up almost the whole height. (evidence: none)
- major: [Picture 3 (front) and picture 1 (three quarter)] Blades vs post proportions: Each blade spans the full model width and the pair forms a large near-square slab that dwarfs the post. At about 0.8 m wide, the blades should be small compared with a 2.2 m post. The overall silhouette is wrong for a wayfinding sign. (evidence: none)
- major: [Picture 3 (front)] Base / ground contact: The bottom of the model is the lower blade edge plus a tiny cap, so it cannot stand on the ground as a roadside post. (evidence: none)
- minor: [Picture 1 (three quarter) and picture 3 (front)] Blade top edge and outer rims: The top edge is wavy and uneven rather than straight, and the rounded rims are covered in dark speckled noise like scan artifacts. (evidence: none)
- minor: [Picture 2 and picture 4 (side views)] Blade edges and post collar: The side rims show blotchy dark speckling, and the post's top rings and cap look lumpy. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model lacks the tall pole clearance required for a roadside wayfinding sign, and the panel borders exhibit noisy geometry.
- major: [front] post / lower assembly: Missing lower pole clearance (evidence: The lower blade ends directly at the base flange rather than providing tall ground clearance.)
- minor: [three quarter] sign panel edges: Rough, noisy perimeter geometry (evidence: Visible noise and jagged tessellation along the outer borders and horizontal gap.)

**OpenAI** (gpt-4.1): fix first, 6/10. The model reads clearly as a wayfinding sign, but the blade edges are rough and the surfaces are not flat, which detracts from realism. The gap between blades is uneven, and the post caps lack definition. Please clean up the mesh, flatten the blades, and ensure even spacing for a more polished result.
- major: [RENDER 1: three quarter, as painted] edges of both blades: Edges are visibly rough, uneven, and lumpy, indicating poor scan smoothing or mesh cleanup. (evidence: RENDER 1: three quarter, as painted)
- major: [RENDER 3: side left, as painted] blade surfaces: Surfaces appear slightly wavy and not planar, which is unrealistic for a manufactured sign blade. (evidence: RENDER 3: side left, as painted)
- minor: [RENDER 1: three quarter, as painted] top and bottom of post: Top and bottom caps of the post are not cleanly defined and appear to blend into the post, lacking crisp separation. (evidence: RENDER 1: three quarter, as painted)
- major: [RENDER 2: front, as painted] gap between blades: Gap between blades is uneven along its length, which is visually distracting and unrealistic for a sign. (evidence: RENDER 2: front, as painted)
