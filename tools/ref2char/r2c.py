"""reference-to-character: silhouette-fit parts + camera projection bake. World cm: x = character's left, y up, z forward."""
import numpy as np, cv2, json, sys, os
sys.path.insert(0, '/home/user/workspace/mfc/tools/modelsheet')
from msheet import load_views
HC = 125.0

def load(folder):
    V = load_views(folder)
    def mid(v, f):
        r = v.runs(f); return (r[0][0] + r[-1][1]) / 2 * v.H + v.cx
    V['front'].cx = mid(V['front'], .30); V['back'].cx = mid(V['back'], .30); V['side'].cx = mid(V['side'], .43)
    V['threequarter'].cx = (V['threequarter'].x0 + V['threequarter'].x1) / 2
    return V

class Env:
    """silhouette measurements in cm for a view set"""
    def __init__(s, V): s.V = V; s.fr, s.sd, s.bk = V['front'], V['side'], V['back']
    def runs_x(s, y, v='front'):
        v = s.V[v]; return [(a * HC, b * HC) for a, b in v.runs(y / HC, 0.004)]
    def zext(s, y):  # side view: (z_back, z_front)
        r = s.sd.runs(y / HC, 0.0004)
        if not r: return (0.0, 0.0)
        return (-r[-1][1] * HC, -r[0][0] * HC)
    def hw(s, y):    # front half width of the whole silhouette (about the body centre line)
        r = s.fr.runs(y / HC, 0.0004)
        if not r: return 0.0
        return max(-r[0][0], r[-1][1]) * HC

def smooth_env(ys, vals, up=1.0, sm=1.0):
    """upper envelope: max filter over +-up cm, then moving average over +-sm cm (on a 0.25 cm grid)"""
    g = np.arange(ys[0], ys[-1] + 1e-6, 0.25); v = np.interp(g, ys, vals)
    ku = int(up / 0.25); ks = int(sm / 0.25)
    pad = np.pad(v, ku, mode='edge'); m = np.array([pad[i:i + 2 * ku + 1].max() for i in range(len(v))])
    pad = np.pad(m, ks, mode='edge'); a = np.convolve(pad, np.ones(2 * ks + 1) / (2 * ks + 1), mode='valid')
    return lambda y: np.interp(y, g, a)

def lerp_tab(tab):
    xs = [t[0] for t in tab]; cols = list(zip(*[t[1:] for t in tab]))
    return lambda y: tuple(float(np.interp(y, xs, c)) for c in cols)

class Part:
    def __init__(s, name, rings, N, e=2.0, bone=None):
        s.name = name; s.rings = rings; s.N = N; s.e = e; s.bone = bone; s.P = None
    # rings: list of dict(y,cx,cz,a,b) ; horizontal elliptical rings (u = x, v = z)
    def grid(s, nose=None, phase=0.0):
        N = s.N; R = len(s.rings); P = np.zeros((R, N + 1, 3))
        t = np.linspace(0, 2 * np.pi, N + 1) + phase
        ex = 2.0 / s.e
        ct = np.sign(np.cos(t)) * np.abs(np.cos(t)) ** ex; st = np.sign(np.sin(t)) * np.abs(np.sin(t)) ** ex
        for i, r in enumerate(s.rings):
            rot = r.get('rot', 0.0); cr, sr = np.cos(rot), np.sin(rot)
            x = r['cx'] + r['a'] * ct * cr + r['b'] * st * sr; z = r['cz'] - r['a'] * ct * sr + r['b'] * st * cr
            if nose is not None:
                amp, sg = nose(r['y'])
                if amp > 0: z = z + amp * np.exp(-((x - r['cx']) / sg) ** 2) * np.clip(st, 0, 1) ** 1.5
            P[i, :, 0] = x; P[i, :, 1] = r['y']; P[i, :, 2] = z
        s.P = P; return P
    def normals(s):
        P = s.P; R, N1, _ = P.shape; N = N1 - 1
        dk = np.zeros_like(P); di = np.zeros_like(P)
        Pk = P[:, :-1]; dk[:, :-1] = np.roll(Pk, -1, 1) - np.roll(Pk, 1, 1); dk[:, -1] = dk[:, 0]
        di[1:-1] = P[2:] - P[:-2]; di[0] = P[1] - P[0]; di[-1] = P[-1] - P[-2]
        n = np.cross(dk, di)
        ln = np.linalg.norm(n, axis=2, keepdims=True)
        # outward: compare with direction from ring centre
        c = P[:, :-1].mean(axis=1, keepdims=True); out = P - c; out[..., 1] = 0
        sgn = np.sign((n * out).sum(axis=2, keepdims=True)); sgn[sgn == 0] = 1
        n = n * sgn / np.maximum(ln, 1e-9)
        bad = ln[..., 0] < 1e-6
        if bad.any():   # poles: take up/down
            for i in range(R):
                if bad[i].all(): n[i] = np.array([0, 1 if i > R / 2 else -1, 0.0])
        s.Nrm = n; return n
    def tris(s):
        R, N1, _ = s.P.shape; N = N1 - 1; T = []
        for i in range(R - 1):
            for k in range(N):
                a, b, c, d = i * N1 + k, i * N1 + k + 1, (i + 1) * N1 + k + 1, (i + 1) * N1 + k
                T += [(a, b, c), (a, c, d)]
        return np.array(T)

