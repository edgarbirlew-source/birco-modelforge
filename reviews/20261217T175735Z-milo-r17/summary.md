# Release review: Claude, Gemini and OpenAI

2026-12-17T17:58:20.880Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5 arms PREVIEW (review pending): palms forward, bent elbows, clean tank top, Climb move | fix first, 4/10 | fix first, 4/10 | fix first, 7/10 | **needs correction** |

### Lifeucate / Milo v5 arms PREVIEW (review pending): palms forward, bent elbows, clean tank top, Climb move (`milo_v5_arms`)

File sha256: a5da33e4567e89956d744abc542d4b5af70c1f78d79d39c495d0cc6a632fab83

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: Cheer move, armpit and tank-top armhole, close (smooth U arm, RENDER 10: detail: Climb move, one hand reaching high, other knee up, RENDER 11: detail: Cheer move, arms up, back (shoulders and back skin), RENDER 12: detail: tank top armhole and neckline binding at rest, close

**Claude** (claude-opus-5-5): fix first, 4/10. At rest Milo matches the sheet well: proportions, face, clothes, hands and feet are good, and the hair is the approved v5 style. However, the Cheer move still tears and smears the armpit skin through the tank-top armholes on both sides, and Climb shows a lighter version of the same smear, so the arm weights or the skin liner need another pass. Also clean the orange specks off the tank-top neckline.
- major: [RENDER 9 (Cheer move, armpit and armhole close)] Armpit and inner upper arm on the near side: In the Cheer pose the armpit skin is torn and stretched. Streaky, smeared skin texture hangs down inside the armhole in ragged flaps, and the inner arm shows crack-like stretch marks. This is the armpit smear the version was meant to fix. (evidence: SOURCE PHOTO 1 (Milo master profile sheet, 10 views) shows a clean armpit under the tank-top armhole)
- major: [RENDER 9 (Cheer move, armpit and armhole close)] Far shoulder and armhole by the neck: Loose skin-coloured fragments poke out above the tank top near the far armhole and neckline. The far arm's skin is separating from the body. (evidence: SOURCE PHOTO 1 (Milo master profile sheet, 10 views))
- major: [RENDER 11 (Cheer move, back)] Right armhole and armpit from behind: A pale, smeared skin sliver shows through and around the armhole edge where the raised arm meets the torso. The back armpit is not deforming cleanly. (evidence: SOURCE PHOTO 1 (Back 180 view))
- minor: [RENDER 10 (Climb move)] Armpit under the lowered arm: A pale streaked patch shows inside the armhole under the arm, so the same armpit smear appears in Climb. (evidence: SOURCE PHOTO 1 (Front-left 315 view))
- minor: [RENDER 12 (tank top binding at rest, close)] Tank-top front below the neckline: Orange specks remain printed on the cream tank top just under the neck binding. These are leftovers of the removed shirt print or skin bleed. They also show in RENDER 3 and RENDER 1. (evidence: SOURCE PHOTO 2 (front, full figure) shows a plain clean tank top)
- minor: [RENDER 5 (side left, as painted)] Top of the armhole at the shoulder: A bright white sliver shows at the top of the armhole between the binding and the shoulder. It reads as a gap or an unshaded liner. (evidence: SOURCE PHOTO 1 (Left 270 view))

**Gemini** (gemini-3.8-flash): fix first, 4/10. While the static proportions and head sculpt closely capture Milo's design, the rig fails critically during arm elevation: the armpits and lats tear open into jagged, collapsed geometry in the Cheer pose. Additionally, the tank top shoulder straps noticeably float above the shoulders at rest.
- major: [Render 11] armpit and upper back mesh (character's left shoulder/lat): Severe mesh tearing and skinning collapse behind the armpit when arms are raised in the Cheer pose, creating broken, jagged geometry and open holes. (evidence: SOURCE PHOTO 1 (Back 180, Back-left 225))
- major: [Render 9] armpit and inner arm mesh: Skin mesh severely stretches, tears, and distorts under the armpit when the arm is raised, showing broken vertex weights and jagged faceted faces. (evidence: SOURCE PHOTO 1 (Right 90, Front 0))
- major: [Renders 1, 2, 5, 6] tank top shoulder straps: The shoulder straps float high off the shoulders at rest, leaving an unnatural air gap between the cloth and the body mesh. (evidence: SOURCE PHOTO 1 (Right 90, Left 270))
- minor: [Renders 3, 4, 7, 8] tank top bottom hem: The bottom edge of the tank top is modelled as an exaggerated rolled hem flaring outward rather than resting flat against the waist and shorts. (evidence: SOURCE PHOTO 1 (Front 0, Back 180, Front-right 45))

**OpenAI** (gpt-4.1): fix first, 7/10. The model matches the intended design and proportions well, and the new rig fixes the previous shoulder and arm issues. However, the tank top's armhole and armpit region break apart badly when the arms are raised, with visible mesh tearing and liner/outer mesh intersection. This must be fixed for clean deformation before release. The rest of the model is solid and matches the reference.
- major: [RENDER 9: detail: Cheer move, armpit and tank-top armhole, close] tank top armhole and armpit region: Severe geometry tearing and visible mesh intersection inside the armhole when the arm is raised; the tank top liner and outer mesh are colliding and breaking apart, exposing jagged, unfinished geometry. (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm (shows a clean, smooth armhole and armpit in all poses))
- major: [RENDER 11: detail: Cheer move, arms up, back (shoulders and back skin)] tank top armhole and back region: Visible mesh separation and jagged edges at the armhole when arms are raised, with the tank top liner and outer mesh not deforming together, causing an unrealistic and broken appearance. (evidence: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm (shows smooth, continuous tank top edges and clean deformation))
- minor: [RENDER 3: front, as painted] tank top neckline and armhole: Minor: slight waviness and thickness variation in the tank top binding, not as smooth as the reference, but not a major issue for cartoon style. (evidence: SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure)
