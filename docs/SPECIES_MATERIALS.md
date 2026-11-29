# Species materials and style modes (Master Animal Asset Library, lane 5)

**Status: PAUSED 2026-11-29 15:44Z** (Edgar: hold the mass asset library until his credits reset Wednesday 2026-12-02).
Nothing here is published: no library entry, Workbench button or game file was changed. Approved animals are untouched.

## What exists (code only, on this branch)
- `recon/creatures_v2/glbio.py`: read/rewrite a GLB keeping rig, clips and morphs byte for byte.
- `recon/creatures_v2/matkit.py`: surface families built in 3D on the animal: fur (combed strands, clumps, undercoat,
  tips, manes, nose leather, pads, whisker pores), scales (pebbly / shingled, scutes, keels, osteoderms, belly plates),
  leathery (crack network, limb-ringing wrinkles, leg folds, pores), feathers (overlapping rows, shafts, barbs),
  aquatic (smooth wet skin, fish scales, shark denticles, lumpy), shell (chitin, joint grooves), amphibian (warts), soft.
  Colours/markings (stripes, rosettes, spots, reticulated, patches, mask, tail bands, socks, dorsal, blaze, speckle).
- `recon/creatures_v2/species_skin.py in.glb out.glb --species=NAME [--res --game --cine=DIR --recolor --preview=DIR]`:
  game GLB (albedo, normal, ORM, sheen/clearcoat/iridescence, fur length + flow textures in extras.mf_fur, `_FURDIR`
  attribute) and a cinematic PNG set (albedo, normal, roughness, metallic, ao, height16, opacity, subsurface, clearcoat,
  fur length/flow) + cinematic GLB + manifest.
- `recon/creatures_v2/species_surfaces.json`: 191 animals (every work-order animal plus dinosaurs) -> family, settings,
  hand-written colours (no photo pixels).
- `host/public/mf-style.mjs`: five style modes on one rig (Cinematic with shell fur, Game, Animated, Cartoon with ink
  outline, Low-poly by vertex clustering keeping bone weights). Not yet wired into the Workbench.

## Where it stopped
- Black bear test bake (cr2_black_bear_v4, 2048 px, ~35 s CPU): fur reads as combed strands. Second tuning pass
  (finer relief, island-edge seams fixed, shorter muzzle fur) was baked but not yet looked at. Known issues from pass 1:
  muzzle strands too coarse (fixed in pass 2, unverified), a crumpled patch on the shoulder where body and leg comb
  directions blend, GLB grows 9 -> 14 MB (check the Perceptifx size rules).
- Not done: Workbench style buttons, offline 5-style export, close-up before/after, 3-API review, PR merge.

## First steps on resume
1. Re-render the bear (head, flank, rear 3/4) and check the shoulder blend; fix the comb-direction mix.
2. Wire `StyleModes` into `host/public/workbench/index.html` (switch to Game when the Paint panel opens) and render
   all five styles on the bear, buck and T-rex.
3. Bake the buck; then the pilot animals as the pilot lane finishes them (use `--recolor` for flat beige builds).
4. 3-API review before anything is listed; never replace an approved version in place.
