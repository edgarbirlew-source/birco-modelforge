# Painted teacup candy bucket: photo-to-3D test (non-vehicle, round object)

Second ModelForge household-object run, picked as a simpler shape after the WIFEY mug. Input: Edgar's 5 phone photos
(2026-11-10) of a hand-painted, teacup-shaped plastic candy bucket with a yellow strap handle, full of candy.
**Private development result. Not published, not in any game.** The painted face resembles a character from a
well-known film, so rights need Edgar's review before anything leaves private development.

## How it was made
1. **Masks**: ISNet general-use (ONNX, CPU), reusing `../mug_wifey/masks.py` (`masks.py` here only sets the boxes).
   Masks include the candy and the handle; neither is compared.
2. **Shape**: surface of revolution (`cupmodel.py`): 22 radii from foot to rim as fractions of height, plus a yellow
   top lip, foot band, two pivot lugs and an upright strap handle.
3. **Cameras + profile** (`fit.py`): one pinhole camera per photo. Loss per photo, all on the photo's own outline:
   - outline XOR below the rim lip (above it the photos show candy and handle);
   - rim lip row and lip width (lowest row of the widest plateau, same rule on photo and model);
   - foot ellipse sag vs half-width (pins camera elevation, which otherwise trades off against proportions).
   Alternating profile / camera rounds, then a camera-only multi-start per photo (`cams_multistart.py`) to escape
   local minima (t3's camera was stuck; it improved from IoU 0.92 to 0.97).
4. **Holdout**: t4 (back, low) was never used for the shape. Its camera and spin are solved with the shape frozen.
5. **Paint (R2)**: no photo pixels. `paint.py` builds the texture only from vector shapes:
   - face shapes (eyes, lashes, brows, cheeks, mouth, gold crescent) traced as outlines on t1 and ray-cast onto the
     fitted body through t1's solved camera; the left cheek sits on t1's outline, so it is the right cheek mirrored;
   - 16 alternating pink/blue petals on a lavender foot (count and shape read from t1's close-up), yellow bands.
   The editable vector source is `work/paint_shapes.json`.
6. **Spin** (`spin.py`): a round body's outline cannot tell its rotation, so each photo's spin about the bucket axis is
   solved by matching painted features (face weighted 2x, petals 1x).

## Result
GLB `out/teacup_bucket.glb`: 75,448 triangles; parts `body` (textured), `rim_top`, `rim_foot`, `pivot_lugs`,
`handle_strap`. Proportions (measured from the photos): rim diameter / body height **0.98**, foot diameter / height
**0.72**, neck at **19%** of height. **Size is NOT measured**: no coin or other known object is in the photos, so
height is set to an assumed 190 mm (rim 186 mm, foot 137 mm at that assumption).

| photo | role | body outline IoU | outline error (px @1000w) | lip row model/photo | lip width model/photo | camera elev. | spin |
|---|---|---|---|---|---|---|---|
| t1_face_front | fit | 0.978 | 2.9 | 268 / 272 | 383 / 382 | 19.7 | 358 |
| t2_eye_side | fit | 0.971 | 2.9 | 281 / 283 | 282 / 282 | 24.6 | 292 |
| t3_back | fit | 0.971 | 4.0 | 321 / 320 | 395 / 405 | 25.3 | 182 |
| t5_face_left | fit | 0.983 | 2.2 | 244 / 244 | 371 / 367 | 10.5 | 50 |
| **t4_back_low** | **holdout** | **0.976** | **3.0** | 217 / 217 | 354 / 355 | 21.2 | 196 |

Evidence: `out/compare_photos.jpg` (photo | model at the solved camera and spin | outlines, green = photo,
red = model), `out/six_views.jpg`, `out/renders/`, `work/fit/fit.json` (all parameters and cameras), `work/masks/`.

## Known gaps (honest)
- **Fit vs independent**: t1, t2, t3 and t5 shaped the model; only t4's outline is independent. t4's *looks* are not
  fully independent: I saw a sliver of face on t4's render and that prompted the face-weighted spin score.
- **Size** is assumed (190 mm height), not measured. One photo with a coin beside the bucket would fix it.
- **Face**: traced on one photo (t1). Features near t1's left edge were seen at a grazing angle, so the left eye is
  stretched sideways when seen face-on (visible in t5 and the six views). Shapes are simplified tracings.
- **Handle**: modelled upright. The real one swings. On t2 the real handle is exactly edge-on while the model's is
  about 20-35 degrees off, so the lug axis vs face angle is uncertain by roughly that much.
- **Candy** is not modelled; the inside has a floor at the neck (the foot is treated as a hollow pedestal).
- Back views (t3, t4) carry only the petals for spin; petals repeat every 45 degrees, so those spins rely on the
  face being hidden.
- Render colours are paler than the photos (lighting / view transform), not a paint difference.

Rerun: `python masks.py && python fit.py && for p in t1_face_front t2_eye_side t3_back t4_back_low t5_face_left; do python cams_multistart.py $p; done && python cams_multistart.py --merge && python build.py && python spin.py && python render.py && python compose.py`
(`fit.py` supports `WARM=<fit.json> ROUNDS=n` to continue from an earlier fit; needs opencv, onnxruntime, trimesh,
rtree, scipy, bpy). Workbench copy: `host/public/workbench/data/teacup_bucket.glb` (Objects group).
