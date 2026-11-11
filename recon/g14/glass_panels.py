"""G14 step 21 (issue #76): windows as real glass parts (G14 rule 3), placed from the photos.

The fitted body's cabin is one swept shape and cannot form the windscreen and pillars (step 20), so glass painted onto
it is ragged. Here each window is its own part:

1. rough glass patches on the accepted body (recon.g9.build.photo_glass) give one prompt per window;
2. in every fitted photo SAM returns that window's whole outline (recon.g14.windows.window_segments);
3. the car's own outer surface near the cabin is carved from the cut-outs of all fitted photos (visual hull, voxels);
4. a hull surface point is on window k when the photos that face it put it inside window k's outline;
5. each window's hull patch, smoothed, becomes a glass panel.

Generic: photos, cut-outs and the solved cameras only. Hold-out photos are never used.

usage: python -m recon.g14.glass_panels PHOTO_DIR MASK_DIR FIT_JSON BUILD_GLB OUT_NPZ [DEBUG_DIR]
"""
import os, sys, json
import numpy as np, cv2, trimesh
from ..g9 import solve as SV, geom as G, paint as PT
from ..g9.build import photo_glass
from . import windows as WN, looks as LK


def hull(views, lo, hi, cell):
    """visual hull occupancy on a grid: a voxel is kept when it falls inside the car cut-out in every photo that sees
    its position in frame"""
    axes = [np.arange(lo[i], hi[i] + 1e-9, cell) for i in range(3)]
    X = np.stack(np.meshgrid(*axes, indexing='ij'), -1).reshape(-1, 3)
    keep = np.ones(len(X), bool)
    for v in views:
        uv, z = G.project(v['cam'], X, v['size']); q = np.round(uv).astype(int); w, h = v['size']
        inf = (z > 1) & (q[:, 0] >= 0) & (q[:, 1] >= 0) & (q[:, 0] < w) & (q[:, 1] < h)
        m = cv2.dilate(v['mask'].astype(np.uint8), np.ones((5, 5), np.uint8)) > 0     # a little slack for camera error
        keep[inf] &= m[q[inf, 1], q[inf, 0]]
    return keep.reshape([len(a) for a in axes]), axes


