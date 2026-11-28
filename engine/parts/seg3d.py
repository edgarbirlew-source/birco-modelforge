"""Fuse per-view SAM masks into face-level segments of a mesh."""
import numpy as np, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
def view_partition(masks, fid, min_px=120):
    """Each model pixel gets the smallest SAM mask (>= min_px) that covers it. Returns region map (-1 none)."""
    H, W = fid.shape; reg = np.full((H, W), -1, np.int32); best = np.full((H, W), np.inf)
    on = fid >= 0
    for i, (mk, sc) in enumerate(masks):
        mk = mk & on; a = mk.sum()
        if a < min_px: continue
        upd = mk & (a < best); reg[upd] = i; best[upd] = a
    return reg
def regions_to_faces(reg, fid, nF):
    """sparse (region x face) pixel counts"""
    ok = (reg >= 0) & (fid >= 0); r = reg[ok]; f = fid[ok]
    ur, ri = np.unique(r, return_inverse=True)
    M = sp.coo_matrix((np.ones(len(f)), (ri, f)), shape=(len(ur), nF)).tocsr()
    return M
def fuse(view_mats, nF, iou_min=0.45):
    """view_mats: list of (regions x faces) csr. Merge regions across views by face-set IoU over co-visible faces."""
    B = [ (M > 0).astype(np.float32).tocsr() for M in view_mats ]
    vis = [ np.asarray(b.sum(0)).ravel() > 0 for b in B ]
    offs = np.cumsum([0] + [b.shape[0] for b in B]); N = offs[-1]; rows = []; cols = []
    for a in range(len(B)):
        for b in range(a + 1, len(B)):
            co = vis[a] & vis[b]
            if co.sum() == 0: continue
            Ba = B[a][:, co]; Bb = B[b][:, co]
            inter = (Ba @ Bb.T).tocoo()
            sa = np.asarray(Ba.sum(1)).ravel(); sb = np.asarray(Bb.sum(1)).ravel()
            iou = inter.data / (sa[inter.row] + sb[inter.col] - inter.data)
            k = (iou >= iou_min) & (inter.data >= 3)
            rows += list(offs[a] + inter.row[k]); cols += list(offs[b] + inter.col[k])
    G = sp.coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(N, N))
    nc, lab = connected_components(G, directed=False)
    # face votes per cluster
    V = sp.vstack(view_mats).tocsr()  # (N x nF) pixel counts
    A = sp.coo_matrix((np.ones(N), (lab, np.arange(N))), shape=(nc, N)).tocsr()
    votes = (A @ V).tocsc()  # (clusters x faces)
    return votes, lab
def assign(votes, adj, nF):
    v = votes.tocsc(); face_lab = np.full(nF, -1)
    seen = np.diff(v.indptr) > 0
    am = np.asarray(v.argmax(0)).ravel(); face_lab[seen] = am[seen]
    return face_lab
def fill_unseen(face_lab, adj, iters=200):
    lab = face_lab.copy()
    for _ in range(iters):
        un = lab < 0
        if not un.any(): break
        a, b = adj[:, 0], adj[:, 1]
        m = un[a] & ~un[b]; lab[a[m]] = lab[b[m]]
        m = un[b] & ~un[a]; lab[b[m]] = lab[a[m]]
    return lab
def smooth(lab, adj, nF, iters=3):
    for _ in range(iters):
        a, b = adj[:, 0], adj[:, 1]
        # per face count neighbours with different label; take majority neighbour label if 2+ of 3 neighbours agree and differ
        nb = [[] for _ in range(0)]
        pairs = np.concatenate([np.c_[a, lab[b]], np.c_[b, lab[a]]])
        key = pairs[:, 0].astype(np.int64) * (lab.max() + 2) + (pairs[:, 1] + 1)
        u, cnt = np.unique(key, return_counts=True)
        f = u // (lab.max() + 2); l = u % (lab.max() + 2) - 1
        o = np.lexsort((-cnt, f)); f, l, cnt = f[o], l[o], cnt[o]
        first = np.r_[True, f[1:] != f[:-1]]
        ff, ll, cc = f[first], l[first], cnt[first]
        ch = (cc >= 2) & (ll != lab[ff]) & (ll >= 0); lab = lab.copy(); lab[ff[ch]] = ll[ch]
    return lab
def islands(lab, adj, nF, area, min_area):
    """relabel connected islands of a label smaller than min_area to their biggest neighbour label"""
    for _ in range(4):
        a, b = adj[:, 0], adj[:, 1]; same = lab[a] == lab[b]
        G = sp.coo_matrix((np.ones(same.sum()), (a[same], b[same])), shape=(nF, nF))
        nc, comp = connected_components(G, directed=False)
        ca = np.bincount(comp, weights=area, minlength=nc)
        small = ca[comp] < min_area
        if not small.any(): break
        # neighbour label by shared edges for small comps
        m = small[a] & (comp[a] != comp[b]); n = small[b] & (comp[a] != comp[b])
        src = np.r_[comp[a[m]], comp[b[n]]]; dst = np.r_[lab[b[m]], lab[a[n]]]
        if len(src) == 0: break
        key = src.astype(np.int64) * (lab.max() + 2) + dst
        u, cnt = np.unique(key, return_counts=True); c = u // (lab.max() + 2); l = u % (lab.max() + 2)
        o = np.lexsort((-cnt, c)); c, l = c[o], l[o]; first = np.r_[True, c[1:] != c[:-1]]
        newl = dict(zip(c[first], l[first]))
        lab = lab.copy(); idx = np.where(small)[0]
        lab[idx] = [newl.get(comp[i], lab[i]) for i in idx]
    return lab
