"""Name fused segments of a vehicle and split the plain body into panels. Returns per-face part names."""
import numpy as np, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
def frame(m):
    lo, hi = m.vertices.min(0), m.vertices.max(0); ext = hi - lo; L = 0 if ext[0] >= ext[2] else 2; S = 2 - L
    return lo, hi, ext, L, S
def face_colours(m):
    tex = np.asarray(m.visual.material.baseColorTexture.convert('RGB')).astype(float); Ht, Wt = tex.shape[:2]
    out = np.zeros((len(m.faces), 3))
    for w in ([1/3, 1/3, 1/3], [.6, .2, .2], [.2, .6, .2], [.2, .2, .6]):
        uv = (m.visual.uv[m.faces] * np.array(w)[None, :, None]).sum(1)
        out += tex[np.clip(((1 - uv[:, 1]) * Ht).astype(int), 0, Ht - 1), np.clip((uv[:, 0] * Wt).astype(int), 0, Wt - 1)]
    return out / 4
def name_vehicle(m, seg, seen):
    a = m.area_faces; c = m.triangles_center; n = m.face_normals; F = len(c)
    lo, hi, ext, L, S = frame(m); col = face_colours(m); br = col.mean(1)
    u = (c[:, L] - lo[L]) / ext[L]; s = (c[:, S] - lo[S]) / ext[S] - 0.5; y = (c[:, 1] - lo[1]) / ext[1]
    nL, nS, nY = n[:, L], n[:, S], n[:, 1]
    K = seg.max() + 1; A = np.bincount(seg, weights=a, minlength=K); tot = a.sum()
    W = lambda v: np.bincount(seg, weights=a * v, minlength=K) / np.maximum(A, 1e-12)
    su, ss, sy, snL, snS, snY, sbr = W(u), W(s), W(y), W(nL), W(nS), W(nY), W(br)
    sseen = W(seen.astype(float))
    def ext_of(v):
        mn = np.full(K, np.inf); mx = np.full(K, -np.inf); np.minimum.at(mn, seg, v); np.maximum.at(mx, seg, v); return mx - mn
    eu, es, ey = ext_of(u), ext_of(s), ext_of(y)
    body = int(np.argmax(A)); bodybr = sbr[body]
    name = np.array([''] * F, dtype=object)
    # ---- wheels: low, at the sides, round in side view
    wk = [k for k in range(K) if sy[k] < .38 and abs(ss[k]) > .25 and .25 < ey[k] < .65 and .06 < eu[k] < .32 and A[k] > tot * .004 and sseen[k] > .3]
    cents = []
    for k in wk:
        f = (seg == k) & (np.abs(nS) > .5)
        if f.sum() < 20: f = seg == k
        cents.append((np.average(u[f], weights=a[f]), np.sign(ss[k]), k))
    axles = []
    for uc, sd, k in cents:
        for ax in axles:
            if abs(ax[0] - uc) < .1: ax[1].append((uc, sd, k)); break
        else: axles.append([uc, [(uc, sd, k)]])
    axles = sorted(axles, key=lambda q: q[0])[:2] if len(axles) >= 2 else axles
    # ---- front: mirrors sit ahead of the cabin; else the end with the shorter overhang to the cabin
    mir = [k for k in range(K) if .55 < sy[k] < .9 and abs(ss[k]) > .38 and A[k] < tot * .01 and es[k] < .25 and k != body]
    gh = (y > .72) & (nY > .3); ghu = np.average(u[gh], weights=a[gh]) if gh.any() else .5
    if mir: front_low = np.average([su[k] for k in mir], weights=[A[k] for k in mir]) < ghu
    else: front_low = ghu > .5
    fu = (lambda v: v) if front_low else (lambda v: 1 - v)  # 0 = nose, 1 = tail
    U = fu(u); sfu = fu(su); fnL = nL * (-1 if front_low else 1)  # + = facing forward
    fsign = -1 if front_low else 1
    up = np.array([0, 1, 0.]); fwd = np.zeros(3); fwd[L] = fsign; left = np.cross(up, fwd); lsign = np.sign(left[S])  # +s means left if lsign>0
    side = lambda v: 'left' if v * lsign > 0 else 'right'
    rad = None; wheelc = []
    for ax in axles:
        for sd in (-1, 1):
            ks = [k for uc, d, k in ax[1] if d == sd]
            if not ks: continue
            f = np.isin(seg, ks); uc = np.average(u[f], weights=a[f])
            yc = np.average(y[f & (np.abs(nS) > .5)] if (f & (np.abs(nS) > .5)).any() else y[f], weights=a[f & (np.abs(nS) > .5)] if (f & (np.abs(nS) > .5)).any() else a[f])
            wheelc.append((uc, yc, sd, ey[ks].max()))
    for uc, yc, sd, eyy in wheelc:
        r = eyy * ext[1] / 2 * 1.04; d = np.hypot((u - uc) * ext[L], (y - yc) * ext[1])
        inner = np.abs(s) > .5 - .2 if True else None
        f = (d < r) & (np.sign(s) == sd) & (np.abs(s) > .30)
        nm = 'wheel_' + ('front' if fu(uc) < .5 else 'rear') + '_' + side(sd); name[f] = nm
    hiR = y > .9; u_roof = np.quantile(U[hiR], .05) if hiR.sum() > 50 else .35
    # ---- named small parts from segments
    for k in range(K):
        if k == body or A[k] < tot * .0003 or sseen[k] < .4: continue
        f = (seg == k) & (name == '')
        if not f.any(): continue
        U0, distinct = sfu[k], abs(sbr[k] - bodybr) > 35
        if k in mir and (U0 < .6):  # the mirror is what sticks out; a window caught in the same region goes on below
            wide = f & (np.abs(s) > .43)
            for sd in (-1, 1): name[wide & (np.sign(s) == sd)] = 'mirror_' + side(sd)
            f = f & ~wide
            if f.sum() < 50: continue
        if (U0 < .1 or U0 > .9) and es[k] > .6 and ey[k] < .3 and sy[k] < .55:  # a bar across the nose or tail: the bumper
            name[f] = 'bumper_front' if U0 < .5 else 'bumper_rear'; continue
        if U0 < u_roof - .1 and abs(ss[k]) < .2 and snY[k] > .4 and sy[k] > .5 and A[k] < tot * .03:  # raised and centred on the hood
            name[f] = 'hood_scoop'; continue
        if U0 > .88 and sy[k] < .3 and A[k] < tot * .003 and es[k] < .3:
            for sd in (-1, 1): name[f & (np.sign(s) == sd)] = 'exhaust_' + side(sd)
            continue
        if sy[k] > .62 and abs(sbr[k] - bodybr) > 20 and A[k] > tot * .002:  # glass
            nf = snL[k] * fsign
            ghmid = (np.quantile(U[gh], .1) + np.quantile(U[gh], .9)) / 2 if gh.any() else .5
            if abs(ss[k]) < .15 and snY[k] > .3 and abs(snS[k]) < .4: name[f] = 'windshield' if U0 < ghmid else 'rear_window'
            else:
                for sd in (-1, 1): name[f & (np.sign(s) == sd)] = 'side_glass_' + side(sd)
            continue
        if U0 < .12 and .2 < sy[k] < .75 and distinct and es[k] < .6:
            if abs(ss[k]) > .18 or es[k] > .5:
                for sd in (-1, 1): name[f & (np.sign(s) == sd)] = 'headlamp_' + side(sd)
            else: name[f] = 'grille_lamp'
            continue
        if U0 > .88 and .3 < sy[k] < .75 and es[k] < .6 and (distinct or col[f, 0].mean() > col[f, 1:].mean() + 25):
            if abs(ss[k]) > .1 or es[k] > .5:
                for sd in (-1, 1): name[f & (np.sign(s) == sd)] = 'tail_lamp_' + side(sd)
            else: name[f] = 'tail_lamp_centre'
            continue
        if distinct and A[k] < tot * .003: name[f] = 'trim_' + ('front' if U0 < .5 else 'rear') + '_' + (side(ss[k]) if abs(ss[k]) > .1 else 'centre')
    # ---- grille: nose faces between the headlamps
    hl = np.char.startswith(name.astype(str), 'headlamp')
    if hl.any():
        sl, sh = np.quantile(s[hl], [.0, 1.]); yl, yh = np.quantile(y[hl], [.0, 1.])
        lam_s = [np.abs(s[hl]).min()]
        g = (name == '') & (U < .1) & (fnL > .45) & (np.abs(s) < lam_s[0]) & (y > yl - .03) & (y < yh + .03)
        name[g] = 'grille'
    # ---- bumpers: the lowest band of the nose and tail
    yb = np.quantile(y[(U < .05) & (fnL > .3)], .5) if ((U < .05) & (fnL > .3)).any() else .3
    name[(name == '') & (U < .06) & (y < yb) & (y > .08)] = 'bumper_front'
    ybr = np.quantile(y[(U > .95) & (fnL < -.3)], .45) if ((U > .95) & (fnL < -.3)).any() else .3
    name[(name == '') & (U > .95) & (y < ybr) & (y > .08)] = 'bumper_rear'
    # ---- body panels from what is left (normals smoothed over a few cm so panel borders run straight)
    ns = n * a[:, None]; aa, bb = m.face_adjacency[:, 0], m.face_adjacency[:, 1]
    for _ in range(25):
        t = ns.copy(); np.add.at(t, aa, ns[bb]); np.add.at(t, bb, ns[aa]); ns = t / np.linalg.norm(t, axis=1, keepdims=True).clip(1e-9) * a[:, None]
    ns = ns / np.linalg.norm(ns, axis=1, keepdims=True).clip(1e-9); nY = ns[:, 1]; nL = ns[:, L]; fnL = nL * fsign
    rest = name == ''
    ws = name == 'windshield'; rw = name == 'rear_window'; sg = np.char.startswith(name.astype(str), 'side_glass')
    u_ws = np.quantile(U[ws], .02) if ws.any() else .35; u_rw = np.quantile(U[rw], .98) if rw.any() else .75
    belt = np.quantile(y[sg], .03) if sg.any() else .62
    fa = min([fu(w[0]) for w in wheelc], default=.2); ra = max([fu(w[0]) for w in wheelc], default=.8); rr = max([w[3] for w in wheelc], default=.4) * ext[1] / 2 / ext[L]
    under = rest & ((nY < -.35) & (y < .45) | (y < .1))
    top = rest & ~under & (np.abs(s) < .38) & (nY > .35) & ((y > belt - .04) | ((U < u_ws) & (nY > .55)) | ((U > u_rw) & (nY > .55)))
    nose = rest & ~under & ~top & (U < .07); tail = rest & ~under & ~top & (U > .93)
    sides = rest & ~under & ~top & ~nose & ~tail
    name[under] = 'underbody'
    name[top & (U < u_ws)] = 'hood'; name[top & (U >= u_ws) & (U <= u_rw)] = 'roof'; name[top & (U > u_rw)] = 'deck_lid'
    name[nose] = 'nose_panel'; name[tail] = 'tail_panel'
    door_a, door_b = fa + rr * 1.25, ra - rr * 1.25
    for nm, f in [('front_fender', U < door_a), ('door', (U >= door_a) & (U <= door_b)), ('rear_quarter', U > door_b)]:
        for sd in (-1, 1):
            name[sides & f & (np.sign(s) == sd)] = nm + '_' + side(sd)
    # side glass the image step missed: light or dark against the paint, in the window band between the pillars
    wb = sides & (np.abs(s) > .28) & (y > belt - .01) & (U > u_ws + .02) & (U < u_rw - .01) & (np.abs(br - bodybr) > 35)
    for sd in (-1, 1): name[wb & (np.sign(s) == sd)] = 'side_glass_' + side(sd)
    sides &= ~wb
    cabin = (U > u_ws - .03) & (U < u_rw + .03) & (y > .25)
    name[sides & cabin & (np.abs(s) < .36)] = 'interior'
    sides &= ~(cabin & (np.abs(s) < .36))
    # roof pillars above the belt go with the roof
    name[sides & (y > belt + .02) & (U >= u_ws - .02) & (U <= u_rw + .02)] = 'roof'
    return name, dict(front_low=bool(front_low), axles=[round(w[0], 3) for w in wheelc], belt=round(float(belt), 3), mirrors=len(mir))
