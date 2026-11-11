"""GT40 candidate G7: the G6 model rebuilt on a body fitted to the photos' outlines (recon.g7.fit7).

  1. cut-outs (recon.g7.cutout) and the fit (recon.g7.fit7): fitted body numbers + every photo's fitted camera
  2. paint: colours as G6 (Gulf blue set to the G6 value); the orange nose outline and stripe width fitted to the
     orange in all photos through the fitted cameras (recon.g7.paint7) instead of G6's straight-line nose
  3. geometry, atlas, Blender bake, GLB: the G6 pipeline (build6 parts library and placements, blend6 bake, export6)
     on the fitted body; wheels at the fitted wheelbase / track / tyre size
  4. gates: G6's gates (measurements now checked against the photo-fitted size, spec differences reported) and the
     Contour match gate (recon.g7.gate7)

usage: python -m recon.g7.run7 PHOTO_DIR REPORT_JSON CUTOUT_DIR FIT_JSON OUT_DIR [--atlas 8192] [--stage-only | --skip-bake]
"""
import argparse, json, os, time, hashlib, pickle, subprocess, sys
import numpy as np, trimesh
from PIL import Image
from ..gt40_body import (views as VW, shell, build, livery as L1, livery3 as L3, livery4 as L4, run4, owner as OW, uv4,
                         build5 as B5)
from ..g6 import build6 as B6, export6 as X6, run6 as R6
from . import tbody as TB, contour as CT, paint7 as P7

IN = VW.IN


def g7_views(photo_dir, report, cut, fit):
    rep = {c['file']: c for c in json.load(open(report))['cameras']}
    vs = CT.fitted_views(photo_dir, fit, cut)
    for v in vs: v['confidence'] = rep[v['file']]['confidence']; v['wheel_identity'] = rep[v['file']]['wheel_identity']; v['pos'] = rep[v['file']]['pos']
    return vs


def g7_body(fit):
    spec, _ = OW.merge(OW.load(None)); ws = TB.wheel_specs_for(fit['shape'], OW.wheel_specs(spec))
    b = TB.G7Body(fit['shape'], crease=fit.get('crease', run4.CREASE), wheel_specs=ws)
    b.g3 = True; b.g4 = True; b.g6 = True; b.wheel_specs = ws
    # tail panel: G6's rear-view features (tail lamps, grilles, exhaust panel) keep their place on the refitted panel
    from ..gt40_body import body2
    b6 = body2.Body2(crease=run4.CREASE, wheel_specs=OW.template_wheel_specs_for(spec))
    def panel(bb):
        x = bb.xa; z0 = float(bb.g['zb'](x)); z1 = float(bb.ztop(np.array([x]), np.array([0.0]))[0]); return z0, z1 - z0
    z0, h0 = panel(b6); z1, h1 = panel(b)
    b.tail_map = (z0, h0, z1, h1); ez = z1 + (17.8 - z0) * h1 / h0
    b.exhaust_centres = ((2.4, ez), (-2.4, ez))
    b.vents7 = VENTS7
    lm = fit.get('landmarks')
    if lm:   # photo landmarks: rear features where the photos put them, at the sizes read off the straight-rear photo
        b.tail_features, b.exhaust_centres = tail_features(lm)
    return b, ws, spec


# side vents back-projected from close-up crops of photo 03 with the fitted camera (car left, inches): the intake slot at
# the front wall of the scoop (x -20.9..-21.2, z 17.9..25.9) and the triangular sail-panel vent behind the side window
VENTS7 = dict(slot=(-21.1, 21.9, 0.8, 4.0, 4.0),
              sail=[(-28.5, 36.4), (-36.9, 36.4), (-38.3, 34.6), (-37.0, 33.1), (-31.9, 33.4)])


# sizes (inches) read off photo 05 (straight rear, 0.0614 in/px from the 70 in body width): lamp 90 px across (5.5 in
# over the chrome bezel; lens r 2.5 + 0.25 bezel; the pocket is cut 3.1 in, the photos show a black surround ring),
# each grille 221 x 120 px, exhaust panel 222 x 161 px; grille centres 235 px either side of the centre line
LAMP_R, GRILLE_HALF, PANEL_HALF, GRILLE_Y = 3.1, (6.8, 3.7), (6.8, 4.9), 14.4


