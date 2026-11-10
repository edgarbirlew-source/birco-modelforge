"""G9 gates (issue #76). Everything is measured on the exported GLB, so Tom can repeat it on the committed file.

  contour      per photo (fitted AND hold-out): in-frame overlap of the model's silhouette (body + wheels) with the
               photo's body cut-out (door mirrors / aerials stripped, recon.g9.masks) >= 0.95. Overlay per photo in
               evidence/gt40_g9/overlays/ (red = model only, green = photo only).
  regions      the model's silhouette rim points in five regions, defined on the model from the spec wheel positions
               and the body's own extent (generic): nose (front 6 % of length), front fender peaks (over the front
               wheels, upper half, outer quarter of the width), rear haunches (same over the rear wheels), cabin roof
               (top 10 % of height), A-pillars (from the roof's front edge forward 12 % of length, 62-95 % of height).
               Distance from each rim point to the photo outline, converted to inches at that point's depth; p90 over
               all photos <= 1.0 in per region.
  dimensions   body-only (no wheels) L / W / H within 1 % of spec; wheelbase and tracks from the wheel centres in the
               GLB within 0.5 in.
  smoothness   recon.g9.surface.roughness of the body vs the same measure of the G6 body (G6 GLB), must be <= G6 x 1.0.
  paint        recon.g8.paint8 clean-paint checks against the G3 atlas (4) + no occlusion/shade map on the body (1).
  lod          LOD0 triangles < 100,000.
"""
import os, json
import numpy as np, cv2
from scipy.ndimage import distance_transform_edt
from . import geom as G, export as X, surface as SF, cameras as CM

MIN_OVERLAP = 0.95; REGION_P90 = 1.0
# step 12: also report tessellation-independent region distances (stable_regions); G9_REGION_REF = json {"params": [...]}
# from region_params() of the accepted body, so every candidate is cut into regions the same way
STABLE = os.environ.get('G9_REGION_STABLE', '1') == '1'; REGION_REF = os.environ.get('G9_REGION_REF')


def region_params(V):
    """the body extents the regions are cut from: L0, L1, H, half-width, roof front edge x."""
    H = V[:, 2].max()
    return [float(V[:, 0].min()), float(V[:, 0].max()), float(H), float(np.abs(V[:, 1]).max()), float(V[V[:, 2] > 0.9 * H, 0].max())]


def regions(V, spec, prm=None):
    L0, L1, H, Wd, xr = prm if prm is not None else region_params(V); Lg = L1 - L0
    wc = G.wheel_centres(spec); rf = spec['tyre_f']['diameter'] / 2; rr = spec['tyre_r']['diameter'] / 2
    reg = {}
    reg['nose'] = V[:, 0] > L1 - 0.06 * Lg
    reg['front_fender_peaks'] = (np.abs(V[:, 0] - wc[0, 0]) < 1.1 * rf) & (V[:, 2] > 0.5 * H) & (np.abs(V[:, 1]) > 0.5 * Wd)
    reg['rear_haunches'] = (np.abs(V[:, 0] - wc[2, 0]) < 1.1 * rr) & (V[:, 2] > 0.5 * H) & (np.abs(V[:, 1]) > 0.5 * Wd)
    reg['cabin_roof'] = V[:, 2] > 0.9 * H
    reg['a_pillars'] = (V[:, 0] > xr) & (V[:, 0] < xr + 0.12 * Lg) & (V[:, 2] > 0.62 * H) & (V[:, 2] < 0.95 * H)
    return reg


def stable_regions(cam, size, m, V, F, body_V, body_F, spec, prm):
    """Region distances that do not depend on how the body is tessellated (step 12, issue #76).
    Every pixel of the model's rendered outer outline is measured (not the decimated rim vertices); each pixel takes the
    region of the body face drawn there, and the regions are cut with FIXED extents `prm` (a reference body, see
    G9_REGION_REF) instead of the extents of the mesh under test."""
    uv, z = G.project(cam, V, size); ids = G.raster_mesh(uv, z, F, size, ids=True)
    cs, _ = cv2.findContours((ids >= 0).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    per = {k: None for k in ('nose', 'front_fender_peaks', 'rear_haunches', 'cabin_roof', 'a_pillars')}
    if not cs: return per
    p = np.concatenate([c[:, 0] for c in cs]); w, h = size
    p = p[(p[:, 0] > 3) & (p[:, 1] > 3) & (p[:, 0] < w - 4) & (p[:, 1] < h - 4)]
    fid = ids[p[:, 1], p[:, 0]]; b = (fid >= 0) & (fid < len(body_F)); p = p[b]; fid = fid[b]
    C = body_V[body_F].mean(1); reg = regions(C, spec, prm)
    edge = m.astype(np.uint8) - cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8))
    dt = distance_transform_edt(edge == 0)
    _, zz = G.project(cam, C[fid], size); d = dt[p[:, 1], p[:, 0]] * zz / float(np.exp(cam[6]))
    for k, r in reg.items():
        s = r[fid]
        per[k] = round(float(np.percentile(d[s], 90)), 2) if s.sum() >= 5 else None
    return per


