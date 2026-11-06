"""GT40 candidate G3: G2's shape with clean paint (no photo pixels), vector decals, one continuous stripe, closed roof
with see-through glass and a faint interior, and small door mirrors.

The photos are used for exactly two things: sampling the paint colours (lighting-normalised) and locating the decals.

usage: python -m recon.gt40_body.run3 PHOTO_DIR REPORT_JSON OUT_DIR
"""
import argparse, json, os, time, hashlib
import numpy as np, trimesh, cv2
from PIL import Image
from . import views as VW, shell, body2, build, build2, wheels as WH, livery as L1, livery3 as L3, export, gates2

# G3 materials: lighter tint so the interior reads faintly through the glass; interior lifted from near-black so the
# windows never read as black holes
G3_MATS = {'glass': ((34, 46, 56), 0.0, 0.03, 0.38, False), 'interior': ((92, 92, 98), 0.0, 0.8, 1.0, False)}


def relight_test(col, seen):
    """The palette must not depend on the light: re-light the projected colours as shade, overcast, dusk and night
    (exposure + colour cast + black level) and sample again. Returns the colour difference to the original palette."""
    base, _ = L3.sample_palette(col, seen, log=lambda s: None)
    cases = {'shade (cool, -45%)': ((0.55, 0.6, 0.72), 0), 'overcast (-25%)': ((0.75, 0.76, 0.8), 4),
             'dusk (warm, -60%)': ((0.48, 0.38, 0.3), 3), 'night (street light, -80%)': ((0.24, 0.2, 0.14), 8),
             'bright sun (+20%, clipped)': ((1.2, 1.18, 1.12), 0)}
    out = {}
    for k, (g, blk) in cases.items():
        c2 = np.clip(col * np.array(g) + blk, 0, 255)
        p, ev = L3.sample_palette(c2, seen, log=lambda s: None)
        out[k] = {n: {'rgb': list(p[n]), 'max_channel_diff': int(np.abs(np.array(p[n]) - np.array(base[n])).max())} for n in ('blue', 'orange')}
    light = [k for k in out if not k.startswith('bright')]
    worst = max(out[k][n]['max_channel_diff'] for k in light for n in ('blue', 'orange'))
    over = max(out[k][n]['max_channel_diff'] for k in out if k.startswith('bright') for n in ('blue', 'orange'))
    return {'base': {n: list(base[n]) for n in ('blue', 'orange')}, 'cases': out, 'worst_channel_diff': int(worst),
            'overexposed_channel_diff': int(over),
            'note': 'synthetic re-lighting of the same photo colours. Shade, overcast, dusk and night must give the same paint '
                    '(gate: <= 6 of 255 per channel). Over-exposure clips the white reference and is reported, not gated: '
                    'clipped pixels have lost their colour, so a clipped photo gets a warning in the palette evidence.'}


