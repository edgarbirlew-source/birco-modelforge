# Release review: Claude, Gemini and OpenAI

2026-12-12T09:11:58.135Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Orbital Space Station | fix first, 4/10 | fix first, 4/10 | ready, 8/10 | **needs correction** (technical gate failed; visual review still ran) |

### Orbital Space Station (`job-20261212T084913Z-a237f4`)

File sha256: fc0da62ae15c4b77aa1760d287d51b3dc85153d61679c06619be11e39b93359d

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 4/10. The overall station silhouette is recognisable and the docking port is present, but the model has four habitat pods where the brief calls for three. The painted surfaces are covered in speckle noise and look melted. Remove one habitat module, or rework the layout to three, and clean up the texture and surface detail before it goes into the library.
- major: [3. RENDER 3: side left] Habitat modules: There are four identical bell-shaped habitat pods, two above and two below the spine. The brief asks for three habitat modules. (evidence: none)
- major: [2. RENDER 2: front and 4. RENDER 4: rear] Whole hull texture: Dense white and dark speckle noise covers every painted surface, like baked-in scan noise rather than painted metal. (evidence: none)
- minor: [1. RENDER 1: three quarter] Pod rims, collars and spine joints: Surfaces are lumpy and melted, with blurred panel lines and wavy edges instead of crisp machined metal. (evidence: none)
- minor: [4. RENDER 4: rear] Docking port latch arms: The white bone-shaped latch arms look organic and thin. A dark outlined bar beside them looks like a separate sliver that does not blend with the collar. (evidence: none)
- minor: [1. RENDER 1: three quarter] Small nubs on pod rims: The pale blue stubs on the pod rims are blobby and inconsistent in shape. (evidence: none)
- minor: [3. RENDER 3: side left] Solar arrays: The solar array reads as one boxy block on the spine rather than clearly folded array panels. The spine itself is very short, so the 40 m station looks stubby. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model features distorted, blobby hard-surface geometry and deviates from the requested module configuration.
- minor: [RENDER 1] habitat modules: incorrect module count (evidence: four cylindrical pods present instead of requested three)
- major: [RENDER 1] entire structure: soft, melted geometry (evidence: wavy edges and blobby surface transitions on hard-surface components)
- minor: [RENDER 2] docking assembly: asymmetric deformation (evidence: misaligned and distorted mounting brackets and end cap)

**OpenAI** (gpt-4.1): ready, 8/10. The model is visually cohesive and matches the intended design of a fictional orbital space station. Some minor surface noise and soft detail on the rear docking port are present, but there are no major visible defects. It is ready for release.
- minor: [RENDER 2: front, as painted] surface of modules: Surface appears somewhat noisy or speckled, possibly due to texture artifacts or scan noise, which slightly detracts from the painted metal look. (evidence: RENDER 2: front, as painted)
- minor: [RENDER 4: rear, as painted] rear docking port: Rear docking port detail is a bit soft and less defined than other parts, which may affect visual clarity at close range. (evidence: RENDER 4: rear, as painted)
