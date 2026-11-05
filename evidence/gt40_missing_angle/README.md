# GT40 missing-angle run, 2026-11-05

The run's files are not in git: a git push to this repo was refused by GitHub on 2026-11-05 ("fatal error in commit_refs_rules"), so this branch was written through the GitHub API, which accepts text only.

Where they are:
- Project files: `modelforge/gt40-missing-angle-2026-11-05/`
  - `report.json`: full run report
  - `tests_gt40.json`: 27/27 pass
  - `renders_8_angles.jpg`: the model from all 8 positions, coloured by provenance
  - `camera_fit_overlays.jpg`: solved cameras over each photo, with the hull outline, the vehicle mask and the projected wheel hubs
  - `wheel_detections.jpg`: accepted, ambiguous and rejected wheel candidates
  - `vehicle_masks/`: the masks used for features and carving
  - `gt40_partial_reconstruction.glb`: sized to spec, with per-face provenance colours

Results are in `docs/GT40_RECONSTRUCTION.md`.
