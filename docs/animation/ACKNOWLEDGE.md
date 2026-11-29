# Acknowledge motion prototype

Work order 18 requests reusable gestures with retargeting and real export checks. This 1.2-second in-place clip gives a standing character two subtle nods and a slight glance. The gate status is an unreviewed prototype. The files carry original animation and the named skeleton hierarchy only. Use the profile for its matching rest rig before retargeting to a different profile.

The existing ModelForge Blender clip builder in `recon/characters/cohen_v4/anim.py` generated the clip on local scratch copies of the current Season 1 Cohen and Dumpy v2 rigs. The two variants are the same motion, with joint rest transforms specific to each target. The source rigs were decoded with ModelForge's GLB engine for Blender 4.3.2, then copied into temporary scenes. The export stripped meshes and materials before creating the standalone GLB and BVH files.

- `library/animation/prototypes/acknowledge/` holds two GLB and two BVH files plus measured evidence and SHA-256 hashes.
- Khronos glTF Validator reported 0 errors and 0 warnings for both animation-only GLBs. Three.js r160 loaded each as a 51-track clip and played back the authored contact and head motion.
- Blender reimported both BVHs and both disposable skinned GLBs. Sampled head travel was 12.32 to 12.37 degrees. Both feet and hips had 0 m displacement in sampled frames. The measured opening and ending head poses matched on both rigs.
- Both feet retain their starting positions throughout the clip. Starting stance and bind orientation come from the target character profile. Root motion and facial morphs do not apply to this gesture.
- Current checks cover Blender and Three.js import and sampled playback. External review, additional game-engine retargeting, and approval remain pending.

## Reproduce locally

Run the existing clip builder with Blender 4.3.2 and Node.js 20 or later. The script reads the two repository fixture GLBs by path, decodes each with ModelForge, then writes only the motion GLB and BVH for each target to the output directory.

```sh
bash tools/animation/build_acknowledge.sh /tmp/modelforge-acknowledge
node tests/animation_acknowledge_test.mjs
```

The build reproduced all four delivered SHA-256 hashes. The test checks both input fixture hashes, the delivered artifact hashes, frame timing, head pose change and return, stationary lower-body channels, and the absence of meshes, materials or images in the motion GLBs.