# ---------------- cameras -----------------
class Cam:
    def __init__(s, name, view, az_deg, mirror=False):
        s.name = name; s.az = np.radians(az_deg); s.mirror = mirror
        s.rgb = view.rgb; s.mask = view.mask; s.H = view.H; s.top = view.top; s.sole = view.sole; s.cx = view.cx
        s.sc = view.H / HC
        if mirror:
            W = s.rgb.shape[1]; s.rgb = s.rgb[:, ::-1].copy(); s.mask = s.mask[:, ::-1].copy(); s.cx = W - 1 - view.cx
        s.r = np.array([np.cos(s.az), 0, -np.sin(s.az)]); s.d = np.array([np.sin(s.az), 0, np.cos(s.az)])
    def project(s, P):
        u = s.cx + s.sc * (P @ s.r); v = s.sole - s.sc * P[..., 1]; return u, v
    def depth(s, P): return P @ s.d

def zbuffer(cam, P3, T, shape):
    """closest-surface depth map. P3 (n,3) verts, T (m,3) tris"""
    h, w = shape; Z = np.full((h, w), -1e9, np.float32)
    u, v = cam.project(P3); dd = cam.depth(P3)
    for a, b, c in T:
        xs = u[[a, b, c]]; ys = v[[a, b, c]]
        x0, x1 = int(np.floor(xs.min())), int(np.ceil(xs.max())); y0, y1 = int(np.floor(ys.min())), int(np.ceil(ys.max()))
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, w - 1), min(y1, h - 1)
        if x1 < x0 or y1 < y0: continue
        den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(den) < 1e-9: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.0, np.arange(y0, y1 + 1) + 0.0)
        l0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / den
        l1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / den
        l2 = 1 - l0 - l1; m = (l0 >= -1e-3) & (l1 >= -1e-3) & (l2 >= -1e-3)
        if not m.any(): continue
        z = l0 * dd[a] + l1 * dd[b] + l2 * dd[c]
        sub = Z[y0:y1 + 1, x0:x1 + 1]; upd = m & (z > sub); sub[upd] = z[upd]
    return Z

def raster_ids(cam, P3, T, shape):
    """z-buffer with triangle ids: returns (Z, ID) arrays"""
    h, w = shape; Z = np.full((h, w), -1e9, np.float32); ID = np.full((h, w), -1, np.int32)
    u, v = cam.project(P3); dd = cam.depth(P3)
    for ti, (a, b, c) in enumerate(T):
        xs = u[[a, b, c]]; ys = v[[a, b, c]]
        x0, x1 = max(int(np.floor(xs.min())), 0), min(int(np.ceil(xs.max())), w - 1); y0, y1 = max(int(np.floor(ys.min())), 0), min(int(np.ceil(ys.max())), h - 1)
        if x1 < x0 or y1 < y0: continue
        den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(den) < 1e-9: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.0, np.arange(y0, y1 + 1) + 0.0)
        l0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / den
        l1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / den
        l2 = 1 - l0 - l1; m = (l0 >= -1e-3) & (l1 >= -1e-3) & (l2 >= -1e-3)
        if not m.any(): continue
        z = l0 * dd[a] + l1 * dd[b] + l2 * dd[c]; sub = Z[y0:y1 + 1, x0:x1 + 1]; sid = ID[y0:y1 + 1, x0:x1 + 1]; upd = m & (z > sub); sub[upd] = z[upd]; sid[upd] = ti
    return Z, ID

def render_textured(cam, P3, UV, T, atlas, shape):
    """orthographic textured render of the mesh in a sheet camera (no lighting). returns bgr image, coverage mask"""
    Z, ID = raster_ids(cam, P3, T, shape); h, w = shape; out = np.full((h, w, 3), 255, np.uint8); m = ID >= 0
    ys, xs = np.nonzero(m); ids = ID[ys, xs]; tri = T[ids]
    u, v = cam.project(P3); a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    x0, x1, x2 = u[a], u[b], u[c]; y0, y1, y2 = v[a], v[b], v[c]
    den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2); den = np.where(np.abs(den) < 1e-9, 1e-9, den)
    l0 = ((y1 - y2) * (xs - x2) + (x2 - x1) * (ys - y2)) / den; l1 = ((y2 - y0) * (xs - x2) + (x0 - x2) * (ys - y2)) / den; l2 = 1 - l0 - l1
    uv = UV[a] * l0[:, None] + UV[b] * l1[:, None] + UV[c] * l2[:, None]
    AH, AW = atlas.shape[:2]; mx = (uv[:, 0] * AW - 0.5).astype(np.float32).reshape(-1, 1); my = (uv[:, 1] * AH - 0.5).astype(np.float32).reshape(-1, 1)
    n = len(mx); pad = (-n) % 512; mx = np.pad(mx.ravel(), (0, pad)).reshape(-1, 512); my = np.pad(my.ravel(), (0, pad)).reshape(-1, 512)
    col = cv2.remap(atlas, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).reshape(-1, 3)[:n]
    out[ys, xs] = col; return out, m
