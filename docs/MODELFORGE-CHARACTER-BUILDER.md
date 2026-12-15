# ModelForge character builder

Goal: make a finished, rigged, close-up-safe character from one parameter file using only ModelForge code. No AI platform, no paid service, no image-to-3D. CPU only.

## Why software-native
The Rodin run showed the limit of generated meshes. Its hair came as stacks of thin torn sheets, so decimation produced needle shards, and its ears and hands needed repeated repair. A solid built from a distance field is closed by construction, so it has no shards, holes or flaps. That is the basis of the builder.

## Command
    python3 tools/charkit/mfchar.py tools/charkit/params/mf_demo.char.json OUT_DIR

One parameter file in, `OUT_DIR/<id>.glb` out (skinned to `lifeucate-rig-v1`, one 2048 atlas, parts as separate nodes with `mf_layer`), then the close-up gate runs and the exit code is its verdict. `--no-gate` skips the gate. `--base` builds the neutral base body (tank, shorts, bare feet) and does not gate.

## Parts and how each is authored
| Part | Method | Parameters |
| --- | --- | --- |
| Head, face, ears, hair | One distance-field solid (skull, jaw, chin, cheeks, nose, eye sockets, ears with rim, concha and lobe, hair shell with hairline, fringe, nape locks, tufts), marching cubes, Taubin smoothing, quadric decimation with extra budget near the ears, flip and relax clean-up, weld | head width/height/depth/jaw, ear height/stand-off/lobe, hair colour/fringe/tufts |
| Hands | Distance field: wrist, palm, four curled fingers with splay, thumb. Right hand is the exact mirror of the left | scale, curl |
| Body, tank top, spandex shorts | Elliptical ring lofts (the Milo charkit spec). Garments are lofts of the body rings plus ease, each its own mesh | torso width/depth, limb thickness, ease, colours |
| Shoes | Modelled sneaker from `shoes.py`: midsole, tread, tongue, laces with loops and tails, stitching, one mesh per shoe | colours |
| Colour | Painted in UV space (analytic painters in `paint.py`, face and ear painted from the field) and baked to one atlas with xatlas | palette |
| Rig | `rigweights.py` weights for every part, including the distance-field skin | fixed rig, built once |

Outfit and shoe library: each garment is a ring list plus a painter name, so a new piece is a new entry in the spec, not new code. Planned library entries are hoodie, shirt, long and short trousers, socks, boots and sandals. The Milo hoodie, cuffs and cords already exist as lofts and can be switched on in the derived spec.

## Gate built in
`closeup_gate.py` runs on every build: open loops and non-manifold edges, neck alignment and join, measured ear geometry (aspect, stand-off, concha relief, hollow), hand creases and fingers, head shards, shoe detail, UV stretch, seam colour, and the 16,500-triangle crowd limit. Thresholds are never loosened; a failure means fix the mesh or the parameter.

## Reuse from Milo v5
Kept: charkit spec and ring lofts, painters, rig weights, `shoes.py`, `head_remesh.py` (relax and ring tools), `rodin_finish.py` helpers (unwrap and bake, flip and relax), and the gate checks for hands, ears and shards. Dropped: everything that depends on a generated source mesh.

## State of the first slice
`mf_demo.char.json` builds a 125 cm character of about 15.5k triangles that passes all eight gate checks. Its measured results are in the pull request.

Known limits, stated plainly:
- Hair is a smooth helmet with a fringe and three tufts, not strands or braids.
- Fingers are fused into a curled mitten shape with a visible thumb; separate finger shapes need more triangles or a smaller voxel.
- Ears pass the measured gate but are shallow; the concha reads weakly at close range.
- The sneaker tongue stands proud of the collar.
- The tank has no straps and the legs end open under the shorts and socks (capped inside the shoes).
- Face painting is the Milo style only: eyes, brows, mouth and blush.

## Roadmap
1. Fix the limits above (finger separation, deeper concha, tongue height).
2. Outfit and shoe library as spec entries with gate checks per piece (hoodie, trousers, boots).
3. Hair library: braids, curls, bald, headwear as separate shells.
4. Optional Blender-script authoring for parts that are easier to model than to describe as fields; the same parameter file, the same gate.
5. Body presets for adults and mobility equipment as separate rigged parts.