def from_masks(views, Vh, Fh, win_dir, share=0.6, min_area=40.0):
    """glass panels from saved per-photo window masks (recon.g14.winmasks): a hull face is glass when the photos that see
    it face-on (and unoccluded on the hull) put it inside a window outline; connected pieces become panels"""
    Fc = Vh[Fh].mean(1); e1 = Vh[Fh[:, 1]] - Vh[Fh[:, 0]]; e2 = Vh[Fh[:, 2]] - Vh[Fh[:, 0]]
    Nf = np.cross(e1, e2); Nf /= np.linalg.norm(Nf, axis=1, keepdims=True) + 1e-12
    hit = np.zeros(len(Fh)); seen = np.zeros(len(Fh))
    for v in views:
        f = os.path.join(win_dir, v['name'] + '.png')
        if not os.path.exists(f): continue
        mk = cv2.imread(f, 0) > 127
        ids, zv = PT.depth_buffer(v['cam'], Vh, Fh, v['size'])
        uv, z = G.project(v['cam'], Fc, v['size']); q = np.round(uv).astype(int); w, h = v['size']
        ok = (z > 1) & (q[:, 0] >= 0) & (q[:, 1] >= 0) & (q[:, 0] < w) & (q[:, 1] < h)
        qq = np.clip(q, 0, [w - 1, h - 1]); hid = ids[qq[:, 1], qq[:, 0]]
        ok &= (hid >= 0) & (np.abs(zv[Fh[np.maximum(hid, 0)]].mean(1) - z) < 1.0)      # front surface, not hidden
        vd = G.cam_centre(v['cam']) - Fc; cosv = (Nf * vd).sum(1) / np.linalg.norm(vd, axis=1); ok &= cosv > 0.25
        seen[ok] += 1; hit[ok] += mk[qq[ok, 1], qq[ok, 0]]
    sel = (seen >= 2) & (hit >= share * seen)
    import scipy.sparse as sps
    ns = int(os.environ.get('G14_PANEL_SMOOTH', 0))
    if ns:
        # smooth window edges: the per-face share of photos that put a face inside a window is noisy at the outline;
        # spread it over G14_PANEL_SMOOTH face rings (faces no photo saw carry no weight) and cut at the same share
        adj0 = trimesh.Trimesh(Vh, Fh, process=False).face_adjacency
        A0 = sps.coo_matrix((np.ones(2 * len(adj0)), (np.r_[adj0[:, 0], adj0[:, 1]], np.r_[adj0[:, 1], adj0[:, 0]])), shape=(len(Fh), len(Fh))).tocsr()
        A0 = A0 + sps.identity(len(Fh), format='csr')
        num, den = hit.copy(), seen.copy()
        for _ in range(ns): num, den = A0 @ num, A0 @ den
        sel = (seen >= 2) & (num >= share * den)
    # close the windows on the hull's face graph (grow G14_PANEL_CLOSE rings, then shrink back): one clean sheet per
    # window instead of a sheet with pinholes where a photo saw a reflection
    import scipy.sparse as sps
    adj = trimesh.Trimesh(Vh, Fh, process=False).face_adjacency
    A = sps.coo_matrix((np.ones(2 * len(adj)), (np.r_[adj[:, 0], adj[:, 1]], np.r_[adj[:, 1], adj[:, 0]])), shape=(len(Fh), len(Fh))).tocsr()
    # never the bottom of the carving box, and never the flat roof (painted on cars; a window outline seen from low
    # down can reach over the roof line)
    up = (Fc[:, 2] > Fc[:, 2].min() + 0.5) & (Nf[:, 2] < float(os.environ.get('G14_PANEL_ROOF_NZ', 1.01)))
    sel &= up
    kc = int(os.environ.get('G14_PANEL_CLOSE', 0))
    for _ in range(kc): sel = up & (sel | (A @ sel.astype(float) > 0))
    for _ in range(kc): sel = sel & (A @ (~sel).astype(float) == 0)
    tm = trimesh.Trimesh(Vh, Fh[sel], process=False); tm.remove_unreferenced_vertices()
    panels = [c for c in tm.split(only_watertight=False) if c.area >= min_area]
    for c in panels: trimesh.smoothing.filter_taubin(c, iterations=10)
    return panels


