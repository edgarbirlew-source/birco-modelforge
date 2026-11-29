"""Pointed, swept-back wingtips for the finished Pteranodon (Edgar 2026-11-29: "The wings should come to a point.
The rounded looks cartoonish").

  python3 wingtips.py finished.glb out.glb [--from=2.0] [--tip=3.5] [--sweep=-0.10]

The words build ended each wing in a round paddle. A real Pteranodon wing narrows along the wing finger to a sharp
tip that sweeps back. Outboard of --from (metres from the centre line, wings along X, head +Z) every point keeps
where it sits across the chord (0 trailing edge, 1 leading edge) and along the span, but the chord narrows to nothing
at the tip, the leading edge curves back to the tip at z = --sweep, and the span stretches out to --tip. Thickness
above/below the membrane is kept and thins toward the tip. Eyes are copied unchanged. Run before the colour pass
(paint_pteranodon.py), which paints from the new shape.
"""
import sys, json, numpy as np, trimesh
sys.path.insert(0, __file__.rsplit('/', 1)[0]); from write import write_glb

A = sys.argv[1:]; IN, OUT = A[0], A[1]
opt = lambda k, d: float(([a.split('=', 1)[1] for a in A if a.startswith('--' + k + '=')] or [d])[0])
X0, XT, ZT = opt('from', 2.0), opt("tip", 3.5), opt('sweep', -0.10)

sc = trimesh.load(IN); body = sc.geometry['body']; eyes = sc.geometry.get('eyes')
V = body.vertices.copy(); x, y, z = V.T; out = V.copy(); rep = {}
for side in (1, -1):
    m = (side * x > X0) & (y > .9)
    ax = side * x[m]; xmax = ax.max(); s = np.clip((ax - X0) / (xmax - X0), 0, 1)
    # chord bounds and mid-height per span slice, smoothed so the new edges are clean curves
    nb = 40; b = np.clip((s * nb).astype(int), 0, nb - 1)
    zlo = np.array([np.percentile(z[m][b == i], 1) if (b == i).sum() > 20 else np.nan for i in range(nb)])
    zhi = np.array([np.percentile(z[m][b == i], 99) if (b == i).sum() > 20 else np.nan for i in range(nb)])
    ymid = np.array([np.median(y[m][b == i]) if (b == i).sum() > 20 else np.nan for i in range(nb)])
    k = np.arange(nb); ok = ~np.isnan(zlo)
    zlo, zhi, ymid = (np.interp(k, k[ok], a[ok]) for a in (zlo, zhi, ymid))
    sm = lambda a: np.convolve(np.pad(a, 3, mode='edge'), np.ones(7) / 7, 'valid')
    zlo, zhi, ymid = sm(zlo), sm(zhi), sm(ymid)
    sc_ = (np.arange(nb) + .5) / nb
    Zlo, Zhi, Ym = (np.interp(s, sc_, a) for a in (zlo, zhi, ymid))
    c = np.clip((z[m] - Zlo) / np.maximum(Zhi - Zlo, 1e-3), 0, 1)
    w0 = Zhi - Zlo
    w = w0 * (1 - s) ** 1.25                                   # chord narrows to a point
    ze = Zhi + (ZT - Zhi) * s ** 1.7                           # leading edge sweeps back to the tip
    zn = ze - (1 - c) * w
    xn = X0 + s * (XT - X0)
    yt = ymid[0] + (ymid[-1] - ymid[0]) * .6                   # tip height: a little below the outer slice
    yn = Ym + (yt - Ym) * s ** 2 + (y[m] - Ym) * np.maximum(1 - s, .3)
    # blend in over the first 15% so the inboard wing is untouched
    t = np.clip(s / .15, 0, 1)[:, None]
    new = np.c_[side * xn, yn, zn]; old = V[m]
    out[m] = old * (1 - t) + new * t
    rep['side_%+d' % side] = dict(points=int(m.sum()), tip_x=round(float(side * xn.max()), 2), old_tip_x=round(float(xmax), 2),
                                 chord_at_from=round(float(w0[s < .05].mean()), 2))
nm = trimesh.Trimesh(out, body.faces, process=False)
parts = [{'name': 'body', 'P': out, 'F': body.faces, 'N': nm.vertex_normals, 'UV': np.c_[body.visual.uv[:, 0], 1 - body.visual.uv[:, 1]],
          'tex': body.visual.material.baseColorTexture, 'rough': .85, 'metal': 0.0}]
if eyes is not None:
    parts.append({'name': 'eyes', 'P': eyes.vertices, 'F': eyes.faces, 'N': eyes.vertex_normals,
                  'UV': np.c_[eyes.visual.uv[:, 0], 1 - eyes.visual.uv[:, 1]], 'tex': eyes.visual.material.baseColorTexture,
                  'rough': .08, 'metal': 0.0})
rep['size_m'] = [round(float(a), 2) for a in np.ptp(np.vstack([out] + ([eyes.vertices] if eyes is not None else [])), 0)]
rep['out_bytes'] = write_glb(OUT, parts)
print(json.dumps(rep))
