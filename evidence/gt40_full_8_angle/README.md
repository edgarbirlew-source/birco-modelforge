# GT40 full 8-angle run (07 retake), 2026-11-05

The run's images and model are not in git. They are in project files under `modelforge/gt40-full-8-angle-2026-11-05/`:
- `report.json`: full run report (status COMPLETE, 12 cameras, measured vs spec, flags)
- `tests_gt40.json`: 29/29 pass
- `renders_vs_photos.jpg`: each of the 8 positions as photo | render from that photo's solved camera
- `renders_8_angles.jpg`: the model from 8 orbit angles, coloured by provenance
- `camera_fit_overlays.jpg`: solved cameras over each photo (hull outline, vehicle mask, projected wheel hubs)
- `gt40_reconstruction.glb`: sized to spec, per-face provenance colours

Inputs: the Drive test folder with `21_gt40_user_07_right_v2.png` (sha256 in `fixtures/gt40/inputs_manifest.json`). Results are in `docs/GT40_RECONSTRUCTION.md`.
