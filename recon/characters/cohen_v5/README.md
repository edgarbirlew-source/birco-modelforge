# Cohen avatar v5 (hands with fingers, even face colour)

Library entry `cohen_avatar_v5`. Same head and body shape as v4 (see `../cohen_v4/`); v4 stays unchanged.

What changed and how (CPU only, $0):
1. `head_blend.py` repaints the head area of the v4 texture. Each photo's colour is gain-matched to the front photo (photo 11) with a smooth low-frequency band, then blended in two bands: broad colour with wide soft weights, fine detail only where a photo sees the skin nearly head-on. Dark under-chin samples (surface facing down) are dropped, uncovered texels are filled from neighbours, and skin-coloured spots on the hood are replaced. This removes the hard colour edge between the front and side photos and the dark patch under the jaw.
2. `hands_build.py` (Blender) builds both hands: wrist stub that runs up inside the sleeve cuff, palm, thenar pad, four fingers with three phalanges each (relaxed curl), a three-segment thumb, knuckles and nails as vertex colours. Voxel-unioned, smoothed, 11,000 triangles per hand. Writes the finger joint positions.
3. `build_static.py` (system python3, `NEWHANDS=1`) assembles the static A-pose model with the new hands and writes the joints, including 30 finger joints.
4. `rig_build.py` (Blender) builds the armature: the 17 Season 1 bones unchanged plus thumb1-3, index1-3, middle1-3, ring1-3, pinky1-3 per side; hand weights by distance to the finger segments.
5. Moves and export: `../cohen_v4/` anim and export scripts with `RIG=cohen_avatar_rig ARMDOWN=37`.

Known limits: the mouth is being reworked separately with the facial animation; hands are built shapes, not from photos; sleeve folds are simpler than the real hoodie; the top of the head was not photographed.
