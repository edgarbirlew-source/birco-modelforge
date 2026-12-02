# Cohen v7 replacement head (private, CPU only)

A new head for the Cohen photo avatar. The face shape is solved from his photos across several views, instead of patching the v6 face.

**No photos, video, frames, renders or output models are kept in git.** Work data lives in the build container (`/tmp/claude-0/cohen`) and is handed to Edgar privately.

## Order

1. `lm_all.py`: runs MediaPipe Face Landmarker locally on every photo.
2. `face_ba.py`: bundle-adjusts the 478 face points and the cameras over photos 11, 9, 1 and 7 (front and three-quarter).
3. `prof_icp.py` and `prof_apply.py`: the side photos (2 and 6) correct the profile depth. `mask2.py` makes a clean outline for photo 2.
4. `gauge.py`: seats the face on the skull by scaling about the photo-11 camera, so the front view stays the same.
5. `build_head.py`: builds the head mesh. Run it with `BASE=0 DNIT=0` and alpha 30. It does four things:
   - fits a smooth surface through the solved points on MediaPipe face topology (decoded from the `.task` file)
   - subdivides it 3 times
   - adds eyeballs from the iris points
   - zips it to the v4 scan skull
6. `carve.py`: trims the back of the head and the neck to the outlines in the side and back photos.
7. Paint and review:
   - `paint_cams.py` and `paint.py`: vertex colours, with photo 10 held out.
   - `review.py`: the review sheet.
8. Face rig:
   - `rig7.py`: ARKit morphs from `recon/characters/face_rig/s5_rig.py`.
   - `mouth7.py`: mouth pouch and teeth.
   - `pose7.py`: poses the head.
9. Video test:
   - `anim7.py`: tracks the clip and turns it into rig weights.
   - `render7.py`: renders the side-by-side test video.

## Results

- Holdout photo 10 is off by 1.23% of face width, against about 0.85% on the photos it was fitted to.
- Both side profiles match within 3 mm.
- Edgar approved the likeness on 2026-11-28.

## Gotchas

- Using the canonical mesh as the base shape gives a lumpy, aged face. Use the smooth surface through the solved points instead.
- The bundle adjustment on its own prefers a deeper nose than the side outlines show. Trust the outlines.
- The masks from the front photos miss blond hair. Carve only below the ears, and only from the side and back photos.
- Smooth the carve displacement, not the geometry.

## Layered head upgrade (Edgar 2026-11-29 18:21Z)

The base head is now bald, and hair, ears and the mouth/eye behaviour are separate, switchable parts. Everything is in `pose7.py` unless noted.

- **Bald base (default; `NO_BALD=1` turns it off).** The photo head carried the hair volume in its shape (164 mm wide, 202 mm long). The hair-covered region is shrunk along its normals (about 7 mm at the sides, 13 mm at the crown), tapered to zero at the hairline, smoothed as a field, then pulled into a skull envelope. Result: 149 mm breadth, 186 mm glabella to occiput, 102 mm nasion to vertex (`skull_dims.py`). The scalp and forehead are repainted as his own skin and get the pore shader.
- **Hair layer (`HAIR_STYLE=none|photo|short|buzz`).** Hair is its own mesh. Each hair vertex hangs off one skull vertex by an offset, so it follows the skin under it and turns with the head. Thickness is capped at real values (8 mm sides, 12 mm crown). `short` and `buzz` thin it and cut a rounded natural hairline.
  - Colour: `HAIR_MELANIN` 0..1 (blond to black), `HAIR_PHEO` 0..1 (red), `HAIR_ROUGH` 0..1 (matte to glossy). Without these, the photo colour is used.
  - Shading (`skin7.py`): strands flowing from the crown, two shifted anisotropic highlight lobes whose tightness follows `HAIR_ROUGH`, a root-to-tip gradient, darker roots, and a feathered edge that fades into the scalp colour.
  - Spring follow-through (`render7.py`, `hair_lag`): an under-damped spring at about 2.5 Hz.
  - Views: `hair_views.py`.
- **Ears (`ear7.py`; `OLD_EAR=1` switches back).** Each ear is its own closed shell. It has a helix rim, scapha, antihelix with crura, triangular fossa, concha (cymba and cavum), crus, tragus, antitragus and lobe, with occlusion paint. It is hinged at the tragus and stands out by `EAR_ANGLE` (18 degrees). It is lifted per region so it clears the skull, and the scan ear is smoothed away under it. Ear verts are locked out of every expression and jaw shape (`EAR_LOCK`). Views: `ear_views.py`.
- **Mouth.**
  - `jawOpen` is smoothed as a field over the lower cheeks, nasolabial area and under the chin (`JAW_SMOOTH`).
  - A submental corrective (`DSUB`) is driven by jawOpen.
  - Jaw couplings: upper lip lift, funnel, and smile easing. Pucker and funnel narrow the stretch.
  - Teeth and tongue darken with depth (`MOUTH_AO`).
  - Visemes run through a critically damped spring in `render7.py`, which gives ease-in and ease-out. `NO_SPRING` restores the old one-pole lag.
- **Eyes.**
  - Lid skin keeps its rest distance from the eye centre, so a blink slides along the eyeball arc.
  - A corneal bulge of 0.6 mm (`CORNEA`).
  - A tear-line highlight on the lower lid margin (`skin7.py`).
  - Seeded micro-saccades of 0.3 degrees every 0.3 to 0.9 s (`NO_SACCADE` turns them off).
  - Brow-to-lid coupling: raised brows open the lids, lowered brows bring them down.
  - Views: `blink_jaw_views.py`.
