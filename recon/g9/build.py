"""G9 build: fitted shape -> smooth body at spec size -> UV atlas -> clean vector paint -> GLB (+ atlas PNG).

  1. the fitted mesh (recon.g9.fit) is smoothed (Taubin, volume-preserving) and the tyre volumes are cut out of it
     (cylinders 0.6 in larger than the spec tyres: wheel wells)
  2. size: the body's photo-implied length / width / height are recorded, then the body is scaled to the spec
     exactly (locked rule 1: photos never set size)
  3. decimated to <= 88k triangles if needed, UV-unwrapped (xatlas), painted from the fitted photos' votes
     (recon.g9.paint), exported with four generic wheels at the spec positions (recon.g9.export)

usage: python -m recon.g9.build PHOTO_DIR MASK_DIR FIT_DIR OUT_DIR [ATLAS_RES]
"""
import os, sys, json
import numpy as np, cv2, trimesh
from . import geom as G, solve as SV, paint as PT, export as X, cameras as CM

SPEC = SV.SPEC


def cut_tyres(V, F, spec, grow=0.6):
    import manifold3d as M3
    body = trimesh.Trimesh(V, F, process=True)
    trimesh.repair.fix_normals(body)
    for c, (r, w) in zip(G.wheel_centres(spec), G.wheel_dims(spec)):
        cyl = trimesh.creation.cylinder(radius=r + grow, height=w + 2 * grow, sections=64)
        cyl.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])); cyl.apply_translation(c)
        body = body.difference(cyl, engine='manifold')
    return np.asarray(body.vertices), np.asarray(body.faces)


def body_dims(V):
    return dict(length=float(V[:, 0].max() - V[:, 0].min()), width=float(V[:, 1].max() - V[:, 1].min()), height=float(V[:, 2].max()))


def to_spec(V, spec):
    d = body_dims(V); xc = (V[:, 0].max() + V[:, 0].min()) / 2
    s = np.array([spec['length'] / d['length'], spec['width'] / d['width'], spec['height'] / d['height']])
    V2 = V.copy(); V2[:, 0] = xc + (V[:, 0] - xc) * s[0]; V2[:, 1] *= s[1]; V2[:, 2] *= s[2]
    return V2, d, s


def fair(V, E, mu, w=None):
    """panel fairing: minimise |V' - V|^2 + mu |L V'|^2 (L = umbrella Laplacian). Takes out the wrinkles a fine
    lattice leaves (wavelength below about 2 pi mu^(1/4) edges) and leaves broad shape and outline nearly where they were."""
    import scipy.sparse as sp, scipy.sparse.linalg as sla
    n = len(V); A = sp.coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(n, n)).tocsr()
    L = sp.diags(1 / np.asarray(A.sum(1)).ravel()) @ A - sp.eye(n)
    W = sp.diags(np.ones(n) if w is None else w)
    s = sla.splu((W + mu * (L.T @ L)).tocsc())
    return np.stack([s.solve(W @ V[:, k]) for k in range(3)], 1)