def contour_gate(parts, views, spec, out_dir, label=''):
    body_V, body_F = parts['body_paint']
    allV = [body_V]; allF = [body_F]; off = len(body_V)
    for k, (V, F) in parts.items():
        if k == 'body_paint': continue
        allV.append(V); allF.append(F + off); off += len(V)
    V = np.concatenate(allV); F = np.concatenate(allF)
    reg = regions(body_V, spec); Nb = CM.vertex_normals(body_V, body_F)
    prm_ref = json.load(open(REGION_REF))['params'] if REGION_REF else region_params(body_V)
    rows = []; region_d = {k: [] for k in reg}
    os.makedirs(os.path.join(out_dir, 'overlays'), exist_ok=True)
    for v in views:
        cam = np.asarray(v['cam']); size = v['size']; m = v['mask']
        uv, z = G.project(cam, V, size); sil = G.raster_mask_fast(uv, z, F, size).astype(bool)
        iou = G.iou_in_frame(sil, m)
        # region distances: body rim vertices -> photo outline
        idx, _ = CM.rim_vertices(cam, V, F, CM.vertex_normals(V, F), size)
        idx = idx[idx < len(body_V)]
        edge = m.astype(np.uint8) - cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8))
        dt = distance_transform_edt(edge == 0)
        p, zz = G.project(cam, body_V[idx], size); q = np.round(p).astype(int); w, h = size
        ok = (q[:, 0] > 3) & (q[:, 1] > 3) & (q[:, 0] < w - 4) & (q[:, 1] < h - 4)
        f = float(np.exp(cam[6])); per = {}
        for k, r in reg.items():
            s = ok & r[idx]
            d_in = dt[q[s, 1], q[s, 0]] * zz[s] / f
            region_d[k].extend(d_in.tolist())
            per[k] = round(float(np.percentile(d_in, 90)), 2) if len(d_in) >= 5 else None
        row = dict(photo=v['name'], role=v['role'], overlap=round(iou, 4), pass_overlap=bool(iou >= MIN_OVERLAP), region_p90_in=per)
        if STABLE:
            row['region_p90_in_stable'] = stable_regions(cam, size, m, V, F, body_V, body_F, spec, prm_ref)
        rows.append(row)
        img = v['img'].copy().astype(np.float32) * 0.55
        img[sil & ~m] = img[sil & ~m] * 0.3 + np.array([0, 0, 255]) * 0.7
        img[~sil & m] = img[~sil & m] * 0.3 + np.array([0, 255, 0]) * 0.7
        img = img.astype(np.uint8)
        cs, _ = cv2.findContours(sil.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(img, cs, -1, (0, 255, 255), 2)
        txt = f"{v['name']} ({v['role']}) overlap {iou:.3f} {'PASS' if iou >= MIN_OVERLAP else 'FAIL'}"
        s = 1280 / max(w, h); small = cv2.resize(img, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
        cv2.rectangle(small, (0, 0), (small.shape[1], 34), (0, 0, 0), -1)
        cv2.putText(small, txt, (8, 24), 0, 0.7, (255, 255, 255), 2)
        cv2.imwrite(os.path.join(out_dir, 'overlays', f"{v['name']}{label}.jpg"), small, [cv2.IMWRITE_JPEG_QUALITY, 85])
    reg_rows = {k: dict(p90_in=round(float(np.percentile(d, 90)), 3) if len(d) else None, n=len(d),
                        pass_=bool(len(d) and np.percentile(d, 90) <= REGION_P90)) for k, d in region_d.items()}
    return rows, reg_rows


def dimensions(parts, spec):
    V = parts['body_paint'][0]
    L = V[:, 0].max() - V[:, 0].min(); W = V[:, 1].max() - V[:, 1].min(); H = V[:, 2].max() - V[:, 2].min() + 0.0
    H = V[:, 2].max()                                  # height above the ground plane (tyres stand on z = 0)
    cen = {}
    for k in ('FL', 'FR', 'RL', 'RR'):
        Vt = parts['tyre_' + k][0]; cen[k] = (Vt.min(0) + Vt.max(0)) / 2
    wb = (cen['FL'][0] + cen['FR'][0]) / 2 - (cen['RL'][0] + cen['RR'][0]) / 2
    tf = cen['FL'][1] - cen['FR'][1]; tr = cen['RL'][1] - cen['RR'][1]
    rows = []
    for k, val, tol_pct in (('length', L, 1), ('width', W, 1), ('height', H, 1), ('wheelbase', wb, 1)):
        rows.append(dict(item=k, model_in=round(float(val), 2), spec_in=spec[k], diff_pct=round(100 * (val - spec[k]) / spec[k], 2),
                         pass_=bool(abs(val - spec[k]) <= spec[k] * tol_pct / 100)))
    for k, val in (('track_f', tf), ('track_r', tr)):
        rows.append(dict(item=k, model_in=round(float(val), 2), spec_in=spec[k], diff_in=round(float(val - spec[k]), 2),
                         pass_=bool(abs(val - spec[k]) <= 0.5)))
    return rows


def smoothness(parts, g6_json, exclude=None):
    """exclude: the solids cut from the body for real parts (openings, lamp pockets); their footprints are left out of
    the gate and the whole-body figure is reported beside it"""
    V, F = parts['body_paint']; r = SF.roughness(V, F, exclude=exclude); g6 = json.load(open(g6_json))
    extra = dict(whole_body_incl_openings=SF.roughness(V, F)) if exclude is not None else {}
    return dict(g9=r, g6=g6, **extra, limit_in=g6['p95_in'], pass_=bool(r['p95_in'] <= g6['p95_in']), margin_pct=round(100 * (1 - r['p95_in'] / g6['p95_in']), 1))


def lod(parts):
    n = int(sum(len(F) for V, F in parts.values()))
    return dict(triangles=n, limit=100000, pass_=bool(n < 100000))


def summary(g):
    """one row per gate (the shape tools/status_page.py reads)."""
    c = g['contour']; n_ok = sum(r['pass_overlap'] for r in c); mn = min(r['overlap'] for r in c)
    fit = [r for r in c if r['role'] == 'fitted']; ho = [r for r in c if r['role'] == 'holdout']
    rows = [dict(gate=f"Outline overlap >= 0.95, fitted photos ({sum(r['pass_overlap'] for r in fit)}/{len(fit)}, min {min(r['overlap'] for r in fit)})",
                 **{'pass': all(r['pass_overlap'] for r in fit)}),
            dict(gate=f"Outline overlap >= 0.95, hold-out photos ({sum(r['pass_overlap'] for r in ho)}/{len(ho)}, min {min(r['overlap'] for r in ho)})",
                 **{'pass': all(r['pass_overlap'] for r in ho)})]
    # every region on EVERY photo (Edgar, G14 rule 4): the worst photo decides, not the pooled value
    for k, r in g['regions'].items():
        per = [(x['region_p90_in'][k], x['photo']) for x in c if x.get('region_p90_in', {}).get(k) is not None]
        worst = max(per) if per else (r['p90_in'], 'pooled')
        n_ok = sum(p <= 1.0 for p, _ in per)
        rows.append(dict(gate=f"Region p90 <= 1.0 in on every photo: {k.replace('_', ' ')} ({n_ok}/{len(per)} photos, worst {worst[0]} in on "
                              f"{worst[1].replace('GT40REAL_', '')}; all photos pooled {r['p90_in']} in)", **{'pass': bool(per) and n_ok == len(per)}))
    if c and 'region_p90_in_stable' in c[0]:
        for k in g['regions']:
            per = [(x['region_p90_in_stable'][k], x['photo']) for x in c if x['region_p90_in_stable'].get(k) is not None]
            if not per: continue
            worst = max(per); n_ok = sum(p <= 1.0 for p, _ in per)
            rows.append(dict(gate=f"Region (stable measure) p90 <= 1.0 in on every photo: {k.replace('_', ' ')} ({n_ok}/{len(per)} photos, worst {worst[0]} in on "
                                  f"{worst[1].replace('GT40REAL_', '')})", **{'pass': n_ok == len(per)}))
    for d in g['dimensions']:
        rows.append(dict(gate=f"{d['item']} {d['model_in']} in vs spec {d['spec_in']}", **{'pass': bool(d['pass_'])}))
    sm = g['smoothness']
    rows.append(dict(gate=f"Smoothness p95 {sm['g9']['p95_in']} in <= G6 {sm['limit_in']} in (margin {sm['margin_pct']} %)", **{'pass': bool(sm['pass_'])}))
    for x in g['paint']['gates']:
        rows.append(dict(gate=f"Clean paint: {x['gate']} ({x['value']})", **{'pass': bool(x['pass'])}))
    rows.append(dict(gate=f"LOD0 triangles {g['lod']['triangles']} < 100,000", **{'pass': bool(g['lod']['pass_'])}))
    for k, s in g.get('addons', {}).get('summary', {}).items():
        rows.append(dict(gate=f"Add-on {k}{' (thin)' if s.get('thin') else ''}: overlap >= {s.get('need', 0.9)} and position p90 <= 1.0 in where visible ({s['pass_']}/{s['photos']} photos, "
                              f"min overlap {s['overlap_min']}, max p90 {s['p90_max']} in)", **{'pass': bool(s['all_pass'])}))
    return rows
