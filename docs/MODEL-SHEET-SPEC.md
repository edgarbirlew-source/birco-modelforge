# Measured model sheet and dimension spec

Status: v1 (schema id `modelforge.modelsheet/1`). Applies to characters, vehicles and buildings.
Machine schema: `docs/schemas/modelsheet.schema.json`. Tools: `tools/modelsheet/`. Worked example: `lifeucate/modelsheets/milo/`.

ModelForge builds from numbers, not from pictures. Every asset gets a measured model sheet and a dimension spec before any geometry is built. The build fits to the spec. A validator measures the finished GLB against the spec and fails when a dimension is off.

## Workflow

1. Source art. An approved painting or reference for the asset. For a character, one approved image of the character. For a vehicle or building, an approved rendering or a set of photos.
2. Turnaround sheet. Generate front, three-quarter, side and back views from the approved art with the image generator, using the approved art as the reference, one asset at a time. Flat orthographic-like camera, same scale, same baseline, pure white background, no text, no grid, no brand marks. A vehicle or building sheet also needs a top view (plan) and, for a building, the left and right elevations.
3. Normalise in code (`tools/modelsheet/prep.py` then `msheet.py`): cut the figure from the white, split the views, scale every view to the same total height, align every baseline to the sole or ground line, centre front and back views on the body or vehicle centre line, put the side view origin on the body centre. Check that the landmarks line up between views (the same landmark may differ by at most 1.5 percent of the height; the tool reports and corrects the baseline and scale).
4. Draw the sheet. `overlay.py` and `overlay_head.py` draw the views on a grid with head-unit rulers (characters) or metre rulers (vehicles, buildings), landmark ticks, and dimension lines. This image is the review artefact.
5. Extract the spec. `extract_character.py` writes the JSON spec. Numbers come from silhouettes and colour masks where the feature is visible (src `measured`), from landmarks read by hand on the gridded sheet (src `picked`, stored in `landmarks.json`), or are assumptions (src `estimated`). Nothing is silently invented: every value says where it came from.
6. Build. The build fits rings, tubes and shells to the spec numbers. Silhouette fit across the front, side and back views gives depth.
7. Validate. `validate.py MODEL.glb SPEC.json` measures the mesh and the skeleton, renders the model in the sheet views and compares the render with the sheet, and exits non-zero on any failure. A pull request that adds or changes an asset must attach the validator output.

## Units and the head unit

