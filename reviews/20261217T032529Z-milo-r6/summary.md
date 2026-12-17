# Release review: Claude, Gemini and OpenAI

2026-12-17T03:26:20.048Z

| Model | Claude | Gemini | OpenAI | Gate (any major finding or missing reviewer blocks) |
|---|---|---|---|---|
| Lifeucate / Milo v5, rig fixed, face controls, 1.28 m, in layers | fix first, 6/10 | fix first, 6/10 | ready, 10/10 | **needs correction** |

### Lifeucate / Milo v5, rig fixed, face controls, 1.28 m, in layers (`milo_v5_face`)

File sha256: aae0256768c47ecbac8b2086f668d189868e2f6f3f3e01159598b2175ce222d0

Gate: **needs correction**

Source photos sent: SOURCE PHOTO 1: reference: Milo master profile sheet: 10 views, 128 cm, SOURCE PHOTO 2: reference: Milo master profile sheet: front, full figure

Renders sent: RENDER 1: three quarter, as painted, RENDER 2: three quarter, neutral white, shape check, RENDER 3: front, as painted, RENDER 4: front, neutral white, shape check, RENDER 5: side left, as painted, RENDER 6: side left, neutral white, shape check, RENDER 7: rear, as painted, RENDER 8: rear, neutral white, shape check, RENDER 9: detail: face controls: neutral, blink, eyes look left and up, wink, , RENDER 10: detail: Cheer move, arms up, front (arm twist check), RENDER 11: detail: Cheer move, arms up, back (shoulders), RENDER 12: detail: glasses and sunglasses as the Workbench dress room fits them

**Claude** (claude-opus-5-5): fix first, 6/10. The body, clothes, Cheer arm pose and glasses fit all look clean and match the Milo sheet well, and the arm and armpit fixes work. The new blink and wink eyelids are flat round discs floating over the eyes with hard edges and shadow rims, which reads as broken. Rebuild those eyelid shapes so they wrap the eyeball and blend into the skin, and consider strengthening the jaw-open shape and cleaning the forehead fleck before release.
- major: [11. RENDER 9 (face controls: blink, wink)] eyelids: When closed, the eyelids are flat skin-coloured discs pasted over the eye area. They have hard circular outlines and a dark shadow crescent along the lower edge. They do not follow the brow or cheek curvature or blend into the surrounding skin, so they read as stuck-on patches rather than closed eyes. (evidence: none)
- minor: [11. RENDER 9 (face controls: happy)] mouth / jaw open: The 'happy (jaw open)' shape barely opens the mouth. It only widens the lip line with a red smear, so no open mouth or inner mouth reads. (evidence: none)
- minor: [11. RENDER 9 (face controls: cross)] forehead at the hairline, upper right: A small dark brown fleck or crack appears on the skin just under the hair at the upper right of the forehead in the cross expression. It looks like leftover hair texture or geometry. (evidence: 2. SOURCE PHOTO 2 (front, full figure))
- minor: [5. RENDER 3 (front, as painted)] eyes: In the full-figure front render the pupils look slightly diverged, giving a mildly wall-eyed look. The sheet shows both eyes looking forward together. (evidence: 2. SOURCE PHOTO 2 (front, full figure))
- minor: [7–8. RENDER 5/6 (side left)] hair crown: A few clump tips on top of the head stick up as sharp horn-like spikes. These break the soft, rounded silhouette of the sheet's hair. (evidence: 1. SOURCE PHOTO 1 (Left 270 / Right 90))

**Gemini** (gemini-3.8-flash): fix first, 6/10. Milo's base proportions, head sculpt, and stylised clothing match the concept well in the resting pose, but major rigging and deformation flaws prevent release: the Cheer pose tears open a visible hole under the right armpit, and the directional eye controls warp the eyeballs into deformed ovals rather than rotating cleanly. Additionally, a persistent brown texture smudge remains on the forehead.
- major: [RENDER 10 (detail: Cheer move, arms up, front)] Right armpit (viewer's left): Severe mesh tearing and stretching creating an open dark hole/void under the armpit where the tank top and arm meet (evidence: SOURCE PHOTO 1 and 2 show continuous, cleanly modelled anatomy without mesh gaps or tears)
- major: [RENDER 9 (detail: face controls, 'look left and up')] Eyes / pupils: The eyes warp and squish into irregular elliptical shapes when looking up and left instead of maintaining rigid spherical form and circular iris proportions (evidence: SOURCE PHOTO 1 (Front 0 and detail views) shows perfectly circular irises and spherical eyeballs)
- minor: [RENDER 1, RENDER 9, RENDER 12] Forehead skin texture: A dark brown smudge/dirty texture artifact remains visible on the forehead just above the right eyebrow (viewer's left) (evidence: SOURCE PHOTO 1 and 2 show a completely smooth, clean peach-toned forehead with no brown spotting or shadow bake marks)
- minor: [RENDER 9 ('blink' and 'wink')] Eyelids: The closed eyelids appear as flat, bulbous protruding patches lacking natural fold lines or integrated stylised lashes (evidence: SOURCE PHOTO 1 shows defined upper eyelid creases and distinct lash lines)
- minor: [RENDER 12 (glasses, three-quarter side)] Glasses temple / fit: The temple of the glasses extends completely straight back into empty space above the ear without hooking or resting on the ear cartilage (evidence: SOURCE PHOTO 1 (Right 90) shows ear position and height relative to eye level)

**OpenAI** (gpt-4.1): ready, 10/10. The model matches the reference sheet very well in all key aspects: proportions, face, hair, hands, feet, and clothing. The rig fixes are effective: arms and shoulders deform cleanly in the Cheer pose, and glasses now sit correctly on the face. Face controls and expressions look natural and match the intended style. No visible geometry, rigging, or deformation issues were found. Ready for release.