def tail_features(lm):
    P = {k: np.array(v['xyz_in']) for k, v in lm.items()}
    ly = 0.5 * (abs(P['lamp_L'][1]) + abs(P['lamp_R'][1])); lz = 0.5 * (P['lamp_L'][2] + P['lamp_R'][2])
    gz = 0.5 * (P['grille_L_bo'][2] + P['grille_R_bo'][2]) + GRILLE_HALF[1]
    ez = float(P['exhaust_c'][2])
    tf = {'taillight': (float(ly), float(lz), LAMP_R, LAMP_R, 2.0),
          'rear_grille': (GRILLE_Y, float(gz), GRILLE_HALF[0], GRILLE_HALF[1], 8.0),
          'exhaust_panel': (0.0, float(gz), PANEL_HALF[0], PANEL_HALF[1], 8.0)}
    return tf, ((2.4, ez), (-2.4, ez))


def _drop_small(m, k, changes, area=7.75):
    """Pieces under 50 cm^2 (7.75 in^2) left by a trim are deleted and logged."""
    import manifold3d as mf
    pcs = m.decompose()
    if len(pcs) < 2: return m
    keep = [q for q in pcs if q.surface_area() >= area]
    for q in pcs:
        if q.surface_area() < area: changes.append(f'{k}: trim fragment removed ({q.surface_area():.2f} in2)')
    return mf.Manifold.batch_boolean(keep, mf.OpType.Add) if keep else m


def _grow(m, d=0.07):
    """m dilated by about d (union of 26 shifted copies: axes, edge and corner diagonals; at least 0.06 in every
    direction, under the 0.1 in attachment limit) for clearance cuts."""
    import manifold3d as mf, itertools
    dirs = [np.array(v) / np.linalg.norm(v) for v in itertools.product((-1, 0, 1), repeat=3) if any(v)]
    return mf.Manifold.batch_boolean([m] + [m.translate(tuple(float(q) for q in d * v)) for v in dirs], mf.OpType.Add)


def mirror_props(V, F, pr):
    """Right-half (y < 0) skin parameters copied from the mirrored left-half faces: s the same, u -> 1 - u (build.grid).
    manifold3d's mirror + union keeps the left side's parameters on the right half, but not vertex for vertex (about
    two thirds land on the wrong vertex: scrambled paint). Matching face by face keeps seam duplicates on the copy their
    own faces use."""
    from scipy.spatial import cKDTree
    pr0 = np.asarray(pr, float); out = pr0.copy(); C = V[F].mean(1)
    Lf = np.nonzero(C[:, 1] > 1e-6)[0]; Rf = np.nonzero(C[:, 1] < -1e-6)[0]
    d, j = cKDTree(C[Lf]).query(C[Rf] * [1, -1, 1]); ok = d < 1e-4; Rf, Gf = Rf[ok], Lf[j[ok]]
    PR = V[F[Rf]]; PG = V[F[Gf]] * [1, -1, 1]
    D = ((PR[:, :, None, :] - PG[:, None, :, :]) ** 2).sum(-1); k = D.argmin(2)
    src = np.take_along_axis(F[Gf], k, 1).ravel(); dst = F[Rf].ravel()
    q = pr0[src]; val = (q >= 0).all(1) & (q <= 1).all(1)
    new = np.where(val[:, None], np.c_[q[:, 0], (1.0 - q[:, 1]) % 1.0], -1.0)
    side = V[dst, 1] < -1e-6
    out[dst[side]] = new[side]
    return out, int(ok.sum()), int(len(ok))


