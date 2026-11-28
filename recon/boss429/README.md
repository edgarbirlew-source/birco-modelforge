# Boss 429 repaint (2026-11-28)

Source: Uploads build `20261128T050052Z-ccfa9c` (`jobs/app_20261128T050052Z-ccfa9c_a1/out_gpu/app_model.glb` on `mf-gen-jobs`).
The stored build is a black car (texture median grey 43/255, like all five of Edgar's photos); the red/maroon halves
Edgar saw are not in the file. The geometry is kept as is (300,000 triangles, closed, no holes).

1. `repaint_segment.py` labels every triangle: wheels and tyres by distance from the four wheel centres, glass from the
   light areas of the old texture above the belt line (filled to each pane's outline), bumpers, grille and headlamps on
   the nose and tail lamps on the tail by height, underside by facing down. Edges are cleaned with a neighbour vote.
2. `repaint_export.py` writes one node per part with flat materials (`paint_body`, `glass_dark`, `chrome`, `trim_black`,
   `lamp_front`, `lamp_rear`, `rubber`, `wheel_metal`, `chassis_mech`); no texture, no photo pixels.

Run from a folder holding `boss/app_model.glb`: `python repaint_segment.py && python repaint_export.py out.glb '#0c0d10'`.
