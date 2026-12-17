# Release review: Claude, Gemini and OpenAI

2026-12-17T05:45:53.409Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5, shoulder bones, natural Wave and Cheer, face controls, 1.28 m, in layers | fix first, 6/10 | fix first, 7/10 | ready, 10/10 | **needs correction** |

### Lifeucate / Milo v5, shoulder bones, natural Wave and Cheer, face controls, 1.28 m, in layers (`milo_v5_arms`)

File sha256: 0dce0e31cffadfdb6afca8e4b15b5eec6d0743a46c865ba77058bfb7caa00bb8

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: Cheer move, arms up in a V, front (palms forward, elbows ben, RENDER 10: detail: Cheer move, arms up, side (shoulder and armpit), RENDER 11: detail: Cheer move, arms up, back (shoulders and back skin), RENDER 12: detail: Wave move, front (forearm up, palm forward, elbow bending)

**Claude** (claude-opus-5-5): fix first, 6/10. In the standing views Milo matches the master sheet well, and the Wave pose with the forearm up, palm forward and elbow bent reads correctly. The Cheer pose still shows a stretched orange skin smear down the side of the tank top under the raised arm, plus texture bleeding at the armpits. This is exactly the problem this version claims to fix, so it needs correcting before release. No Run render was supplied, so the Run deformation the brief asks about could not be checked.
- major: [12. RENDER 10: Cheer move, arms up, side] Armpit and side of tank top under the raised arm: A long orange, skin-coloured smear runs from the armpit down the side seam of the tank top. The armhole edge is stretched and pulled down. The baked armpit shadow and pinching that this version was meant to fix are still clearly visible when the arm is raised. (evidence: 1. SOURCE PHOTO 1, Right 90 and Left 270 views (clean cream top side, no streak))
- minor: [11. RENDER 9: Cheer move, arms up in a V, front] Both armpits at the tank top armholes: Whitish blotches of the tank top texture bleed onto the armpit skin, with ragged edges where the top meets the stretched skin. (evidence: 1. SOURCE PHOTO 1, Front 0 view (clean armhole edge))
- minor: [13. RENDER 11: Cheer move, arms up, back] Viewer's left hand next to the head: The raised hand sits right against the side of the hair mass and looks as if it is touching or clipping into it. The two arms read asymmetric from behind compared with the V in the front view. (evidence: none)
- minor: [3. RENDER 1: three quarter, as painted] Tank top shoulder strap and neckline (viewer's left shoulder): Strap edge shows a frayed, jagged white texture seam where the top meets the skin. (evidence: 2. SOURCE PHOTO 2: front, full figure (clean strap edges))
- minor: [5. RENDER 3: front, as painted] Neck below the viewer's right ear: A small dark stray mark or hair fragment sits on the jaw and neck line. (evidence: 2. SOURCE PHOTO 2: front, full figure)

**Gemini** (gemini-3.8-flash): fix first, 7/10. The model closely matches the Milo master profile in proportions, facial expression, and general outfit styling, and the new shoulder deformation works well in the posed views. However, messy white texture bleeding onto the skin around the tank top armholes and armpits looks unfinished and must be cleaned up before release.
- major: [Render 1, Render 3, Render 7, Render 9, Render 10, Render 11, Render 12] torso / tank top armholes and armpits: White texture from the tank top smears and bleeds heavily onto the skin around the armhole borders, shoulders, and deep into the armpits, creating messy white fringe and paint blotches on the flesh. (evidence: Source Photo 1 (all turnaround views) and Source Photo 2 show sharp, clean garment edges with clear separation between the white tank top and smooth skin tone.)
- minor: [Render 1, Render 3] forehead / brow: Slight dark smudge and uneven skin texture remain on the forehead above the right eyebrow near the hairline. (evidence: Source Photo 2 shows clean, smooth skin tone across the forehead without dark shading artifacts under the hairline.)

**OpenAI** (gpt-4.1): ready, 10/10. This model is a faithful and clean match to the Milo master profile sheet. The proportions, face, hair, and clothing all align with the intended stylised look. The new rig fixes for the arms and shoulders work well, with no visible pinching or deformation in the posed renders. No issues found—ready for release.