def decal_sharpness(b, tex, meas, layout=None):
    """Texel size (in) at every roundel and the Gulf discs, and the measured edge width of the white disc."""
    TH, TW = tex.shape[:2]; rows = []
    for r in meas['roundels'] + [dict(g, kind='gulf') for g in meas['gulf']]:
        c = np.array(r['center_in'])
        # nearest (s, u) to the centre on a coarse grid, then texel size from the surface derivatives
        s = np.linspace(0, 1, 600); u = np.linspace(0, 1, 600); S, U = np.meshgrid(s, u, indexing='ij')
        P = b.eval(S.ravel(), U.ravel()); i = int(np.argmin(np.linalg.norm(P - c, axis=1)))
        s0, u0 = S.ravel()[i], U.ravel()[i]
        p0 = b.eval(np.array([s0]), np.array([u0]))[0]
        if layout is not None:                       # even G4 layout: step one texel in the atlas, back to the surface
            q = layout.pixel(np.array([s0]), np.array([u0]), p0[None])[0]
            S_, U_, _ = layout.texel_su(np.array([q[1], q[1] + 1, q[1]]), np.array([q[0], q[0], q[0] + 1]))
            Q = b.eval(S_, U_); ts, tu = float(np.linalg.norm(Q[1] - Q[0])), float(np.linalg.norm(Q[2] - Q[0]))
            rr, cc = int(q[1]), int(q[0])
        else:
            ds, du = 1.0 / TH, 1.0 / TW
            ps = b.eval(np.array([s0 + ds]), np.array([u0]))[0]; pu = b.eval(np.array([s0]), np.array([u0 + du]))[0]
            ts, tu = float(np.linalg.norm(ps - p0)), float(np.linalg.norm(pu - p0))
            rr, cc = int((1 - s0) * TH), int(u0 * TW)
        # edge width: luminance profile across the disc edge in the atlas, 10 % -> 90 % transition in texels
        win = cv2.cvtColor(tex[max(rr - 400, 0):rr + 400, max(cc - 400, 0):cc + 400], cv2.COLOR_RGB2GRAY).astype(float)
        gy, gx = np.gradient(win); g = np.hypot(gx, gy)
        widths = []
        for line in (win[win.shape[0] // 2], win[:, win.shape[1] // 2]):
            d = np.abs(np.diff(line)); k = np.nonzero(d > 20)[0]
            for j in k[:40]:
                seg = line[max(j - 3, 0):j + 5]; lo, hi = seg.min(), seg.max()
                if hi - lo < 60: continue
                t = (seg - lo) / (hi - lo); widths.append(int(((t > 0.1) & (t < 0.9)).sum()))
        ew = float(np.median(widths)) if widths else None
        rows.append({'decal': r.get('kind'), 'center_in': [round(float(q), 1) for q in c], 'texel_in': [round(ts, 4), round(tu, 4)],
                     'edge_width_texels': ew, 'edge_width_in': round(ew * max(ts, tu), 3) if ew is not None else None,
                     'pass': bool(ew is not None and ew * max(ts, tu) <= 0.1)})
    return {'gate': 'decals sharp at close zoom (vector-drawn; edge <= 0.1 in)', 'pass': all(r['pass'] for r in rows), 'rows': rows,
            'note': 'every decal is drawn from its outline per texel with 2x2 antialiasing; no photo pixels, no blur'}


def mirrors_gate(P):
    m = P.get('mirror'); ok = m is not None
    out = {'gate': 'mirrors: small, door-mounted next to the windshield base', 'pass': False}
    if not ok: return out
    V = m['vertices']; lo, hi = V.min(0), V.max(0)
    out.update({'bbox_in': {'x': [round(float(lo[0]), 1), round(float(hi[0]), 1)], 'abs_y': [round(float(np.abs(V[:, 1]).min()), 1), round(float(np.abs(V[:, 1]).max()), 1)],
                            'z': [round(float(lo[2]), 1), round(float(hi[2]), 1)]},
                'height_above_door_in': round(float(hi[2] - 29.0), 1)})
    out['pass'] = bool(20 < lo[0] and hi[0] < 28 and hi[2] < 36 and hi[2] - lo[2] < 8)
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('photos'); ap.add_argument('report'); ap.add_argument('out')
    ap.add_argument('--atlas', type=int, default=8192)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); t0 = time.time()
    log = lambda s: print(f'[{time.time() - t0:6.0f}s] {s}', flush=True)
    man = json.load(open(os.path.join(VW.REPO, 'fixtures/gt40/inputs_manifest.json')))['files']
    views = VW.load(a.photos, a.report)
    for v in views:
        assert man[v['file']]['sha256'] == hashlib.sha256(open(v['path'], 'rb').read()).hexdigest(), v['file']
    log(f'{len(views)} photos, hashes match the manifest')
    hull_cam, _ = shell.build(views); hull_spec, sc = shell.to_spec(hull_cam)          # CHECK ONLY
    b = body2.Body2(); b.g3 = True
    # 1) photos -> colours and decal positions (projection on the bare surface + wheels as occluders)
    W0 = {k: WH.wheel_solid(sp, 36) for k, sp in WH.specs().items()}
    occ = trimesh.util.concatenate([build.weld(*build.body_mesh(b, 180, 220)[:3])[0]] + [w[0] for w in W0.values()])
    occ.vertices = occ.vertices * VW.IN
    proj = L1.project(b, views, occ, log=log)
    col, seen = proj['col'].astype(np.float32), proj['seen']
    pal, pal_ev = L3.sample_palette(col, seen, log=log)
    cls, _ = L1.classify(proj['col'], proj['seen'])
    meas = L1.measure(b, proj)
    w, w_ev = L3.stripe_half_width(proj, cls, zones=[(33, 44), (-10, 5), (-72, -45)], frac_level=0.75)   # G3 settings
    meas['stripe_half_width_in'] = w; b.stripe_half_width = w
    log(f'palette {pal}; stripe half-width {w} in; {len(meas["roundels"])} roundels')
    rl = relight_test(col, seen); log(f'relight test worst channel diff {rl["worst_channel_diff"]}')
    # 2) geometry (regions depend on the stripe width)
    lods = {}
    for lod in (0, 1, 2):
        lods[lod] = build2.assemble(b, lod, log=lambda s: None)
        log(f'LOD{lod}: {build2.tri_count(lods[lod][0], lods[lod][4], lods[lod][5])}')
    full, fid, st, P, inner, W = lods[0]
    wheel_meshes = [w_[0] for w_ in W.values()]
    # 3) clean vector paint
    tex, tmask = L3.render(b, meas, pal, out_size=(a.atlas, a.atlas // 2), log=log)
    Image.fromarray(tex).save(os.path.join(a.out, 'livery_atlas_G3.png'), optimize=False)
    ev = L3.evenness(tex, pal, tmask); sc_ = L3.stripe_continuity(b, tex, pal, tmask, meas)
    log(f'evenness {ev}; stripe {sc_["non_stripe_painted_samples"]} off-stripe samples')
    # 4) export (8k atlas for LOD0, 4k / 2k for the lower LODs), tyre lettering at 2048
    for k_, v_ in G3_MATS.items(): export.MATS2[k_] = v_
    ttex = WH.tyre_texture(2048)
    lt = Image.fromarray(tex)
    for lod, (f_, fi_, st_, P_, in_, W_) in lods.items():
        sz = {0: a.atlas, 1: a.atlas // 2, 2: a.atlas // 4}[lod]
        img = lt if sz == a.atlas else lt.resize((sz, sz // 2), Image.LANCZOS)
        g = os.path.join(a.out, f'gt40_candidate_G3_lod{lod}.glb'); export.scene2(b, P_, in_, W_, img, ttex).export(g)
        log(f'GLB LOD{lod} {os.path.getsize(g) / 1e6:.1f} MB')
    # 5) gates
    E = {'gate': 'no baked lighting: each paint colour is one solid value across the body', 'rows': ev,
         'pass': all(r['max_dev_rgb'] is not None and r['max_dev_rgb'] <= 2 for r in ev.values()) and rl['worst_channel_diff'] <= 6,
         'relight_test': rl, 'photo_pixels_in_texture': 0}
    S = {'gate': 'stripe continuous nose -> roof -> tail (no breaks on painted surface)', 'pass': sc_['non_stripe_painted_samples'] == 0, **sc_,
         'note': 'the windshield and rear window are glass, so the centre line crosses them; the rear window is split into two panes so the stripe runs over the roof panel between them'}
    G = [gates2.holes(full, wheel_meshes, inner), gates2.floating(full, P, wheel_meshes, inner),
         gates2.overlaps(b, full, fid, P, wheel_meshes, inner), gates2.symmetry(full, wheel_meshes, inner),
         gates2.G1.measurements(full, P, wheel_meshes), gates2.silhouettes(full, wheel_meshes, inner, views, hull_spec),
         gates2.views_vs_shell(full, wheel_meshes, hull_spec),
         gates2.budget({k: build2.tri_count(v[0], v[4], v[5]) for k, v in lods.items()}),
         E, decal_sharpness(b, tex, meas), S, mirrors_gate(P)]
    rep = {'candidate': 'GT40 G3', 'built': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'all_gates_pass': all(g['pass'] for g in G),
           'gates': G, 'palette': {k: list(v) for k, v in pal.items()}, 'palette_evidence': pal_ev, 'stripe_width': w_ev,
           'livery_layout': {k: v for k, v in meas.items() if k in ('roundels', 'gulf', 'stripe_half_width_in', 'nose_front_boundary', 'nose_flank_boundary')},
           'materials': {k: {'srgb': list(v[0]), 'alpha': v[3]} for k, v in G3_MATS.items()},
           'parts': {k: {'faces': int(len(p['faces']))} for k, p in P.items()}}
    json.dump(rep, open(os.path.join(a.out, 'gates_G3.json'), 'w'), indent=1, default=float)
    for g in G: log(f"{'PASS' if g['pass'] else 'FAIL'}  {g['gate']}")
    jobs = [{'name': 'cam_' + v['file'][13:-4], 'size': list(v['size']), 'K': v['K'].tolist(), 'R': v['R'].tolist(), 't': np.asarray(v['t']).ravel().tolist(), 'scale': 0.5} for v in VW.primary(views)]
    jobs += [{'name': f'orbit_{az}', 'size': [1280, 720], 'orbit': [az, el, 8.0], 'lens': 45} for az, el in ((90, 3), (35, 16), (145, 16), (0, 5), (180, 7), (-35, 16), (-90, 3), (-145, 30))]
    jobs += [{'name': 'orbit_top', 'size': [1280, 720], 'orbit': [90, 89.5, 9.0], 'lens': 45},
             {'name': 'close_nose', 'size': [1600, 1000], 'orbit': [28, 18, 3.2], 'lens': 50, 'target': [1.55, 0.0, 0.55]},
             {'name': 'close_roof', 'size': [1600, 1000], 'orbit': [55, 38, 2.9], 'lens': 50, 'target': [0.05, 0.0, 0.92]},
             {'name': 'close_door_roundel', 'size': [1600, 1000], 'orbit': [68, 10, 2.2], 'lens': 50, 'target': [0.0, 0.8, 0.55]},
             {'name': 'close_mirror', 'size': [1600, 1000], 'orbit': [40, 20, 1.6], 'lens': 50, 'target': [0.6, 0.72, 0.8]}]
    json.dump(jobs, open(os.path.join(a.out, 'render_jobs.json'), 'w'))
    log('done')


if __name__ == '__main__':
    main()