def tidy(m, name, keep=('wheel', 'mirror', 'headlamp', 'tail_lamp', 'grille_lamp'), iters=4, min_frac=.0004):
    """majority filter at part borders (not across wheel/lamp borders), then fold tiny islands into their neighbour"""
    adj = m.face_adjacency; F = len(name); u, lab = np.unique(name.astype(str), return_inverse=True)
    fixed = np.isin(u[lab], [x for x in u if x.startswith(keep)])
    a, b = adj[:, 0], adj[:, 1]
    for _ in range(iters):
        K = len(u); key = np.r_[a * K + lab[b], b * K + lab[a]]; v, cnt = np.unique(key, return_counts=True); f = v // K; l = v % K
        o = np.lexsort((-cnt, f)); f, l, cnt = f[o], l[o], cnt[o]; first = np.r_[True, f[1:] != f[:-1]]
        ff, ll, cc = f[first], l[first], cnt[first]; ch = (cc >= 2) & (ll != lab[ff]) & ~fixed[ff]; lab[ff[ch]] = ll[ch]
    area = m.area_faces
    for _ in range(3):
        same = lab[a] == lab[b]; G = sp.coo_matrix((np.ones(same.sum()), (a[same], b[same])), shape=(F, F))
        nc, comp = connected_components(G, directed=False); ca = np.bincount(comp, weights=area, minlength=nc)
        # keep each part's biggest island; fold others under min size, or any island much smaller than the part's main island
        big = np.zeros(len(u)); np.maximum.at(big, lab, ca[comp])
        small = (ca[comp] < area.sum() * min_frac) | (ca[comp] < big[lab] * .05)
        small &= ~(fixed & (ca[comp] >= area.sum() * .00005))
        if not small.any(): break
        m1 = small[a] & (comp[a] != comp[b]); m2 = small[b] & (comp[a] != comp[b])
        src = np.r_[comp[a[m1]], comp[b[m2]]]; dst = np.r_[lab[b[m1]], lab[a[m2]]]
        K = len(u); key = src.astype(np.int64) * K + dst; v, cnt = np.unique(key, return_counts=True); cs = v // K; l = v % K
        o = np.lexsort((-cnt, cs)); cs, l = cs[o], l[o]; first = np.r_[True, cs[1:] != cs[:-1]]; mp = dict(zip(cs[first], l[first]))
        idx = np.where(small)[0]; lab[idx] = [mp.get(comp[i], lab[i]) for i in idx]
    return u[lab].astype(object)
