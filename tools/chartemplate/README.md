# Character template and character gate

One rigged child body that every human character is built on, plus a gate that
refuses a character until it is clean in every clip.

## Why

Milo v1 to v6 were single fused meshes that were rigged after the fact, so the
shoulders tore, the eyes floated in their sockets and clothes poked through.
Here every part is its own closed mesh (body, eyeballs, teeth, tongue, brows,
hair, each garment) on one shared skeleton, and clothes take the body's own
weights and corrective shapes, so they bend with the skin instead of through it.

## Build a character

```
python3 build.py characters/milo.json out/tpl_milo.glb
python3 gate.py out/tpl_milo.glb > gate.json
```

`gate.json` has `passed`, `failures` and `info`. Add
`--renders DIR --glb-rel <glb path served by the hero viewer> --shotr <shot script>`
to also write the review close-ups (front, sides, back, under the chin, each eye,
each shoulder in Idle and Cheer).

Needs Python 3 with numpy and scipy (already used by publish-check and
app-builds). Nothing else: no Blender, no outside services.

## Base mesh source

The base body, skeleton, weights and shape targets come from the MakeHuman
`makehuman/data` folder, released CC0 in September 2020. Point `MH_DIR` at that
folder of a checkout of makehumancommunity/makehuman.

## What the gate checks (every clip, sampled through time)

| Check | Rule |
|---|---|
| Closed parts | every part is watertight |
| Spikes | no visible triangle squeezed into a needle (longer than 8 mm and more than 25 times longer than it is wide) |
| Stretch | no visible triangle grows past 2.2x its rest size (judged against its neighbours' size, so tiny slivers are not over-counted) |
| Clothes | no skin point outside a garment where it should be covered |
| Self-crossing | no garment passes through itself at rest or through Idle |
| Eyes | eyeballs stay centred in the sockets, lids close over them |
| Mouth parts | teeth and tongue hidden when the mouth is closed |
| Budget | under 100k triangles, clean skin weights |

`--clips Sit,Climb` checks only those clips for a quick try; a partial run never
passes. `failures` names the worst case of each kind; `info` has every part.

Hidden triangles (under clothes, inside the mouth) are judged by the clothes
check, not the spike and stretch checks, since nobody can see them.

## Bend shapes and clothes settings (character JSON)

| Setting | What it does |
|---|---|
| `correctives.hip_deg`, `hip_mid`, `knee_mid`, `elbow_mid` | angles of the full and in-between bend shapes |
| `correctives.hips2_mid` | adds an in-between sitting shape (both legs half up) |
| `correctives.<shape>_iters` | how long one bend shape settles, e.g. `raise_iters` |
| `correctives.<shape>_bulge` | rounds a crushed crease outward, e.g. `elbow_bulge` |
| `correctives.cloth_own` | bend shapes a garment works out on itself, e.g. `{"bottoms__shorts": ["corr_hips2"]}` (a name, or a prefix ending in a dot) |
| `weights.shoulder_relax`, `shoulder_spread` | evens the shoulder skin so raised arms don't needle or stretch |
| garment `even_outer` | evens the outer cloth where it is squeezed (crotch) |
| garment `hem_flare` | `[out, reach, inner]` flares a hem away from the skin |
| garment `fold_thin`, `fold_smooth` | how far the cloth thins and smooths where it would cross itself |
| `fit.sculpt.widen`, `lift` | head width and feature heights by height on the body, to match a model sheet |
| `fit.sculpt` `eye_*`, `ear_shift`, `nose`, `cheek`, `throat` | moves eyes, ears and nose as whole pieces, plus soft pushes for cheeks and throat |
| `hair.envelope`, `envelope_scale` | grows the hair out to the silhouette measured from the sheet's front and side views |
| `hair.fringe`, `lock_length` | points the hairline over the forehead and stretches the curls into locks |
| `hair.sliver_relax`, `sliver_aspect` | evens out thin triangles in the hair so locks don't needle when the head moves |
| `colors.hair` | default hair colour. It is stored on the `hair` material (the curl shading is grey vertex colour), so a game recolours the hair by setting that material's colour; brows have their own `brow` material |

## Files

| File | What it does |
|---|---|
| `mh.py` | reads the CC0 base mesh, targets and weights |
| `body.py` | 19-bone skeleton, posing |
| `fit.py` | fits the base to a character's measured spec |
| `parts.py` | eyeballs, teeth, tongue, brows, hair, garments |
| `clips.py` | Idle, Walk, Run, Wave, Cheer, Point, Talk, Sit, Climb |
| `build.py` | builds the character, corrective shapes and the GLB |
| `gate.py` | the character gate |
| `characters/*.json` | one spec per character |
