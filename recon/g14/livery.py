"""G14 clean vector livery (Edgar, G14 rule 3: paint stays clean vector livery, no photo pixels).

The photos only vote which palette colour each part of the body is. Instead of painting texel by texel (blotchy, ragged
edges where cameras disagree), the votes are pooled per face, smoothed over the surface, and every colour region smaller
than `min_frac` of the body area is merged into its neighbour. The surviving regions become per-vertex colour fields that
are interpolated across each triangle, so region borders are smooth curves on the surface (like a vector decal), not
texel noise. Nothing here is GT40-specific: it works on any body and any palette.
"""
import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components


def _weld(V, tol=1e-4):
    """UV seams duplicate vertices; weld them so the surface is one connected sheet for smoothing"""
    key = np.round(V / tol).astype(np.int64)
    _, idx, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return inv.ravel(), len(idx)


def _face_adjacency(Fw, nv):
    e = np.sort(np.concatenate([Fw[:, [0, 1]], Fw[:, [1, 2]], Fw[:, [2, 0]]]), 1)
    fi = np.tile(np.arange(len(Fw)), 3)
    key = e[:, 0] * nv + e[:, 1]
    o = np.argsort(key); key, fi = key[o], fi[o]
    same = key[1:] == key[:-1]
    a, b = fi[:-1][same], fi[1:][same]
    n = len(Fw)
    A = sp.coo_matrix((np.ones(len(a) * 2), (np.r_[a, b], np.r_[b, a])), shape=(n, n)).tocsr()
    A.data[:] = 1.0
    return A


def labels(V, F, uv, ys, xs, f, votes, npal, smooth=6, min_frac=0.002, vsmooth=2):
    """per-texel palette labels for the texels (ys, xs) lying on faces f; votes is (n_texels, npal)"""
    wv, nv = _weld(V); Fw = wv[F]
    A = _face_adjacency(Fw, nv)
    area = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    # 1. pool each texel's vote share on its face
    sh = votes / np.maximum(votes.sum(1, keepdims=True), 1e-9)
    S = np.zeros((len(F), npal))
    np.add.at(S, f, sh)
    seen = S.sum(1) > 0
    S = S / np.maximum(S.sum(1, keepdims=True), 1e-9)
    # unseen faces (underside) take nothing until diffusion reaches them
    deg = np.asarray(A.sum(1)).ravel()
    Dinv = sp.diags(1.0 / np.maximum(deg, 1))
    W = Dinv @ A
    # 2. diffuse the shares over the surface (seen faces keep half their own evidence each step)
    for _ in range(smooth):
        N = W @ S
        S = np.where(seen[:, None], 0.5 * S + 0.5 * N, N)
    L = S.argmax(1)
    L[S.sum(1) == 0] = np.bincount(L[seen]).argmax()
    # 3. merge colour islands smaller than min_frac of the body area into the neighbour colour they touch most
    amin = min_frac * area.sum()
    for _ in range(6):
        Ar = A.tocoo(); same = L[Ar.row] == L[Ar.col]
        G = sp.coo_matrix((np.ones(same.sum()), (Ar.row[same], Ar.col[same])), shape=A.shape)
        nc, comp = connected_components(G, directed=False)
        carea = np.bincount(comp, weights=area, minlength=nc)
        small = carea < amin
        if not small[comp].any(): break
        bad = small[comp[Ar.row]] & ~same
        if not bad.any(): break
        # for each small component: the neighbouring label with the longest shared border
        votes_c = sp.coo_matrix((np.ones(bad.sum()), (comp[Ar.row[bad]], L[Ar.col[bad]])), shape=(nc, npal)).toarray()
        tgt = votes_c.argmax(1)
        m = small[comp] & (votes_c.sum(1)[comp] > 0)
        changed = int((L[m] != tgt[comp[m]]).sum())
        L[m] = tgt[comp[m]]
        if changed == 0: break
    # 4. per-vertex colour fields (area-weighted one-hot of incident faces), lightly smoothed
    H = np.zeros((nv, npal))
    for k in range(3): np.add.at(H, Fw[:, k], np.eye(npal)[L] * area[:, None])
    H /= np.maximum(H.sum(1, keepdims=True), 1e-12)
    rows = np.r_[Fw[:, 0], Fw[:, 1], Fw[:, 2], Fw[:, 1], Fw[:, 2], Fw[:, 0]]
    cols = np.r_[Fw[:, 1], Fw[:, 2], Fw[:, 0], Fw[:, 0], Fw[:, 1], Fw[:, 2]]
    Av = sp.coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(nv, nv)).tocsr(); Av.data[:] = 1.0
    Wv = sp.diags(1.0 / np.maximum(np.asarray(Av.sum(1)).ravel(), 1)) @ Av
    for _ in range(vsmooth): H = 0.5 * H + 0.5 * (Wv @ H)
    return L, H, Fw


def texel_labels(V, F, uv, ys, xs, f, votes, npal, res, **kw):
    L, H, Fw = labels(V, F, uv, ys, xs, f, votes, npal, **kw)
    # texel centre in uv (same convention as recon.g9.paint.texel_points: x = u * res, y = v * res)
    p = np.stack([(xs + 0.5) / res, (ys + 0.5) / res], 1)
    T = uv[F[f]]
    x0, y0, x1, y1, x2, y2 = (T[:, i, j] for i in range(3) for j in range(2))
    den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2); den = np.where(np.abs(den) < 1e-15, 1e-15, den)
    b0 = ((y1 - y2) * (p[:, 0] - x2) + (x2 - x1) * (p[:, 1] - y2)) / den
    b1 = ((y2 - y0) * (p[:, 0] - x2) + (x0 - x2) * (p[:, 1] - y2)) / den
    b = np.clip(np.stack([b0, b1, 1 - b0 - b1], 1), 0, 1); b /= np.maximum(b.sum(1, keepdims=True), 1e-9)
    Ht = (H[Fw[f]] * b[:, :, None]).sum(1)
    return Ht.argmax(1), L
