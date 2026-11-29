# Supercar v20: Edgar's notes on v19 (2026-11-29 Workbench screenshots)

Edgar: in the Materials light the car "looks like modelling clay"; in real light it is better, "but there's still some issues
with the taillights lining up and the details around the taillights and the trim". Same car as v19 (outline vs the original
game car: top 0.984, side 0.976, front 0.979). Coordinates: glTF, x side, y up, nose -z.

Order, on v19's skin (`q24h.npz`, v19 README step 2 output):
1. `hood.py in out`: the hood top had 2-5 mm lumps 20-30 cm across, different left and right. One symmetric surface
   y = sum a_ij x^2i t^j (i<=5, j<=6) fitted to the hood paint (rms 1.4 mm); hood paint verts move vertically onto it,
   blended out at the zone edge, open edges, other classes on the surface and where the surface turns steep.
2. `rearsym.py in out` (Blender python): rear face height field z(x, y), made left/right symmetric (one corner was +8 mm,
   the other -8 mm), median + gaussian, zone verts move along z onto it.
3. `tail3.py skin parts_in out parts_out` (Blender python, `pip install triangle`): v18's dark rear panel ran up to y 0.745
   right across to |x| 0.73 where the lamps come down to 0.72, so panel and lamp openings were one merged hole. The panel's
   top corners now step down under each lamp, 2.5 cm below its lower edge. The skin round both lamps, the band between them
   and the rear corners beside the panel is cut away and re-made (constrained Delaunay on a smooth symmetric rear field,
   stitched to the untouched skin vertex for vertex); panel pocket + lip, lamp housings, bezels and lenses are rebuilt on
   the same field. Writes `<out>_panel.npy` (the panel outline, saved here as `panel_outline.npy`).
4. Build: v18 build (`../v18/build16.py`, `cut15.py`) with `CUT_HOOK=cuthook3.py PANEL_NPY=panel_outline.npy
   ROOF_EDGE=roof_edge.npy` (v19 hook plus: the rear face is paint except one dark panel band on the new outline and the
   reflectors, so no lamp-red strip and no second chrome ring is drawn on the paint round the lamps).
   Viewer BODY_DEC 1.0, game 0.045 / EXTRA_DEC 0.25, light 0.008 / 0.08.

Viewer 1,505,677 triangles; game copy 187,928; light copy 99,523. Evidence: evidence/supercar_v20 (v19 | v20).
