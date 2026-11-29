# Supercar v21: Edgar's ten Workbench screenshots of v20 and the first release review

Edgar sent ten close-ups of v20 (2026-11-29): swirly reflections on the door, behind the side window and on the haunches, a dark
notch at the outer end of each tail lamp, a ragged dark fringe above the headlamps, folded bezel tips, blue slivers where the
arches meet the sills, and a crude mirror. The release review (Claude 6/10, Gemini 4/10, OpenAI no credit) flagged the same
wavy sides. Same car as v20. Coordinates: glTF, x side, y up, nose -z.

Main finding: `engine/ai3d/vehicle/quantize_glb.py` stored normals as int8. That is a 0.45 degree step, which shows as blotchy
swirls in glossy paint. Normals are now int16, and a zebra render of the int16 file matches the float file.

Order, on v20's skin (`q25t.npz`, v20 README step 3 output):
1. `flank.py in out 6 8`: door and sill-top sides (y 0.18-0.80, z -0.95-1.02) are projected sideways onto one symmetric
   Legendre surface |x|(y, z) (rms 1.2 mm).
2. `zfit.py` (general zone fit along a direction, symmetric, Legendre degrees I J):
   - B-pillar base `"-0.75,0.66,0" "-1.0,-0.5,0.70,1.12,0.35,1.25" 8 10`
   - A-pillar base `"-0.5,0.87,0" "-1.0,-0.55,0.72,0.98,-1.15,-0.55" 6 7`
   - haunch tops `"-0.45,0.9,0" "-1.06,-0.6,0.75,1.05,1.1,1.95" 6 8`
3. `fillslit.py in out`: closes the hairline slits tail3 left beside the rear panel's side edges (x +-0.73).
4. `lampedge.py in ../v20-parts.npz out` (Blender python): moves every vert of each lamp opening onto the lamp outline, relaxes
   3 rings and puts them back on the surface. Headlamps get only the top and ends; tail lamps get the whole loop, which closes
   the 5 cm overcut at the outer corner. Then step 2 again for the mirror root, `"-0.9,0.45,0" "-1.0,-0.72,0.74,0.96,-0.90,-0.40" 4 4`.
5. `fixbezel.py parts_in parts_out`: lamp bezels re-swept with 12 sides, and the tube radius cut to 0.6 times the local turn radius
   at the sharp lamp ends (no folded tabs).
6. Build: v18 build (`build16.py`, `cut15.py`) with `parts16.py` from here (new mirrors: shaped housing, dark glass in a black
   rim, slim blade stalk), `CUT_HOOK=cuthook4.py PANEL_NPY=../v20/panel_outline.npy ROOF_EDGE=../v20/roof_edge.npy
   LAMPFRAME=lampframe.npy`. cuthook4 = v20 hook, plus paint under the sill line at the arch ends goes dark, plus paint right up
   to the headlamp bezels except on the fascia side.
   Viewer BODY_DEC 1.0 / EXTRA_DEC 0.25, game 0.045 / 0.25, light 0.008 / 0.08.

Viewer 1,519,600 triangles (33.6 MB with int16 normals); game copy 192,955; light copy 97,535. Outline vs the original game car:
top 0.984, side 0.977, front 0.978. Evidence: evidence/supercar_v21 (v20 | v21 and close-ups).
