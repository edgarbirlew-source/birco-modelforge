# Release review: Claude, Gemini and OpenAI

2026-12-11T08:12:18.426Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Theater Stage Proscenium | fix first, 5/10 | fix first, 4/10 | ready, 8/10 | **needs correction** |

### Theater Stage Proscenium (`job-20261211T073746Z-fb5438`)

File sha256: 0be87639471ccd315b0e6efbf74afd4982b3dd510fc444318dbbf361d4f0a8c5

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The proscenium reads well, with good carved wood, a gold-trimmed valance and red velvet drapes. The drapes have see-through holes, and red texture blotches stain the wooden stage floor, so the piece needs fixing before library use. Also clean the speckled side faces, close the apron seam, and consider a taller stage platform.
- major: [3 (labelled side left; actually shows the front)] Left and right tied-back curtain drapes, mid to lower height: The drape meshes have open holes. Background white shows through several gaps along the inner edges of both drapes and near the tie-back tassels. (evidence: none)
- major: [1 (three quarter)] Left drape near the tie-back: Holes are visible in the curtain where it meets the main curtain, so the background shows through. (evidence: none)
- major: [1 (three quarter)] Stage floor / apron top surface: Red curtain-coloured blotches bleed across the wooden floor texture in front of the curtains. This looks like baked texture contamination, not painted wood. (evidence: none)
- minor: [2 and 4 (labelled front and rear; actually side views)] Outer side faces of the pillars and cornice: Dense red and white speckle noise covers the plain wood side faces, a texture-bleed artifact. (evidence: none)
- minor: [2 (side view)] Stage apron base: A visible light vertical seam line splits the apron side face where two parts join. (evidence: none)
- minor: [2 and 4 (side views)] Stage platform height: The stage platform is shallow compared with the overall height (roughly 1/12 of total). That falls short of the requested proportion of about 1 m stage height to 6 m overall. (evidence: none)
- minor: [1 (three quarter)] Curtain bottom edge at the floor: The curtain hem meets the floor raggedly, with light-coloured fringe fragments and an uneven contact line. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model features severe transparency clipping along the drapery edges and notable texture speckling across wood surfaces.
- major: [RENDER 1, RENDER 3] Curtains: Jagged cutouts and missing geometry along curtain edges (evidence: Visible alpha clipping holes and torn edges along the swag drapery borders)
- minor: [All renders] Stage floor and frame: Texture noise and speckling artifacts (evidence: Red pixelated speckles across the stage apron and wooden proscenium surfaces)

**OpenAI** (gpt-4.1): ready, 8/10. The model is visually convincing as a theater proscenium with rich red curtains and ornate woodwork. There are minor texture issues such as small holes in the curtain and speckling on the wood, but nothing that would prevent use in a game scene. Overall, it is ready for release.
- minor: [RENDER 2: front, as painted] curtains (center area): Several small white holes or missing pixels are visible in the curtain texture, which break the illusion of continuous fabric. (evidence: RENDER 2: front, as painted)
- minor: [RENDER 1: three quarter, as painted] stage floor and wood trim: There are scattered red speckles and minor texture artifacts on the stage floor and wood trim, which may be unintentional and reduce realism. (evidence: RENDER 1: three quarter, as painted)
