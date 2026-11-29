# Supercar v19: Edgar's three spots on v18 (2026-11-28 screenshots)

Same car as v18 (outline vs the original game car: side 0.977, unchanged). v19 smooths the spots Edgar circled
in the Workbench and gives two ragged paint edges a drawn line. Every step projects ALL zone verts onto one
smooth surface, blended out at the zone edge (same method as v18). Coordinates: glTF, x side, y up, nose -z.

Order, on v18's skin (v18 README step 7 output, `q22g.npz`):
1. `roof2.py skin hf.npz out` (height field from `hf.py`): the roof behind the cabin was a groove and a 1 cm kick
   just ahead of the rear glass. One surface y = sum a_ij x^2i z^j (i<=3, j<=2) fitted on the clean roof
   (|x|<0.60, z 0.40..0.60, rms 0.8 mm) runs to the edge; the step under the edge follows its corner.
   Writes `roof_edge.npy` (edge corner height across the car).
2. `zsmooth.py` (median + gaussian height field along one axis, closest-point projection, any zone):
   - haunch sides above the rear wheels (scan marks): axis x, both sides, box y 0.80..0.96, z 0.95..1.90,
     13-cell median, arch circle (0.39, 1.437) r 0.455 left out.
   - rear fender tops: axis y, |x| outside the engine cover border + 5 cm, 25-cell median, PAINTONLY, MAXMV 0.035.
   - C-pillars beside the cover: axis x, box |x| 0.45..1.0, y 0.93..1.15, z 0.45..0.95, PAINTONLY.
   - behind the side window (the dent): axis x, box |x| 0.5..1.0, y 0.78..1.12, z 0.38..0.88, 19-cell median,
     PAINTONLY with PO_D0 0.002 PO_R 0.012 (moves right up to the glass edge).
3. Build: v18 build (`../v18/build16.py`, `cut15.py`) with `CUT_HOOK=cuthook2.py` (v18 cover border plus:
   roof edge paint line 6 mm under the edge corner; rear corners dark below 21.5 cm; arch liner lip 3.5 cm wide
   below 40 cm so no blue sliver hangs at the arch ends). Viewer BODY_DEC 1.0, game 0.045 / EXTRA_DEC 0.25,
   light 0.008 / 0.08.

Viewer 1,511,567 triangles; game copy 192,421. Evidence: evidence/supercar_v19/ (v18 | v19 at each spot).
