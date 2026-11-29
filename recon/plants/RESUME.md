# Plants lane (landscape library lane 3): paused 2026-11-29 15:44Z

Edgar paused the mass asset libraries until his credits reset (Wednesday 2026-12-02). Nothing here is in the library,
the Workbench or the game yet, and nothing has been through the 3-API review.

## Done (code only, renders checked privately)
- `plantlib.py`: shaped leaves/petals/blades, cut-out leaf cards (alpha atlas, 4 tris a leaf), sprig cards for LOD1/2,
  greyscale detail atlas tinted by vertex colour, GLB writer (materials leaf / leafcut / wood, nodes `<variant>__lod<k>__<mat>`).
- `shrubs.py` + `species_shrubs.py`: 12 Southeast shrubs in 3 kits (boxwood globe + natural, privet hedge, dwarf yaupon,
  azalea, hydrangea, Knock Out rose, gardenia, loropetalum, Indian hawthorn, nandina, lavender). Look is close; see fixes below.
- `flowers.py` + `species_flowers.py`: 11 flowers in 3 kits (first render of the bulbs kit only).
- `plant_look.py`: Cycles look renders (texture x vertex colour, alpha cut-outs). `build.py`: builds kits, prints tris.

## First things on resume
1. flowers.py: `plant()` crashes on hosta (stems=0 still enters the stem loop; skip the loop when `S['stems'] == 0`).
2. Review the flower renders (tulip, daffodil, daylily, sunflower), fix, then perennials and bedding kits.
3. Shrub fixes: loropetalum fringe flowers too small/few; nandina foliage too airy (leaf_L ~.09, compound leaves larger);
   azalea flower shape (more open lobes); trim azalea/rose/natural boxwood LOD0 under 100k tris; check LOD1/LOD2 renders.
4. Kits must stay under 200k tris per GLB file (Perceptifx gate): split or trim.
5. Then grass/turf conditions, ornamental grasses, desert, wetland (plan in the thread).
6. Add wind attributes (_WIND_A/_B/_C, spec from the growth/wind lane) and species JSON in core/flora/species/ (their schema).
7. Registry: update library/landscape/registry.json entries (lane shrubs_flowers_grass) with status + evidence; run
   `python tools/landscape/registry.py all`.
8. 3-API release review (2 of 3) and close-up check before anything goes to the Workbench.

Setup: `pip install bpy trimesh manifold3d rtree scikit-image fast-simplification`;
`python recon/plants/build.py <kit> --out=<scratch>`; `python recon/plants/plant_look.py <glb> <outdir> --views=34,close`.
