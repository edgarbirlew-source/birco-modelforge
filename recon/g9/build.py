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
    if len(F) > 88000:
        import fast_simplification
        V, F = fast_simplification.simplify(V.astype(np.float32), F.astype(np.int64), target_reduction=1 - 88000 / len(F))
        V = V.astype(float)
    import xatlas
    vmap, Fu, uv = xatlas.parametrize(V.astype(np.float32), F.astype(np.uint32))
    Vu = V[vmap]; chart_of_face = np.zeros(len(Fu), int)
    print('uv', len(Vu), len(Fu), flush=True)
    # paint
    cams = fj['cameras']; views = []
    for n in sorted(cams):
        img, msk = SV.load(photo_dir, mask_dir, n)
        c = cams[n]['cam'] if isinstance(cams[n], dict) else cams[n]
        views.append(dict(name=n, img=img, mask=msk, size=(msk.shape[1], msk.shape[0]), cam=np.asarray(c, float)))
    pal, members, cen, cmap = PT.palette(views)
    Nf = np.cross(Vu[Fu[:, 1]] - Vu[Fu[:, 0]], Vu[Fu[:, 2]] - Vu[Fu[:, 0]]); Nf /= np.maximum(np.linalg.norm(Nf, axis=1, keepdims=True), 1e-12)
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
    if tau > 0:
        # glass and dark trim: in glass the sky and the body colour reflect into some photos, so the vote splits; on
        # paint the darkest colour almost never gets votes. A texel where the darkest palette colour takes at least
        # `tau` of the votes is painted that colour (the lightest colour, decal grounds, is left alone)
        share = votes / np.maximum(votes.sum(1, keepdims=True), 1e-9); Lp = np.array(pal)[:, 0]
        dk, lt = int(Lp.argmin()), int(Lp.argmax()); g = (share[:, dk] >= tau) & (win != lt)
        print('glass rule: texels set to the darkest colour', int((g & (win != dk)).sum()), flush=True); win = np.where(g, dk, win)
    lbl[ys, xs] = np.where(has, win, -2)
    if os.environ.get('G9_DUMP_VOTES'): np.savez_compressed(os.environ['G9_DUMP_VOTES'], ys=ys, xs=xs, f=f, votes=votes, pal=np.array(pal), chart=chart_of_face[f], Vu=Vu, Fu=Fu, uv=uv)
    # texels nobody saw (underside): the dominant paint
    dom = int(np.bincount(lbl[lbl >= 0]).argmax()); lbl[lbl == -2] = dom
    lbl = PT.clean(lbl, fid, chart_of_face, npal=len(pal))
    rgb_pal = np.array([PT.lab_to_rgb(p) for p in pal])
    atlas = np.zeros((res, res, 3), np.uint8); atlas[lbl >= 0] = rgb_pal[lbl[lbl >= 0]]
    # pad charts by 4 texels so mip-mapping does not bleed black
    msk = (lbl >= 0).astype(np.uint8)
    for _ in range(4):
        dil = cv2.dilate(atlas, np.ones((3, 3), np.uint8)); grow = cv2.dilate(msk, np.ones((3, 3), np.uint8)) & (1 - msk)
        atlas[grow > 0] = dil[grow > 0]; msk = msk | grow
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
            Va = Va.copy(); Va[:, 0] = xc + (Va[:, 0] - xc) * scale[0]; Va[:, 1] *= scale[1]; Va[:, 2] *= scale[2]
            extra.append(('addon_' + nm, Va, Fa, col[nm[:-2]]))
    X.build(Vu, Fu, uv, atlas, SPEC, rim_rgb, os.path.join(out, 'gt40_g9_lod0.glb'), extra=extra)
    shares = np.bincount(lbl[lbl >= 0], minlength=len(pal)) / max(1, (lbl >= 0).sum())
    json.dump(dict(photo_implied_body_size_in={k: round(v, 2) for k, v in implied.items()}, scale_to_spec=[round(float(s), 4) for s in scale],
                   triangles_body=int(len(Fu)), atlas_res=res,
                   palette=[dict(rgb=[int(c) for c in rgb_pal[i]], share_of_atlas=round(float(shares[i]), 4), **members[i]) for i in range(len(pal))],
                   rim_rgb=[int(c) for c in rim_rgb], paint_photos=sorted(cams),
                   addon_parts=[dict(name=e[0], triangles=int(len(e[2])), rgb=list(e[3])) for e in extra]),
              open(os.path.join(out, 'build.json'), 'w'), indent=1)
    print('built', flush=True)


def rim_colour(views, rgb_pal, cen, cmap):
    from . import wheels as WH
    counts = np.zeros(len(rgb_pal))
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
            l = PT.classify(L, cen, cmap); l = l[l >= 0]
            counts += np.bincount(l, minlength=len(rgb_pal))
    return rgb_pal[int(counts.argmax())] if counts.sum() else np.array([160, 160, 160])


if __name__ == '__main__':
    run(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]) if len(sys.argv) > 5 else 2048)
