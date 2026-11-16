# Technology and licensing register

License fields read from package registries on 2026-11-01. Not legal advice; trade-dress question needs counsel.

| Component | Version checked | License | How ModelForge uses it | Obligation / risk | State |
|---|---|---|---|---|---|
| three.js | 0.170.0 in use (latest 0.187.0) | MIT | Studio viewport, loaders, exporter | Keep notice | In use |
| Babylon.js | 9.33.1 | Apache-2.0 | Comparison spike only | Notice | Not used yet |
| Blender (`bpy`) | 5.2.3 LTS | GPL-3.0 | Separate worker process building geometry | Our scripts call Blender's API from Python. Distributing a modified Blender, or bundling `bpy` inside a shipped product, triggers GPL. Running it on our server and shipping the resulting models does not put the models under GPL. Keep the worker a separate service | In use (sandbox) |
| Manifold (`manifold-3d`) | 3.5.4 | Apache-2.0 | Booleans in browser | Notice | Planned |
| glTF-Transform | 4.5.1 | MIT | Export pipeline, LOD, compression | Notice | Planned |
| meshoptimizer | 1.3.0 | MIT | LOD simplification | Notice | Planned |
| xatlas-web | 0.1.0 | MIT | UV packing | Notice | Planned |
| Khronos glTF-Validator | 2.0.0-dev.3.10 | Apache-2.0 | Export validation | Notice | Planned |
| three-mesh-bvh | latest on npm not read this run (peer of three-bvh-csg: >=0.9.7) | MIT per upstream repo (UNVERIFIED this run: registry read blocked) | Spatial acceleration for picking and booleans | Notice | Planned; re-verify license text |
| three-bvh-csg | 0.0.18 | MIT (read from package.json via jsDelivr, 2026-11-02) | Browser booleans (alternative to Manifold) | Notice. **Peer dependency `three >=0.179.0`; the Studio pins three 0.170.0, so adopting it forces a three upgrade (see MF-T11)** | Planned |
| OpenCASCADE (opencascade.js) | 1.1.1 (V1) | LGPL-2.1 | Only if CAD-exact surfaces are needed | Dynamic linking / replaceability | Deferred |
| Google Fonts (Barlow, Barlow Semi Condensed, JetBrains Mono) | — | OFL-1.1 | Studio UI | None for web use | In use |
| Ultralytics YOLOv8 + weights (yolov8x-seg, yolov8x-oiv7) | 8.4.203 | AGPL-3.0 (code and weights) | GT40 workflow: vehicle masks and wheel/tyre detection in an offline worker | Running it on our own machines is fine; serving it to outside users over a network or shipping it inside a product triggers AGPL source obligations. Enterprise licence or a permissive detector (e.g. RT-DETR Apache-2.0, retrained on wheels) needed before productising | In use (worker) |
| COLMAP / pycolmap | 4.2.1 | BSD-3-Clause | Masked SIFT matching, RANSAC two-view geometry | Notice | In use (worker) |
| TRELLIS / TRELLIS.2 via Replicate | — | MIT (model), paid GPU | Optional guide meshes | Per-run cost (~$0.06–0.50 per V1 log); cost-gated | Not used |

Brand / trade dress: the F-350 is a Ford product. Ford names, badges and distinctive styling need permission or a generic replacement before any store release (V1 Part 9 #9). ModelForge masters can stay internal; the release decision belongs to the game.

Costs incurred today: $0. No services created, no purchases.

## Sources (MF-T7, 2026-11-02)

- three-bvh-csg 0.0.18 package.json: https://cdn.jsdelivr.net/npm/three-bvh-csg@0.0.18/package.json (read, MIT)
- three-bvh-csg repo: https://github.com/gkjohnson/three-bvh-csg (not opened this run)
- three-mesh-bvh repo: https://github.com/gkjohnson/three-mesh-bvh (license NOT read this run; fetch was denied)
- Blender license page: https://www.blender.org/about/license/ (fetch denied this run; the GPL/output statement in the Blender row remains UNVERIFIED against the primary source until re-read)

Open items: re-read the three-mesh-bvh LICENSE and the Blender license page; counsel review of GPL worker boundary. Not legal advice.
