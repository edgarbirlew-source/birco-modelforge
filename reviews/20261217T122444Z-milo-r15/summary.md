# Release review: Claude, Gemini and OpenAI

2026-12-17T12:25:33.559Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5 arms PREVIEW (review pending): palms forward, bent elbows, clean tank top, Climb move | fix first, 5/10 | fix first, 6/10 | fix first, 8/10 | **needs correction** |

### Lifeucate / Milo v5 arms PREVIEW (review pending): palms forward, bent elbows, clean tank top, Climb move (`milo_v5_arms`)

File sha256: 802ddc6eeb60a95e1dbb4b43353e9b05aa5fe1a32cec811a3a532c6946dd068d

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: Cheer move, arms up in a V, front (palms forward, elbows ben, RENDER 10: detail: Cheer move, arms up, side (shoulder and armpit), RENDER 11: detail: Cheer move, arms up, back (shoulders and back skin), RENDER 12: detail: Wave move, front (forearm up, palm forward, elbow bending)

**Claude** (claude-opus-5-5): fix first, 5/10. Body, face, shorts, feet and the new Cheer and Wave poses (palms forward, bent elbows, shoulders lifting) look good and match the sheet. However, the tank top is still not clean: the armhole and neck bindings are ragged, skin smears through at the armpits when the arms are raised, and red speckles cover the shirt texture. Fix the garment, and include a Climb render next round so the new move can be checked.
- major: [RENDER 10: Cheer side; RENDER 9: Cheer front] Tank top armpit / armhole: With the arm raised, the side of the shirt under the arm shows a skin-coloured, semi-transparent smear with a grey outline where the armhole binding meets the body. This is the same armpit smear the round was meant to fix. (evidence: SOURCE PHOTO 1: Right 90 and Front 0 (plain cream armhole, no skin showing through))
- major: [RENDER 11: Cheer back; RENDER 12: Wave front] Armhole and neckline binding: The armhole edges look ragged and frayed, with jagged fringe at both armpits and along the back neckline, instead of smooth bound edges. (evidence: SOURCE PHOTO 1: Back 180 and Back-right 135)
- major: [RENDER 3: front painted; RENDER 7: rear painted; RENDER 8: rear white] Tank top side seams at the armholes: In the static pose, the armhole binding is broken at the sides. There is a vertical stray strip on the right armhole in front, and the edges are torn or frilled at both sides in the rear shape view. (evidence: SOURCE PHOTO 2: front, full figure)
- major: [RENDER 1, RENDER 3, RENDER 5, RENDER 7 (painted)] Tank top texture: Red and orange speckles are scattered over the whole shirt, front and back. The shirt reads dirty, not plain, and looks like leftover print or bake noise. (evidence: SOURCE PHOTO 1: Front 0 / Back 180 (plain cream shirt))
- minor: [RENDER 3: front painted; RENDER 1: three quarter] Forehead at hairline (viewer's right) and near right ear: There is a small dark brown smudge or tip on the skin at the right hairline, and dark specks beside the right ear and jaw. (evidence: SOURCE PHOTO 2: front, full figure)

**Gemini** (gemini-3.8-flash): fix first, 6/10. The overall character proportions, facial sculpt, hair masses, and base geometry capture the reference sheet well, but the tank top has a broken geometry seam across the left shoulder strap and severe mesh tearing/alpha fringing around the armholes when deformed in the Cheer pose.
- major: [Render 2, Render 4, Render 8] Tank top left shoulder strap: The character's left shoulder strap (viewer's right from front, viewer's left from rear) has an open geometric gap and disconnection right at the shoulder seam, visible in both textured and untextured clay renders. (evidence: Source Photo 1 (Front 0 and Back 180 views) show continuous, clean tank top straps sitting smoothly over the shoulders without cuts or gaps.)
- major: [Render 10, Render 11] Tank top armholes / shoulder seam in Cheer pose: When the arms are raised in the Cheer pose, the armhole trim and shoulder seams tear severely, creating ragged alpha fringes, jagged edges, and texture bleed around the armpit and back of the garment. (evidence: Source Photo 1 (Right 90, Back 180, Underneath) shows clean, solid fabric construction with smooth hems.)
- minor: [Render 1, Render 3, Render 7] Tank top texture: Noticeable reddish/brown stippling and color speckles appear across the front and back fabric surfaces of the tank top instead of a smooth cream finish. (evidence: Source Photo 1 and 2 show a clean, uniform off-white/cream fabric surface.)

**OpenAI** (gpt-4.1): fix first, 8/10. The model matches the intended cartoon style and overall proportions of the Milo master profile, and the new shoulder rig improves the arm and shoulder movement. However, when the arms are raised in the Cheer move, the tank top mesh intersects with the upper arm and shoulder, and the armhole binding distorts and pinches, creating visible mesh tearing and jagged edges. These major issues with the tank top's deformation in raised-arm poses must be fixed before release.
- major: [RENDER 10: detail: Cheer move, arms up, side (shoulder and armpit)] Tank top (armpit area): Tank top geometry is visibly intersecting with the upper arm and shoulder, creating a clear mesh poke-through and tearing artifact when the arm is raised. (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm (shows clean, smooth armholes with no intersection or tearing in any pose))
- major: [RENDER 10: detail: Cheer move, arms up, side (shoulder and armpit)] Tank top (armpit seam): Tank top armhole binding distorts and stretches unnaturally, losing its smooth, rounded shape and creating a jagged edge. (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm (shows a smooth, even armhole seam))
- major: [RENDER 11: detail: Cheer move, arms up, back (shoulders and back skin)] Tank top (back armhole): Tank top back armhole binding is jagged and the mesh appears to be pinching or tearing where the arm meets the body. (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm (shows a clean, undistorted armhole))
- minor: [RENDER 9: detail: Cheer move, arms up in a V, front (palms forward, elbows bent)] Tank top (front armhole): Front armhole binding is visibly stretched and the tank top mesh is not conforming smoothly to the body, with some minor poke-through at the shoulder/armpit transition. (evidence: SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure (shows a smooth, fitted armhole))
