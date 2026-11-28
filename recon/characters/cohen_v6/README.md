# Cohen avatar v6 (anatomical hands, sharper face)

Library entry `cohen_avatar_v6`. Same head and body shape as v4/v5; v5 is archived, not deleted.

Hands (replaces v5's capsule fingers):
1. `mh_hand_a.py` cuts the left hand, plus 7 cm of forearm, out of the MakeHuman base mesh. Source: `makehumancommunity/makehuman`, `makehuman/data/3dobjs/base.obj`, released CC0 in September 2020 by Data Collection AB, Joel Palmius and Jonas Hauquier. The script scales the hand to Cohen (wrist to middle fingertip about 15.5 cm), brings the spread fingers together, tucks the thumb, adds a relaxed curl with per-segment skinning, and moves it into the wrist frame.
2. `mh_hand_b.py` (Blender) subdivides it twice (Catmull-Clark), triangulates it, and decimates it to 14,000 triangles.
3. `mh_hand_c.py` colours it:
   - skin matched to the face texture, with a pinker palm;
   - knuckle tint, nails, crease occlusion (ray-cast) and soft mottling.
   It then places both hands at the wrists (the right hand is a mirror) and writes the finger joints.

Face: `head_blend6.py` is v5's `head_blend.py` with these changes:
- The smiling front photo (0) is left out of the head.
- The close-up front photo (9) leads the fine detail, but only where it sees the surface well, so there are no grazing-edge marks.
- The under-jaw shadow lift stops softly below the mouth, so it no longer washes out the lips.

Run: `DROP=0 BOOST=9:8 python3 head_blend6.py 9`

Then: `HANDDIR=<v6 dir> NEWHANDS=1 python3 build_static.py tex_v6.png out.glb 35`. After that, `../cohen_v5/rig_build.py` and the v4 anim and export scripts with `RIG=cohen_avatar_rig ARMDOWN=37`.

Known limits:
- The face shape is still the AI build's shape: cheeks a little wide, lips flat.
- The mouth shape is being reworked with the facial animation.
- Sleeve folds are simpler than the real hoodie.
- The top of the head was not photographed.
