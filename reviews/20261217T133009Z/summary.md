# Release review: Claude, Gemini and OpenAI

2026-12-17T13:31:06.878Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5 with real eyeballs that turn (carved eye openings), shoulder bones, clean tank top, 1.28 m, in layers | fix first, 6/10 | fix first, 6/10 | ready, 9/10 | **needs correction** |

### Lifeucate / Milo v5 with real eyeballs that turn (carved eye openings), shoulder bones, clean tank top, 1.28 m, in layers (`milo_v5_eyes`)

File sha256: 3fe9df60c4a62f0d01cca3931ac2506cab32f74e7d0bbf0423a9944f04e52d9b

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: Run move, mid stride (rig check: face, shoulders, elbows), RENDER 10: detail: face, front, close, RENDER 11: detail: face, three-quarter, close, RENDER 12: detail: forehead and hairline, close (clump removed)

**Claude** (claude-opus-5-5): fix first, 6/10. Body, clothes, hands, feet and the Run pose all look clean and match the sheet; the swept-lock hair is the accepted v5 design. However, the new eyeballs still show a black gap at the outer corner of one eye and pale slivers or rings between the lids and eyeballs, the same issue round 1 flagged. Close the eye openings tightly around the eyeballs (and clean the speckles) before release.
- major: [RENDER 12: detail: forehead and hairline, close] right eye (viewer's right), outer corner: A black crescent gap runs between the eyeball and the lower and outer lid, so the carved eye opening is visibly hollow. This is the dark-gap defect round 1 flagged and it is still present. (evidence: SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure)
- major: [RENDER 10: detail: face, front, close] both eyes, lid rims: A pale greyish ring or strip shows between the lid edge and the eyeball, worst along the upper lid of the left eye and the outer edge of the right eye. Dark specks also sit at the corners, so the eyes read as stuck on rather than set into the lids. (evidence: SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure)
- minor: [RENDER 3: front, as painted] eye sockets: Even at full-figure distance, both eyes show a light outline and black pixel flecks round the eyeball edge, unlike the clean painted lids on the sheet. (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm (Front 0))
- minor: [RENDER 1: three quarter, as painted] near eye and cheek: Dark speckles sit around the eye and on the cheek next to it, which looks like texture bleed at the new eye cut. (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm (Front-right 45))
- minor: [RENDER 12: detail: forehead and hairline, close] front hairline: The hair edge meeting the forehead is ragged, with a light brown smudge and a jagged cut line under the front swoop. (evidence: SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure)
- minor: [RENDER 1: three quarter, as painted] shorts hems and tank top rims: Thin dark fringe pixels run along the shorts leg openings and some trim edges, which looks like texture seam bleed. (evidence: none)

**Gemini** (gemini-3.8-flash): fix first, 6/10. The model matches Milo's general stylization and proportions well, but the candidate cannot pass due to a broken mesh/texture artifact on the character's right upper eyelid, creating an obvious pale tear above the eye. In addition, the tank top trims float off the body with excessive thickness and the leg musculature is sculpted slightly too maturely compared to the source design.
- major: [detail: forehead and hairline, close (Render 12) and detail: face, front, close ] character's right upper eyelid (viewer's left): Visible pale, stretched texture artifact and jagged discolored gap along the upper eyelid margin directly above the eyeball, leaving a noticeable tear/unpainted flaw where the eye opening was carved. (evidence: Source photos 1 and 2 show a clean, solid dark lash line and seamless skin transition along the upper eyelids.)
- minor: [three quarter (Render 1, 2) and side left (Render 5, 6)] tank top armholes and hem: The tank top edges are modeled as thick, heavy tubular rolls that visibly float off the torso and shoulders, creating hollow gaps rather than conforming naturally to the body. (evidence: Source photos 1 and 2 show thin, flat fitted seams resting flush against the skin and shorts.)
- minor: [front (Render 3, 4) and rear (Render 7, 8)] legs and knees: The legs feature overly defined, adult-like muscular cuts around the patella, vastus medialis, and calves, which departs from the soft, youthful proportions of the character. (evidence: Source photos 1 and 2 show smooth, softly contoured child anatomy with minimal muscle separation.)
- minor: [detail: forehead and hairline, close (Render 12)] center forehead hairline: A discolored, smudged texture patch and faint crease remain visible on the forehead skin where the central hair clump was edited out. (evidence: Source photo 2 shows smooth, evenly toned skin across the entire forehead.)

**OpenAI** (gpt-4.1): ready, 9/10. This version of Milo is clean and matches the master profile sheet very well. The new shoulder rig and hairline fix are successful, and the carved eye sockets with real eyeballs look natural in all views. No floating, missing, or broken parts are visible, and the body deforms cleanly in the running pose. Ready for release.

