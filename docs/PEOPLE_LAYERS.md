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
- A **closet** (Edgar, 2026-11-29: "create all these as their own separate 3D models"): every hairstyle, top,
  bottom and pair of shoes, including the ones from the photos, is its own GLB holding the same armature and one mesh:
  `host/public/models/closet/<id>/<layer>__<option>.glb`. The base GLB holds only the body and hands. The list is
  `closet/<id>.closet.json`: `{avatar, note, items: [{layer, id, label, file, default, kind, tris}]}`, exactly one
  `default` per layer. `kind` is `photo` (cut from the scan, textured) or `modelled`.
- Library entry: `"category": "people"`, `"kind": "character"`, `"layers": [...]`, `"closet": "closet/<id>.closet.json"`.
  (The older single `"wardrobe"` GLB still loads.)

## In the Workbench

Any model whose nodes carry `mf_layer` gets the **Outfit** panel (`host/public/mf-layers.js`): pick a choice per
layer, recolour any layer (photo-textured layers keep their folds and shading), **Save outfit** stores the choices
and colours in the model's saved look (`outfit` field, `/api/appearance`), **Original outfit** goes back.
Closet items load the first time they are picked and are re-bound to the avatar's own bones by name, so every move
plays with every outfit. While the Outfit panel is open the 3D view stays pinned at the top of the screen (below the
app header), so a change shows while scrolling through the choices, on a phone too.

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
4. `build_closet.py out/base.blend out/base_ub.npz closet <id>` (uses `garment_util.py`) writes the base GLB, one
   GLB per closet item and the closet list:
   - Photo pieces: welded, crumbs dropped, then the torn openings are cut off along planes (hoodie hem and cuffs,
     shorts leg hems, sneaker collars); the shorts get a clean modelled waistband, the sneakers a sock cuff.
   - Modelled clothes: the under-body offset outward and smoothed, vertices near the opening snapped onto it, then cut
     exactly along a smooth field (collar, sleeve ends, hem, waist, cuffs), so every opening is one clean line. Shirts
     hang straight from the chest (no lump where they clear the shorts); bottoms stay tucked inside the hoodie.
   - Hats and the buzz cut: a dome over the head (rays from the head centre, max-filtered then smoothed so no tuft
     pokes through) with one straight tilted lower edge; the cap adds a curved brim.
   - Every piece is skinned from the skin under it, pushed out wherever the skin comes within 4 mm in any move, then
     given thickness (Solidify, rim kept as a sharp crease so no pale spikes show along the edges).
5. `gate.py file.blend <options> [move]`: paints the under-body magenta and counts what shows from 16 views.
   `rc.py`: colour renders for the library pictures (no owner photos).

Private inputs (owner photos, work files) stay in `MF_WORK` (default `/tmp/mf_layers`) and are never committed.

## Known limits (v1)

Extra clothes are plain shapes without folds or seams. The face shape, lips and chin colouring come from the source
avatar (v6); the jaw's lower outline still follows the scan. Segmentation thresholds in `seg*.py` are tuned on Cohen;
a new person needs them checked on close-ups (front, back, side, every outfit) before it is shown.

## Adding a closet item

1. In `build_closet.py`, make the mesh (`garment(name, cut_field, gap, ...)` for clothes, `dome(...)` for hats and
   short hair, `build(...)` for shoes), name it `<layer>__<option>`, set `mf_label`, give it a material and append it
   to `items`. Its colour is only the starting colour: the Workbench recolours any item.
2. Run the script; the new GLB and the closet list are written. Copy `closet/` into `host/public/models/`.
3. Check close-ups front, back and side (openings, waist, cuffs, collar) with each other layer, in a move, then run
   `python3 tools/models_check.py` (it checks every item file exists, is tagged, uses the avatar's bones, and that
   every layer has one default).

## Workbench gotchas

Hidden outfit pieces must not be picked or highlighted (`mf-parts.js` checks that every parent is visible); swapping a
piece clears a restyle selection on it. The `scalp` material follows the hair colour. Recolouring a photo piece
levels its texture to mid-grey first (dark shorts take a bright colour too). The pinned view needs `overflow-x: clip`
(not hidden) on `html` and `body`, else `position: sticky` sticks to nothing.
