# Release review: Claude, Gemini and OpenAI

2026-12-13T07:44:28.156Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Sawhorse Barricade | ready, 7/10 | ready, 6/10 | fix first, 6/10 | **needs correction** |

### Sawhorse Barricade (`job-20261213T070537Z-cfebfc`)

File sha256: 3b992eea1c7297756bbda04b27f0e795345997d910a697f116c215f0c8d5646c

Gate: **needs correction** (no source photos were sent, so nobody could compare the model with the real subject; OpenAI: missing reference: Source photos of the real subject)

Source photos sent: none

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: front, as painted, RENDER 3: side left, as painted, RENDER 4: rear, as painted

**Claude** (claude-opus-5-5): ready, 7/10. The model is a clean, solid wooden sawhorse barricade with a single blank board, top rail, cross brace and splayed legs. All parts sit together with no floating pieces or holes. Only small texture blemishes on the end faces and a possible facing or orientation issue remain, and none of these blocks use as a trackside obstacle.
- minor: [4. RENDER 4: rear] Lower end of the board where it meets the leg: A pinkish-purple patch shows on the wood texture. It looks like a texture-bake colour artifact. (evidence: none)
- minor: [2. RENDER 2: front and 4. RENDER 4: rear] Leg and board end grain: The texture on the end faces is blurrier and has more speckles than the clean wood grain on the long faces. White and dark specks are scattered over the legs. (evidence: none)
- minor: [2. RENDER 2: front] Overall orientation: The view labelled front shows the narrow end (the A-frame profile), not the board face. The long axis of the barricade seems to run along the depth axis, not the width axis. This may need a rotation so it faces the track as intended. (evidence: none)
- minor: [3. RENDER 3: side left] Bottom of the right leg: There is a small dark speck or smudge on the foot of the leg. (evidence: none)

**Gemini** (gemini-3.8-flash): ready, 6/10. Asset matches the requested single-board sawhorse barricade design with intact geometry and reasonable texturing.
- minor: [RENDER 2] legs: feet ends not cut flush to ground plane (evidence: rounded leg bottoms rest on edges rather than sitting flat)
- minor: [RENDER 1] plank edges: soft, rounded edge bevels (evidence: perimeter edges appear slightly melted and indistinct)

**OpenAI** (gpt-4.1): fix first, 6/10. The model has the correct overall shape for a sawhorse barricade, but the transitions between parts are too rounded and lack the crispness of real wood construction. Surfaces are overly smooth and lumpy, reducing realism. Please provide source photos for accurate comparison and refine the geometry for sharper, more defined edges and joins.
- major: [RENDER 3: side left, as painted] Legs and top board: The legs appear to merge into the top board with overly rounded, blobby transitions, lacking the crisp separation and joinery expected in a real wooden barricade. This gives an imprecise, almost melted appearance. (evidence: none)
- major: [RENDER 1: three quarter, as painted] Legs and lower crossbar: The lower crossbar and legs have visible smoothing and blending artifacts, with the geometry appearing lumpy and not sharply defined. This detracts from the realism and manufactured look of a construction barricade. (evidence: none)
- major: [RENDER 2: front, as painted] Overall surface: Surface detail is overly smooth and lacks the planar, sharp-edged look of real wood planks. The model appears more like a soft, plastic version than a solid wooden barricade. (evidence: none)
- missing reference: Source photos of the real subject
