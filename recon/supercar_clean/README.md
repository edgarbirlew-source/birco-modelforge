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