def clearance7(P, log=print):
    """G7 body refit vs the G5/G6 parts made for the G6 body: fix what the geometry gates find, and log every change
    by name (process rule: fragments are deleted and each removal logged).
    1. body fragments: the window cut and cabin cavity cut off a sliver of the inner sill on the refitted body; keep
       the body's one main solid.
    2. overlaps: a seal (contact by design) is trimmed by what it touches; any other part is trimmed by the other part
       grown 0.07 in, so it clears it by the 1 mm rule (cabin dash under the windshield, side glass edge in the door).
    3. floating pieces (a hood-vent slat cut loose by the refitted vent pocket) are removed."""
    import trimesh
    from ..gt40_body import gates5 as G5
    for v in P.values():
        if 'man' not in v: v['man'] = G5.man_of(v)
    def setm(k, m):
        P[k]['man'] = m; V, T, fid = B5._mesh(m); P[k]['mesh'] = trimesh.Trimesh(V[:, :3], T, process=False); P[k]['labels'] = fid
        P[k]['props'] = V[:, 3:5] if V.shape[1] >= 5 else None
    changes = []
    # 0. exact symmetry: the flat-area simplify (0.09 in) decimates each side differently; keep the left half and mirror it
    import manifold3d as mf
    bm = P['body']['man']; bb = np.array(bm.bounding_box(), float).reshape(2, 3); lo, hi = bb[0] - 1.0, bb[1] + 1.0
    half = bm ^ mf.Manifold.cube([float(hi[0] - lo[0]), float(hi[1]) + 1.0, float(hi[2] - lo[2])]).translate([float(lo[0]), 0.0, float(lo[2])])
    setm('body', half + half.mirror([0, 1, 0])); changes.append('body: left half mirrored to the right (exact symmetry after the flat-area simplify)')
    pcs = P['body']['man'].decompose()
    if len(pcs) > 1:
        pcs = sorted(pcs, key=lambda q: -q.volume())
        for q in pcs[1:]:
            bb = np.round(np.array(q.bounding_box()).reshape(2, 3), 1).tolist(); changes.append(f'body fragment removed: {q.volume():.2f} in3 at {bb}')
        import manifold3d as mf
        setm('body', pcs[0])
    for it in range(4):
        g = G5.overlaps(P); bad = g['overlapping'] + g['too_close']
        if not bad: break
        grown = {}; dd = 0.07 + 0.03 * it          # union-of-shifts dilation can fall short in places: widen and repeat
        for r in bad:
            a, b_ = r['a'], r['b']
            if G5.seam(a, b_):
                k, o = (a, b_) if '_seal_' in a else (b_, a); m = P[k]['man'] - P[o]['man']; why = f'trimmed by {o} (seal contact)'
            else:
                k, o = (b_, a) if a == 'body' or (b_ != 'body' and P[a]['man'].volume() > P[b_]['man'].volume()) else (a, b_)
                if o not in grown: grown[o] = _grow(P[o]['man'], dd)
                m = _drop_small(P[k]['man'] - grown[o], k, changes); why = f'trimmed {dd:.2f} in clear of {o}'
            v0 = P[k]['man'].volume(); setm(k, m); changes.append(f'{k}: {why} ({v0 - m.volume():.4f} in3 removed)')
    att = list(G5.attachment(P))
    fl = [r for gg in att for r in gg.get('floating', [])] + [r for gg in att for r in gg.get('orphans', []) if r['area_in2'] < 1.0]
    for r in sorted(fl, key=lambda r: -r['piece']):
        k = r['part']; pcs = P[k]['man'].decompose(); keep = [q for j, q in enumerate(pcs) if j != r['piece']]
        if keep:
            import manifold3d as mf
            setm(k, mf.Manifold.batch_boolean(keep, mf.OpType.Add)); changes.append(f'{k}: loose piece {r["piece"]} removed ({r["area_in2"]} in2)')
    if P['body'].get('props') is not None:
        P['body']['props'], nm, nt = mirror_props(np.asarray(P['body']['mesh'].vertices), np.asarray(P['body']['mesh'].faces), P['body']['props'])
        changes.append(f'body: right-half paint coordinates set from the mirrored left half ({nm} of {nt} faces matched)')
    for c in changes: log('  clearance: ' + c)
    return changes


