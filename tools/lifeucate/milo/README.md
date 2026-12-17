# Milo v5 fix pipeline

`run.sh SRC.glb OUT.glb` turns the Rig-it rigged Milo v5 (Drive: Lifeucate / GLB Files / Milo Rigging /
job-20261214T210458Z-df4d72.glb, sha256 c3eb21f1...) into `host/public/models/data/milo_v5_rigged.glb`
(sha256 5228cdb5...). Same input, same output: the run is deterministic.

| Step | Script | Milo settings |
|---|---|---|
| 0 vertex colours from the texture | vcol.py | none |
| 1 head and neck weights | head_weights.mjs (copy of PR #757 stabilizeHead) | band 0.31 to 0.40 m, model units |
| 2 bone-heat weights | heat_weights.py (Blender 4.5.3 bpy) | bone tails set to the child heads first (the glTF import points hand and foot bones the wrong way, which gave chest skin thigh weight) |
| 3 arm weights | apply_arm_weights.py | only vertices with arm influence and below 0.31 m; fades into the head band |
| 4 forehead clump | forelock.py | components 1221, 1244, 28301 (the lock hanging on the forehead) are pulled toward their root on the hair mass (MILO_LOCK=shrink, MILO_SHRINK=0.3), so no hole or torn edge is left; forehead skin smoothed (MILO_SMOOTH=8); forehead texture inpainted; brown smear beside the inner brows filled from nearby skin (MILO_BROWLUM=70, MILO_SKINCUT=0.55); the lock's ridge is flattened out of the normal map. MILO_LOCK=drop is the round 1 behaviour |
| 5 layers | split_parts.py | texture colour classes (HSV), smoothed over the mesh: body, hair, top, bottoms; brows and eyes stay on the body |
| 6 closet | closet.py | bald = hair pulled onto a skull ellipsoid (centre 0.005, 0.555, -0.005; radii 0.207, 0.225, 0.218); no top = tank area 1.5 mm inward in skin colour |
| 7 scale | scale.py | sheet height / model height (1.28 / 1.699); baked into vertices, joints, inverse binds and translation keys |

`measure.py A.glb B.glb` prints torso drift and collapsed or stretched triangles per move.

Milo-specific numbers (band heights, component ids, skull ellipsoid) must be re-measured for another character.

Review pictures: `MF_CHROMIUM=... python3 render_review.py OUT.glb BEFORE.glb DIR` writes the detail_*.render.jpg files (Run first, so the review always sends it), labels.json for renders.json, and the library thumb, turnaround, moves, closeups and before/after pictures.

## Round 5 (Edgar, Dec 17): Cheer arms, glasses, face controls

- `clip_twist.py IN OUT [MAX_DEG=20] [bones]` (run.sh step 8): splits every upperarm/forearm rotation key into swing and twist about the bone and caps the twist. Cheer had 81-91 degree twists that wrung the shoulders into a candy wrapper.
- `facerig.py IN OUT` (step 9): finds the painted eyes (white sclera) and the painted mouth line (sampled from the texture), subdivides the mesh once around them (`FACE_SUBDIV`), and adds 22 ARKit-named morph targets as sparse accessors: eyeLookIn/Out/Up/Down per eye (iris slides inside the opening), jawOpen (lower lip and chin drop, the painted line widens), mouthSmile/mouthFrown per side, browInnerUp, browOuterUp and browDown per side. It also adds empty `eye.L` / `eye.R` nodes under the head bone and `faceRig` extras (`look: 'morph'`). Eyelids (eyeBlink, eyeSquint per eye, a separate `eyelids` mesh) are off by default since Dec 17 (owner chose to ship without blink: painted eyes with no eyeballs made the closed lids read as flat discs); `FACE_LIDS=1` adds them back. jawOpen also slides out a separate `mouth` mesh (dark opening, lip-red rim, tongue hint; follows smile/frown) over the painted lip line, folded behind the upper lip at rest; `FACE_MOUTH=0` leaves it out. Brows move with a rigid core (brow + paint round it) and a wide soft band; hair at the hairline and temples is held still.
- Workbench: `face-rig.js` drives the eyeLook* shapes from the look sliders; `mf-dress.js` seats glasses on the eye nodes (not the centre of the head + hair mass).
- `render_review.py` adds Cheer front/back and a face-moves sheet; `chibi_view.html` takes `cfg.morph` ({name: weight}).

## Round 10 (Dec 17): arms that move like a person's
- `arm_rig.py IN OUT` (step 10): adds `shoulder.L` / `shoulder.R` (collarbone) bones between the chest and the upper arms, moves the skin on top of the shoulders to them, hands up to 30 degrees of every big arm lift to them in all clips, and rebuilds Wave and Cheer from aims: palms forward, elbows bent and moving, wrists following a beat late. The palm faces along the elbow hinge, so palm direction and elbow bend are set together. `PALM_OUT` (default 0.45) turns the Cheer palms a little outward (less upper-arm spin).
- `armpit_paint.py IN OUT` (step 11): repaints texels in the armpits, inner arms and tank-top sides that are darker than their surface (baked arms-down shadow) with that surface's colour.
- `tank_shell.py` (used by garment.py): `build()` wraps source surfaces with a ray grid from inside the chest and cuts a tank top out of it (hem, two armhole ellipsoids, neck ellipsoid; TANK_* settings); TANK_FILL=1 fills rays that missed, for the armpit web.
- `garment.py IN OUT` (step 11b): remakes the tank top as a clean garment: plain shirt colour (no texture), simplified with pyfqmr (edges kept), edges smoothed and lifted off the skin, edge skin weights smoothed, a round binding along armholes, neckline and hem, a liner inside (skin colour under the arms, shirt colour elsewhere), the body's own ragged hole edge under the shirt smoothed and tucked under, and shirt print on the skin next to it repainted skin. Since round 17 the top itself is cut fresh by `tank_shell.py` (smooth U armholes, scoop neck, level hem; no arm weight below the straps) and an armpit web of skin fills the armpit under each armhole. Milo: whole file 96,482 triangles.
- `climb.py IN OUT` (step 11c): adds a Climb clip (1.6 s loop): hand over hand (upper arm 100-150 degrees, elbow 15-95, palm to the wall), the other knee up (thigh 60, knee 95), lean in, look up, hips rise on each pull. Needs the shoulder bones from `arm_rig.py`.
- `pose_check.py GLB SHEET_H` (step 12): the gate. Fails a character before review on height, missing shoulder bones, stiff elbows or palms down/out in Wave and Cheer, arm lift over 140, arm twist over 80 (upper) / 30 (forearm), missing or misplaced eye anchors, missing face shapes, hair hanging on the forehead. The previous Milo (milo_v5_face) fails 4 of these; milo_v5_arms passes all 25.
- Lessons for every character: see `tools/lifeucate/LESSONS.md`.

## Real eyes (Dec 17): eyeballs that turn, lids that blink
- `eyeballs.py IN OUT` (run.sh step 11d, the last step on the body): finds each painted eye opening from the texture (white sclera, dark iris and lash line, sampled onto a 0.25 mm grid), fits the rim plane and an eyeball ellipsoid behind it, cuts the face exactly along the rim, removes the skin inside and lines the hole with a dark `socket` mesh. Adds an `eyeSocket.L/R` node under the head bone with `eyeball`, `lidUpper`, `lidLower` and `socket` meshes. The eyeball texture takes the iris colour from the paint (shared by both eyes) and keeps the painted gaze as its rest turn. The body's eyeLook*/eyeBlink*/eyeSquint* shapes are removed; `faceRig` gets `look: 'node'`, `lookNodes`, `lookAxes` and `nodeControls` (eyeBlink/eyeSquint per eye turn the lid nodes). Face morphs fade to zero at the cut. `EYE_DEBUG=dir` saves the detected openings.
- Defaults after the owner's Dec 17 12:53 PM notes (thicker irises, flush sockets, visible lids): `EYE_Q=0.3` (bigger, flatter-fronted eyeballs that sit flush), `EYE_IRIS=1.2` (iris 1.2x the painted one, smaller pupil), blink on (`EYE_BLINK=0` turns it off), lower lid visible along the bottom of the opening, `EYE_LASH=5` degree lash line on the upper lid's edge with skin above it. `faceRig.lookScale` per eyeball scales look angles so big eyeballs don't swing the iris out of the opening.
- Workbench `face-rig.js` and `chibi_view.html` drive `lookNodes` and `nodeControls`; `pose_check.py` adds a 'real eyes' check; `render_review.py` shows blink, wink, look and squint when the file has real eyes.

## Shoulders and lids (Dec 17, owner: blink + "shoulders squeeze in or shrink up")
- `shoulders.py IN OUT` (run.sh step 11c2, after climb.py, before eyeballs.py): the tank top's armhole edge takes part of the arm's
  motion (`SH_EDGE_ARM`, default 0.7; upper arm at the bottom of the armhole, shoulder bone on the strap) and the rest of the shirt
  within `SH_SHIRT_R` (0.75 S) of a shoulder joint gets harmonic weights; the binding and armpit web take the nearest shell weights;
  liner and armpit web sink `SH_SINK` (0.02 S) deeper. Body skin within `SH_R` (0.55 S) of a shoulder joint: its open edge and skin
  under the shirt take the shirt's weights, the rest is a harmonic field, blended to the shirt's weights near the shirt
  (`SH_BLEND0/1`). Skin triangles hidden under the shirt at rest (normal test + five rays blocked by the shirt) are dropped (`SH_DROP=0`
  keeps them). Same vertices, so face shapes and later steps are untouched. Milo: shoulder skin stretched past 3x in Cheer 397 -> 101.
- `eyeballs.py`: socket lip is skin (dark only along the top, `EYE_LIP_LASH` 0.35; `EYE_SKIN_LIP=0` = old dark lip), lid shading
  rounds towards the corners, squint = upper lid 35% of the blink + lower lid 7 degrees up.
- `pose_check.py`: 'shoulder skin (Cheer / Climb / Wave)' checks (limit `SHOULDER_TEAR`, 150).
