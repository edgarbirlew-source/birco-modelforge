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
| Spikes | no visible triangle folds back on itself |
| Stretch | no visible triangle grows past 2.2x its rest size (judged against its neighbours' size, so tiny slivers are not over-counted) |
| Clothes | no skin point outside a garment where it should be covered |
| Eyes | eyeballs stay centred in the sockets, lids close over them |
| Mouth and nose | closed at rest, no gaps |

Hidden triangles (under clothes, inside the mouth) are judged by the clothes
check, not the spike and stretch checks, since nobody can see them.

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
