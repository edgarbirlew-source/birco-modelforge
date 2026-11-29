# Cohen v7: procedural outer ears as their OWN geometry (Edgar 18:21Z "ears: isolated geometry with real cartilage depth").
# The scan ear was a low smeared bump. Each ear is now a closed thin shell (front relief + back), built in an ear frame on
# the side of the head: helix rim rolling over, scapha groove, Y-shaped antihelix, deep concha bowl, crus of the helix,
# tragus and antitragus, a soft lobe. It stands out from the head by ANGLE degrees and is hinged at its front root (tragus).
# It is static relative to the head (rides head turns, never any expression or jaw shape).
import numpy as np, os
RELIEF_K = float(os.environ.get('EAR_RELIEF_K', '1.1'))

def _g(x, c, s): return np.exp(-((x - c) / s) ** 2)

def ear_shell(L=0.054, W=0.030, angle=24.0, nr=34, nt=144):
    """returns (P, F, ao, rim) in ear-local metres: x = posterior from the root, y = up, z = out from the head plane.
    P rows: front grid nr*nt, back grid nr*nt (rim ring shared by stitching)."""
    th = np.linspace(0, 2 * np.pi, nt, endpoint=False)   # 0 = posterior, pi/2 = up, pi = anterior (root), 3pi/2 = down (lobe)
    r = np.linspace(0.04, 1.0, nr) ** 0.8
    R, T = np.meshgrid(r, th, indexing='ij')
    # outline: blade centre (cx, cy) from the root; wider at the top, narrowing to the lobe
    cx, cy = W * 0.52, L * 0.06
    ax = W * 0.50 * (1 - 0.30 * np.clip(-np.sin(T), 0, 1) ** 1.5 + 0.06 * np.clip(np.sin(T) * np.cos(T), 0, 1))   # half-width: narrow lobe, broad upper back
    ay = L * 0.50 * np.where(np.sin(T) > 0, 0.92, 1.08)                 # half-height (lobe hangs lower)
    sup = 2.4                                                           # superellipse: fuller than an ellipse
    ct, st = np.cos(T), np.sin(T)
    rad = 1.0 / (np.abs(ct) ** sup + np.abs(st) ** sup) ** (1 / sup)
    X = cx + R * rad * ct * ax; Y = cy + R * rad * st * ay
    Xm = X * 1000; Ym = Y * 1000                                         # mm, for the feature layout
    ang = np.degrees(T) % 360
    # helix: rolled rim from the anterior top (crus, ~110deg) round the back down to the lobe (~290deg)
    _ad = np.abs((ang - 195 + 180) % 360 - 180)                       # angular distance from the front-lower gap (root, tragus, lobe front)
    hel_span = np.clip((_ad - 70) / 25, 0, 1)
    hel = 2.6 * _g(R, 0.90, 0.075) * hel_span
    scapha = -1.7 * _g(R, 0.74, 0.065) * hel_span * (1 - np.clip((ang - 300) / 30, 0, 1) * 0) * np.clip(np.sin(T) + 0.8, 0, 1)
    # antihelix: ridge inside the scapha on the posterior side, forking upward (superior + inferior crura)
    anti = 1.9 * _g(R, 0.56, 0.075) * np.clip(np.cos(T) + 0.35, 0, 1) * (1 - np.clip(-np.sin(T) - 0.55, 0, 1) * 2).clip(0, 1)
    fork = 1.2 * np.exp(-(((Xm - W * 1000 * 0.45) / 4.0) ** 2 + ((Ym - (cy * 1000 + 13)) / 6.0) ** 2))
    fossa = -1.3 * np.exp(-(((Xm - W * 1000 * 0.38) / 3.5) ** 2 + ((Ym - (cy * 1000 + 17)) / 4.0) ** 2))   # triangular fossa
    # concha: the deep bowl in front of the antihelix, cymba above the crus, cavum below it
    cav = -7.0 * np.exp(-(((Xm - 9.5) / 6.5) ** 2 + ((Ym - (cy * 1000 - 3)) / 7.5) ** 2) ** 1.2)
    cym = -4.0 * np.exp(-(((Xm - 11) / 6.0) ** 2 + ((Ym - (cy * 1000 + 7)) / 3.0) ** 2) ** 1.2)
    crus = 2.2 * np.exp(-(((Ym - (cy * 1000 + 3.5 - 0.25 * (Xm - 4))) / 1.6) ** 2)) * np.clip(1 - (Xm - 3) / 13, 0, 1) * (Xm > 1)
    tragus = 4.2 * np.exp(-(((Xm - 1.2) / 3.0) ** 2 + ((Ym - (cy * 1000 - 5)) / 4.0) ** 2))
    antitr = 2.4 * np.exp(-(((Xm - 11.5) / 3.2) ** 2 + ((Ym - (cy * 1000 - 13)) / 2.8) ** 2))
    lobe = np.clip(((cy * 1000 - 16) - Ym) / 6, 0, 1)                   # the lobe: soft, no cartilage relief
    relief = RELIEF_K * (hel + scapha + anti + fork + fossa + cav + cym + crus + tragus + antitr) * (1 - 0.85 * lobe)
    # stand-out: hinged at the root (x=0), rising away from the head with the posterior distance; the bowl stays near the head
    base = np.sin(np.radians(angle)) * X * 1000 * 0.9
    zf = base + relief + 4.0                                            # front surface (mm)
    thick = 1.6 + 3.2 * _g(R, 0.90, 0.10) + 2.4 * lobe                  # thin plate, a rolled tube of a rim, fuller lobe
    zb = base + 0.35 * np.clip(relief, 0, None) - thick                 # back follows the raised shapes only (bowl backs onto the head)
    zf = np.maximum(zf, zb + 0.6)
    # roll the rim: front and back meet at r=1
    # round the rim like a tube: front and back close over the outer 12% on a quarter-circle profile (no knife edge)
    u = np.clip((R - 0.88) / 0.12, 0, 1); k_ = np.sqrt(np.clip(1 - u ** 2, 0, 1))
    mid = (zf + zb) / 2; zf = mid + (zf - mid) * k_; zb = mid + (zb - mid) * k_
    Xc = X * np.cos(np.radians(angle) * 0)                              # (blade not foreshortened: the head plane is the hinge)
    Pf = np.stack([Xc, Y, zf / 1000], -1).reshape(-1, 3)
    Pb = np.stack([Xc, Y, zb / 1000], -1).reshape(-1, 3)
    P = np.r_[Pf, Pb]
    idx = lambda i, j: i * nt + (j % nt)
    Ff = []
    for i in range(nr - 1):
        for j in range(nt):
            a, b, c_, d = idx(i, j), idx(i, j + 1), idx(i + 1, j + 1), idx(i + 1, j)
            Ff += [[a, b, c_], [a, c_, d]]
    Ff = np.array(Ff)
    # close the centre hole of each grid with a fan to an added centre vertex (front and back)
    cf = np.r_[Pf[:nt].mean(0)]; cb = np.r_[Pb[:nt].mean(0)]
    n = nr * nt
    Fb = Ff[:, ::-1] + n
    # stitch rims (ring nr-1 front to ring nr-1 back) with a strip
    Fs = []
    for j in range(nt):
        a, b = idx(nr - 1, j), idx(nr - 1, j + 1)
        Fs += [[a, b + n, b], [a, a + n, b + n]]
    P = np.r_[P, cf[None], cb[None]]
    Fc = [[2 * n, idx(0, j + 1), idx(0, j)] for j in range(nt)] + [[2 * n + 1, idx(0, j) + n, idx(0, j + 1) + n] for j in range(nt)]
    F = np.r_[Ff, Fb, np.array(Fs), np.array(Fc)]
    rel = relief.reshape(-1)
    ao = np.r_[np.clip(-rel / 9.0, 0, 1) ** 1.1 * 0.18, np.full(n, 0.10), [0.4, 0.25]]
    rim = np.r_[(_g(R, 0.92, 0.07) * hel_span).reshape(-1), np.zeros(n), [0, 0]]
    return P, F, ao, rim, n

