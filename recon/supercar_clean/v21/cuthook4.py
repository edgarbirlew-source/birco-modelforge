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
# v21: lower arch ends at the sill: paint under the sill line (y 0.211 front of the door, 0.216 behind it) goes dark, so no blue
# sliver curls down between the arch lip and the sill (Edgar's v20 screenshots)
_sz = (np.abs(G[:, 0]) > 0.72) & (G[:, 1] < 0.30) & (((G[:, 2] > -1.0) & (G[:, 2] < -0.40)) | ((G[:, 2] > 0.70) & (G[:, 2] < 1.15))) & (Wv[:, 2] + Wv[:, 3] + Wv[:, 4] < 0.3)
_ys = np.where(G[_sz, 2] < 0, 0.211, 0.216)
_t = np.clip(0.5 + (_ys - G[_sz, 1]) / 0.004, 0, 1)
_p = Wv[_sz, 0] + Wv[_sz, 1]; _l = np.maximum(Wv[_sz, 1], _p * _t); Wv[_sz, 1] = _l; Wv[_sz, 0] = _p - _l
print('cut hook: sill line verts', int((_t > 0.5).sum()))
# v21: headlamps: the skin round each lamp opening is paint right up to the bezel (v20 had a ragged dark fringe and blue specks
# there), except below the lamp where the black fascia meets it
from scipy.ndimage import gaussian_filter1d as _g1
_mu, _uu, _vv, _nn = np.load(os.environ.get('LAMPFRAME', os.path.join(HERE, 'lampframe.npy')))
_LP = np.array([(182,306),(300,298),(372,328),(438,374),(478,436),(506,512),(486,520),(446,480),(408,420),(380,398),(320,362),(236,350),(184,330)], float)
_LP = (_LP - (410, 395)) * 1.18 + (410, 395); _LP = np.c_[-(_LP[:, 0] - 400) / 1000, (400 - _LP[:, 1]) / 1000]
_Q = np.r_[_LP, _LP[:1]]; _sg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_Q, axis=0), axis=1))]; _s = np.linspace(0, _sg[-1], 400, endpoint=False)
_LA = np.c_[np.interp(_s, _sg, _Q[:, 0]), np.interp(_s, _sg, _Q[:, 1])]; _LA = np.c_[_g1(_LA[:, 0], 0.006 / (_sg[-1] / 400), mode='wrap'), _g1(_LA[:, 1], 0.006 / (_sg[-1] / 400), mode='wrap')]
_ON = np.roll(_LA, -1, 0) - np.roll(_LA, 1, 0); _ON = np.c_[_ON[:, 1], -_ON[:, 0]]; _ON /= np.linalg.norm(_ON, axis=1)[:, None]
_ar = 0.5 * np.sum(_LA[:, 0] * np.roll(_LA[:, 1], -1) - np.roll(_LA[:, 0], -1) * _LA[:, 1])
if _ar < 0: _ON = -_ON                                              # outward normals
for _sgn in (1, -1):
    _X = G * [_sgn, 1, 1] - _mu; _uv = np.c_[_X @ _uu, _X @ _vv]; _dn = _X @ _nn
    _c = (np.abs(_dn) < 0.06) & (np.linalg.norm(_X, axis=1) < 0.4) & (G[:, 0] * _sgn > 0) & (Wv[:, 2] + Wv[:, 3] + Wv[:, 4] < 0.3)
    _ci = np.where(_c)[0]
    if not len(_ci): continue
    _d = np.linalg.norm(_uv[_ci, None, :] - _LA[None], axis=2); _j = _d.argmin(1); _dm = _d[np.arange(len(_ci)), _j]
    _side = np.einsum('ij,ij->i', _uv[_ci] - _LA[_j], _ON[_j]) > 0
    _keep = (_ON[_j, 1] < 0.55)                                       # not the lamp's lower edge (fascia side; +v points down)
    _t = np.clip(0.5 + (0.030 - _dm) / 0.010, 0, 1) * _side * _keep
    _p = Wv[_ci, 0] + Wv[_ci, 1]; _pa = np.maximum(Wv[_ci, 0], _p * _t); Wv[_ci, 0] = _pa; Wv[_ci, 1] = _p - _pa
    print('cut hook: headlamp surround paint verts', int((_t > 0.5).sum()))
# v21: skin beside the tail lamps' outer ends is paint (a small dark flap was drawn there)
_tz = (np.abs(G[:, 0]) > 0.86) & (G[:, 2] > 1.80) & (G[:, 1] > 0.68) & (G[:, 1] < 0.90)
_s = Wv[_tz].sum(1); Wv[_tz] = 0; Wv[_tz, 0] = _s; print('cut hook: tail lamp end paint verts', int(_tz.sum()))