def photo_targets(b, fit, spec):
    """Photos are the authority: the measurement gate checks the built model against the photo-fitted size (does the
    rebake keep the fitted body?), and every difference from Edgar's spec is reported, not hidden."""
    import copy
    sh = fit['shape']; x = np.linspace(sh['x_tail'] + 1, sh['x_nose'] - 1, 400)
    H = float(np.max(b.ztop(x, np.zeros_like(x))))
    # width of the actual skin (the fitted widest-line knots alone missed tumblehome bulges and the offset lattice)
    W = float(2 * np.max(b.half_section(np.linspace(sh['x_tail'] + 2, sh['x_nose'] - 2, 41))[..., 0]))
    fitd = {'length': sh['x_nose'] - sh['x_tail'], 'width': W, 'height': H, 'wheelbase': sh['wb'],
            'track_front': sh['tr_f'], 'track_rear': sh['tr_r']}
    sg = copy.deepcopy(spec); sg.update(fitd)
    sg['tyre_front'] = dict(spec['tyre_front'], od=sh['od_f']); sg['tyre_rear'] = dict(spec['tyre_rear'], od=sh['od_r'])
    rows = {k: {'photo_fit_in': round(float(v), 2), 'spec_in': round(float(spec[k]), 2), 'diff_pct': round(100 * (v - spec[k]) / spec[k], 2)} for k, v in fitd.items()}
    rows['tyre_front_od'] = {'photo_fit_in': round(sh['od_f'], 2), 'spec_in': spec['tyre_front']['od'], 'diff_pct': round(100 * (sh['od_f'] - spec['tyre_front']['od']) / spec['tyre_front']['od'], 2)}
    rows['tyre_rear_od'] = {'photo_fit_in': round(sh['od_r'], 2), 'spec_in': spec['tyre_rear']['od'], 'diff_pct': round(100 * (sh['od_r'] - spec['tyre_rear']['od']) / spec['tyre_rear']['od'], 2)}
    return sg, rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('photos'); ap.add_argument('report'); ap.add_argument('cut'); ap.add_argument('fit'); ap.add_argument('out')
    ap.add_argument('--atlas', type=int, default=8192); ap.add_argument('--bake', type=int, default=8192)
    ap.add_argument('--skip-bake', action='store_true'); ap.add_argument('--stage-only', action='store_true')
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); t0 = time.time()
    log = lambda s: print(f'[{time.time() - t0:6.0f}s] {s}', flush=True)
    fit = json.load(open(a.fit))
    man = json.load(open(os.path.join(VW.REPO, 'fixtures/gt40/inputs_manifest.json')))['files']
    views = g7_views(a.photos, a.report, a.cut, fit)
    for v in views: assert man[v['file']]['sha256'] == hashlib.sha256(open(v['path'], 'rb').read()).hexdigest(), v['file']
    log(f'{len(views)} photos, hashes match the manifest; fitted cameras')
    b, ws, spec = g7_body(fit)
    from ..gt40_body import regions5 as R5
    R5.OPENINGS['roof_scoop'] = ('pocket', 3.0, 'open')
    B6.EXHAUST_AXIS = (-1.0, 0.0, 0.0)
    R5.PILLAR_W = 2.7                                       # A-pillar target (G5 2.6): the refitted cowl corner came out 2.48 in
    B5.LOD5['g6']['simplify'] = 0.09                        # game LOD under 100k: coarser flat areas (bake carries detail)
    B6.TAIL_R_WANT = 2.5                                   # lens radius; bezel outer edge = 2.75 in (photo 05)
    spec_g, sdiff = photo_targets(b, fit, spec)
    json.dump({'spec': spec, 'photo_targets': spec_g, 'photo_vs_spec': sdiff, 'fit_shape': fit['shape']},
              open(os.path.join(a.out, 'spec_used.json'), 'w'), indent=1, default=float)
    log('photo fit vs spec: ' + ', '.join(f'{k} {r["photo_fit_in"]} ({r["diff_pct"]:+.1f}%)' for k, r in sdiff.items()))
    hull_cam, _ = shell.build(views); hull_spec, _ = shell.to_spec(hull_cam)
    from ..gt40_body import wheels as WH
    W0 = {k: WH.wheel_solid(sp, 36) for k, sp in ws.items()}
    occ = trimesh.util.concatenate([build.weld(*build.body_mesh(b, 180, 220)[:3])[0]] + [w[0] for w in W0.values()]); occ.vertices = occ.vertices * IN
    # 1) colours + decal layout (G5 method, fitted cameras) and the G7 paint edges
    proj = L1.project(b, views, occ, log=log)
    pal, pal_ev = L3.sample_palette(proj['col'].astype(np.float32), proj['seen'], log=log)
    meas = L1.measure(b, proj)
    if os.environ.get('MF_G8'):     # G8 (#67): G3 clean-paint path; nose and stripe are G3's vector curves, no photo votes
        w = getattr(b, 'stripe_half_width', None); agree = float('nan')
        paint_fit = {'method': 'G3 vector livery (livery3); photo orange votes not used (issue #67)', 'stripe_half_width_in': w}
        json.dump(paint_fit, open(os.path.join(a.out, 'paint_fit.json'), 'w'), indent=1)
    else:
      P, N = P7.surface_points(b); frac, wt, per = P7.votes(b, views, occ, P, N, log=log)
      frac, wt = P7.mirror_average(P, frac, wt)
      zo, xo, agree = P7.fit_nose(P, N, frac, wt, log=log)
      w, prof = P7.stripe_width(P, N, frac, wt)
      meas['nose_fn'] = P7.nose_fn(zo, xo); meas['stripe_half_width_in'] = w; b.stripe_half_width = w
      paint_fit = {'nose_zo_knots_abs_y_in': P7.YK.tolist(), 'nose_zo_in': [round(float(v), 2) for v in zo],
                   'nose_xo_knots_z_in': P7.ZK.tolist(), 'nose_xo_in': [round(float(v), 2) for v in xo], 'nose_vote_agreement': round(agree, 4),
                   'stripe_half_width_in': w, 'stripe_orange_fraction_by_abs_y': [None if np.isnan(q) else round(float(q), 3) for q in prof],
                   'points_seen_per_photo': per}
      json.dump(paint_fit, open(os.path.join(a.out, 'paint_fit.json'), 'w'), indent=1)
    pal_photo = dict(pal); pal['blue'] = R6.G6_BLUE
    log(f'palette {pal}; stripe half-width {w} in; nose agreement {agree:.3f}')
    # 2) geometry
    A = B5.Assembly(b, log=log); A.no_mirrors = True
    P0, rep = B6.build(A, 0, log=log)
    rep['clearance_g7'] = clearance7(P0, log=log)
    Ph, _ = B6.build(A, 'hi', log=log, lettering=R6.lettering_fn(), fixed=rep)
    json.dump(rep, open(os.path.join(a.out, 'placements.json'), 'w'), indent=1, default=float)
    # 3) atlas + bake
    lay = uv4.Layout(b, a.atlas); log(f'even UV layout: {lay.describe()}')
    base, H, M, mask, metric, lay = L4.render(b, meas, pal, out_size=a.atlas, log=log, layout=lay, g5=True)
    nrm = L4.normal_map(H, metric); orm = L4.orm_map(H, M)
    for nm_, im in (('base_g5', base), ('normal_g5', nrm), ('orm_g5', orm)): Image.fromarray(im).save(os.path.join(a.out, f'atlas_{nm_}.png'))
    stage = os.path.join(a.out, 'stage'); os.makedirs(stage, exist_ok=True)
    pickle.dump({'game_body': R6.body_nodes(P0, b, lay, A.ds), 'hi_body': R6.body_nodes(Ph, b, lay, A.ds), 'hi_parts': R6.part_nodes(Ph),
                 'game_parts': R6.part_nodes(P0), 'specs': {k: {kk: (vv.tolist() if hasattr(vv, 'tolist') else vv) for kk, vv in sp.items()} for k, sp in ws.items()}},
                open(os.path.join(stage, 'scene.pkl'), 'wb'))
    pickle.dump({k: {kk: vv for kk, vv in v.items() if kk != 'man'} for k, v in P0.items()}, open(os.path.join(stage, 'game_parts.pkl'), 'wb'))
    pickle.dump({'meas': meas, 'pal': pal, 'pal_photo': pal_photo, 'pal_ev': pal_ev, 'paint_fit': paint_fit, 'info': A.info,
                 'seams': A.seam_paths, 'loops': A.loops}, open(os.path.join(stage, 'meta.pkl'), 'wb'))
    log('stage written for Blender')
    if a.stage_only: return
    if not a.skip_bake:
        subprocess.run([sys.executable, '-m', 'recon.g6.blend6', 'bake', a.out, str(a.bake)], check=True, cwd=VW.REPO)
    bk = lambda n: np.asarray(Image.open(os.path.join(a.out, f'bake_{n}.png')).convert('RGB'))
    base6, nrm6, orm6 = R6.composite(base, nrm, orm, bk('mask'), bk('normal'), bk('ao'))
    for nm_, im in (('base', base6), ('normal', nrm6), ('orm', orm6)): Image.fromarray(im).save(os.path.join(a.out, f'atlas_{nm_}.png'))
    log('baked maps composited into the atlas')
    tb, tn, to = L4.tyre_maps(2048); tyre = tuple(Image.fromarray(x) for x in (tb, tn, to))
    mp = {k: Image.fromarray(v) for k, v in (('base', base6), ('normal', nrm6), ('orm', orm6))}
    g = os.path.join(a.out, 'gt40_candidate_G7_lod0.glb')
    used = X6.export(g, b, P0, mp, tyre, lay, A.ds.V, A.ds.ST)
    log(f'GLB {os.path.getsize(g) / 1e6:.1f} MB, extensions {used}')
    from ..g6 import gates6
    gates6.run(a.out, A, P0, b, base6, lay, meas, pal, spec_g, views, hull_spec, g, mask=mask, log=log, livery=base)
    log('done')


if __name__ == '__main__':
    main()