def name_generic(m, seg, seen):
    """Subjects that are not vehicles: the biggest region is the main body, the rest are numbered parts by position."""
    a = m.area_faces; c = m.triangles_center; lo, hi = m.vertices.min(0), m.vertices.max(0); ext = hi - lo
    K = seg.max() + 1; A = np.bincount(seg, weights=a, minlength=K); body = int(np.argmax(A)); tot = a.sum()
    name = np.array(['main_body'] * len(c), dtype=object); n = 0
    for k in np.argsort(-A):
        if k == body or A[k] < tot * .001: continue
        f = seg == k
        if seen[f].mean() < .4: continue
        p = (np.average(c[f], axis=0, weights=a[f]) - lo) / np.maximum(ext, 1e-9); n += 1
        where = ('top' if p[1] > .66 else 'bottom' if p[1] < .33 else 'middle')
        name[f] = f'part_{n:02d}_{where}'
    return name, {'parts_found': n}
def measure(m, names):
    lo, hi, ext, L, S = frame(m); c = m.triangles_center; out = {'length': ext[L], 'height': ext[1]}
    body = ~np.char.startswith(names.astype(str), 'mirror'); v = m.vertices[np.unique(m.faces[body])]; out['width'] = np.ptp(v[:, S])
    wc = {}
    for nm in set(names):
        if str(nm).startswith('wheel_'):
            vv = m.vertices[np.unique(m.faces[names == nm])]; wc[nm] = ((vv.min(0) + vv.max(0)) / 2, vv.max(0) - vv.min(0))
    g = lambda pre: [x for k, x in wc.items() if k.startswith(pre)]
    fr, rr = g('wheel_front'), g('wheel_rear')
    if fr and rr: out['wheelbase'] = abs(np.mean([x[0][L] for x in fr]) - np.mean([x[0][L] for x in rr]))
    # track = tyre centre to tyre centre: the outer tyre faces, less one tyre width (a 7-inch wheel's tyre, about 0.22 m)
    for nm, pre in (('track_front', 'wheel_front'), ('track_rear', 'wheel_rear')):
        ks = [k for k in wc if k.startswith(pre)]
        if len(ks) == 2:
            outer = [np.abs(m.vertices[np.unique(m.faces[names == k])][:, S] - (lo[S] + hi[S]) / 2).max() for k in ks]; out[nm] = sum(outer) - 0.22
    if wc: out['wheel_diameter'] = float(np.median([max(x[1][1], x[1][L]) for x in wc.values()]))
    mirs = [k for k in set(names) if str(k).startswith('mirror')]
    if mirs:
        vv = m.vertices[np.unique(m.faces[names == mirs[0]])]; d = vv.max(0) - vv.min(0); out['mirror_size'] = float(max(d[L], d[1], d[S]))
    return {k: float(v) for k, v in out.items()}
