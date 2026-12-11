# Release review: Claude, Gemini and OpenAI

2026-12-11T10:52:55.658Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Greek Temple Portico | fix first, 4/10 | fix first, 4/10 | fix first, 5/10 | **needs correction** |

### Greek Temple Portico (`job-20261211T101552Z-fbe92d`)

File sha256: 63e013d12002fe4a82c87fe3d7e5b4137f71cb53a40af9ddd99d166c799a76a0

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; Anthropic: missing reference: A true rear view showing the back gable end. Render 4, labelled rear, shows the opposite long side, so the back end of the roof and pediment is never seen.; OpenAI: missing reference: Source photos of the real subject (Greek temple portico))

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 4/10. The overall temple form is recognisable, with the stepped base, four front columns and pediment in place. However, the columns are not fluted as requested, and the facade faces sideways. The file also has a hole in the inner wall, a stray blob on the base, and lumpy, blotchy scan-like surfaces. These need fixing, and a proper rear view is needed, before this can go into the library.
- major: [3. RENDER 3: side left, as painted] Overall orientation / main facade: The pediment facade with four columns appears in the 'side left' view, while the 'front' view shows a long side. The model's front faces sideways instead of toward the front axis. (evidence: none)
- major: [1. RENDER 1: three quarter, as painted] All columns: The brief asks for fluted marble columns, but every column shaft is smooth and round with no flutes. Only faint colour banding appears. (evidence: none)
- major: [3. RENDER 3: side left, as painted] Inner back wall, upper left behind second column: There is a hole or torn gap at the top of the inner wall. Background shows through, and the wall edge is ragged and broken. (evidence: none)
- major: [2. RENDER 2: front, as painted] Base, bottom right corner (also 4. RENDER 4 bottom left): A loose lumpy blob sits on the stylobate corner. It looks like stray scan debris rather than architecture. (evidence: none)
- major: [1. RENDER 1: three quarter, as painted] Right side anta / wall pier and inner cella walls: The surfaces are lumpy, dented and warped, with smeared texture and dark blotches. They read as a noisy scan, not dressed marble blocks. (evidence: none)
- minor: [2. RENDER 2: front, as painted] Architrave band: The architrave is a flat, bright, untextured white stripe with dark specks. It clashes with the weathered marble elsewhere and looks like a texture-baking gap. (evidence: none)
- minor: [1. RENDER 1: three quarter, as painted] Roof: The roof is a very smooth, featureless slab with no tiles or edge detail. The cornice edges are wavy and melted-looking. (evidence: none)
- minor: [2. RENDER 2: front, as painted] Column and wall surfaces: Scattered dark and light speckle noise covers the texture across the surfaces. (evidence: none)
- minor: [1. RENDER 1: three quarter, as painted] Base front left corner: The base steps are chipped and distorted at the corner, with dark smudged texture. (evidence: none)
- missing reference: A true rear view showing the back gable end. Render 4, labelled rear, shows the opposite long side, so the back end of the roof and pediment is never seen.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The asset resembles the specified Greek portico structure, but suffers from missing column fluting, an unfinished flat roof plane, and disjointed material textures.
- major: [RENDER 1] roof: lacks architectural detail and texture (evidence: solid flat brown shading without tiles or modeled roof structure)
- major: [all renders] columns: missing fluting (evidence: column shafts are smooth rather than fluted as requested)
- minor: [all renders] architrave: unblended texture mismatch (evidence: bright white band across the beam clashes with the surrounding weathered stone)

**OpenAI** (gpt-4.1): fix first, 5/10. The model captures the basic form of a Greek temple portico but misses key details such as fluted columns and realistic marble textures. The overall appearance is stylized and lacks photorealism. Please provide source photos and address the missing fluting and marble material for approval.
- major: [RENDER 1: three quarter, as painted] columns: Columns are smooth and lack the characteristic fluting of Greek marble columns. (evidence: none)
- major: [RENDER 1: three quarter, as painted] material/texture: Surface texture and color do not convincingly represent weathered marble; appears flat and painted, lacking realistic marble veining or reflectivity. (evidence: none)
- minor: [RENDER 2: front, as painted] pediment and entablature: Details on the pediment and entablature are overly simplified and lack the crispness and depth expected in photorealistic models. (evidence: none)
- minor: [RENDER 2: front, as painted] hole in wall: Visible hole in the left rear wall is not typical for a Greek temple portico and breaks the illusion of a solid structure. (evidence: none)
- minor: [RENDER 3: side left, as painted] base: Base steps are lumpy and lack the sharp, defined edges expected of carved marble. (evidence: none)
- missing reference: Source photos of the real subject (Greek temple portico)
