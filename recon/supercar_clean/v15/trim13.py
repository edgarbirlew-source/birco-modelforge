# v13 trim: real separate parts along every class border of the finished body (glass surrounds, lamp bezels, vent/intake/arch/sill edges)
from collections import defaultdict
from scipy.spatial import cKDTree as _KD
bm.normal_update(); bm.verts.index_update(); bm.faces.index_update(); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
PV = np.array([v.co[:] for v in bm.verts]); NV = np.array([v.normal[:] for v in bm.verts])
FF = np.array([[v.index for v in f.verts] for f in bm.faces])
ed = defaultdict(list)
for fi, tri in enumerate(FF):
    for k in range(3):
        a_, b_ = tri[k], tri[(k + 1) % 3]; ed[(min(a_, b_), max(a_, b_))].append(fi)
GROUPS = {'trim_glass_surround': [], 'trim_lamp_bezel': [], 'trim_edge_black': []}
for e_, fs in ed.items():
    if len(fs) != 2: continue
    c1, c2 = sorted((int(cls[fs[0]]), int(cls[fs[1]])))
    if c1 == c2: continue
    if 2 in (c1, c2): GROUPS['trim_glass_surround'].append(e_)
    elif c2 >= 3: GROUPS['trim_lamp_bezel'].append(e_)
    else: GROUPS['trim_edge_black'].append(e_)
def _chains(edges):
    nb = defaultdict(list)
    for a_, b_ in edges: nb[a_].append(b_); nb[b_].append(a_)
    used = set(); out = []
    def walk(s, n):
        path = [s, n]; used.add((min(s, n), max(s, n)))
        while len(nb[n]) == 2:
            nx = nb[n][0] if nb[n][0] != path[-2] else nb[n][1]; k = (min(n, nx), max(n, nx))
            if k in used: break
            used.add(k); path.append(nx); n = nx
        return path
    for v in list(nb):
        if len(nb[v]) != 2:
            for n in nb[v]:
                if (min(v, n), max(v, n)) not in used: out.append(walk(v, n))
    for v in list(nb):
        for n in nb[v]:
            if (min(v, n), max(v, n)) not in used: out.append(walk(v, n))
    return out
TRIM_R = {'trim_glass_surround': (0.013, 0.0045), 'trim_lamp_bezel': (0.008, 0.004), 'trim_edge_black': (0.007, 0.004)}   # half-width across the border, height off the surface
TRIM_MIN = {'trim_glass_surround': 0.06, 'trim_lamp_bezel': 0.04, 'trim_edge_black': 0.12}
def ribbon(R, Nr, w, h, closed, seg=int(os.environ.get('TRIM_SEG', '6'))):
    """flat oval moulding that lies on the body: w across the border, h proud of the surface"""
    T = np.gradient(R, axis=0)
    if closed: T[0] = T[-1] = R[1] - R[-2]
    T /= np.linalg.norm(T, axis=1)[:, None] + 1e-12
    S = np.cross(T, Nr); S /= np.linalg.norm(S, axis=1)[:, None] + 1e-12
    N2 = np.cross(S, T)
    a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    rings = [R[i] + N2[i] * h * 0.25 + w * np.cos(a)[:, None] * S[i] + h * np.sin(a)[:, None] * N2[i] for i in range(len(R))]
    if closed: rings = rings[:-1]
    from mfgeom import loft, grid_faces
    if closed:
        Vr = np.array(rings).reshape(-1, 3); nr = len(rings); F_ = []
        for i in range(nr):
            j = (i + 1) % nr
            for k in range(seg):
                k2 = (k + 1) % seg; F_ += [(i * seg + k, j * seg + k, j * seg + k2), (i * seg + k, j * seg + k2, i * seg + k2)]
        return Vr, F_
    return loft(rings, True, True)
STEP = float(os.environ.get('TRIM_STEP', '0.025'))
TRIM = []; tstats = {}
for gname, edges in GROUPS.items():
    parts = []; L_ = 0.0
    for ch in _chains(edges):
        Q = PV[ch]; closed = ch[0] == ch[-1]
        seg = np.linalg.norm(np.diff(Q, axis=0), axis=1); tot = seg.sum()
        if tot < TRIM_MIN[gname]: continue
        if '_VENT_SKIP' in globals() and _VENT_SKIP(Q): continue          # v15: vents get their own clean drawn bead (parts15)
        s_ = np.r_[0, np.cumsum(seg)]; n_ = max(int(tot / STEP), 3) + 1
        ss = np.linspace(0, tot, n_); R = np.c_[[np.interp(ss, s_, Q[:, k]) for k in range(3)]].T
        Nn = NV[ch]; Nr = np.c_[[np.interp(ss, s_, Nn[:, k]) for k in range(3)]].T
        for _ in range(int(os.environ.get("TRIM_SMOOTH", "14"))):                                   # smooth the bead path (removes the stair-step of the triangle cut)
            if closed:
                R[:-1] = 0.5 * R[:-1] + 0.25 * (np.roll(R[:-1], 1, 0) + np.roll(R[:-1], -1, 0)); R[-1] = R[0]
            else:
                R[1:-1] = 0.5 * R[1:-1] + 0.25 * (R[:-2] + R[2:])
        Nr /= np.linalg.norm(Nr, axis=1)[:, None] + 1e-12
        if len(R) < 3: continue
        parts.append(ribbon(R, Nr, *TRIM_R[gname], closed)); L_ += tot
    if parts: TRIM.append((gname, merge(*parts)))
    tstats[gname] = (len(parts), round(L_, 2))
print("dbg", len(ed), sum(len(v) == 2 for v in ed.values()), {k: len(v) for k, v in GROUPS.items()}); print("trim chains (count, metres):", tstats)
