# Release review: Claude, Gemini and OpenAI

2026-12-17T13:12:05.943Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5 with real eyeballs that turn (carved eye openings), shoulder bones, clean tank top, 1.28 m, in layers | fix first, 5/10 | fix first, 6/10 | ready, 9/10 | **needs correction** |

### Lifeucate / Milo v5 with real eyeballs that turn (carved eye openings), shoulder bones, clean tank top, 1.28 m, in layers (`milo_v5_eyes`)

File sha256: d26dbe2f4172ee7b54a59741496aca6cd221571c73d463cfb7bef7397ef9e244

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: Run move, mid stride (rig check: face, shoulders, elbows), RENDER 10: detail: face, front, close, RENDER 11: detail: face, three-quarter, close, RENDER 12: detail: forehead and hairline, close (clump removed)

**Claude** (claude-opus-5-5): fix first, 5/10. The body, clothes, proportions and the Run pose all look good, and the shoulders deform cleanly mid-stride. However, the new eyeballs leave visible dark gaps and grey outline rings in the sockets and lack a lash line, so Milo's face looks startled and unfinished next to the sheet. Fit the eyeballs and lids so the sockets close cleanly, remove the rim fringe, and tidy the hairline before release.
- major: [RENDER 12 (forehead and hairline close), RENDER 10 (face front close)] eyeballs and eye sockets: The eyeballs do not fill the carved openings. Black crescent gaps show between the lid and the ball, worst at the upper inner corner of his left eye (viewer's right) and the outer edge of his right eye. Each eye is also ringed by a grey/silver fringe, so it reads as a googly insert rather than a painted cartoon eye. (evidence: SOURCE PHOTO 2 (front, full figure): the eye whites meet the lids cleanly, with no gaps or outline)
- major: [RENDER 3 (front, as painted), RENDER 1 (three quarter, as painted)] eye rims: At normal viewing distance each eye shows a bright white/grey outline ring and dark edge notches around the socket. These are clearly visible artefacts. (evidence: SOURCE PHOTO 1 (Front 0, Front-left 315))
- major: [RENDER 10 (face front close), RENDER 11 (face three-quarter close)] upper lids / lash line: There is no dark upper lash line or soft lid shape above the eyes. With the white ring showing all round the iris, the expression reads wide-eyed and startled instead of the sheet's warm, lidded look. (evidence: SOURCE PHOTO 2 (front, full figure))
- minor: [RENDER 12 (forehead and hairline, close)] front hairline under the swoop: The edge where the hair meets the forehead is ragged and torn-looking, with brown texture bleeding onto the skin at the centre and right of the hairline. (evidence: SOURCE PHOTO 2 (front, full figure): clean hairline)
- minor: [RENDER 7 (rear, as painted)] nape of the hair: There is a very dark, muddy patch where the hair meets the neck. (evidence: SOURCE PHOTO 1 (Back 180))

**Gemini** (gemini-3.8-flash): fix first, 6/10. While the character's facial likeness, proportions, and basic rigging deform well in motion, the newly carved eye socket does not fit snugly to the eyeball mesh, leaving an open interior gap visible beneath the upper eyelid in angled views. Additionally, the armholes of the tank top mesh float rigidly away from the torso with large visible gaps under the arms instead of conforming to the body.
- major: [RENDER 5, RENDER 6, RENDER 1, RENDER 2] Tank top armholes: The armhole borders/straps of the tank top form rigid, protruding hoops that float significantly away from the torso and armpit areas with clear daylight visible behind them, rather than fitting snugly against the body as depicted in the reference. (evidence: SOURCE PHOTO 1 (Right 90, Left 270) and SOURCE PHOTO 2)
- major: [RENDER 12] Right eye / upper eyelid margin: The carved socket for the right eye (viewer's left) does not seat flush against the inserted eyeball sphere, resulting in an open gap/crescent void between the upper eyelid edge and the sclera when viewed from slightly below. (evidence: SOURCE PHOTO 1 (Underneath, Front 0) and SOURCE PHOTO 2)
- minor: [RENDER 3, RENDER 4, RENDER 5, RENDER 6] Tank top waist hem and collar trim: The bottom hem and collar opening of the tank top have an oversized, thick tubular rolled piping that protrudes heavily from the fabric surface, whereas the source reference features standard flat, fitted hems. (evidence: SOURCE PHOTO 1 (Front 0, Right 90) and SOURCE PHOTO 2)
- minor: [RENDER 12] Forehead skin / hairline: Visible dark baked shadow/staining artifacts remain on the forehead skin directly beneath the root of the central hair clump. (evidence: SOURCE PHOTO 2)

**OpenAI** (gpt-4.1): ready, 9/10. This is a strong, clean update of the Milo v5 model, with the new eyeballs and rig improvements working as intended. The proportions, face, and outfit match the reference very well. Only minor differences remain in the eye openings and hairline, but these do not affect the overall quality or recognisability. Ready for release.
- minor: [RENDER 3: front, as painted] eyeballs: The new carved eyeballs are slightly more prominent and round than the painted eyes in the source, making the eye openings appear a bit larger and more pronounced than the original design. (evidence: SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure)
- minor: [RENDER 12: detail: forehead and hairline, close (clump removed)] hairline: The transition between the hair and forehead is slightly less soft and more abrupt than in the painted reference, but the stray lock is now correctly removed and the skin is clean. (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm)
