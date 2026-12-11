# Release review: Claude, Gemini and OpenAI

2026-12-11T03:45:12.365Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Industrial Workbench | fix first, 4/10 | fix first, 4/10 | fix first, 6/10 | **needs correction** |

### Industrial Workbench (`job-20261211T032040Z-41ea05`)

File sha256: fc6463c5f54f48de40d27310e1856e49e1a774311e8cf0090cbf7ee193c188ea

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; OpenAI: missing reference: No source photos of the real subject were provided.)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 4/10. The bench's overall shape, vise and drawers are recognisable. However, a stray floating rod cuts through the model, the overhead light is missing, and the pegboard holes cover only part of the panel. Remove the rod, add the light, and clean up the noisy steel and shelf textures and the plastic-looking top before using it as a photorealistic game prop.
- major: [1 (three quarter), 2 (front), 3 (side left), 4 (rear)] Thin vertical rod beside the bench: A long, thin, rusty rod about 2 m tall stands on its own, disconnected from the bench. In views 2 and 4 it passes straight through the vise and the bench top. It is a loose, floating artefact. (evidence: none)
- major: [1 (three quarter), 3 (side left)] Overhead light: The requested overhead light is missing. The top frame is an empty rectangle with two small hooks and no lamp fixture. (evidence: none)
- major: [1 (three quarter), 3 (side left)] Pegboard panel: Peg holes appear only on the right third. The rest of the panel is a blurry, smeared grey texture with no holes. (evidence: none)
- minor: [1 (three quarter)] Lower shelf: The shelf surface is covered in blotchy rust and white patches that look like scan noise rather than a clean steel shelf. Under the drawer unit, the shelf is only partial thin plates with gaps. (evidence: none)
- minor: [2 (front), 4 (rear)] Steel frame and back panel: Heavy black, white and orange speckle noise across all of the grey steel surfaces. This does not read as photorealistic painted steel. (evidence: none)
- minor: [1 (three quarter), 2 (front)] Bench top: The top is a smooth, glossy orange slab with no wood grain, so it reads as plastic rather than hardwood. (evidence: none)
- minor: [2 (front), 4 (rear)] Drawer cabinet base: A thin plate flange sticks out at the bottom of the drawer cabinet, past its side. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model contains floating stray geometry and an incomplete pegboard backer texture that require correction before approval.
- major: [all] scene / extraneous geometry: Floating detached vertical mesh element artifact present alongside the model. (evidence: A thin textured vertical strip floats disconnected to the left and through the model space.)
- major: [front] backboard: Incomplete pegboard perforation pattern. (evidence: Pegboard holes appear on the right half while the left half is flat and unperforated.)
- minor: [three quarter] lower shelf: Severe texture distortion and missing floor plate section. (evidence: Rust texture on the lower shelf is heavily distorted with an irregular cutout near the leg.)

**OpenAI** (gpt-4.1): fix first, 6/10. The model captures the general shape and material intent of an industrial workbench, but it is missing a visible overhead light fixture and the pegboard lacks realistic perforation detail. These are significant issues for a photorealistic asset. Please address these before resubmitting. Source photos of the real subject would also help with further accuracy.
- major: [RENDER 1: three quarter, as painted] pegboard area (upper back frame): The overhead light is missing; only the frame is present, with no visible light fixture or illumination element. (evidence: none)
- major: [RENDER 1: three quarter, as painted] pegboard (back panel): Pegboard holes are not clearly defined; the surface appears as a blurry or low-detail texture rather than a perforated pegboard, reducing photorealism. (evidence: none)
- minor: [RENDER 1: three quarter, as painted] vise: The vise's handle appears slightly bent and the vise base blends into the worktop, lacking clear separation or mounting detail. (evidence: none)
- minor: [RENDER 1: three quarter, as painted] lower shelf: The lower shelf texture appears excessively rusted and noisy, which may not match the intended photorealistic but functional factory prop aesthetic. (evidence: none)
- missing reference: No source photos of the real subject were provided.