def spec_check(m, names, spec):
    """spec: {"subject": .., "dims": {key: {"m": value, "tol": 0.05, "source": url, "note": ..}}}; returns one row per check"""
    got = measure(m, names); rows = []
    for k, d in spec.get('dims', {}).items():
        if k not in got: rows.append({'check': k, 'expected_m': d['m'], 'measured_m': None, 'pass': None, 'source': d.get('source'), 'note': 'not measurable on this model'}); continue
        tol = d.get('tol', .05); ok = abs(got[k] - d['m']) <= tol * d['m']
        rows.append({'check': k, 'expected_m': d['m'], 'measured_m': round(got[k], 3), 'off_pct': round((got[k] / d['m'] - 1) * 100, 1), 'pass': bool(ok), 'tol_pct': tol * 100, 'source': d.get('source'), **({'note': d['note']} if d.get('note') else {})})
    return rows
def preview(m, names, C, c, vs, path, keys=('endA', 'endB', 'qAA', 'qBB', 'sideA', 'hiA')):
    import colorsys
    from PIL import Image, ImageDraw
    u = sorted(set(names)); pal = {x: np.array(colorsys.hsv_to_rgb((i * 0.381966) % 1, .75, .95)) * 255 for i, x in enumerate(u)}; tiles = []
    for k in [k for k in keys if k in vs][:6] or list(vs)[:6]:
        img, fid = C.view(vs[k], c, W=640, H=480); col = img.astype(float); h = fid >= 0
        col[h] = col[h] * .3 + np.array([pal[x] for x in names[fid[h]]]) * .7; tiles.append(col.astype(np.uint8))
    while len(tiles) < 6: tiles.append(np.full_like(tiles[0], 225))
    im = Image.fromarray(np.vstack([np.hstack(tiles[:3]), np.hstack(tiles[3:])])); leg = Image.new('RGB', (260, im.height), (245, 245, 245)); dr = ImageDraw.Draw(leg)
    for i, x in enumerate(u): dr.rectangle([8, 8 + i * 22, 24, 24 + i * 22], fill=tuple(int(v) for v in pal[x])); dr.text((32, 10 + i * 22), x, fill=(0, 0, 0))
    W = Image.new('RGB', (im.width + 260, im.height)); W.paste(im, (0, 0)); W.paste(leg, (im.width, 0)); W.save(path, quality=88)
def main_island_only(m, names, prefixes=('mirror', 'headlamp', 'tail_lamp', 'grille_lamp', 'wheel', 'exhaust', 'hood_scoop')):
    """a small named part (mirror, lamp, wheel) is one piece: stray islands of it go to the part they touch most"""
    adj = m.face_adjacency; a, b = adj[:, 0], adj[:, 1]; F = len(names); names = names.copy()
    for nm in sorted(set(names)):
        if not str(nm).startswith(prefixes): continue
        f = names == nm; e = f[a] & f[b]
        G = sp.coo_matrix((np.ones(e.sum()), (a[e], b[e])), shape=(F, F)); nc, comp = connected_components(G, directed=False)
        ca = np.bincount(comp[f], weights=m.area_faces[f], minlength=nc); main = np.argmax(ca)
        for c_ in set(comp[f]) - {main}:
            isl = f & (comp == c_); m1 = isl[a] & ~isl[b]; m2 = isl[b] & ~isl[a]
            nb = np.r_[names[b[m1]], names[a[m2]]]; nb = nb[nb != nm]
            if len(nb): v, cn = np.unique(nb.astype(str), return_counts=True); names[isl] = v[cn.argmax()]
    return names
