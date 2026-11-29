# Cohen ears-only revision ("ears12") on the approved v7 face

Edgar's 2026-11-29 21:34Z brief: v8 was rejected. Start again from the head he approved for likeness (v7, sheet 2), change only
the ears, and fit each ear separately to his photos with no gap. Everything else stays locked.

**Baseline:** `v8/head_geo_c.npz` + `head_col.npy`. Re-rendering `cohen_v7/review.py` from them reproduces the approved sheet pixel for pixel.

| script | what |
|---|---|
| `ear_crops.py` | 80 mm gridded ear crops of each photo at its solved camera (the trace grid) |
| `ear_trace.json` | per-ear traces in crop cells: outline, upper root, lobe attachment (profile photos 6 and 2), plus the angle each ear sticks out (photo 11) and the relief settings |
| `ears12.py` | refines the mesh around each ear (flat midpoint splits) and grows each ear out of the same surface: profile footprint, rotation about the root line, folds from his painted ear, rolled helix rim, concha, and a back wall folded under the rim. Reports face lock (moved baseline vertices must all be inside the ear zones) |
| `earsheet.py`, `sheet9.py` | ear close-ups and full-head checks: photo, approved v7, candidate painted, candidate unpainted, at each photo's camera |
| `static_glb.py` | static GLB (normals, linear vertex colours, eyes) of the baseline or the candidate, for the review viewer |

No photos, renders or meshes are committed; they stay private on the project drive.

ears12 (2026-11-29): same placement as ears9; third refinement pass (~0.3 mm), sculpted helix/scapha/antihelix/concha/canal/tragus/antitragus/lobe from per-ear traces in ear_trace.json, and ear colour from the side profile photo (private, never committed). Outputs go to /mnt/project-files/cohen-avatar/ears12/.

ears12: bowl/canal/tragus use their own 1.5-4 mm ramp (no longer flattened by the root ramp), thicker curled helix, weaker photo relief, ear-only baked AO, photo colour facing measured on the displaced ear. ear_trace.json holds the values.

ears12: tragus as its own anisotropic flap at the bowl's front edge (tragus_* in ear_trace.json, zone Tz added to the ear zone), cupping (cup_m), thicker rim back (rim_back_m).
