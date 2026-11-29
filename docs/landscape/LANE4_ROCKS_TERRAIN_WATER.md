# Landscape lane 4: rocks, terrain materials, water (PAUSED 2026-11-29)

Edgar 2026-11-29 15:43Z: hold the mass asset libraries until his credits reset (Wednesday 2026-12-02). Work stopped here.

## Where it stopped
- **Terrain materials** `recon/landscape/lsc_terrain_g1.py`: code done. 28 seamless PBR materials (Georgia red clay =
  USDA Cecil Bt 10R 4/8 with quartz grains and mica; longleaf pine straw; sands; gravel; crushed granite; mulches; snow,
  ice, permafrost; roads, trails), 10 surface variations (tire tracks + puddles, footprints in mud and snow, erosion rills,
  drainage channel, depressions, exposed roots, wet clay, snow on gravel, leaves on gravel) and a height-blend strip.
  Seam check per map in `evidence/landscape/terrain_report.json` (generated). First close-up self-check done and fixed.
  NOT reviewed by the 3 APIs, NOT in the library or Workbench. The GLB (about 21 MB) is not committed: regenerate it.
- **Rocks and formations** `recon/landscape/lsc_rocks_g1.py` + `sdf.py`: code written (18 stone variants, 13 formations:
  cliffs, canyon wall, cave entrance/interior, stalactites, basalt columns, sea stack, coral, steps, retaining rocks),
  NOT run yet.
- **Forest-floor debris** and **water** (pond, river, waterfall, ocean, ice; morph-target wave animation helpers are in
  `glbx.py`: `wave_targets` / `wave_weights`): not started.

## First steps on resume
1. `pip install bpy trimesh manifold3d scikit-image fast-simplification rtree scipy`
2. `python recon/landscape/lsc_rocks_g1.py all`, render with `python recon/landscape/look.py <glb> <out>`, close-up check, fix.
3. Shrink terrain GLB (target under 12 MB: lower normal-map JPEG quality or split into two kits).
4. Debris kit, then water kit (tell the FX thread, work order 11, the wave/flow function names).
5. Register in `library/landscape/registry.json` (lane-1 PR #469; my categories rock, terr, watr, dead), run the
   release-review workflow on this branch (2 of 3 ready), only then add library entries + Workbench links.

Tools: `glbx.py` (GLB writer: PBR texture sets, transmission/volume, morph targets, animation), `tex.py` (tileable noise,
stamps, normal/AO), `sdf.py` (SDF + marching cubes + LOD simplify), `look.py` (Cycles review renders).
