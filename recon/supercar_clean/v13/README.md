# Supercar v13: trim + clean borders on the v12 skin

Same body as v12 (`../v12`, skin `skinC_dec.npz` from `vol3.py` → `bdec.py` → `dec.py`). New in v13:

- `cut13.py`: class weights averaged with the mirrored vertex (left = right), headlamps replaced by one clean
  hockey-stick shape on both sides (signed distance to a polygon in the lamp plane, `lampframe.npy`), `CUT_ITER=40`.
- `build13.py`: bigger island limits for paint/black (0.010 / 0.008 m²).
- `trim13.py` / `trim13b.py`: every finished class border is chained, resampled at 2.2 cm, smoothed
  (`TRIM_SMOOTH`, default 14) and swept as an oval moulding: `trim_glass_surround` (gloss black, 26 mm wide),
  `trim_lamp_bezel` (dark chrome), `trim_edge_black` (satin black). Separate objects; names avoid "wheel"/"window".

```
CUT_ITER=40 MFGEOM=recon/sedan python3 build13.py skinC_dec.npz v13.glb
python3 engine/ai3d/vehicle/quantize_glb.py v13.glb v13q.glb
```
About 189k triangles with wheels (game limit 200k). Evidence: `evidence/supercar_v13`.
