# Cohen avatar v8 (head pass: bare scalp, ears, talking mouth)

v8 is a new version. `cohen_v7/` and the current live avatar are untouched. No photos, video frames or renders are in the
repo; all of them stay private on the project drive.

Edgar's brief (2026-11-29 19:01Z and 19:18Z): one combined pass on scalp, ears and mouth in motion, then a versioned master
and a rigged GLB for the ModelForge viewer, left for his approval.

## What changed from v7

**Bare scalp** (`pose7.py`, BALD block)
- The baked hair bulk is removed from the base mesh: normal shrink to the skull envelope, then smoothing.
- The crown is narrower (`BALD_A` 0.071, `BALD_CR` 0.096) and the vault above the temples is lowered (`BALD_VS` 0.91).
- The face is not scaled. This is not a cap or a second shell: the scalp *is* the head surface.
- The pre-bald surface (`VPRE`) is kept, but only to measure hair thickness.

**Hair** (`hairmask8.py` + the hair8 block in `pose7.py`)
- The mask comes from a hue vote over 13 photos projected onto the pre-bald surface.
- The hair is its own layer built from the scalp outward, so there is no ledge. Its thickness is the removed bulk, capped at 8–12 mm.
- The fringe hangs over the forehead to 7 mm above the brows, cut into strand tips of uneven length.
- Colour is blond (`HAIR_RGB`), keeping the photo's light and dark pattern.
- Hair is trimmed 3 mm around each ear shell.
- `HAIR_STYLE=photo|short|buzz|none` picks the style; `none` is bald.

**Ears** (`ear7.py`)
- Each ear is a modelled shell: helix, antihelix and fork, concha, tragus, antitragus and lobe.
- They are placed per side from photos 1, 2, 6 and 7. Ear half 1 is the one seen in photos 2 and 1; half 0 in photos 6 and 7.
- Size is 50 x 34 mm. Side -1 sits 2 mm down and 14 mm back; side +1 sits 5 mm down and 8 mm back.
- The scan ear is smoothed away under each shell.
- The ears have zero weight in every expression shape (`EAR_LOCK`).
- `hr.py` has a `lit` material channel, so the ear folds get real light from the geometry. Painted shading had made them read as flat plates.

**Mouth**
- `render7.py` `match_gap` scales the lip opening frame by frame to his measured inner-lip gap (`GAP_K` 0.82). His audio and timing are untouched.
- Closed frames seal the lips pair by pair (`lipSeal`), so no strip of teeth shows.
- `lipFV` tucks the lower lip under the upper incisors for F and V.
- The upper teeth sit on the head (raised 0.8 mm, set 1.8 mm back) and the lower teeth ride the jaw.
- A posed smile pulls the corners up 7 mm and out 3 mm, lifts the upper lip 6.5 mm and parts the jaw to show both rows of teeth, matching his smile photos. The tracked video keeps his own corners and gap.

## Scripts
| script | what |
|---|---|
| `render7.py` | test video: his clip next to front and 3/4 renders. Segments come from `segments.json`; `HELDOUT=1` adds the held-out line (9.0–12.5 s), which is not used for fitting |
| `export_glb.py` | rigged GLB: face mesh with one sparse morph target per control, hair as a separate node, and a spoken-line test animation |
| `ref_sheets.py` | photo, bald and hair-on rows at each photo's solved camera, at matched scale (front, both 3/4s, both profiles, holdout photo 10) |
| `earcmp.py`, `earside.py` | ear crops against the photos, and which ear each photo shows |
| `rigtest.py`, `smilet.py`, `frontv.py` | rig pose sheet, smile against his photo, quick front/3/4/profile check |
| `mouthcmp.py`, `review.sh` | per-frame mouth metrics (his tile against ours), and the side-by-side review clips (normal speed and slowed) |

## Estimated, not measured
- The crown and the top-back of the skull are covered by hair in every photo. That shape is the scalp prior fitted to the visible temples and nape.
- 7,125 head vertices are never seen in any photo.
