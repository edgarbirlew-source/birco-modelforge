# v22: engine cover border runs exactly along the crest of the channel's outer rise (a smooth designed line)
def _xw(z): return 0.39-0.275*(z-1.1)
_zc = lambda z: np.clip(z, 0.78, 1.65)
_sc = lambda z: 0.063+0.206*(_zc(z)-0.8)+0.004
_sv = np.abs(G[:, 0]) - _xw(G[:, 2])
_hz = (G[:, 2] > 0.76) & (G[:, 2] < 1.62) & (_sv > -0.10) & (_sv < 0.28) & (G[:, 1] > 0.85) & (Wv[:, 3] + Wv[:, 4] < 0.1)
_t = np.clip(0.5 + (_sc(G[_hz, 2]) - _sv[_hz]) / 0.008, 0, 1)        # 1 = cover
Wv[_hz] = 0; Wv[_hz, 2] = _t; Wv[_hz, 0] = 1 - _t
print('cut hook: cover border verts', _hz.sum())
