# Supercar v11 (2026-11-27)

Edgar on v10: "This one has quite a few issues. Not very smooth paint. Lots of misses and glass is messed up. Probably a 6.5".
v11 keeps the same car (same mesh shape within 8 mm, same size, wheels and blue) and fixes those three things.

- `supercar_v11_before_after.jpg`: v10 vs v11, whole car plus close-ups of the nose/headlamp, front intakes, side sill and windshield.
- `ingame_v8_vs_v11.jpg`: local car-game capture, current game car (v8) on the left, v11 on the right. Not shipped.

Built with `recon/supercar_clean/finish.py` (+ `cut.py`) on the v10 float build (restore_trim.py output), then `quantize_glb.py`.
Perceptifx: M01, M02, M04, M05 pass; M03, M06, M09 do not apply (no textured paint). Host smoke test passes.
Not fixed: the scan's own ripples (hood creases) and the tyre outline, which comes from the wheel scan.
