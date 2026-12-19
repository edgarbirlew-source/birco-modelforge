# ModelForge character spec: approved concept to published entry

One command takes an approved concept to a Models-list entry, and the close-up gate sits between the build and the listing. Dozens of characters go through the same path; nobody reviews one by eye.

```
python3 tools/charkit/mf_character.py all --name NAME --out OUT --board BOARD.png \
    --baseline BASE.glb --baseline-name BASE (--spec tools/charkit/specs/X.charkit.json | --raw RAW_IMAGE_TO_3D.glb) \
    --id ID --title T --short S --summary TEXT --source TEXT --thumb THUMB.jpg
```

Stages can run alone: `build`, `gate`, `publish`. A failed gate stops the run with exit code 1 before anything is copied into the repo.

## Inputs

| Input | What it is |
|---|---|
| Approved concept | Style board plus character sheet images. The source of truth for shape and colour. |
| Spec (parts route) | `tools/charkit/specs/NAME.charkit.json`, schema `charkit/1`: palette, measured ring dimensions, layer-tagged parts. |
| Raw GLB (image-to-3D route) | Output of the generator: Rodin Gen-2 through the in-app ModelForge route (`host/gen.mjs`, about 0.80 USD a run, on-screen cost confirm, per-effort cap 2.00 USD, overall cap 10.00 USD), or the free TRELLIS space (`tools/charkit/hf_trellis.py`). |
| Baseline | The best published model of the same character, for the side-by-side and the detail comparison. |

## Build

- Parts route: `gen.py` lofts rings into parts, paints one atlas and exports one node per part with an `mf_layer` tag (`body`, `hair`, `top`, `bottoms`, `socks`, `shoes`). Outfits are separate meshes over the base body.
- Image-to-3D route: `trellis_finish.py` scales to 1.25 m, puts the feet on the ground, skins to `lifeucate-rig-v1` (18 bones) and writes the clips Idle, Walk, Arms up, Crouch, Reach. The generator is fed the concept views with the body in a fitted tank top and spandex-style shorts, so the base body is clean, and the outfit pieces (top, bottoms, socks, shoes) are built as separate meshes over it. Clothes cover the join lines; they never replace body geometry.
- Budget: hero at most 16,500 triangles (about 16k) (raised from 12,000 on 2026-12-14: the close-up gate needs real fingers, ears and a neck; the crowd LOD of 4,000 to 6,000 carries the scene cost), crowd LOD 4,000 to 6,000, one atlas, no brand marks.

## Close-up gate (`tools/charkit/closeup_gate.py`)

Reads only the finished GLB, works on any model that uses the rig names. Every limit is in `T` at the top of the file and is printed in the report JSON. One failed check rejects the model.

| Check | What is measured | Rejects |
|---|---|---|
| holes | Boundary loops of the welded surface that are not buried inside another shell; non-manifold edges; a ray grid over the face (front) and back (behind) that must not see a back face or pass through | open eye socket or brow, split face, see-through torso |
| neck | Neck centre against cranium centre sideways and front to back, drift of the neck centre line over 3 cm, millimetres the neck reaches into the head shell | neck off the head, gap or seam between neck and head |
| ears | Per ear: height over depth, protrusion over height, concha relief, triangle count, ballness, left against right | flat chunk, mole-like ball, missing ear, mismatched ears |
| hands | Triangles per hand, finger gaps in the silhouette (convexity defects), share of hard creases, spike vertices, sliver triangles, dark patches, left against mirrored right | fist or mitten, faceting, spikes, mismatched hands |
| shoes | Left against mirrored right surface gap, colour difference at matched points, triangle counts | shoes that differ, smeared lopsided shoes |
| uv_stretch | Texel density spread and anisotropy on the torso back and the waistband | stretched or banded texture |
| seams | Colour jump along UV seams on head, back, waistband, hands, shoes | visible seams |

### How the ear and hand measures work (revised 2026-12-14)

- Ear mask: the rim of an ear is found by its contrast with the surroundings (protrusion above the skull envelope minus the same map blurred over about 10 cm), at 25 percent of the strongest contrast, on skin-coloured cells only. The earlier mask used absolute protrusion, which let the cheek and jaw join the ear, so a good ear could read as a wide flat blob and the two ears of a mirrored mesh could differ by a whole 4 mm cell. At 30 percent the thin helix top dropped out of one ear but not the other; at 20 percent the cheek joined. 25 percent keeps both ears of this character at the same height.
- Stand-off is the ear surface against the skull in a ring just outside the mask, not against a global envelope that falls away at the jaw. The 0.55 limit is unchanged.
- Concha relief is the depth of the hollow inside the convex hull of the rim: hull cells that are not rim, floor taken as their median. A solid lump has no hollow, so it reads zero. The absolute limit (2.2 mm) is unchanged, and a new relative limit says the hollow must be at least a quarter of the stand-off.
- Hand region: skin triangles bound to the hand bone (weight above 0.5), not everything inside a 11.5 cm ball, which pulled in thigh and hip when the hand rests at the side. Spike vertices are not judged on the cut edge of that region, where part of the neighbour ring is missing. Hard creases, slivers and spike limits are unchanged.
- Hero budget is 16,000 triangles since 2026-12-14. Every other limit is unchanged.

`closeup_render.py` renders 19 fixed 1000 px close-ups placed from the rig joints and the measured geometry (face front and three-quarter, both ears, neck side and back, both hands front and side, back of the torso, waistband back and side, each shoe front, side and back), always framed whole. It also writes four contact sheets (face, hands, torso, shoes) with the baseline beside the new model and the approved board on top, and a per-view detail comparison; the new model must reach 0.9 of the baseline's detail on every view.

## Publish

`publish_entry.py` refuses without a passing close-up gate JSON. It copies the GLB, thumb and evidence into `host/public/models`, inserts one line into `library.json` after a named entry (existing entries are not touched or reordered) and adds the id to the order list in `host/test.mjs`. The CI jobs `models_check`, `perceptifx-model-gate` and `publish-check` run on the pull request.

## Honest limits

- A single image-to-3D output is a shaped surface with a projected texture. Its ears, hands and shoes are only as good as the generator made them; the gate decides, and a character that fails is not listed. The fix for a failed hand or ear is a new generation or a parts-route build, not a patch.
- Cost per character: parts route 0.00 USD (CPU only, minutes); TRELLIS free space 0.00 USD but quota-limited; Rodin Gen-2 about 0.80 USD per generation, and a second attempt doubles it.
- The thresholds were set on the Milo v3 and v3.1 close-ups and the approved board; the first new character should confirm them, and any change to `T` goes through review.
