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


def labels(V, F, uv, ys, xs, f, votes, npal, smooth=6, min_frac=0.002, vsmooth=2, drop=None, mirror=0.0):
    """per-texel palette labels for the texels (ys, xs) lying on faces f; votes is (n_texels, npal)"""
    wv, nv = _weld(V); Fw = wv[F]
    A = _face_adjacency(Fw, nv)
    area = 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)
    # 1. pool each texel's vote share on its face
    sh = votes / np.maximum(votes.sum(1, keepdims=True), 1e-9)
    S = np.zeros((len(F), npal))
    np.add.at(S, f, sh)
    if drop is not None:
        # (face mask, colour): votes for that colour on those faces are ignored, e.g. the dark glass colour on the
        # greenhouse, which is painted by the separate glass part
        fm, c = drop; S[fm, c] = 0
    if mirror > 0:
        # most liveries are left/right symmetric: each face also hears its mirror face (y -> -y), so a stripe or a
        # roundel seen well on one side helps the other
        from scipy.spatial import cKDTree
        cen = V[F].mean(1); _, mi = cKDTree(cen).query(cen * np.array([1, -1, 1]))
        S = S + mirror * S[mi]
    seen = S.sum(1) > 0
    S = S / np.maximum(S.sum(1, keepdims=True), 1e-9)
    # unseen faces (underside) take nothing until diffusion reaches them
    deg = np.asarray(A.sum(1)).ravel()
    Dinv = sp.diags(1.0 / np.maximum(deg, 1))
    W = Dinv @ A
    # 2a. faces no texel landed on (the atlas has fewer texels than small faces) take their seen neighbours' shares,
    # spreading outward until every face has some; otherwise they would all fall back to the body colour
    known = seen.copy()
    for _ in range(1000):
        if known.all(): break
        N = W @ S; new = ~known & (N.sum(1) > 0)
        if not new.any(): break
        S[new] = N[new] / N[new].sum(1, keepdims=True); known |= new
    # 2b. diffuse the shares over the surface (seen faces keep half their own evidence each step)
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


def hue_groups(pal, max_deg=14.0, min_chroma=12.0):
    """palette entries (Lab) that are the same paint in light and shade: chromatic entries whose hue angles are within
    max_deg of each other. The photo palette often splits one paint (e.g. orange in sun, orange in shade) into several
    entries; their votes must be pooled or a thin stripe loses to the one undivided body colour."""
    pal = np.asarray(pal, float); n = len(pal)
    C = np.hypot(pal[:, 1], pal[:, 2]); h = np.degrees(np.arctan2(pal[:, 2], pal[:, 1]))
    g = np.arange(n)
    for i in range(n):
        for j in range(i + 1, n):
            dh = abs((h[i] - h[j] + 180) % 360 - 180)
            if C[i] > min_chroma and C[j] > min_chroma and dh < max_deg: g[g == g[j]] = g[i]
    _, g = np.unique(g, return_inverse=True)
    return g


def texel_labels(V, F, uv, ys, xs, f, votes, npal, res, pal=None, **kw):
    if pal is not None:
        # pool the votes of same-hue entries, decide on the groups, then paint each group with its most voted entry
        g = hue_groups(pal); ng = g.max() + 1
        M = np.zeros((npal, ng)); M[np.arange(npal), g] = 1
        rep = np.array([np.nonzero(g == k)[0][votes[:, g == k].sum(0).argmax()] for k in range(ng)])
        tl, L = texel_labels(V, F, uv, ys, xs, f, votes @ M, ng, res, **kw)
        return rep[tl], rep[L]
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


def voxel_labels(X, votes, npal, pal=None, cell=0.5, sigma=1.5, mirror=1.0, drop=None):
    """per-texel labels from a 3-D vote field: every texel's vote shares are splatted into a voxel grid around the body
    (cell inches), blurred in 3-D (sigma cells, normalised by the splat count), mirrored left/right, and each texel takes
    the winning colour at its own position. Resolution-independent (works the same at any atlas size) and smooth across
    UV seams, because it never looks at the atlas layout. drop = (texel mask, colour) votes to ignore."""
    from scipy import ndimage
    sh = votes / np.maximum(votes.sum(1, keepdims=True), 1e-9)
    if drop is not None:
        m, c = drop; sh = sh.copy(); sh[m, c] = 0
    rep = np.arange(npal)
    if pal is not None:
        g = hue_groups(pal); ng = g.max() + 1
        M = np.zeros((npal, ng)); M[np.arange(npal), g] = 1
        rep = np.array([np.nonzero(g == k)[0][votes[:, g == k].sum(0).argmax()] for k in range(ng)])
        sh = sh @ M
    ng = sh.shape[1]
    seen = votes.sum(1) > 0
    # grid symmetric about y = 0 so the mirror is a plain flip
    lo = X.min(0) - 3 * sigma * cell; hi = X.max(0) + 3 * sigma * cell
    ym = max(abs(lo[1]), abs(hi[1])); lo[1], hi[1] = -ym, ym
    n = np.ceil((hi - lo) / cell).astype(int) + 1
    if n[1] % 2 == 0: n[1] += 1
    lo[1] = -(n[1] - 1) / 2 * cell
    ijk = np.clip(np.round((X - lo) / cell).astype(int), 0, n - 1)
    flat = np.ravel_multi_index(ijk.T, n)
    cnt = np.bincount(flat[seen], minlength=np.prod(n)).reshape(n).astype(np.float32)
    if mirror > 0: cnt = cnt + mirror * cnt[:, ::-1, :]
    cntb = ndimage.gaussian_filter(cnt, sigma, mode='constant')
    best = np.full(len(X), -np.inf); lab = np.zeros(len(X), int)
    for k in range(ng):
        a = np.bincount(flat[seen], weights=sh[seen, k], minlength=np.prod(n)).reshape(n).astype(np.float32)
        if mirror > 0: a = a + mirror * a[:, ::-1, :]
        a = ndimage.gaussian_filter(a, sigma, mode='constant') / np.maximum(cntb, 1e-6)
        v = a[ijk[:, 0], ijk[:, 1], ijk[:, 2]]
        w = v > best; best[w] = v[w]; lab[w] = k
    return rep[lab]


