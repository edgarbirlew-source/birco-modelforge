# Release review: Claude, Gemini and OpenAI

2026-12-04T04:45:47.332Z

| Model | Claude | Gemini | OpenAI | Result (2 of 3 ready = release) |
|---|---|---|---|---|
| Cohen v3 · his face on a clean kid body (candidate) | fix first, 5/10 | fix first, 4/10 | ready, 9/10 | fix first (1 of 3 ready) |

### Cohen v3 · his face on a clean kid body (candidate) (`cohen_talk_v3`)

Pictures: extra 1_body_front_34_side_back.jpg, extra 2_neck_shoulders.jpg, extra 3_moves_hands_legs_shoes.jpg

**Claude** (claude-opus-5-5): fix first, 5/10. The body, outfit, hands, wrists, shoes and moves all look clean and believable. The tank straps and neckline hold up well, even in Cheer. The head-to-neck join is still not finished: there are torn edges behind both ears, a hard wavy skin line over the hair at the nape, floating hair slivers and a pale sliver on the ear, so fix those before showing it in the viewer.
- major: Head join behind the ears: In the 'behind the right ear' and 'behind the left ear' close-ups, the skin edge under the ear lobe and along the hairline is jagged and torn. Small skin-coloured and dark flecks stick out where the scan surface is tucked under the base skin, so it reads as a cut-out patch.
- major: Nape and hair underside: In 'neck back' and 'nape close', the base neck skin ends in a hard, wavy line laid over the hair. The hair then stops abruptly in a flat bowl edge instead of thinning onto the neck. Loose hair-coloured slivers float beside the neck on the left side.
- major: Ear tops: A pale white or grey sliver shows at the top or back of the right ear in 'neck front', 'under the chin' and 'Talk, jaw open'. It looks like a piece of geometry or backface poking through.
- minor: Face to neck skin tone: The face is still slightly pinker and lighter than the browner neck and body. The difference is most visible in 'neck front' and 'under the chin', where a faint tone step shows across the jaw.
- minor: Neck proportions: The neck reads a little long and narrow under the fitted head in the close-ups and side view, which adds to the 'head placed on top' look.
- minor: Shoe heels: In 'shoes, back', small grey vertical bits are visible at the heel of each sneaker near the sole, like stray geometry or a texture seam.
- minor: Hairline at temples/sides: The hair silhouette ends in a hard clipped edge over the ears in the profile views rather than softening, so it looks like a helmet.

**Gemini** (gemini-3.8-flash): fix first, 4/10. The attempt to graft the scanned head onto the CC0 base body is not yet seamless. Noticeable jagged mesh flaps, detached geometry, harsh texture seams around the jaw and nape, and poor wrist topology must be cleaned up before this model is ready.
- major: Neck and jaw join: Obvious jagged seams, overlapping mesh edges, and loose/floating geometry fragments visible along the jawline and beneath both ears (most prominent in 'under the chin' and 'neck front').
- major: Head and neck texturing: Stark demarcation between the detailed, photo-sourced face texture and the flat, untextured, uniform skin tone of the neck and torso.
- major: Hairline / Nape: The transition from the hair to the nape of the neck terminates in an abrupt, scalloped cut-off with no soft blending or natural hair edge.
- minor: Wrist: Sharp pinching and an unnatural angular bump on the outer wrist joint seen in the closeup hand view.
- minor: Mouth interior: In the open-jaw talking pose, the inner mouth is flat and dark with rudimentary, blocky teeth, while deformation around the mandibular angle stretches awkwardly below the ear.

**OpenAI** (gpt-4.1): ready, 9/10. This version is a strong improvement: the head-to-neck join is smooth and seamless from all angles, with no visible tears, holes, or mismatched patches. The skin tone is consistent from face to body, and the tank top and shorts fit well and stay clean in all poses. Hands, wrists, ankles, and shoes are all well-formed and proportional. The avatar looks believable and moves naturally. Ready for release.

