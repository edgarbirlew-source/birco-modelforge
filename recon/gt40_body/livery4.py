"""G4 surface maps: base colour, normal (fine detail as height), and occlusion/roughness/metal, all on the body atlas.

Detail lives in textures, not triangles:
  * panel gaps     0.12 in wide, 0.07 in deep grooves along every shut line (normal + cavity occlusion; the paint colour
                   is not darkened, so the gap reads from the lighting, as on a real car)
  * window seals   0.55 in black rubber band round every glass edge, with a row of rivet heads (as in photos 03b/04)
  * rivets         domed heads on the window frames and the door hinge plates
  * door furniture chrome door handle, round chrome fuel filler cap and lock behind each door (photo 03b)
  * vents          dark recesses for the hood vents, side intakes and roof scoop, with slats
  * grilles        raised wire mesh; louvres raised slats; tail lamps fresnel rings; headlamp reflector
The base colour comes from livery3 (solid paint + vector decals), with the decals in the same paint layer, so the
clear coat (glTF KHR_materials_clearcoat) lies over paint and decals alike.
ORM packing (glTF): R = occlusion, G = roughness, B = metalness.
"""
import numpy as np, cv2
from . import build, regions as RG, livery3 as L3

MAT = {  # id: (roughness, metalness)
    0: (0.42, 0.0),    # paint / decals (under the clear coat)
    1: (0.88, 0.0),    # rubber seal
    2: (0.10, 1.0),    # chrome
    3: (0.55, 0.6),    # grille wire / mesh
    4: (0.14, 1.0),    # lamp reflector (chrome bowl) under the clear lens
    6: (0.08, 0.0),    # coloured lens (tail lamps)
    5: (0.70, 0.0),    # dark recess / slats / louvres
}
CHROME = (226, 228, 232)


def _lattice_dist(P, step):
    q = P / step; return np.linalg.norm((q - np.round(q)) * step, axis=1)


