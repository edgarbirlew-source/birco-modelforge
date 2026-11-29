# v22: engine cover border runs exactly along the crest of the channel's outer rise (a smooth designed line)
def _xw(z): return 0.39-0.275*(z-1.1)
_zc = lambda z: np.clip(z, 0.78, 1.65)
_sc = lambda z: 0.063+0.206*(_zc(z)-0.8)+0.004
_sv = np.abs(G[:, 0]) - _xw(G[:, 2])
_hz = (G[:, 2] > 0.76) & (G[:, 2] < 1.62) & (_sv > -0.10) & (_sv < 0.28) & (G[:, 1] > 0.85) & (Wv[:, 3] + Wv[:, 4] < 0.1)
_t = np.clip(0.5 + (_sc(G[_hz, 2]) - _sv[_hz]) / 0.008, 0, 1)        # 1 = cover
Wv[_hz] = 0; Wv[_hz, 2] = _t; Wv[_hz, 0] = 1 - _t
print('cut hook: cover border verts', _hz.sum())
# v19: roof rear edge: paint stops on one clean line just under the roof's edge corner, the step below is the dark frame
_E = np.load(os.environ.get('ROOF_EDGE', 'roof_edge.npy'))
_ax = np.abs(G[:, 0]); _rz = (_ax < 0.365) & (G[:, 2] > 0.68) & (G[:, 2] < 0.745) & (G[:, 1] > 1.085) & (Wv[:, 2] < 0.5)
_yt = np.interp(G[_rz, 0], _E[:, 0], _E[:, 1]) - 0.006
_t = np.clip(0.5 + (G[_rz, 1] - _yt) / 0.003, 0, 1) * np.clip(0.5 + (0.735 - G[_rz, 2]) / 0.004, 0, 1)
Wv[_rz] = 0; Wv[_rz, 0] = _t; Wv[_rz, 1] = 1 - _t
print('cut hook: roof edge verts', _rz.sum())
# v20: rear: one dark panel whose top corners step down under the tail lamps (tail3.py outline), paint everywhere else on the
# rear face (no lamp-red strip and no second chrome ring on the paint round the lamps: the modelled bezel sits on the opening)
_PN = np.load(os.environ.get('PANEL_NPY', 'panel_outline.npy'))
_rz = (G[:, 2] > 1.85) & (G[:, 1] > 0.20) & (G[:, 1] < 0.84) & (np.abs(G[:, 0]) < 1.0) & (Wv[:, 2] < 0.3)
_Q = G[_rz, :2]; _wd = np.clip(0.5 + (sdpoly(_Q, _PN) + 0.006) / 0.004, 0, 1)
_Qa = np.c_[np.abs(_Q[:, 0]), _Q[:, 1]]; _wr = np.clip(0.5 + sdrect(_Qa, 0.80, 0.92, 0.29, 0.36) / 0.03, 0, 1)
_w = np.maximum(_wd, _wr); Wv[_rz] = 0; Wv[_rz, 1] = _w; Wv[_rz, 0] = 1 - _w
print('cut hook: rear panel/lamp verts', _rz.sum())
# v19: rear corners: the paint ends on one straight line 21.5 cm up, below it the dark lower edge (the scan's ragged bottom goes dark)
_bz = (G[:, 2] > 1.84) & (np.abs(G[:, 0]) > 0.55) & (G[:, 1] < 0.26) & (Wv[:, 3] + Wv[:, 4] + Wv[:, 2] < 0.3)
_t = np.clip(0.5 + (G[_bz, 1] - 0.215) / 0.004, 0, 1); _p = Wv[_bz, 0] + Wv[_bz, 1]
Wv[_bz, 0] = _p * _t * (Wv[_bz, 0] > 0.0); Wv[_bz, 1] = _p - Wv[_bz, 0]
print('cut hook: rear corner bottom verts', _bz.sum())
# v19: lower ends of the wheel arches: the liner lip widens to 3.5 cm below 40 cm so no blue sliver hangs at the arch ends
for _cy, _cz, _ra in ((0.395, -1.269, 0.435), (0.39, 1.437, 0.445)):
    _r = np.hypot(G[:, 1] - _cy, G[:, 2] - _cz); _z = (_r < _ra + 0.06) & (np.abs(G[:, 0]) > 0.75) & (G[:, 1] < 0.40) & (Wv[:, 2] + Wv[:, 3] + Wv[:, 4] < 0.3)
    _t = np.clip(0.5 + (_ra + 0.035 - _r[_z]) / 0.006, 0, 1) * np.clip(0.5 + (0.40 - G[_z, 1]) / 0.03, 0, 1)
    _p = Wv[_z, 0] + Wv[_z, 1]; _l = np.maximum(Wv[_z, 1], _p * _t); Wv[_z, 1] = _l; Wv[_z, 0] = _p - _l
    print('cut hook: arch end verts', _z.sum())
