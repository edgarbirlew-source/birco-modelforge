# Release review: Claude, Gemini and OpenAI

2026-12-11T20:03:54.641Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Chimera | fix first, 5/10 | fix first, 4/10 | ready, 8/10 | **needs correction** |

### Chimera (`job-20261211T194137Z-b3f004`)

File sha256: 5405c5497f10adf1a816821f2b987cd34b9f61db49f9fd525d02f18d9132766f

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): fix first, 5/10. The lion body and goat head are well formed and the model stands cleanly. However, the tail has no snake head and just ends in a knob with a drip, so a key part of the chimera is missing. Add a proper snake head to the tail and clean up the blotchy leg texture, drippy beard and lumpy mane before release.
- major: [2. RENDER 2: front, and 4. RENDER 4: rear] Tail tip: The brief asks for a snake as the tail, but the tail ends in a plain rounded knob with a small droplet-like blob hanging from it. There is no snake head, eyes or mouth, so the snake element is effectively missing. (evidence: none)
- major: [3. RENDER 3: side left] Tail end: From the side the tail tip looks like a lion's tuft knob, which confirms it does not read as a snake head. (evidence: none)
- minor: [1. RENDER 1: three quarter] Far hind leg and paw: Pale cream blotches are smeared across the knee and paw. They look like misplaced texture patches, not fur colouring. (evidence: none)
- minor: [3. RENDER 3: side left] Goat beard: The beard ends in dangling drip-like strands that hang loose and look like melted geometry. (evidence: none)
- minor: [2. RENDER 2: front] Beard and chest fur: Dark speckle dots and hard, outlined seams run through the white fur, breaking the photorealistic look. (evidence: none)
- minor: [4. RENDER 4: rear] Mane: The back of the mane is lumpy and blobby, like clay clumps rather than fur. It also stops abruptly at the body with a hard edge. (evidence: none)
- minor: [1. RENDER 1: three quarter] Belly fringe: A strip of mane-like fur hangs under the chest and belly with a ragged, blobby edge. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 4/10. The model replaces the lion head with a goat head rather than featuring a goat head emerging from the shoulders. Surface textures also show stretching artifacts on the limbs.
- major: [RENDER 1] head: Missing separate lion head (evidence: Goat head is mounted directly on the neck rather than rising from the shoulders of a lion body.)
- minor: [RENDER 1] rear leg and paws: Texture stretching and artifacts (evidence: Discolored, stretched UV mapping on inner hind leg and around paw bases.)
- minor: [RENDER 3] mane and underbelly: Clumpy geometry (evidence: Fur clusters appear as blocky, solid geometry rather than realistic fur.)

**OpenAI** (gpt-4.1): ready, 8/10. This is a strong and creative chimera model, with clear lion, goat, and snake features as requested. The fur and scales are generally convincing, but the paws and tail transition could use more detail for true photorealism. No major defects are visible, so it is ready for release.
- minor: [RENDER 2: front, as painted] front paws: The claws are not individually defined and appear somewhat blocky, lacking detail for photorealism. (evidence: RENDER 2: front, as painted)
- minor: [RENDER 3: side left, as painted] snake tail: The transition between the lion body and the snake tail is abrupt and could be blended more naturally for realism. (evidence: RENDER 3: side left, as painted)