def run(photo_dir, mask_dir, fit_dir, out, res=2048):
    os.makedirs(out, exist_ok=True)
    z = np.load(os.path.join(fit_dir, 'fit_mesh.npz')); fj = json.load(open(os.path.join(fit_dir, 'fit.json')))
    m = trimesh.Trimesh(z['V'], z['F'], process=True)
    trimesh.smoothing.filter_taubin(m, lamb=0.5, nu=-0.53, iterations=int(os.environ.get('G9_TAUBIN', 30)))
    mu = float(os.environ.get('G9_FAIR', 0))
    if mu > 0:
        rim = float(os.environ.get('G9_FAIR_RIM', 0)); w = None
        if rim > 0:
            # the photos pin only the outer outline each fitted camera sees; panels inside the outline are where the
            # lattice wrinkles. Faces on a camera's rendered outline (plus a few rings) keep their place with weight `rim`.
            Vm = np.asarray(m.vertices); Fm = np.asarray(m.faces); pin = np.zeros(len(Vm), bool); D = 4
            for n_, c in fj['cameras'].items():
                c = np.asarray(c['cam'] if isinstance(c, dict) else c, float).copy()
                h0, w0 = cv2.imread(os.path.join(mask_dir, 'body_' + n_ + '.png'), 0).shape
                size = (w0 // D, h0 // D); c[6] -= np.log(D); c[8:] /= D
                uv, zz = G.project(c, Vm, size); ids = G.raster_mesh(uv, zz, Fm, size, ids=True)
                inside = (ids >= 0).astype(np.uint8); edge = inside & ~cv2.erode(inside, np.ones((3, 3), np.uint8)).astype(bool)
                pin[Fm[ids[edge.astype(bool)]].ravel()] = True
            A = m.vertex_adjacency_graph
            for _ in range(int(os.environ.get('G9_FAIR_RINGS', 3))):
                pin[[k for v in np.nonzero(pin)[0] for k in A[v]]] = True
            w = 1 + rim * pin; print('fair: pinned outline vertices', int(pin.sum()), 'of', len(Vm), flush=True)
        m.vertices = fair(np.asarray(m.vertices), m.edges_unique, mu, w)
    V, F = cut_tyres(np.asarray(m.vertices), np.asarray(m.faces), SPEC)
    V = V.copy(); V[:, 2] = np.maximum(V[:, 2], 0.0)
    xc = (V[:, 0].max() + V[:, 0].min()) / 2
    V, implied, scale = to_spec(V, SPEC)
    print('photo-implied body size', implied, 'scale to spec', scale, flush=True)
    feat_parts = []
    if os.environ.get('G14_FEATURES'):
        # real lamps, grilles and intakes placed from the photos (recon.g14.features): recesses pressed into the body
        # here, before the unwrap, so the paint and the gates see the final surface
        from ..g14 import features as FT
        det = dict(np.load(os.environ['G14_FEATURES']))
        unscale = lambda P: np.c_[xc + (P[:, 0] - xc) / scale[0], P[:, 1] / scale[1], P[:, 2] / scale[2]]
        fk, fsh = FT.face_classes(det, V, F, unscale)
        wl = [(c, d[0]) for c, d in zip(G.wheel_centres(SPEC), G.wheel_dims(SPEC))]
        cab0 = cabin_faces(z, V, F, xc, scale) if 'cabin_zt' in z.files else None
        V, F, feat_parts, feat_log, feat_cut = FT.build_parts(V, F, fk, share=fsh, wheels=wl, exclude=cab0)
        print('feature parts', feat_log, flush=True)
        if feat_cut is not None:
            np.savez_compressed(os.path.join(out, 'feature_cutters.npz'), V=np.asarray(feat_cut.vertices), F=np.asarray(feat_cut.faces))
        json.dump(feat_log, open(os.path.join(out, 'feature_parts.json'), 'w'), indent=1)
    nbody = int(os.environ.get('G9_BODY_TRIS', 88000))   # LOD0 budget for the body (detailed wheels take ~17k)
    if len(F) > nbody:
        import fast_simplification
        V, F = fast_simplification.simplify(V.astype(np.float32), F.astype(np.int64), target_reduction=1 - nbody / len(F))
        V = V.astype(float)
    # sliver triangles (three nearly collinear corners, left by the boolean union and the decimation) make xatlas give
    # one chart a near-infinite UV length, which shrinks every other chart: the atlas then covered ~2 % of its texels and
    # most faces got no texel at all. They carry no visible area, so they are dropped before unwrapping.
    T = V[F]; A2 = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    q = 2 * np.sqrt(3) * A2 / np.maximum((np.linalg.norm(T[:, [1, 2, 0]] - T, axis=2) ** 2).sum(1), 1e-12)
    sliver = q < float(os.environ.get('G9_SLIVER_Q', 1e-3))
    import xatlas
    vmap, Fu, uv = xatlas.parametrize(V.astype(np.float32), F[~sliver].astype(np.uint32))
    if sliver.any():
        # the slivers go back into the mesh (the surface stays closed, so silhouettes and gates are unchanged) as their
        # own vertices, all three corners at ONE uv point (that of an unwrapped neighbour): a sliver spanning two charts
        # in UV would otherwise paint over thousands of texels of other faces
        from scipy.spatial import cKDTree
        Fs = F[sliver]; first = np.full(len(V), -1); first[vmap[::-1]] = np.arange(len(vmap))[::-1]
        c0 = first[Fs[:, 0]]
        if (c0 < 0).any(): c0[c0 < 0] = cKDTree(V[vmap]).query(V[Fs[c0 < 0, 0]])[1]
        n0 = len(vmap); vmap = np.r_[vmap, Fs.ravel()]; uv = np.vstack([uv, np.repeat(uv[c0], 3, axis=0)])
        Fu = np.vstack([Fu, n0 + np.arange(3 * len(Fs)).reshape(-1, 3)]).astype(Fu.dtype)
        print('sliver faces kept out of the UV unwrap', int(sliver.sum()), flush=True)
    Vu = V[vmap]; chart_of_face = np.zeros(len(Fu), int)
    # G14 two-piece bodies: which faces belong to the cabin (greenhouse) piece. Glass can only be on the cabin, and the
    # glass becomes its own part there (G14 rule 3).
    cab_face = cabin_faces(z, Vu, Fu, xc, scale) if 'cabin_zt' in z.files else None
    print('uv', len(Vu), len(Fu), flush=True)
    # paint
    cams = fj['cameras']; views = []
    for n in sorted(cams):
        img, msk = SV.load(photo_dir, mask_dir, n)
        c = cams[n]['cam'] if isinstance(cams[n], dict) else cams[n]
        views.append(dict(name=n, img=img, mask=msk, size=(msk.shape[1], msk.shape[0]), cam=np.asarray(c, float)))
    pal, members, cen, cmap = PT.palette(views)
    Nf = np.cross(Vu[Fu[:, 1]] - Vu[Fu[:, 0]], Vu[Fu[:, 2]] - Vu[Fu[:, 0]]); Nf /= np.maximum(np.linalg.norm(Nf, axis=1, keepdims=True), 1e-12)
    if os.environ.get('G9_VOTE_TYRES'):
        # the spec tyres (1 in oversize) hide the body behind them from each photo's paint vote
        import trimesh as _tm
        Vo, Fo = [], []; o = 0
        for c, (r, wd) in zip(G.wheel_centres(SPEC), G.wheel_dims(SPEC)):
            cy = _tm.creation.cylinder(radius=r + 1.0, height=wd + 1.0, sections=48)
            cy.apply_transform(_tm.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])); cy.apply_translation(c)
            Vo.append(np.asarray(cy.vertices)); Fo.append(np.asarray(cy.faces) + o); o += len(cy.vertices)
        PT.OCCLUDERS = (np.vstack(Vo), np.vstack(Fo))
    ys, xs, f, votes, fid = PT.vote(views, Vu, Fu, Nf, uv, res, cen, cmap, len(pal))
    blur = float(os.environ.get('G9_VOTE_BLUR', 0))
    if blur > 0:
        # soft votes: each colour's vote field is smoothed inside its chart before the winner is picked, so a 1-2 px
        # camera error no longer leaves ragged decal and stripe edges (normalised convolution, charts kept apart)
        ch = chart_of_face[f]
        votes = PT.blur_votes(ys, xs, ch, votes, res, blur)
    lbl = np.full((res, res), -1, np.int32)
    has = votes.sum(1) > 0
    win = votes.argmax(1); tau = float(os.environ.get('G9_GLASS', 0))
    if tau > 0 and os.environ.get('G14_GLASS_MODE') not in ('photo', 'sam') and not os.environ.get('G14_GLASS_PANELS'):   # photo mode: windows are the glass part only
        # glass and dark trim: in glass the sky and the body colour reflect into some photos, so the vote splits; on
        # paint the darkest colour almost never gets votes. A texel where the darkest palette colour takes at least
        # `tau` of the votes is painted that colour (the lightest colour, decal grounds, is left alone)
        share = votes / np.maximum(votes.sum(1, keepdims=True), 1e-9); Lp = np.array(pal)[:, 0]
        dk, lt = int(Lp.argmin()), int(Lp.argmax()); g = (share[:, dk] >= tau) & (win != lt)
        if cab_face is not None: g &= cab_face[f]          # glass only on the greenhouse, never on the body sides
        print('glass rule: texels set to the darkest colour', int((g & (win != dk)).sum()), flush=True); win = np.where(g, dk, win)
    lbl[ys, xs] = np.where(has, win, -2)
    if os.environ.get('G14_LIVERY') == 'voxel':
        # G14 clean livery from a blurred, mirrored 3-D vote field (recon.g14.livery.voxel_labels), then the usual
        # in-chart island clean-up below; no photo pixels
        from ..g14 import livery as LV
        _, _, _, Xt, _ = PT.texel_points(Vu, Fu, uv, res)
        dk = int(np.array(pal)[:, 0].argmin())
        tl = LV.voxel_labels(Xt, votes, len(pal), pal=pal, cell=float(os.environ.get('G14_LIVERY_CELL', 0.5)),
                             sigma=float(os.environ.get('G14_LIVERY_SIGMA', 1.5)), mirror=float(os.environ.get('G14_LIVERY_MIRROR', 1)),
                             drop=None if cab_face is None else (cab_face[f], dk))
        if os.environ.get('G14_STRIPE') == 'band':
            # step 18 (issue #76): a centre racing stripe as one clean vector band (recon.g14.livery.centre_band)
            _nf = np.cross(Vu[Fu[:, 1]] - Vu[Fu[:, 0]], Vu[Fu[:, 2]] - Vu[Fu[:, 0]])
            _nf /= np.maximum(np.linalg.norm(_nf, axis=1, keepdims=True), 1e-12)
            tl, srep = LV.centre_band(Xt, _nf[f], tl, np.array(pal))
            print('centre band:', srep, flush=True)
            if srep: json.dump(srep, open(os.path.join(out, 'stripe.json'), 'w'), indent=1)
        dec_keep = None
        if os.environ.get('G14_DECALS'):
            from ..g14 import decals as DC
            if os.environ.get("G14_DECALS") == "vector":
                tl, dec_rep, dec_idx = DC.vector(views, Vu, Fu, Xt, f, tl, pal, cen, cmap)
                if os.environ.get('G14_DECAL_ONLY_LIGHT', '0') == '1':
                    # the lightest colour is the decals' ground (roundels); elsewhere it is a reflection (lamp lenses,
                    # sky on glossy paint), so outside the vector decals it takes the nearest other colour
                    from scipy.spatial import cKDTree
                    lt = int(np.array(pal)[:, 0].argmax()); ind = np.zeros(len(tl), bool); ind[dec_idx] = True
                    bad = (tl == lt) & ~ind; src = np.nonzero((tl != lt) & ~ind)[0]
                    if bad.any() and len(src):
                        _, j = cKDTree(Xt[src]).query(Xt[bad]); tl[bad] = tl[src[j]]
                    print('light colour kept to decals: texels repainted', int(bad.sum()), flush=True)
                dec_keep = (ys[dec_idx], xs[dec_idx], tl[dec_idx])     # re-applied after the island clean-up
                json.dump(dec_rep, open(os.path.join(out, "decals.json"), "w"), indent=1)
            else:
                tl = DC.override(views, Vu, Fu, Xt, f, tl, pal, cen, cmap)
        lbl[ys, xs] = tl; print('voxel livery: colour shares', np.round(np.bincount(tl, minlength=len(pal)) / len(tl), 3), flush=True)
    if os.environ.get('G14_LIVERY') == 'vector':
        # G14 clean vector livery: votes pooled per face, smoothed over the surface, small islands merged, smooth borders
        from ..g14 import livery as LV
        tl, _ = LV.texel_labels(Vu, Fu, uv, ys, xs, f, votes, len(pal), res, pal=pal if os.environ.get('G14_LIVERY_HUE') else None,
                                min_frac=float(os.environ.get('G14_LIVERY_MIN', 0.002)),
                                smooth=int(os.environ.get('G14_LIVERY_SMOOTH', 6)),
                                mirror=float(os.environ.get('G14_LIVERY_MIRROR', 0)),
                                drop=None if cab_face is None or not os.environ.get('G14_LIVERY_DROP_DARK') else
                                (cab_face, int(np.array(pal)[:, 0].argmin())))
        lbl[ys, xs] = tl; print('vector livery: colour shares', np.round(np.bincount(tl, minlength=len(pal)) / len(tl), 3), flush=True)
    vote_sh = votes / np.maximum(votes.sum(1, keepdims=True), 1e-9); vote_f = f      # kept for the glass part
    if os.environ.get('G9_DUMP_VOTES'): np.savez_compressed(os.environ['G9_DUMP_VOTES'], ys=ys, xs=xs, f=f, votes=votes, pal=np.array(pal), chart=chart_of_face[f], Vu=Vu, Fu=Fu, uv=uv)
    # texels nobody saw (underside): the dominant paint
    dom = int(np.bincount(lbl[lbl >= 0]).argmax()); lbl[lbl == -2] = dom
    if os.environ.get('G14_LIVERY') == 'voxel':
        lbl = PT.clean(lbl, fid, chart_of_face, rad=int(os.environ.get('G14_CLEAN_RAD', 3)), min_island=int(os.environ.get('G14_CLEAN_ISLAND', 1500)), npal=len(pal))
        if dec_keep is not None: lbl[dec_keep[0], dec_keep[1]] = dec_keep[2]
    elif os.environ.get('G14_LIVERY') != 'vector': lbl = PT.clean(lbl, fid, chart_of_face, npal=len(pal))
    rgb_pal = np.array([PT.lab_to_rgb(p) for p in pal])
    # pad charts by 4 texels so mip-mapping does not bleed black. The padding copies a neighbouring LABEL, never a
    # per-channel max of colours (which made light false colours, seen as pale hairlines along the UV seams)
    pad = lbl.copy()
    for _ in range(4):
        dil = cv2.dilate((pad + 1).astype(np.float32), np.ones((3, 3), np.uint8)).astype(np.int32) - 1
        grow = (pad < 0) & (dil >= 0); pad[grow] = dil[grow]
    atlas = np.zeros((res, res, 3), np.uint8); atlas[pad >= 0] = rgb_pal[pad[pad >= 0]]
    cv2.imwrite(os.path.join(out, 'atlas_base.png'), cv2.cvtColor(atlas, cv2.COLOR_RGB2BGR))
    # rim colour: the palette entry most voted inside the projected rim discs (generic)
    rim_rgb = rim_colour(views, rgb_pal, cen, cmap)
    extra = []
    if os.environ.get('G13_ADDONS'):
        # add-on parts (recon.g13): same scale to spec as the body; colour = a palette entry (no photo pixels)
        from ..g13 import addon_fit as AF
        from ..g13 import addon_gate as AG
        parts = AF.meshes(os.environ['G13_ADDONS'], fit_dir); fb = AF.Body(fit_dir); col = {}
        for base in sorted({nm[:-2] for nm, _, _ in parts}):
            # paint = the palette entry most voted by the photo pixels the part covers (fitted photos, both sides)
            Va = np.concatenate([V for nm, V, _ in parts if nm[:-2] == base])
            Fa = np.concatenate([F + sum(len(V2) for nm2, V2, _ in parts[:i] if nm2[:-2] == base) for i, (nm, _, F) in enumerate(parts) if nm[:-2] == base])
            votes = np.zeros(len(pal))
            for v in views:
                uvb, zb = G.project(v['cam'], fb.V, v['size']); ids = G.raster_mesh(uvb, zb, fb.F, v['size'], ids=True)
                zf = zb[fb.F].mean(1); zbuf = np.where(ids >= 0, zf[np.maximum(ids, 0)], np.inf)
                ren, _ = AG.render(v['cam'], v['size'], Va, Fa, zbuf)
                ren = cv2.erode(ren.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
                if ren.sum() < 50: continue
                c = PT.classify(PT.lab(v['img'])[ren], cen, cmap); c = c[(c >= 0) & (c < len(pal))]
                votes += np.bincount(c, minlength=len(pal))
            col[base] = tuple(int(x) for x in rgb_pal[int(votes.argmax())])
        for nm, Va, Fa in parts:
            if os.environ.get('G14_ADDON_CLEAN') and nm.startswith('plate'):
                from ..g14 import features as FT
                Va, Fa = FT.clean_plate(Va)      # one clean flat plate instead of the carved voxel cells
            Va = Va.copy(); Va[:, 0] = xc + (Va[:, 0] - xc) * scale[0]; Va[:, 1] *= scale[1]; Va[:, 2] *= scale[2]
            extra.append(('addon_' + nm, Va, Fa, col[nm[:-2]]))
    extra += feat_parts
    if os.environ.get('G14_MIRROR'):
        # door mirrors as real parts (G14 rule 3): the parts-library bullet mirror (recon.g6.blib) on the body surface at
        # x, y (inches; mirrored to the other side), head d inches (the whole part scaled from the 4 in library mirror); colour r,g,b (default: the body's most voted colour)
        from ..g6 import blib as BL
        q = [float(a) for a in os.environ['G14_MIRROR'].split(',')]; mx, my, md = q[:3]
        mrgb = tuple(int(a) for a in q[3:6]) if len(q) >= 6 else tuple(int(a) for a in rgb_pal[int(np.bincount(pad[pad >= 0]).argmax())])
        near = (np.abs(Vu[:, 0] - mx) < 1.0) & (np.abs(np.abs(Vu[:, 1]) - abs(my)) < 1.0)
        mz = float(Vu[near, 2].max()) - 0.15                    # base plate sits just into the skin
        for side in (1, -1):
            for nm, Vm, Fm, mat in BL.bullet_mirror(4.0, hi=False):
                Vm = Vm * (md / 4.0);       # the whole library mirror scaled (head, stalk height, base)
                Vm[:, 1] *= side; Fm = Fm if side > 0 else Fm[:, ::-1]
                Vm += np.array([mx, side * abs(my), mz])
                extra.append((f"{nm}_{'L' if side > 0 else 'R'}", Vm, np.asarray(Fm), mrgb if nm == 'mirror_body' else (40, 44, 50)))
    if cab_face is not None and tau > 0:
        # glass part (G14 rule 3): windows are found from the cabin's shape and the photos together. Candidates are
        # cabin faces that are not roof (normal not mostly up), clear of the crease and the roof edge; a candidate is
        # glass where the photos do not vote it firmly as paint (glass splits its votes between sky, interior and
        # reflected body colour; painted pillars do not). The glass is its own mesh, lifted 0.04 in off the body.
        Lp = np.array(pal)[:, 0]; dk = int(Lp.argmin())
        nf = np.cross(Vu[Fu[:, 1]] - Vu[Fu[:, 0]], Vu[Fu[:, 2]] - Vu[Fu[:, 0]]); nf /= np.maximum(np.linalg.norm(nf, axis=1, keepdims=True), 1e-12)
        zc = Vu[Fu].mean(1)[:, 2]; zlo, zhi = np.percentile(zc[cab_face], [2, 99.5])
        cand = cab_face & (nf[:, 2] < 0.8) & (zc > zlo + 1.5) & (zc < zhi - 1.0) & (CABIN_CLEAR > float(os.environ.get('G14_GLASS_CLEAR', 3.0)))
        sh = vote_sh; f = vote_f
        top = np.zeros(len(Fu)); n_t = np.bincount(f, minlength=len(Fu)).astype(float)
        for k in range(len(pal)):
            if k == dk: continue
            top = np.maximum(top, np.bincount(f, weights=sh[:, k], minlength=len(Fu)) / np.maximum(n_t, 1))
        dark = np.bincount(f, weights=sh[:, dk], minlength=len(Fu)) / np.maximum(n_t, 1)
        gsel = cand & ((dark >= float(os.environ.get("G14_GLASS_DARK", 0.45))) | (top < float(os.environ.get("G14_GLASS_TOP", 0.35))))
        if os.environ.get('G14_GLASS_MODE') in ('photo', 'sam'):
            # step 17 (issue #76): the cabin piece of the fitted body does not follow the real greenhouse (on the GT40 it
            # covers the door, so the old rule put glass on the door roundel and missed the side windows). Glass is read
            # from the photos instead: any upper, not-flat-roof face that the photos that see it face-on show as dark and
            # grey (glass shows the dark interior; painted panels are bright or coloured). Generic: photos + cameras only.
            gsel, cand = photo_glass(views, Vu, Fu)
            if os.environ.get('G14_GLASS_MODE') == 'sam':
                # step 19: the dark patches only seed SAM; the windows are its whole-window segments (recon.g14.windows)
                from ..g14.windows import sam_glass
                gsel = sam_glass(views, Vu, Fu, cand, gsel, debug_dir=out)
                print('sam glass faces', int(gsel.sum()), flush=True)
        # clean the selection on the mesh: drop specks, fill pinholes (two rounds of face-neighbour majority)
        # face neighbours across UV seams too (the export mesh splits vertices at chart seams; without welding, the
        # clean-up below only ever saw a face's neighbours inside its own chart and left windows ragged)
        _tw = trimesh.Trimesh(Vu, Fu, process=False); _tw.merge_vertices(merge_tex=True, merge_norm=True)
        assert len(_tw.faces) == len(Fu)
        adj = _tw.face_adjacency
        for _ in range(int(os.environ.get('G14_GLASS_ROUNDS', 3))):
            cnt = np.bincount(adj.ravel(), minlength=len(Fu)).astype(float)
            on = np.bincount(adj[:, 0], weights=gsel[adj[:, 1]], minlength=len(Fu)) + np.bincount(adj[:, 1], weights=gsel[adj[:, 0]], minlength=len(Fu))
            gsel = cand & (on / np.maximum(cnt, 1) >= 0.5) | (gsel & (on >= 2))
        if os.environ.get('G14_GLASS_MODE') in ('photo', 'sam') and gsel.sum():
            # close the window shapes on the face graph (grow G14_GLASS_CLOSE rings inside the candidates, then shrink
            # them back), so a window is one clean patch, not a scribble of single faces
            nb = [[] for _ in range(len(Fu))]
            for i, j in adj: nb[i].append(j); nb[j].append(i)
            ai = np.repeat(np.arange(len(Fu)), [len(x) for x in nb]); aj = np.concatenate([np.asarray(x, int) for x in nb])
            kc = int(os.environ.get('G14_GLASS_CLOSE', 4))
            for _ in range(kc): gsel = cand & (gsel | (np.bincount(ai, weights=gsel[aj], minlength=len(Fu)) > 0))
            for _ in range(kc): gsel = gsel & (np.bincount(ai, weights=(~gsel[aj]) & cand[aj], minlength=len(Fu)) == 0)
            # keep whole windows only: drop connected pieces smaller than G14_GLASS_MINAREA square inches
            import scipy.sparse as sps
            from scipy.sparse.csgraph import connected_components
            ii = np.nonzero(gsel)[0]; pos = np.full(len(Fu), -1); pos[ii] = np.arange(len(ii))
            e = adj[gsel[adj[:, 0]] & gsel[adj[:, 1]]]
            _, cc = connected_components(sps.coo_matrix((np.ones(len(e)), (pos[e[:, 0]], pos[e[:, 1]])), shape=(len(ii), len(ii))), directed=False)
            area = trimesh.Trimesh(Vu, Fu, process=False).area_faces[ii]
            big = np.bincount(cc, weights=area) >= float(os.environ.get('G14_GLASS_MINAREA', 40))
            gsel = np.zeros(len(Fu), bool); gsel[ii[big[cc]]] = True
            print('glass windows kept:', int(big.sum()), 'areas', sorted(np.round(np.bincount(cc, weights=area)[big]).tolist()), flush=True)
        if gsel.sum() > 50:
            gm = trimesh.Trimesh(Vu, Fu[gsel], process=False); gm.remove_unreferenced_vertices()
            Vg = np.asarray(gm.vertices) + float(os.environ.get('G14_GLASS_LIFT', 0.04)) * gm.vertex_normals
            extra.append(('glass', Vg, np.asarray(gm.faces), (18, 24, 30)))
            print('glass part: faces', int(gsel.sum()), 'of', int(cand.sum()), 'candidates', flush=True)
    if os.environ.get('G14_CABIN_HULL'):
        from ..g14.glass_panels import snap_cabin
        Vu = snap_cabin(Vu, Fu, os.environ['G14_CABIN_HULL'])
    if os.environ.get('G14_GLASS_PANELS'):
        # step 21 (issue #76): the windows are separate glass panels carved from the photos (recon.g14.glass_panels),
        # seated on the body at their edges; they replace any glass painted onto the body above
        from ..g14.glass_panels import seat
        extra = [e for e in extra if e[0] != 'glass']
        Vg, Fg = seat(os.environ['G14_GLASS_PANELS'], Vu, Fu)
        if os.environ.get('G14_PANEL_TRIM'):
            from ..g14.glass_panels import trim_body
            Vu = trim_body(Vu, Fu, Vg, Fg)
        extra.append(('glass', Vg, Fg, (18, 24, 30)))
    X.build(Vu, Fu, uv, atlas, SPEC, rim_rgb, os.path.join(out, 'gt40_g9_lod0.glb'), extra=extra)
    shares = np.bincount(lbl[lbl >= 0], minlength=len(pal)) / max(1, (lbl >= 0).sum())
    json.dump(dict(photo_implied_body_size_in={k: round(v, 2) for k, v in implied.items()}, scale_to_spec=[round(float(s), 4) for s in scale],
                   triangles_body=int(len(Fu)), atlas_res=res,
                   palette=[dict(rgb=[int(c) for c in rgb_pal[i]], share_of_atlas=round(float(shares[i]), 4), **members[i]) for i in range(len(pal))],
                   rim_rgb=[int(c) for c in rim_rgb], paint_photos=sorted(cams),
                   addon_parts=[dict(name=e[0], triangles=int(len(e[2])), rgb=list(e[3])) for e in extra]),
              open(os.path.join(out, 'build.json'), 'w'), indent=1)
    print('built', flush=True)


CABIN_CLEAR = None


def cabin_faces(z, Vu, Fu, xc, scale):
    """faces nearer the cabin piece than the lower piece of a G14 two-piece fit (pieces rebuilt from the saved controls,
    scaled to spec like the body)"""
    from scipy.spatial import cKDTree
    from ..g14.two_piece import TwoPieceBody
    b = TwoPieceBody(SPEC, str(z['vtype']), int(z['K']), int(z['Kc']), 241, 91, J=int(z['lower_R'].shape[1] - 1) if 'lower_R' in z.files else 0)
    b.load(z); P = b.vertices().detach().numpy(); s = b.split
    P = P.copy(); P[:, 0] = xc + (P[:, 0] - xc) * scale[0]; P[:, 1] *= scale[1]; P[:, 2] *= scale[2]
    c = Vu[Fu].mean(1)
    dl, _ = cKDTree(P[:s]).query(c); dc, _ = cKDTree(P[s:]).query(c)
    lab = dc < dl; print('cabin faces', int(lab.sum()), 'of', len(Fu), flush=True)
    global CABIN_CLEAR
    CABIN_CLEAR = dl                                   # distance of each face from the lower piece (glass sits clear of it)
    return lab


def photo_glass(views, V, F):
    """(glass faces, candidate faces): faces above G14_GLASS_ZFRAC of the height, not flat roof, that the photos seeing
    them face-on show as dark grey on average (fraction >= G14_GLASS_PHOTO)."""
    Fc = V[F].mean(1); nf = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    nf /= np.linalg.norm(nf, axis=1, keepdims=True) + 1e-12
    cand = (Fc[:, 2] > float(os.environ.get('G14_GLASS_ZFRAC', 0.68)) * V[:, 2].max()) & (nf[:, 2] < 0.85)
    dk = np.zeros(len(F)); wt = np.zeros(len(F))
    for v in views:
        cam, size = v['cam'], v['size']
        ids, _ = PT.depth_buffer(cam, V, F, size)
        L = PT.lab(v['img']); dark = ((L[..., 0] < 38) & (np.hypot(L[..., 1], L[..., 2]) < 20)).astype(np.float32)
        dark = cv2.blur(dark, (5, 5))
        idx = np.nonzero(cand)[0]; p, z = G.project(cam, Fc[idx], size); q = np.round(p).astype(int)
        ok = (z > 1) & (q[:, 0] >= 0) & (q[:, 1] >= 0) & (q[:, 0] < size[0]) & (q[:, 1] < size[1]); idx, q = idx[ok], q[ok]
        vis = ids[q[:, 1], q[:, 0]] == idx
        vd = G.cam_centre(cam) - Fc[idx]; cosv = (nf[idx] * vd).sum(1) / np.linalg.norm(vd, axis=1)
        vis &= cosv > 0.3; idx, q, cosv = idx[vis], q[vis], cosv[vis]
        dk[idx] += cosv * dark[q[:, 1], q[:, 0]]; wt[idx] += cosv
    frac = dk / np.maximum(wt, 1e-9)
    sel = cand & (wt > 0.5) & (frac >= float(os.environ.get('G14_GLASS_PHOTO', 0.45)))
    if os.environ.get('G14_GLASS_MIRROR', '1') == '1':
        # a car's windows are left/right symmetric, and each side is seen face-on by different photos: a window found on
        # one side is also a window on the other (mirror the face centres across y = 0, nearest candidate face)
        from scipy.spatial import cKDTree
        ci = np.nonzero(cand)[0]; d, j = cKDTree(Fc[ci]).query(Fc[sel] * [1, -1, 1])
        mir = np.zeros(len(F), bool); mir[ci[j[d < 1.5]]] = True
        print('glass mirror: +', int((mir & ~sel).sum()), 'faces', flush=True); sel |= mir
    return sel, cand


def rim_colour(views, rgb_pal, cen, cmap):
    from . import wheels as WH
    counts = np.zeros(len(rgb_pal)); allL = []
    for v in views:
        for c, (r, w), tyre in zip(G.wheel_centres(SPEC), G.wheel_dims(SPEC), [SPEC['tyre_f']] * 2 + [SPEC['tyre_r']] * 2):
            Cc = G.cam_centre(v['cam']); n = np.array([0, np.sign(c[1]), 0])
            if np.dot(Cc - c, n) <= 0.4 * np.linalg.norm(Cc - c): continue
            a = np.linspace(0, 2 * np.pi, 36); rr = tyre['rim'] / 2 * 0.8
            P = c + np.stack([rr * np.cos(a), np.full(36, np.sign(c[1]) * w / 2), rr * np.sin(a)], 1)
            uv, zz = G.project(v['cam'], P, v['size'])
            mk = np.zeros(v['mask'].shape, np.uint8); cv2.fillConvexPoly(mk, np.int32(uv), 1)
            L = PT.lab(v['img'])[mk.astype(bool)]
            if len(L) < 50: continue
            allL.append(L)
            l = PT.classify(L, cen, cmap); l = l[l >= 0]
            counts += np.bincount(l, minlength=len(rgb_pal))
    # step 17 (issue #76): the most voted class inside a wheel is usually the SHADOW between the spokes (the GT40's red
    # wheels came out black). When a clear colour covers a good share of the wheel face, the wheel is painted that
    # colour: take the chromatic pixels' hue and their lit (upper-quartile) lightness. G14_RIM_CHROMA=0 restores the vote.
    if allL and os.environ.get('G14_RIM_CHROMA', '1') == '1':
        L = np.concatenate(allL); ch = np.hypot(L[:, 1], L[:, 2]); sel = ch > 25
        print(f'rim: {sel.mean():.2f} of wheel-face pixels are chromatic', flush=True)
        if sel.mean() >= 0.25:
            q = [np.percentile(L[sel, 0], 75), np.median(L[sel, 1]), np.median(L[sel, 2])]
            return np.array(PT.lab_to_rgb(q), float)
    return rgb_pal[int(counts.argmax())] if counts.sum() else np.array([160, 160, 160])


if __name__ == '__main__':
    run(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]) if len(sys.argv) > 5 else 2048)