def quad_sheet(c, faces, px=0.25):
    """a clean glass sheet for one carved window: a smooth quadratic surface fitted to the carved patch, cut by the
    patch's outline smoothed in the sheet's own plane (real glass is a smooth sheet with a clean edge)"""
    from scipy.spatial import Delaunay
    P = np.asarray(c.vertices); C = P.mean(0); U, S, Vt = np.linalg.svd(P - C, full_matrices=False)
    e1, e2, n = Vt[0], Vt[1], Vt[2]
    if (np.asarray(c.vertex_normals) @ n).mean() < 0: n = -n
    u, v, w = (P - C) @ e1, (P - C) @ e2, (P - C) @ n
    A = np.stack([np.ones_like(u), u, v, u * u, u * v, v * v], 1); coef = np.linalg.lstsq(A, w, rcond=None)[0]
    # outline: rasterise the patch in (u, v), close small gaps and notches, keep the biggest piece, smooth its edge
    lo = np.array([u.min(), v.min()]) - 2; sz = np.ceil((np.array([u.max(), v.max()]) + 2 - lo) / px).astype(int) + 1
    img = np.zeros((sz[1], sz[0]), np.uint8)
    tri = ((np.stack([(P - C) @ e1, (P - C) @ e2], 1) - lo) / px)[np.asarray(c.faces)]
    for t in tri: cv2.fillConvexPoly(img, np.round(t).astype(np.int32), 255)
    r = int(round(float(os.environ.get('G14_PANEL_EDGE', 1.5)) / px)); ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    img = cv2.morphologyEx(cv2.morphologyEx(img, cv2.MORPH_CLOSE, ker), cv2.MORPH_OPEN, ker)
    img = (cv2.GaussianBlur(img.astype(np.float32), (0, 0), r) > 127).astype(np.uint8)
    cs, _ = cv2.findContours(img, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cs: return c
    ct = max(cs, key=cv2.contourArea)[:, 0].astype(float)
    area = cv2.contourArea(ct.astype(np.float32)) * px * px; step = np.sqrt(area / max(faces / 2, 1))
    keep = [0]
    for i in range(1, len(ct)):
        if np.linalg.norm(ct[i] - ct[keep[-1]]) * px >= step: keep.append(i)
    B = ct[keep] * px + lo
    g = np.mgrid[lo[0]:lo[0] + sz[0] * px:step, lo[1]:lo[1] + sz[1] * px:step].reshape(2, -1).T
    gi = ((g - lo) / px).astype(int); gi = np.clip(gi, 0, [sz[0] - 1, sz[1] - 1])
    inner = img[gi[:, 1], gi[:, 0]] > 0
    path = __import__('matplotlib.path', fromlist=['Path']).Path(B)
    inner &= path.contains_points(g) & (np.min(np.linalg.norm(g[:, None] - B[None], axis=2), 1) > 0.5 * step)
    Q = np.vstack([B, g[inner]]); T = Delaunay(Q).simplices
    T = T[path.contains_points(Q[T].mean(1))]
    w2 = np.stack([np.ones(len(Q)), Q[:, 0], Q[:, 1], Q[:, 0] ** 2, Q[:, 0] * Q[:, 1], Q[:, 1] ** 2], 1) @ coef
    X = C + Q[:, :1] * e1 + Q[:, 1:2] * e2 + w2[:, None] * n
    return trimesh.Trimesh(X, T, process=True)


def seat(npz, Vb, Fb, faces=None, lift=None, rings=None):
    """the saved panels made ready to be the model's glass part: decimated (LOD budget), outer face out, and seated on
    the body: each panel keeps the photo-carved shape inside and blends to the body surface (lifted G14_PANEL_LIFT in)
    over G14_PANEL_RINGS vertex rings at its border, so it never floats off or sinks into the body at its edge"""
    faces = int(os.environ.get('G14_PANEL_FACES', 2400)) if faces is None else faces
    lift = float(os.environ.get('G14_PANEL_LIFT', 0.06)) if lift is None else lift
    rings = int(os.environ.get('G14_PANEL_RINGS', 4)) if rings is None else rings
    d = np.load(npz); tb = trimesh.Trimesh(Vb, Fb, process=False); tb.merge_vertices()
    allp = trimesh.Trimesh(d['V'], d['F'], process=True); parts = allp.split(only_watertight=False)
    tot = sum(len(c.faces) for c in parts); outV, outF, n = [], [], 0
    for c in parts:
        k = max(60, int(faces * len(c.faces) / tot))
        if os.environ.get('G14_PANEL_FIT') == 'quad':
            c = quad_sheet(c, k)
        elif len(c.faces) > k: c = c.simplify_quadric_decimation(face_count=k)
        c = trimesh.Trimesh(np.asarray(c.vertices), np.asarray(c.faces), process=True)
        P = np.asarray(c.vertices); cp, _, tri = tb.nearest.on_surface(P); nb = tb.face_normals[tri]
        off = ((P - cp) * nb).sum(1)
        # rings from the border: 0 on the boundary, growing inward
        e = c.edges_sorted; u, cnt = np.unique(e, axis=0, return_counts=True); bnd = np.unique(u[cnt == 1])
        ring = np.full(len(P), rings, float); ring[bnd] = 0; frontier = set(bnd.tolist())
        g = c.vertex_neighbors
        for r in range(1, rings):
            nxt = {j for i in frontier for j in g[i] if ring[j] > r}
            for j in nxt: ring[j] = r
            frontier = nxt
        w = ring / rings
        newoff = w * off + (1 - w) * lift
        if not os.environ.get('G14_PANEL_TRIM'): newoff = np.maximum(lift, newoff)     # never inside the body
        Q = cp + nb * newoff[:, None]
        Fq = np.asarray(c.faces)
        if (np.cross(Q[Fq[:, 1]] - Q[Fq[:, 0]], Q[Fq[:, 2]] - Q[Fq[:, 0]]) * nb[Fq[:, 0]]).sum() < 0: Fq = Fq[:, ::-1]
        rc = float(os.environ.get('G14_PANEL_CLEAR', 0))
        if rc > 0:
            # step 25: clear the body's local bumps. Between sheet vertices the fitted body can rise above the sheet
            # and poke through; each sheet vertex is lifted above the highest body point within rc in of it (along
            # the body normal), the lift is smoothed over the sheet, and the sheet border keeps its seat on the body
            from scipy.spatial import cKDTree
            kb = cKDTree(np.asarray(tb.vertices)); Vbb = np.asarray(tb.vertices); up = np.zeros(len(Q))
            for i, nbr in enumerate(kb.query_ball_point(Q, rc)):
                if nbr: up[i] = max(0.0, float(((Vbb[nbr] - Q[i]) @ nb[i]).max()) + lift)
            gq = trimesh.Trimesh(Q, Fq, process=False).vertex_neighbors
            for _ in range(3): up = np.maximum(up, np.array([up[j].mean() if len(j) else 0 for j in [list(x) for x in gq]]))
            up *= np.clip(ring / max(rings, 1), 0, 1) if os.environ.get('G14_PANEL_CLEAR_EDGE', '1') == '1' else 1.0
            Q = Q + nb * up[:, None]
            print('glass panel lifted clear of the body: max', round(float(up.max()), 2), 'in, median', round(float(np.median(up)), 2), flush=True)
        outV.append(Q); outF.append(Fq + n); n += len(Q)
        print('glass panel seated: faces', len(Fq), 'offset from body median', round(float(np.median(newoff)), 2), 'in', flush=True)
    return np.vstack(outV), np.vstack(outF)


def trim_body(Vb, Fb, Vg, Fg, depth=None, edge=1.0):
    """step 22: the body is pushed in under each glass sheet (to depth in below it) wherever it pokes through, so the
    fitted cabin's bumps no longer show through the glass. Only body points whose nearest glass point lies inside a
    sheet (more than edge in from its border) move; the border itself stays where the sheet meets the body."""
    depth = float(os.environ.get('G14_PANEL_TRIM', 0.15)) if depth is None else depth
    tg = trimesh.Trimesh(Vg, Fg, process=False)
    e = tg.edges_sorted; u, cnt = np.unique(e, axis=0, return_counts=True); bnd = Vg[np.unique(u[cnt == 1])]
    lo, hi = Vg.min(0) - 3, Vg.max(0) + 3; cand = np.where(((Vb > lo) & (Vb < hi)).all(1))[0]
    cp, dist, tri = tg.nearest.on_surface(Vb[cand]); n = tg.face_normals[tri]
    s = ((Vb[cand] - cp) * n).sum(1)
    from scipy.spatial import cKDTree
    dB, _ = cKDTree(bnd).query(cp)
    # a body point under the sheet's interior, closer than 3 in, sitting above (s > -depth): push it below the sheet
    hit = (dB > edge) & (dist < float(os.environ.get('G14_PANEL_TRIM_MAX', 3.0))) & (s > -depth)
    w = np.clip((dB[hit] - edge) / 2.0, 0, 1)                       # ease in from the border over 2 in
    V = Vb.copy(); V[cand[hit]] = Vb[cand[hit]] + w[:, None] * ((cp[hit] - depth * n[hit]) - Vb[cand[hit]])
    print('body trimmed under the glass:', int(hit.sum()), 'vertices, max move', round(float(np.linalg.norm(V - Vb, axis=1).max()), 2), 'in', flush=True)
    return V


def snap_cabin(Vb, Fb, hull_npz, box=None, reach=None, ramp=3.0):
    """step 26: the body's cabin snapped to the photo-carved surface (visual hull) inside an edit box: each body point
    within reach in of the hull moves to it, eased in over ramp in from the box walls. The hull is what every fitted
    photo's cut-out allows, so it carries the true windscreen/pillar shape that the swept cabin cannot form."""
    d = np.load(hull_npz); th = trimesh.Trimesh(d['V'], d['F'], process=False)
    box = [float(x) for x in (box or os.environ.get('G14_CABIN_BOX', '-45,-40,22,45,40,45')).split(',')]
    lo, hi = np.array(box[:3]), np.array(box[3:]); reach = float(os.environ.get('G14_CABIN_REACH', 2.0)) if reach is None else reach
    inb = ((Vb > lo) & (Vb < hi)).all(1); idx = np.nonzero(inb)[0]
    cp, dist, _ = th.nearest.on_surface(Vb[idx])
    edge = np.minimum((Vb[idx] - lo).min(1), (hi - Vb[idx]).min(1))
    w = np.clip(edge / ramp, 0, 1) * (dist < reach)
    D = w[:, None] * (cp - Vb[idx])
    sr = float(os.environ.get('G14_CABIN_SMOOTH', 0))
    if sr > 0:
        # the carved surface is voxel-lumpy: average the move over sr in so the cabin stays fair
        from scipy.spatial import cKDTree
        kt = cKDTree(Vb[idx]); nb = kt.query_ball_point(Vb[idx], sr)
        for _ in range(2): D = np.array([D[j].mean(0) for j in nb])
    V = Vb.copy(); V[idx] += D
    print('cabin snapped to the carved surface:', int((w > 0).sum()), 'vertices, median move', round(float(np.median(dist[w > 0])) if (w > 0).any() else 0, 2), 'in', flush=True)
    return V


def run(photo_dir, mask_dir, fit_json, glb, out, debug=None):
    b = [p for p in LK.load_model(glb) if p['name'] == 'body_paint'][0]; V, F = b['V'], b['F']
    cams = json.load(open(fit_json))['cameras']; views = []
    for n in sorted(cams):
        img, m = SV.load(photo_dir, mask_dir, n)
        views.append(dict(name=n, img=img, mask=m > 0, size=(m.shape[1], m.shape[0]), cam=np.asarray(cams[n]['cam'], float)))
    H = V[:, 2].max(); cell = float(os.environ.get('G14_PANEL_CELL', 0.5))
    lo = np.array([V[:, 0].min(), -np.abs(V[:, 1]).max() - 2, 0.45 * H]); hi = np.array([V[:, 0].max(), np.abs(V[:, 1]).max() + 2, H + 3])
    occ, axes = hull(views, lo, hi, cell)
    from skimage import measure
    vs, fs, _, _ = measure.marching_cubes(np.pad(occ.astype(np.float32), 1), 0.5)
    tm = trimesh.Trimesh((vs - 1) * cell + lo, fs[:, ::-1], process=True)      # skimage winds faces inward
    trimesh.smoothing.filter_taubin(tm, iterations=20)
    Vh, Fh = np.asarray(tm.vertices), np.asarray(tm.faces); print('hull faces', len(Fh), flush=True)
    if os.environ.get('G14_HULL_OUT'): np.savez_compressed(os.environ['G14_HULL_OUT'], V=Vh, F=Fh)
    win_dir = os.environ.get('G14_PANEL_MASKS')
    if win_dir:
        panels = from_masks(views, Vh, Fh, win_dir, float(os.environ.get('G14_PANEL_SHARE', 0.6)))
        panels = [c for c in panels if c.vertices[:, 2].mean() > 0.55 * H]
        for c in panels: print('panel faces', len(c.faces), 'area', round(float(c.area)), 'centre', np.round(c.vertices.mean(0), 1), flush=True)
        return save(panels, out, views, debug, V, F)
    seed, _ = photo_glass(views, V, F); P = WN.prompts(V, F, seed)
    print('windows (prompts):', len(P), flush=True)
    from .features import predictor
    pred = predictor()
    # per photo, per window: the whole-window outline (or None when the window is not seen)
    wins = {}
    for v in views:
        ids, zv = PT.depth_buffer(v['cam'], V, F, v['size'])
        zf = V[F].mean(1)[:, 2]; upper = (ids >= 0) & (zf[np.maximum(ids, 0)] > 0.6 * H)
        uv, z = G.project(v['cam'], P, v['size']); q = np.round(uv).astype(int)
        for k, ((x, y), zz) in enumerate(zip(q, z)):
            if 0 <= x < v['size'][0] and 0 <= y < v['size'][1] and v['mask'][y, x] and ids[y, x] >= 0 and abs(zv[F[ids[y, x]]].mean() - zz) < 3:
                mk = WN.window_segments(pred, v['img'], v['mask'], [(x, y)], upper=upper)
                if mk.any(): wins[(v['name'], k)] = mk
        print('photo', v['name'], 'windows seen', sum(1 for (n, _) in wins if n == v['name']), flush=True)
    Fc = Vh[Fh].mean(1); Nf = np.asarray(tm.face_normals)
    panels = []
    for k in range(len(P)):
        hit = np.zeros(len(Fh)); seen = np.zeros(len(Fh))
        for v in views:
            mk = wins.get((v['name'], k))
            if mk is None: continue
            vd = G.cam_centre(v['cam']) - Fc; cosv = (Nf * vd).sum(1) / np.linalg.norm(vd, axis=1)
            uv, z = G.project(v['cam'], Fc, v['size']); q = np.round(uv).astype(int); w, h = v['size']
            ok = (cosv > 0.25) & (z > 1) & (q[:, 0] >= 0) & (q[:, 1] >= 0) & (q[:, 0] < w) & (q[:, 1] < h)
            seen[ok] += 1; hit[ok] += mk[q[ok, 1], q[ok, 0]]
        sel = (seen >= 2) & (hit >= float(os.environ.get('G14_PANEL_SHARE', 0.6)) * seen) & (Fc[:, 2] > 0.55 * H)
        if sel.sum() < 30: print('window', k, 'no panel'); continue
        pm = trimesh.Trimesh(Vh, Fh[sel], process=False); pm.remove_unreferenced_vertices()
        parts = pm.split(only_watertight=False); pm = max(parts, key=lambda c: c.area)
        trimesh.smoothing.filter_taubin(pm, iterations=10)
        print('window', k, 'panel faces', len(pm.faces), 'area', round(float(pm.area)), 'sq in', 'centre', np.round(pm.vertices.mean(0), 1), flush=True)
        panels.append(pm)
    return save(panels, out, views, debug, V, F)


def save(panels, out, views, debug, V, F):
    if not panels: raise SystemExit('no glass panels')
    allp = trimesh.util.concatenate(panels)
    np.savez_compressed(out, V=np.asarray(allp.vertices), F=np.asarray(allp.faces))
    if debug:
        os.makedirs(debug, exist_ok=True)
        Vp, Fp = np.asarray(allp.vertices), np.asarray(allp.faces)
        Va = np.vstack([V, Vp]); Fa = np.vstack([F, Fp + len(V)])
        for v in views:
            ids, _ = PT.depth_buffer(v['cam'], Va, Fa, v['size']); mk = ids >= len(F)      # panel pixels not hidden by the body
            o = v['img'].copy(); o[mk] = (0.45 * o[mk] + 0.55 * np.array([0, 255, 0])).astype(np.uint8)
            cv2.imwrite(os.path.join(debug, 'panels_' + v['name'] + '.jpg'), cv2.resize(o, None, fx=0.3, fy=0.3))


if __name__ == '__main__':
    run(*sys.argv[1:6], *(sys.argv[6:7] or [None]))
