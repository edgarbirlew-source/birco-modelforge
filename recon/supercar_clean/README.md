# Supercar v10: clean-up of the game's supercar (2026-11-26)

Edgar: "I just needed it cleaned up" (after the from-scratch v9 redesign, which is archived and not used).

`restore_trim.py v8.glb v6.glb out.glb [ARCH=0.60] [ROUNDS=3]` (Blender as a Python module), then
`engine/ai3d/vehicle/quantize_glb.py out.glb ccc_supercar_v10.glb`.

v7's "full paint" pass moved about 37k faces from trim to paint, so the headlamps, intakes, grille, splitter, sills, rear
panel and diffuser became blue paint with dark blotches. The script puts every v8 paint face that v6 had as trim back to trim
(matched by face centre; v5 to v8 share one mesh), keeps the wheel-arch lips paint (within ARCH m of a wheel centre, |x| > 0.7),
tidies the border by an area-weighted majority over neighbouring faces, and draws the restored faces with a neutral grey copy of
v6's texture (material `trim_restored`), so a repaint never leaves old blue on them. Mesh, vertex positions, UVs, the paint
texture and the paint shop's `paintHue` extras are untouched.

Result: 30,790 faces restored; Perceptifx M01-M06 and M09 pass. Evidence: evidence/supercar_v10.
Tried and dropped: Taubin smoothing and per-texel line clean-up (no visible gain in game; smoothing made the scan look lumpier).

## v11 finish (2026-11-27): `finish.py` + `cut.py`

`CUT_ITER=16 python3 finish.py v10_float.glb out.glb`, then `quantize_glb.py`. On the body mesh:
1. Classes: paint, trim (satin_trim + trim_restored), glass, tail lamp, headlamp (bright trim texels at the front, z 0.45 to 0.85 m).
   Trim faces on the wheel-arch lips go back to paint.
2. Small islands (paint < 40 cm², trim < 25 cm², glass/headlamp < 20 cm²) flip to their surroundings; 6 rounds of area-weighted majority tidy.
3. Taubin smoothing (12 rounds) on paint and glass only, borders and open edges pinned, capped at 8 mm.
4. `cut.py`: per-vertex class weights are diffused, and border triangles are cut along the zero line between the two classes,
   so borders follow smooth curves instead of the triangle sawtooth. Tail lamps stay uncut (they keep their texture).
5. Materials are untextured: paint in v10's blue (20 to 45 percentile texels) with clear coat and NO paintHue extras, so the game
   and the paint shop repaint the whole material; satin trim; dark tinted glass; light grey headlamps. Smooth normals by angle (45°).
