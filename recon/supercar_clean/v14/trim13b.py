TM = {'trim_glass_surround': mk('trim_gloss_black', (0.012, 0.012, 0.014), 0.2, 0.12, coat=1.0),
      'trim_lamp_bezel': mk('trim_dark_chrome', (0.30, 0.31, 0.33), 1.0, 0.18),
      'trim_edge_black': mk('trim_satin_black', (0.018, 0.018, 0.02), 0.1, 0.4)}
ntri = 0
for gname, (Vt, Ft) in TRIM:
    mesh_obj(gname, (Vt, Ft), TM[gname], root); ntri += len(Ft)
print('trim tris', ntri)
