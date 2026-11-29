# Animal rig templates v2 — paused 2026-11-29 (Edgar: hold mass asset libraries until credits reset Wed 2026-12-02)

Status: work in progress on branch claude/project-thread-9g4k7u, NOT merged, NOT live. Rig it still uses v1 by default;
v2 only runs with rigModel(..., { engine: 'v2' }).

Built so far
- host/rig-qc.mjs: rig quality check (creases, collapse, stretch, seam tears, ground, foot sliding vs clip speed, loop). Works.
  Baseline (v1 rigs): cr2_black_bear_v4 Run 1093 crease edges, feet 3-5 % under ground; polar bear v1 Run 1489.
- host/rig-templates.mjs: 12 body plans, stances, gaits, joint limits, 160+ species -> template map.
- host/rig-animal.mjs: quadruped/primate/reptile/biped v2 fitting (anatomical knees/hocks, scap/pelvis helpers, toe bones),
  leg IK with ground speed per clip, 27-clip library, surface-diffusion skin weights, writer.
- host/rig-strip.mjs + tools/rig/strip.mjs: remove a rig (keeps jaw as _JAW, morph clips, faceRig) to re-rig.
- tools/rig/render.mjs: proof sheets (three.js in headless Chromium). tools/rig/qc.mjs: QC printout.

Not good yet (do not ship)
- v2 bear (black bear v4 re-rigged) is WORSE on QC than v1: more creases (Walk 3671, Run 6661), idle 288. Suspects: upper-leg
  weights spreading into the body, diffusion too strong, IK sign/pole issues. Feet slide is fixed for gaits (~1.5 % of height).

First steps on resume
1. Render /tmp proof (render.mjs) of re-rigged bear at rest/Idle/Walk/Run; find why Idle creases (weights vs pose).
2. Fix weights/IK until v2 beats v1 on QC for black bear, polar bear, deer, T-rex; then polar bear shoulder before/after.
3. Chain templates (snake, fish, marine, worm), then many-leg/tentacle; bird upright fallback.
4. Validate on pilot builds (pilot thread branch claude/project-thread-lzy4c9), Workbench grouped clip picker, tests, PR.
Facial lane asks: keep 'head' and 'jaw' bones; keep morph targets, 'weights' clips and extras.faceRig on re-rig.