def centre_band(X, N, lab, pal, bin_x=2.0, bin_s=1.0, min_w=2.0, gap=32.0):
    """G14 step 18 (issue #76): a racing stripe as a clean vector band. The voxel vote leaves a centre stripe broken into
    blobs where the photos disagree (camera error differs per photo). A colour that, along most of the car's length,
    holds the centre line (|y| small) out to a steady half-width is a centre band: it is repainted as one band of the
    median half-width over its whole run, on every surface that faces up, forward or back (|n_y| < 0.6), and stray
    patches of that colour just outside the band go to the body colour. Generic: no colours, widths or car parts named.
    X, N: texel positions and normals; lab: texel labels. Returns (labels, report or None)."""
    lab = lab.copy(); body = int(np.bincount(lab).argmax())
    top = (np.abs(N[:, 1]) < 0.6) & (N[:, 2] > -0.3) & (X[:, 2] > 0.25 * X[:, 2].max()); s = np.abs(X[:, 1])   # not the floor
    xb = np.floor(X[:, 0] / bin_x).astype(int); xb -= xb.min(); nx = xb.max() + 1
    core = top & (s < min_w)
    cand = [k for k in np.unique(lab[core]) if k != body]
    best = None
    for k in cand:
        w = np.full(nx, np.nan)
        for i in range(nx):
            m = top & (xb == i)
            if (m & (s < min_w)).sum() < 20: continue
            if (lab[m & (s < min_w)] == k).mean() < 0.5: w[i] = 0; continue
            ws = 0.0
            for j in range(int(30 / bin_s)):
                r = m & (s >= j * bin_s) & (s < (j + 1) * bin_s)
                if r.sum() < 5: break
                if (lab[r] == k).mean() < 0.5: break
                ws = (j + 1) * bin_s
            w[i] = ws
        on = np.nan_to_num(w) >= min_w
        if on.sum() < 5: continue
        # longest run of stripe bins, bridging gaps up to `gap` inches (windows, vents cover the stripe there)
        idx = np.nonzero(on)[0]; runs = [[idx[0], idx[0]]]
        for i in idx[1:]:
            if (i - runs[-1][1]) * bin_x <= gap: runs[-1][1] = i
            else: runs.append([i, i])
        r0, r1 = max(runs, key=lambda r: r[1] - r[0])
        # a stripe broken by several covered stretches (windscreen, rear window, vents): take the whole span when the
        # stripe holds on at least half of it
        if on[idx[0]:idx[-1] + 1].mean() >= 0.5: r0, r1 = idx[0], idx[-1]
        print('centre band candidate', int(k), 'on bins', ''.join('#' if o else '.' for o in on), flush=True)
        score = r1 - r0
        if best is None or score > best[0]:
            best = (score, k, r0, r1, float(np.median(w[r0:r1 + 1][on[r0:r1 + 1]])))
    if best is None or best[0] * bin_x < 0.3 * (X[:, 0].max() - X[:, 0].min()):
        return lab, None
    _, k, r0, r1, W = best
    inrun = (xb >= r0) & (xb <= r1)
    band = inrun & top & (s < W)
    stray = inrun & (N[:, 2] > 0.5) & (s >= W) & (s < W + 4.0) & (lab == k)   # only on upward faces (a chin painted in the stripe colour stays)
    lab[band] = k; lab[stray] = body
    x0 = float(X[:, 0].min() + r0 * bin_x); x1 = float(X[:, 0].min() + (r1 + 1) * bin_x)
    return lab, dict(colour_lab=[round(float(c), 1) for c in np.asarray(pal[k])], label=int(k), half_width_in=W, x_from_in=x0, x_to_in=x1,
                     texels_painted=int(band.sum()), stray_texels_cleared=int(stray.sum()))
