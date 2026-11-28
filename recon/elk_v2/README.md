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

## Elk v3: face clean-up and rig (2026-11-28 evening)
Edgar wanted the face cleaned up to the standard of his bison build, and every animal rigged. The photo bull was bugling,
so the build had an open ring-shaped mouth, no eyes, a blunt box nose, white smears on the antlers and white blobs at the
ear bases. Reference sheet with sources: `SPECS.md`. Library id `elk_v3`; `elk_v2` moved to the archive for rollback.

Steps (same folder layout as above):
1. `vox_sdf.py 0.004 9 300` is `vox.py` stopped before marching cubes: it saves the signed distance (`sdf_base.npy`).
2. `face_edit.py` works on that distance field in a box round the head: closes the mouth (local closing, then a full
   signed distance and hard smoothing of the muzzle only), lengthens the face 6 % in front of the eyes and tapers the
   muzzle 15 % toward the nose (exact inverse warp), tucks the chin under the upper lip, then carves eye sockets with
   almond eyeballs, brow and cheek, tear-gland slits, comma nostrils, a lip line, and adds a knobbly burr ring at each
   antler base. It saves the feature positions (`face_marks.npy`) for the paint step. `sec.py` draws head sections.
3. Reduce to 380,000 triangles, `bakepos.py`, `transfer.py`, `colourfix.py` as before.
4. `make_v4.py out.glb`: v3's clean-up (now on the padded image: v3 median-filtered across UV island borders, which is
   what painted the black specks along seams), softens the flat colour cells on the face and adds a fine fur grain,
   paints the eyes (dark iris, horizontal pupil, gloss 0.08), lid rims, glands, nostrils, nose pad, lip line, burrs,
   antlers (geodesic distance from the burr and from each tine tip: dark base, brown beam, ivory polished tips) and tones
   the ear-base blobs; the fur normal map is rebuilt from the final colour.
5. `node rig_it.mjs in.glb out.glb` runs the app's own Rig it (`host/rig.mjs`, kind creature): 16 bones, Idle, Walk,
   Run, Sit, Lay.
