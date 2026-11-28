# Elk v2 (2026-11-28)

Source: Edgar's Uploads build "Elk", `20261128T123814Z-d7b0d4` (Hunyuan3D-2 from the first of his 7 photos, 400,000
triangles): `jobs/app_20261128T123814Z-d7b0d4_a1/out_gpu/app_model.glb` on `mf-gen-jobs`. The build itself is untouched;
v2 is a separate library model (`elk_v2`).

What was wrong with the build, and why:
- Very dark in the Workbench: the builder's GLB has no `metallicFactor`, so glTF's default of 1.0 made the elk a fully
  metallic surface. Under the Workbench's room light that renders almost black, worst on the front and underside.
  Fixed here (metal 0) and in `tools/app_builds.mjs` for every future build.
- Blue patch on the throat/chest: the texture painter left sky-blue colour on a ribbed, slotted throat surface (deep
  fins, which also read as a hollow). Same ribbed pocket on the belly in front of the hind legs.
- Hooves: the legs just ended in rounded stumps.

Steps (run from a folder holding `in/app_model.glb`, scripts in `tools/`):
1. `vox.py 0.004 9 300` rebuilds one closed surface: signed distance near the surface from dense samples (plane distance
   of the 6 nearest), a morphological closing (radius 9 voxels) kept only where it fills a large slot inside the throat
   and belly boxes, a light smoothing inside those boxes, marching cubes. Everything else keeps the build's shape.
2. Reduce to 380,000 triangles (fast-simplification), flip faces outward, `bakepos.py` (Blender) unwraps new UVs and bakes
   each texel's position to a 4096 EXR.
3. `transfer.py` copies the build's own colours onto the new 4096 texture (nearest of 3.1M surface samples, bilinear).
4. `colourfix.py`: blue smears become the elk's own dark neck brown (keeping the fur light/dark pattern), baked shadows
   lifted (gamma 0.88), light sharpening, and a fur-detail normal map from the colour.
5. `make_v2.py out.glb` darkens white specks on the head and leg ends, adds cloven hooves with
   dewclaws (`hooves.py`, sized from each leg's own width, planted feet on the ground), writes the GLB with smooth normals
   and the same real-size node as the build.
`render.py` (Blender) and a three.js page with the Workbench's lights were used for the checks.

## Hooves, second pass (same day)
Edgar's close-ups showed the first hooves (`hooves.py`, separate lofted parts) as grey blocks stuck on the legs with the
leg end showing below. `make_v3.py out.glb` replaces them: `hoofshape.py` moves the body's own leg-end vertices into a
hoof (flare to a flat sole about 11.1 x 8.9 cm, i.e. a bull elk track of roughly 4 to 4.5 in long, an estimate from track
guides such as https://a-z-animals.com/blog/elk-tracks-identification-guide-for-snow-mud-and-more/; pointed toes; a cleft
at the front, heel and sole; a hairline over the coronet; dewclaw bumps on the back). The texture paints the hoof wall
dark with growth lines, and a metal/roughness map makes only the hooves glossy. Light and dark flecks are replaced by
the surrounding fur colour. `hooves.py` stays only as the leg-tip finder (`fit`, `TIPS`).