def extras(b, P, N, R, col, seams, g5=False):
    """Detail layer for surface points: returns (colour, height in inches, material id, detail mask).
    g5: the openings, seals, lamps, vents, grilles and panel gaps are real geometry in G5 (no texture stand-ins);
    only the door furniture (handle, fuel cap, lock, hinge plates) stays in the maps."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]; ay = np.abs(y)
    H = np.zeros(len(P), np.float32); mid = np.zeros(len(P), np.int8); det = np.zeros(len(P), bool)
    if not g5:
        # panel gaps: a real 0.1 in gap on every shut line (doors with the roof cut, front clam, rear clam, front lid):
        # dark (you see into the gap), recessed in the height map with rounded panel edges either side
        for name, fn in seams.items():
            d = np.abs(fn(P, N)); g = d < 0.16
            H[g] = np.minimum(H[g], -0.18 * np.clip(1 - (d[g] / 0.16) ** 2, 0, 1) ** 1.5)
            core = d < 0.05; col[core] = (14, 14, 16); mid[core] = 5
        # vents: dark recesses with slats
        for name in ('hood_vent', 'side_intake', 'roof_scoop'):
            f = R[name](P, N); sel = f < 0
            if not sel.any(): continue
            col[sel] = (14, 14, 16); mid[sel] = 5; det[sel] = True
            H[sel] = np.minimum(H[sel], -0.25)
            if name != 'side_intake':
                sl = sel & (np.mod(x, 0.7) < 0.22); H[sl] = -0.08; col[sl] = (34, 35, 38)
        # grilles: raised wire, louvres: raised slats, lamps
        for name in ('grille', 'rear_grille', 'nose_slot'):
            sel = R[name](P, N) < 0.3
            a = np.abs(np.mod(y[sel] + z[sel], 0.6) - 0.3); c = np.abs(np.mod(y[sel] - z[sel], 0.6) - 0.3)
            w = np.maximum(np.clip(1 - (0.3 - a) / 0.07, 0, 1), np.clip(1 - (0.3 - c) / 0.07, 0, 1))
            H[sel] = -0.3 + 0.3 * w; mid[sel] = np.where(w > 0.3, 3, 5); det[sel] = True
            col[sel] = np.where((w > 0.3)[:, None], np.array([[30, 30, 32]]), np.array([[7, 7, 8]]))     # black wire mesh, dark behind
        sel = R['exhaust_panel'](P, N) < 0.3; mid[sel] = 5; det[sel] = True
        for name in ('louvre_outer', 'louvre_inner'):
            sel = R[name](P, N) < 0.3; t = np.mod(x[sel], 0.5) / 0.5
            H[sel] = -0.2 + 0.2 * np.clip(np.sin(np.pi * t) * 1.4, 0, 1); mid[sel] = 5; det[sel] = True
        sel = R['taillight'](P, N) < 0.0
        if sel.any():
            q = np.hypot(ay[sel] - 24.6, z[sel] - 22.4); H[sel] = 0.03 * np.sin(q * 2 * np.pi / 0.35); mid[sel] = 6; det[sel] = True
        for name in ('headlamp', 'driving_lamp'):
            sel = R[name](P, N) < 0.0; mid[sel] = 4; det[sel] = True
        # rubber seals round the glass, with rivets
        for name in ('windshield', 'side_glass', 'rear_glass'):
            f = R[name](P, N); band = (f >= 0) & (f < 0.55)
            col[band] = (16, 16, 17); mid[band] = 1; det[band] = True
            H[band] = np.maximum(H[band], 0.05 * np.sin(np.pi * np.clip(f[band] / 0.55, 0, 1)))
            if name != 'windshield':
                rv = band & (np.abs(f - 0.3) < 0.2) & (_lattice_dist(P * [1, 0, 1], 1.5) < 0.16)
                r_ = _lattice_dist(P[rv] * [1, 0, 1], 1.5)
                H[rv] = 0.06 * np.sqrt(np.clip(1 - (r_ / 0.16) ** 2, 0, 1)); col[rv] = (150, 152, 156); mid[rv] = 2
    # door furniture (both sides): handle, fuel filler cap, lock; hinge plates with rivets
    side = (np.abs(N[:, 1]) > 0.5)
    def chrome_rect(x0, x1, z0, z1, h, rr=0.35):
        dx = np.maximum(np.maximum(x0 - x, x - x1), 0); dz = np.maximum(np.maximum(z0 - z, z - z1), 0)
        inside = side & (x > x0 - rr) & (x < x1 + rr) & (z > z0 - rr) & (z < z1 + rr) & (np.hypot(dx, dz) < rr)
        col[inside] = CHROME; mid[inside] = 2; det[inside] = True; H[inside] = np.maximum(H[inside], h); return inside
    def chrome_disc(cx, cz, r, h):
        d = np.hypot(x - cx, z - cz); sel = side & (d < r)
        col[sel] = CHROME; mid[sel] = 2; det[sel] = True
        H[sel] = np.maximum(H[sel], h * np.sqrt(np.clip(1 - (d[sel] / r) ** 2, 0, 1)))
        ring = sel & (np.abs(d - 0.8 * r) < 0.05); H[ring] -= 0.03; return sel
    chrome_rect(-11.6, -6.4, 24.0, 24.5, 0.18)                     # door handle
    chrome_disc(-16.3, 22.4, 1.05, 0.12)                           # fuel filler cap
    for cz in (() if g5 else (22.4,)):                                             # fuel filler door: its own panel with a gap round it
        d = np.abs(np.hypot(x - (-16.3), z - cz) - 1.55); g = side & (d < 0.12)
        H[g] = np.minimum(H[g], -0.14 * np.clip(1 - (d[g] / 0.12) ** 2, 0, 1)); core = g & (d < 0.04); col[core] = (14, 14, 16); mid[core] = 5; det[g] = True
    chrome_disc(-16.3, 25.6, 0.42, 0.08)                           # lock
    for x0, z0 in ((23.6, 12.0), (-15.2, 12.5)):                   # hinge plates
        p = chrome_rect(x0, x0 + 0.6, z0, z0 + 2.4, 0.03, rr=0.05)
        for zz in (z0 + 0.4, z0 + 2.0):
            d = np.hypot(x - (x0 + 0.3), z - zz); rv = p & (d < 0.12); H[rv] = 0.06
    return col, H, mid, det


def render(b, meas, pal, out_size=8192, rows_per_chunk=128, ss=2, log=print, layout=None, g5=False):
    """Atlas maps on the even G4 layout (uv4.Layout: square texels, flat end-panel charts). Returns base (N, N, 3
    uint8), height (inches, float32), material id (uint8), mask (bit 1 detail, bit 2 shut line), the surface metric
    (inches per texel along rows and columns) and the layout."""
    from . import uv4
    N = out_size if np.isscalar(out_size) else out_size[0]
    L = layout or uv4.Layout(b, N); R = RG.build(b); seams = RG.panel_lines(b)
    if g5:
        from . import build5; seams = build5.seams5(b)
    base = np.zeros((N, N, 3), np.uint8); base[:] = pal['blue']; Hm = np.zeros((N, N), np.float32); M = np.zeros((N, N), np.uint8)
    mask = np.zeros((N, N), np.uint8); ds_ = np.full((N, N), L.t, np.float32); du_ = np.full((N, N), L.t, np.float32)
    rects = [L.main_rect] + [c['rect'] for c in L.caps.values()]; p = L.pad
    for r0 in range(0, N, rows_per_chunk):
        r1 = min(N, r0 + rows_per_chunk); nr = r1 - r0
        live = [(max(x0 - p, 0), min(x0 + w + p, N)) for x0, y0, w, h in rects if y0 - p < r1 and y0 + h + p > r0]
        if not live: continue
        c0, c1 = min(a for a, _ in live), max(z for _, z in live); nc = c1 - c0
        acc = np.zeros((nr, nc, 3), np.float32); hacc = np.zeros((nr, nc), np.float32)
        for i in range(ss):
            for j in range(ss):
                RR, CC = np.meshgrid(np.arange(r0, r1) + (i + 0.5) / ss, np.arange(c0, c1) + (j + 0.5) / ss, indexing='ij')
                S, U, used = L.texel_su(RR.ravel(), CC.ravel())
                P = b.eval(S, U); Nn = build.surface_normals(b, S, U)
                c_, d_, _ = L3.paint_points(b, P, Nn, meas, pal, R, {})              # paint + decals, no darkened seams
                c_, h_, m_, e_ = extras(b, P, Nn, R, c_, seams, g5=g5)
                acc += c_.reshape(nr, nc, 3); hacc += h_.reshape(nr, nc)
                if i == ss // 2 and j == ss // 2:
                    M[r0:r1, c0:c1] = m_.reshape(nr, nc)
                    sm = np.zeros(len(P), bool)
                    for fn in seams.values(): sm |= np.abs(fn(P, Nn)) < 0.16        # the whole gap incl. its rounded edges (G5: the groove)
                    mask[r0:r1, c0:c1] = ((d_ | e_).astype(np.uint8) | (sm.astype(np.uint8) << 1)).reshape(nr, nc)
                    Pg = P.reshape(nr, nc, 3)
                    du_[r0:r1, c0:c1] = np.linalg.norm(np.gradient(Pg, axis=1), axis=-1) if nc > 1 else L.t
                    ds_[r0:r1, c0:c1] = np.linalg.norm(np.gradient(Pg, axis=0), axis=-1) if nr > 1 else L.t
        base[r0:r1, c0:c1] = np.clip(acc / (ss * ss) + 0.5, 0, 255).astype(np.uint8); Hm[r0:r1, c0:c1] = hacc / (ss * ss)
        if r0 % (rows_per_chunk * 8) == 0: log(f'  maps rows {r0}/{N}')
    # anti-aliased edge texels of a detail (part paint, part detail) count as detail: grow the detail bit by one texel
    d1 = cv2.dilate((mask & 1).astype(np.uint8), np.ones((3, 3), np.uint8)); mask = (mask & 2) | d1
    # texel steps that jump a chart border are not surface lengths: use the layout's texel there
    ds_ = np.where((ds_ > 0) & (ds_ < 4 * L.t), ds_, L.t); du_ = np.where((du_ > 0) & (du_ < 4 * L.t), du_, L.t)
    return base, Hm, M, mask, (np.maximum(ds_, 1e-4), np.maximum(du_, 1e-4)), L


def normal_map(H, metric, flake=0.0, flake_mask=None, seed=7):
    """Tangent-space normal map (OpenGL / glTF convention: +x along u (image right), +y along image up)."""
    ds, du = metric
    gx = np.zeros_like(H); gy = np.zeros_like(H)
    gx[:, 1:-1] = (H[:, 2:] - H[:, :-2]) / (2 * du[:, 1:-1])
    gy[1:-1] = -(H[2:] - H[:-2]) / (2 * ds[1:-1])                 # image rows go down; +y is up
    gx = np.clip(gx, -3, 3); gy = np.clip(gy, -3, 3)
    if flake > 0:                                                  # metallic flake: tiny random facets in the paint
        rng = np.random.default_rng(seed); fx = rng.normal(0, flake, H.shape).astype(np.float32); fy = rng.normal(0, flake, H.shape).astype(np.float32)
        m = flake_mask if flake_mask is not None else np.ones(H.shape, bool); gx[m] += fx[m]; gy[m] += fy[m]
    n = np.stack([-gx, -gy, np.ones_like(H)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return np.clip((n * 0.5 + 0.5) * 255 + 0.5, 0, 255).astype(np.uint8)


def orm_map(H, M):
    """Occlusion from cavities (grooves, recesses, mesh), roughness and metalness from the material id."""
    lut = np.array([MAT.get(k, MAT[0]) for k in range(8)], np.float32)
    rough, metal = lut[M, 0], lut[M, 1]
    cav = np.clip(-H, 0, None)
    blur = cv2.GaussianBlur(cav, (0, 0), 3)
    ao = np.clip(1.0 - 2.4 * blur - 1.2 * cav, 0.25, 1.0)
    return np.stack([ao * 255, rough * 255, metal * 255], -1).round().astype(np.uint8)


def tyre_maps(size=2048, od=26.9, rim_d=15.0):
    """Tyre sidewall: base colour (rubber + lettering in the same rubber, slightly lighter), normal map with the
    GOODYEAR letters raised 0.06 in, and ORM (matte rubber)."""
    from . import wheels as WH
    base = np.asarray(WH.tyre_texture(size, od, rim_d)).astype(np.float32)
    letters = (base.max(-1) > 120).astype(np.float32)
    h = cv2.GaussianBlur(letters, (0, 0), size / 1024) * 0.06
    px = od / size
    gx = np.gradient(h, axis=1) / px; gy = -np.gradient(h, axis=0) / px
    n = np.stack([-gx, -gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    nrm = np.clip((n * 0.5 + 0.5) * 255 + 0.5, 0, 255).astype(np.uint8)
    rough = 0.9 - 0.25 * letters
    orm = np.stack([np.full_like(h, 255), rough * 255, np.zeros_like(h)], -1).astype(np.uint8)
    return base.astype(np.uint8), nrm, orm
