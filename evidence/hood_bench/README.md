# Hood benchmark evidence (2026-11-02)

Write-up and tables: [docs/HOOD_BENCHMARK.md](../../docs/HOOD_BENCHMARK.md). Not an approval.

| File | What it is |
|---|---|
| `review_sheet.jpg` | The hood alone: clay, wireframe and material, from four views |
| `views/` | Each render separately |
| `overlay/overlay_A_hood.jpg`, `overlay/overlay_B_hood.jpg` | The fitted hood (green) and V2's hood (red) drawn on both real photos through the solved cameras; yellow = the marks; cyan rings = marked body points, radius = stated uncertainty |
| `overlay/overlay_A.jpg`, `overlay/overlay_B.jpg` | The same on the full photos |
| `hood_fit.glb` | The fitted hood (one component, black metallic paint material) |
| `hood_params.json` | Its 12 parameters, corners, solved cameras and 3D points |
| `hood_fit_report.json` | Dimensions, image errors, Monte Carlo spread, assumption runs, hold-out checks, V2 comparison |
| `hood_bench_cameras.json` | Joint camera solve: every run, per-mark residuals, per-point uncertainty |
| `hood_bench_test_results.json` | tests/hood_bench_test.py: 8/8, plus the reported penetrations with V2's neighbours |

Reproduce (Python env with trimesh, scipy, opencv; Blender's bpy for the renders):
```
python recon/hood_bench.py fixtures/f350/hood_bench_marks.json out/cams
python recon/hood_fit.py fixtures/f350/hood_bench_marks.json out/fit v2_parts.glb --mc 40
python recon/hood_overlay.py fixtures/f350/hood_bench_marks.json out/fit photoA.png photoB.jpg out/overlay v2_parts.glb
python recon/render_hood.py out/fit/hood_fit.glb out/views
python tests/hood_bench_test.py fixtures/f350/hood_bench_marks.json out/fit v2_parts.glb out/test
```