All lengths in centimetres. Characters also give every value in head units (`hu`). One head unit is the distance from the chin to the top of the hair mass (stray tufts above the mass are ignored). Total height is measured from the sole to the highest hair tuft. Height values are heights above the sole. Horizontal values are offsets from the centre line (x, image right is the character's left) or from the body centre (z, forward positive). For vehicles and buildings use metres in the unit-bearing keys named `_m` and keep the same item shape.

## Item shape

Every number is an item:

```json
{ "cm": 28.3, "hu": 0.922, "tol_pct": 5, "src": "measured", "view": "front", "check": "mesh",
  "probe": { "op": "span", "axis": "x", "y_cm": 40.0, "sel": "torso" }, "note": "free text" }
```

- `src`: `measured` (pixel-level mask or silhouette), `picked` (hand-read landmark on the gridded sheet), `estimated` (not visible, assumption, must carry a note), `derived` (computed from other items), `design` (a decision, for example the total height).
- `check`: `mesh` (validator measures the GLB geometry with `probe`), `rig` (validator measures the skeleton joint positions), `sheet` (validator renders the GLB in the sheet camera and compares to the sheet in a window around the feature; used for painted features such as eyes), `none` (informational).
- `tol_pct`: tolerance in percent of the value. Default 5. A value passes when `|mesh - spec| <= max(tol_pct/100 * spec, abs_floor_cm)`, with `abs_floor_cm` 0.3 by default (one pixel of the sheet is about 0.1 cm at 125 cm height). The global default of 5 percent applies unless an item states a looser, documented tolerance (small facial features carry 10 to 15 percent because a one-pixel pick error is already 3 to 8 percent of a 1.5 cm brow).
- Compound items (for example `nose`, `mouth`, `ear`) hold several `_cm` numbers with one `src`, `tol_pct` and `check`. Curve items hold `points` (list of heights with front and back depth, or half widths).
- Points use `p_cm` `[x, y, z]` and `p_hu`.

### Probe grammar (for `check: mesh`)

| op | fields | measures |
|---|---|---|
| `span` | `axis` x or z, `y_cm`, `sel` | extent of the mesh section at height `y_cm` along the axis |
| `min`, `max` | `axis`, optional `y_cm` (section slab of 1.5 cm), `sel`, optional `relative_to` | extreme coordinate |
| `profile` | `axis`, `sel` | for each point of the curve item, section extents at its height |
| `height_range` | `sel` | height extent of a selection |
| `feature_y` | `name` | landmark height read from the feature map the build writes into the GLB extras |

`sel` picks triangles by dominant skin bone group (characters) or by node name pattern (vehicles, buildings): `all`, `head`, `neck`, `torso`, `torso_arms`, `torso_legs`, `arm_l`, `arm_r`, `hand`, `hand_l_only`, `leg_l_only`, `leg_both`, `foot_both`, `foot_l_only`, or `{ "node": "regex" }`.

## Character spec blocks

`scale`, `tolerance`, `landmark_heights`, `head`, `hair`, `body`, `clothing`. All keys below exist in the Milo spec.

### landmark_heights
sole, ankle, shoe_collar, sole_top, toe_box_top, knee, hip_joint, crotch, shorts_hem, cargo_bottom, cargo_top, hoodie_hem, hoodie_hem_top, wrist, hand_tip, elbow, pocket_bottom, pocket_top, armpit, shoulder_joint, shoulder, neck_base, chin, mouth, nose_base, nose_tip, ear_bottom, eye_line, ear_top, brow, hairline, hair_crown, hair_top. Clothing landmarks change per outfit; the body landmarks do not.

### head
Skull and hair: `hair_width`, `hair_depth`, `head_height_with_hair`, `face_width`, `face_width_with_ears`, `skull_width`, `skull_depth`, `skull_height`, `cranium_curve_side` (depth front and back at 7 heights), `jaw_curve_front` (half width from chin to ear bottom).
Eyes: `eye_socket_centre` (x offset, y, z of the face plane), `eye_socket_depth`, `eyeball_radius`, `iris_diameter`, `pupil_diameter`, `upper_lid_y`, `lower_lid_y`, `lash_line_y`.
Brow: `brow_ridge` (y, inner and outer x, length, thickness, arch).
Nose: `nose` (bridge top y, tip y, base y, tip projection from the face plane, width, nostril width).
Mouth and lower face: `mouth` (width, y, both corners, lip fullness, projection), `cheek_volume`, `chin` (y and depth against the forehead plane), `jaw_depth`.
Ears: `ear` (top and bottom y, height, width, side width, thickness, distance behind the jaw, angle off the head).
Neck: `neck` (width, depth, length).

### hair
`hairline_front` (curve), `parting`, `volume_offsets_cm` (front, top, sides, back, as offsets from the skull), `curl_size_cm`, `curl_count_visible`, `lock_directions`, `sideburn`, `nape`.

### body
Shoulders and torso: `shoulder_width_over_sleeves`, `shoulder_slope_deg`, `elbow_span_width`, `torso_depth_profile_side` (chest, waist and hip depth profile), `waist_width_hoodie_hem`, `waist_depth_hoodie_hem`, `chest_depth`, `chest_width_estimated`, `hip_width_shorts`, `hip_depth_shorts`.
Arms and hands: `arm_length_shoulder_to_wrist`, `upper_arm_length`, `forearm_length`, `wrist_width`, `hand` (length, width, thickness, finger lengths, finger thickness).
Legs and feet: `thigh_length_hip_to_knee`, `shin_length_knee_to_ankle`, `thigh_width_in_shorts`, `knee_width`, `knee_depth`, `calf_width`, `calf_depth`, `ankle_width`, `foot_length`, `foot_width`, `toe_box`.

### clothing
`hoodie` (body and sleeve thickness offsets, hem band, cuff roll, pocket, hood, drawstring), `shorts` (length, hem, cuff roll, leg opening, cargo pocket), `socks`, `shoes` (length, width, sole thickness, collar height, toe cap height, `no_logo` true). Clothing blocks are per outfit: a new outfit supplies its own `clothing` block and thickness offsets; the body blocks stay.

No real brand mark may appear on any asset. The sheet and the texture are checked for logos by hand at review; the spec records `no_logo`.

## Vehicle spec (kind `vehicle`)

Same item shape, metres. Blocks:
- `scale`: `length_m`, `width_m` (body, mirrors excluded), `width_with_mirrors_m`, `height_m`, `wheelbase_m`, `track_front_m`, `track_rear_m`, `ground_clearance_m`, `front_overhang_m`, `rear_overhang_m`, `curb_weight_kg` optional.
- `body`: `hood_length_m`, `hood_height_m`, `cowl_height_m`, `cabin_length_m`, `roof_height_m`, `roof_length_m`, `beltline_height_m`, `windshield_rake_deg`, `rear_window_rake_deg`, `bed_length_m`, `bed_width_m`, `bed_depth_m` (pickups), `side_profile` (points: x along the length, y height of the roofline, hood and floor), `plan_profile` (points: x, half width, from the top view), `fender_flare_m`.
- `wheels`: `count`, `diameter_m`, `tire_width_m`, `sidewall_m`, `rim_diameter_m`, `positions` (x, z per wheel), `wheel_arch_radius_m`, `arch_clearance_m`.
- `doors`: list with `count`, `width_m`, `height_m`, `sill_height_m`, `x_front_edge_m`, `hinge` front or rear, `handle_xy_m`.
- `windows`: list of `{name, x_m, y_m, width_m, height_m}` in the side view plus windshield and rear window in the front and back views.
- `lights_and_trim`: headlights, taillights, grille, bumpers (position, width, height, depth), mirrors, antenna, exhaust.
- `interior_box`: seat positions and cabin volume, optional.

## Building spec (kind `building`)

Metres. Blocks:
- `scale`: `length_m`, `width_m`, `total_height_m`, `eave_height_m`, `ridge_height_m`, `storeys`, `storey_height_m`, `foundation_height_m`.
- `walls`: `thickness_m`, `plan_profile` (points of the footprint outline from the top view), `corner_trim_m`.
- `roof`: `type` (gable, hip, flat, shed, gambrel), `pitch_deg`, `overhang_front_m`, `overhang_side_m`, `ridge_length_m`, `thickness_m`, `chimney` (x, z, width, depth, height).
- `doors`: list `{name, wall, x_m, width_m, height_m, sill_height_m, frame_m}`.
- `windows`: list `{name, wall, x_m, y_m, width_m, height_m, mullions}`.
- `porch_and_steps`: depth, width, step count, step rise and run, rail height.
- `facade_zones`: list of material zones with y ranges (siding, brick, trim, signage board size).

## Validator

```
node/python tools/modelsheet/validate.py MODEL.glb SPEC.json [--views VIEWS_DIR] [--json OUT.json]
```

It reports one line per check with spec value, measured value, error in cm and percent, and PASS or FAIL. Exit code 0 only when every `mesh` and `rig` check passes and the render comparison passes (silhouette overlap of at least 0.93 in front, side and back; mean colour difference below 22 of 255 in the face and clothing windows). Estimated items with `check: none` are listed but never fail the build. The count of `estimated` items is printed so reviewers can see how much of a spec is assumption.

## Rules for new assets

1. Never skip the sheet. A model without a spec does not enter `lifeucate/public/assets/mf`.
2. Re-measure after a sheet change; the extraction is deterministic given the landmarks file.
3. Keep the landmarks file in git (small); keep sheets, renders and atlases out of git.
4. No brand marks on the sheet, the texture or the geometry.
