# Real-person face rig (first test: Cohen, private)

Turns a photo avatar's head into an animatable face: clean loop topology around eyes, lips and jaw,
29 ARKit-named morph targets, eye nodes that rotate, teeth, tongue and inner mouth, and clips retargeted
from a phone video tracked locally with MediaPipe Face Landmarker. CPU only, no paid GPU, no external AI service.

**No source photos, video, frames, renders or output GLBs are kept in git.** They live in a private work folder
(`/home/claude/work` in the build container) and the output is handed over privately (Uploads screen or Workbench "Open file").

Order: `track.py` (clip -> landmarks + blendshapes) · `s1_landmarks.py` (smooth head, find landmarks on the avatar) ·
`s2_patch.py` (canonical face mesh -> subdivided loop patch fitted to the head, lip closure/volume) ·
`s3_assemble.py` (overlap seam: cut the old face under the patch) · `s4_face.py` (lid/lip rims, UVs, texture from the front photo) ·
`s5_rig.py` (morph targets) · `s7_anim.py` (clip retarget + audio sync check) · `s6_build.py` (writes the GLB with `gltfw.py`).

Needs: numpy, scipy, trimesh, open3d, opencv-python, mediapipe (+ `face_landmarker.task`), Pillow, pygltflib.

The Workbench shows face sliders for any model with a `jawOpen` morph and `eye.L`/`eye.R` nodes (`host/public/workbench/face-rig.js`).
Note: three.js strips dots from node names on load (`eye.L` -> `eyeL`); the Workbench matches both.
