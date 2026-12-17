# Speech mouth shapes (visemes) and Say a line

For every Lifeucate character that has face controls (`milo/facerig.py`: jawOpen, smile, frown, brows, mouth piece).
Free, CPU only, nothing character-specific: sizes come from the file's own mouth piece and jawOpen shape.

| File | What it does |
|---|---|
| `visemes.json` | the 15 speech mouth shapes (sil, PP, FF, TH, DD, kk, CH, SS, nn, RR, aa, E, I, O, U, the Meta / Oculus lip-sync set), each a mix of ARKit-named shapes. Single source: `host/public/mf-visemes.mjs` has the same table and `host/test-visemes.mjs` checks they match |
| `visemes.py IN OUT` | adds mouthFunnel, mouthPucker, mouthStretchLeft/Right, mouthPressLeft/Right, mouthRollLower to the body (and funnel, pucker, stretch to the mouth piece, so the opening narrows and rounds), then bakes `viseme_sil` .. `viseme_U` (VISEME_BAKE=0 skips) and writes the table into the body's `faceRig.visemes`. Rest shape untouched, no triangles added. `milo/run.sh` step 11e |
| `speech_review.py GLB OUTDIR` | review pictures: the 15 shapes front (4 x 4 sheet), six from three-quarter, the single new shapes alone and with jaw open |

Workbench (`host/public/mf-say.js` + `mf-visemes.mjs`): when a face has these shapes, the Say box drives them from the typed
words: spelling to mouth shapes, a timeline (vowels 0.12 s, consonants 0.07 s, pauses at , and .), fitted onto the talking parts
of the sound (our voice engine's line or the person's own sound file), loudness on top so the mouth shuts in silences; brows lift
at the start of each sentence, on stressed words (CAPITALS, *stars*, !) and at the end of a question. Mouth only plays the line
with no sound (free, works with the voice engine off). Faces without the shapes keep the older loudness-only mouth.

Lessons (Milo, Dec 17):
- Narrowing must be full across the mouth width and fade over the cheeks; a soft radial weight left the corners where they were and pucker read as nothing.
- Keep the upper reach short (0.3 x half width above the line): the first version pinched the nostrils.
- Funnel / pucker must not part the lips on their own: that stretches the painted lip line into a smear. They open the middle with a share of jawOpen instead, so the mouth piece comes out.
- The mouth piece needs the same tangent slide (tdz) as the lips, using the lip surface's normals, or the lips pass in front of it and show skin bars inside the opening.
- Round 1 (Claude 6): facerig.py's jawOpen creased one cheek (smoothed here, lips pinned, JAW_SMOOTH=30 passes) and its mouth piece rested 2-4 mm behind the lips, so a part-open mouth showed lip-skin shards across the opening, already in milo_v5_face. visemes.py now rests the piece 0.15 mm under the surface (PIECE_LEAD=1), same open position. The piece's speech moves are the body's own moves at that spot, so lips and piece never cross.