SIDE = {-1: dict(up=-0.0020, back=0.014, tilt=15.0, L=0.050, W=0.034),
        1: dict(up=-0.0050, back=0.008, tilt=13.0, L=0.050, W=0.034)}

def place_ears(Vm, G, nS, nA, col, angle=24.0, L=0.054, W=0.034):
    """build both ears on the head mesh Vm; returns V (world), F (local indices), C colours"""
    import trimesh
    c = (Vm[nS + 234] + Vm[nS + 454]) / 2
    xa, ya, fw = G['xa'], G['ya'], G['fwd']
    Vh = Vm[:nA]; rel = Vh - c
    Fh = G['F'][(G['F'] < nA).all(1)]
    nrm = trimesh.Trimesh(Vh, Fh, process=False).vertex_normals
    out_V, out_F, out_C = [], [], []; off = 0
    for sg in (-1, 1):
        # Edgar 19:01Z: fitted to his ears in profile photos 2 (this -x side) and 6 (+x side), 3/4 photos 1 and 7 and front 11:
        # his ears are bigger (~58 x 33 mm), sit ~8 mm higher, lean back ~15 deg at the top; the -x ear also sits ~7 mm further
        # back than the +x ear (his real asymmetry, seen in both profiles)
        sp = SIDE[sg]
        tgt_y, tgt_z = -0.008 + sp['up'], -0.004 - sp['back']
        side = (rel @ xa) * sg > 0.03
        cand = np.where(side)[0]
        d = (rel[cand] @ ya - tgt_y) ** 2 + (rel[cand] @ fw - tgt_z) ** 2
        k = cand[np.argsort(d)[:30]]
        k = k[np.argmax((rel[k] @ xa) * sg)]                            # outermost surface point there
        root = Vh[k]
        en = sg * xa * 0.85 + nrm[k] * 0.15; en -= (en @ ya) * ya; en /= np.linalg.norm(en)   # out of the head side
        et = ya - (ya @ en) * en; et /= np.linalg.norm(et)
        es = -fw - (-fw @ en) * en - (-fw @ et) * et; es /= np.linalg.norm(es)   # posterior along the head side
        tl = np.radians(sp['tilt']); et, es = np.cos(tl) * et + np.sin(tl) * es, np.cos(tl) * es - np.sin(tl) * et   # top leans back
        P, F, ao, rim, n = ear_shell(sp.get('L', L), sp.get('W', W), sp.get('angle', angle))
        P[:, 1] -= L * 0.06 - 0.003                                     # blade centre a little below the tragus level
        Vw = root[None] + P[:, 0:1] * es[None] + P[:, 1:2] * et[None] + (P[:, 2:3] - 0.0015) * en[None]
        # lift the shell out of the head side: the back of the blade must clear the skin (only the root and bowl touch it)
        hm = trimesh.Trimesh(Vh, Fh, process=False)
        # per posterior-distance lift (monotone): the root stays on the skin, the blade only rises where the head would poke through
        sel = np.arange(0, len(Vw), 2)
        cp, _, _ = trimesh.proximity.closest_point(hm, Vw[sel])
        pen = (cp - Vw[sel]) @ en
        from scipy.interpolate import RegularGridInterpolator as _RGI
        from scipy.ndimage import gaussian_filter as _gf
        xb = np.linspace(0, P[:, 0].max() + 1e-4, 13); yb = np.linspace(P[:, 1].min() - 1e-4, P[:, 1].max() + 1e-4, 13)
        lb = np.zeros((len(xb), len(yb)))
        for i_ in range(len(xb) - 1):
            for j_ in range(len(yb) - 1):
                mm = (P[sel, 0] >= xb[i_]) & (P[sel, 0] < xb[i_ + 1]) & (P[sel, 1] >= yb[j_]) & (P[sel, 1] < yb[j_ + 1])
                if mm.any(): lb[i_, j_] = max(0.0, float(np.percentile(pen[mm], 99))) + 0.0006
        lb[-1] = lb[-2]; lb[:, -1] = lb[:, -2]
        lb = np.maximum.accumulate(lb, axis=0)                          # never dips back toward the head going back
        lb = np.maximum(lb, _gf(lb, 1.0))
        lift = _RGI((xb, yb), lb)(P[:, :2])
        Vw = Vw + en[None] * lift[:, None]
        print('ear', sg, 'lift mm root/back', round(lift.min() * 1000, 1), round(lift.max() * 1000, 1))
        if np.cross(es, et) @ en < 0: F = F[:, ::-1]                    # left-handed frame (one side): keep faces pointing out
        # skin colour: his cheek just in front of the ear, a little pinker; occlusion in the bowl/grooves; warm translucent rim
        near = np.where(np.linalg.norm(Vh - Vm[nS + (234 if sg * ((Vm[nS + 234] - c) @ xa) > 0 else 454)], axis=1) < 0.008)[0]   # his lit cheek beside the ear
        base = np.nanmedian(col[near], 0) if len(near) else np.array([0.55, 0.40, 0.35])
        base = base * np.array([1.10, 1.03, 1.09])                     # ears run a little pinker than the cheek (his photos)
        C = base[None] * (1 - ao[:, None]) + rim[:, None] * np.array([0.025, -0.005, -0.01])[None]
        out_V.append(Vw); out_F.append(F + off); out_C.append(np.clip(C, 0, 1)); off += len(Vw)
    return np.concatenate(out_V), np.concatenate(out_F), np.concatenate(out_C)
