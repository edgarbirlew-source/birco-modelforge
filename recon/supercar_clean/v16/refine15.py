# v15: split the coarse shell's long edges where they cross a designed border (vents, lamps, front fascia, tail lamps,
# rear panel) so the cut lines follow the drawn shapes exactly instead of zig-zagging across big flat triangles
import json as _json
def sdpoly(Q, poly):                                         # signed distance, + inside
    d = np.full(len(Q), np.inf); inside = np.zeros(len(Q), bool); n_ = len(poly)
    for k in range(n_):
        a_, b_ = poly[k], poly[(k + 1) % n_]; ab = b_ - a_
        t_ = np.clip(((Q - a_) @ ab) / (ab @ ab), 0, 1); d = np.minimum(d, np.linalg.norm(Q - (a_ + t_[:, None] * ab), axis=1))
        c1 = (a_[1] > Q[:, 1]) != (b_[1] > Q[:, 1]); xx = a_[0] + (Q[:, 1] - a_[1]) * ab[0] / (ab[1] + 1e-12)
        inside ^= c1 & (Q[:, 0] < xx)
    return np.where(inside, d, -d)
_src = open(os.path.join(HERE, 'cut15.py')).read()
for _name in ('LAMP_PX = ', 'LS = ', 'LAMP = ', 'FASCIA = ', 'FANG = ', 'TAIL = '):
    _line = next(l for l in _src.splitlines() if l.startswith(_name)); exec(_line)
_mu, _uu, _vv, _nn = np.load(os.path.join(HERE, 'lampframe.npy'))
_VENTS = [v_ for v_ in _json.load(open(os.path.join(HERE, 'vents_top.json'))) if v_['area'] > 0.03 and not (abs(v_['x']) < 0.05 and v_['z'] < 0)]
def _codes(Pb):
    G = np.c_[Pb[:, 0], Pb[:, 2], -Pb[:, 1]]; code = np.zeros(len(G), np.int64); bit = 1
    for v_ in _VENTS:
        pl = np.array(v_['poly'])
        for sgn in ((1, -1) if v_['x'] > 0.05 else (1,)):
            code |= ((G[:, 1] > 0.62) & (sdpoly(np.c_[G[:, 0] * sgn, G[:, 2]], pl) > 0)) * bit; bit <<= 1
    for sgn in (1, -1):
        p_ = G * [sgn, 1, 1] - _mu; ok = (np.abs(p_ @ _nn) < 0.08) & (np.linalg.norm(p_, axis=1) < 0.40)
        code |= (ok & (sdpoly(np.c_[p_ @ _uu, p_ @ _vv], LAMP) > 0)) * bit; bit <<= 1
    Q = np.c_[np.abs(G[:, 0]), G[:, 1]]
    fz = (G[:, 2] < -1.85) & (G[:, 1] < 0.50)
    code |= (fz & (sdpoly(Q, FASCIA) > 0)) * bit; bit <<= 1
    code |= (fz & (sdpoly(Q, FANG) > 0)) * bit; bit <<= 1
    rz = (G[:, 2] > 1.90) & (G[:, 1] < 0.90)
    code |= (rz & (sdpoly(Q, TAIL) > 0)) * bit; bit <<= 1
    code |= (rz & (Q[:, 0] < 0.73) & (Q[:, 1] < 0.755)) * bit; bit <<= 1
    return code
for f in bm.faces: f.material_index = int(cls[f.index])
for it_ in range(6):
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    Pb = np.array([v.co[:] for v in bm.verts]); cd = _codes(Pb)
    E_ = [e for e in bm.edges if cd[e.verts[0].index] != cd[e.verts[1].index] and e.calc_length() > 0.008]
    _el = [e for e in bm.edges if cd[e.verts[0].index] == cd[e.verts[1].index] and e.calc_length() > 0.03]   # long edge bridging a shape
    if _el:
        _cm = _codes(np.array([(e.verts[0].co + e.verts[1].co)[:] for e in _el]) * 0.5)
        E_ += [e for e, c_ in zip(_el, _cm) if c_ != cd[e.verts[0].index]]
    _fl = [f for f in bm.faces if f.calc_area() > 4e-4 and len({cd[v.index] for v in f.verts}) == 1]
    if _fl:
        _cf = _codes(np.array([f.calc_center_median()[:] for f in _fl]))
        _fp = [f for f, c_ in zip(_fl, _cf) if c_ != cd[f.verts[0].index]]
        if _fp: bmesh.ops.poke(bm, faces=_fp); print('refine poke', len(_fp)); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); continue
    if not E_: break
    bmesh.ops.subdivide_edges(bm, edges=E_, cuts=1, use_grid_fill=False)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    print('refine pass', it_, 'edges split', len(E_))
bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.verts.index_update(); bm.faces.index_update()
cls = np.array([f.material_index for f in bm.faces]); area = np.array([f.calc_area() for f in bm.faces])
ev = np.array([(e.verts[0].index, e.verts[1].index) for e in bm.edges]); deg = np.bincount(ev.ravel(), minlength=len(bm.verts)).astype(float); deg[deg == 0] = 1
print('refined faces', len(bm.faces))
