# People avatars are built in layers

Standing rule (Edgar, 2026-11-28): "The character Avatars should be made in layers so their hair and clothing and
shoes can be changed." Every person avatar ModelForge makes from now on is delivered this way. `tools/models_check.py`
blocks a new People character (dated after 2026-11-28) that does not list its layers.

## What a layered avatar is

- One GLB with one rig. Each layer is its own mesh node, skinned to that rig, with glTF extras:
  `mf_layer` (body, hands, hair, top, bottoms, shoes), `mf_option` (e.g. `photo`, `base`), `mf_label` (what the
  Workbench shows), `mf_default` (true for the pieces worn by default).
- A complete body under the clothes: torso, arms, legs, feet and a scalp under the hair, so swapping any layer never
  shows a hole. The under-body is kept just inside every garment, in every move, so it cannot poke through.
- Optional wardrobe GLB (same armature and bone names) with extra choices per layer, `mf_default` false.
- Library entry: `"category": "people"`, `"kind": "character"`, `"layers": [...]`, `"wardrobe": "data/<id>.wardrobe.glb"`.

## In the Workbench

Any model whose nodes carry `mf_layer` gets the **Outfit** panel (`host/public/mf-layers.js`): pick a choice per
layer, recolour any layer (photo-textured layers keep their folds and shading), **Save outfit** stores the choices
and colours in the model's saved look (`outfit` field, `/api/appearance`), **Original outfit** goes back.
Wardrobe pieces are re-bound to the avatar's own bones by name, so every move plays with every outfit.

## How to build one (first: Cohen, `cohen_layers_v1`)

Scripts: `recon/characters/cohen_layers/` (Blender 4.5 as the `bpy` pip module, CPU only, $0).

1. `dump.py`, `joints.py`: mesh, texture, weights and joint positions from the rigged avatar.
2. `seg.py`, `seg2.py`, `segfin.py`: label every face (head skin, hair, top, bottoms, leg skin, socks, hands, shoes)
   from colour and height, then per-direction boundary fits (hairline, collar, hem, sock line) and smoothing.
3. `build_base.py SRC.glb CLASSES.npy out/base.glb`: split into layers along smooth lines (hairline and neck line
   are fitted per direction and the faces are cut along them, so no zig-zag triangle edges), build the under-body
   (distance-field tubes capped by the scan, plus a jaw fill that closes the open chin underneath, pushed inside every
   photo garment over rest + sampled frames of each move; the neck and jaw stay visible skin), scalp under the hair,
   snap the head's lower edge and the wrists onto the body, blend the edge texels into the body skin colour, clear
   hair-coloured texels below the hairline (so a hair recolour leaves no brown band), re-skin, export (armature in POSE
   mode so the moves are kept).
4. `build_wardrobe.py out/base.blend out/base_ub.npz out/wardrobe.glb` (uses `garment_util.py`): each extra piece is
   the under-body surface offset outward and smoothed, then cut along a smooth field (collar, sleeve ends, hem), given
   a rolled edge and a 2.8 mm thickness, skinned from the skin under it, then pushed out wherever the skin comes within
   6 mm in any move.
5. `gate.py file.blend <options> [move]`: paints the under-body magenta and counts what shows from 16 views.
   `rc.py`: colour renders for the library pictures (no owner photos).

Private inputs (owner photos, work files) stay in `MF_WORK` (default `/tmp/mf_layers`) and are never committed.

## Known limits (v1)

Extra clothes are plain shapes without folds or seams. The face shape, lips and chin colouring come from the source
avatar (v6); the jaw's lower outline still follows the scan. Segmentation thresholds in `seg*.py` are tuned on Cohen;
a new person needs them checked on close-ups (front, back, side, every outfit) before it is shown.

## Workbench gotchas

Hidden outfit pieces must not be picked or highlighted (`mf-parts.js` checks that every parent is visible); swapping a
piece clears a restyle selection on it. The `scalp` material follows the hair colour.
