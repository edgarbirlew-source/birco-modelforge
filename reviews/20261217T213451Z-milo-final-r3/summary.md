# Release review: Claude, Gemini and OpenAI

2026-12-17T21:35:39.983Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5 final PREVIEW (review pending): blink, broad shoulders with arms up, real eyes, clean tank top, speech shapes | fix first, 3/10 | fix first, 3/10 | fix first, 6/10 | **needs correction** |

### Lifeucate / Milo v5 final PREVIEW (review pending): blink, broad shoulders with arms up, real eyes, clean tank top, speech shapes (`milo_v5_final`)

File sha256: da6c6a5ae445ba96fe26c92ba5859b5746f013b7c561c89882d0eced9216b4ce

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: Cheer move, arms up in a V, front (palms forward, elbows ben, RENDER 10: detail: Cheer move, arms up, back (shoulders and back skin), RENDER 11: detail: Cheer move, armpit and tank-top armhole, close (bound edge, , RENDER 12: detail: eyes, close: both lids fully closed (blink)

**Claude** (claude-opus-5-5): fix first, 3/10. At rest Milo matches the sheet well in proportions, face, outfit and feet, and the swept hair is the accepted v5 look. The round 3 fixes are not there yet: the closed eyelids still show ragged rims and dark gaps, and in Cheer the armhole floats off the shoulder, skin shards hang from the armpits and a hand sinks into the hair. The tank top also looks speckled and see-through instead of clean cream, so this needs another pass before release.
- major: [14. RENDER 12 detail: eyes, closed (blink)] Closed eyelids and eye openings: The closed lids read as flat skin-coloured patches sitting inside the sockets. Ragged, doubled rim edges overlap the cut opening. A dark crescent gap shows along the top of each socket and a dark line along the bottom. The promised smooth rolled skin rim with the lids tucked under it is not achieved; it looks like cut-out holes with plugs. (evidence: none)
- major: [13. RENDER 11 detail: Cheer armpit and armhole] Tank-top armhole and armpit skin: The armhole binding lifts off and floats above the shoulder as a loose loop. Jagged skin shards hang below the raised arm at the armpit. The neckline binding is doubled and crosses itself at the front. (evidence: none)
- major: [12. RENDER 10 detail: Cheer back] Left hand and hair: The raised left hand passes into the side of the hair mass instead of staying clear of the head. (evidence: none)
- major: [11. RENDER 9 detail: Cheer front] Armpits and neckline: Thin stretched skin strips trail from both armpits down onto the tank top. The neckline edge is wavy and ragged rather than a clean bound edge. (evidence: 2. SOURCE PHOTO 2: front full figure)
- major: [3. RENDER 1 / 5. RENDER 3 / 9. RENDER 7 as painted] Tank top surface: The tank top reads as a speckled, skin-tinted, semi-translucent fabric with orange dots showing through everywhere. The sheet shows a clean, opaque cream-white top. (evidence: 2. SOURCE PHOTO 2: front full figure)
- minor: [5. RENDER 3 front / 10. RENDER 8 rear white] Right armhole side seam: A small loose white fragment of cloth sticks out at the right armhole at the side of the chest. (evidence: none)
- minor: [5. RENDER 3 front painted] Eyes and skin: The eyes have pale, ringed halos around the iris edges. Stray black dots appear on the cheeks, temples and hands. (evidence: 2. SOURCE PHOTO 2: front full figure)

**Gemini** (gemini-3.8-flash): fix first, 3/10. The model has critical rigging and geometry defects. In the blink state, the eyelids do not seat into the sockets, creating glaring open holes into the head mesh. In the Cheer pose, the armpits suffer severe weight-painting failure resulting in torn skin webbing and broken tank top geometry. Additionally, the tank top straps float well off the shoulders in the neutral pose.
- major: [RENDER 12] Eyelids and eye sockets: Severe mesh separation and holes around the closed eyelids; the lid geometry does not seal against the orbital rim, leaving ragged edges and gaping interior voids. (evidence: SOURCE PHOTO 1)
- major: [RENDER 9, RENDER 11] Armpits and shoulder joint: Skin and tank top tear badly when arms are raised in the Cheer pose, creating stretched, semi-transparent skin webbing and broken, jagged mesh gaps at the armpit seams. (evidence: SOURCE PHOTO 1)
- major: [RENDER 5, RENDER 6] Tank top armhole and shoulder strap: The tank top strap floats excessively high off the top of the shoulder, creating a large unnatural gap between the garment and the body in the resting pose. (evidence: SOURCE PHOTO 1 (Right 90 and Left 270))
- minor: [RENDER 1, RENDER 3, RENDER 7] Tank top bottom hem: The lower hem forms a heavy, irregular rolled bead that sits unevenly across the waist instead of lying flat against the shorts. (evidence: SOURCE PHOTO 2)

**OpenAI** (gpt-4.1): fix first, 6/10. The model matches the intended stylized look and proportions, but there are major mesh issues: the armpit/shoulder area tears open in the Cheer pose, and the eyelids leave large holes when closed. Both must be fixed for clean deformation and proper facial animation. Address these before release.
- major: [RENDER 11: detail: Cheer move, armpit and tank-top armhole, close (bound edge, )] Tank top armhole and shoulder/armpit skin: There is a visible gap and mesh tearing in the armpit area where the tank top armhole meets the shoulder/torso, exposing an unnatural hole and jagged geometry. This breaks the intended smooth deformation and violates the requirement for no holes or skin strips in the armpit during arm raises. (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm (shows clean, continuous armhole and shoulder/torso connection in all poses))
- major: [RENDER 12: detail: eyes, close: both lids fully closed (blink)] Eyelids and eye socket: The eyelids do not fully close and leave large, irregular holes with jagged edges, exposing the inside of the head. The rim of face skin is not continuous and the eyelid geometry is visibly broken, which is not present in the reference and breaks the intended look. (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm (shows smooth, closed eyelids with no holes or gaps))
