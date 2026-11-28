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
