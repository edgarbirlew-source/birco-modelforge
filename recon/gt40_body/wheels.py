"""Wheels and tyres: each wheel is one closed solid of revolution (tyre + rim), built from a smooth profile curve.

Positions (inches): wheelbase 95.0 (axles at x = +-47.5), track 57.5 front / 58.5 rear (owner spec, tyre centre
planes at y = +-track/2). Tyre sizes are ASSUMED (not measured): front 25.0 x 8.5 in, rear 26.5 x 10.5 in on 15 in
rims, i.e. GT40-style 15 in wheels with a larger rear tyre as seen in the photos. Wheel centre height = tyre radius.
"""
import numpy as np, trimesh
from .body import WB, TRACK_F, TRACK_R

TYRES = {'front': dict(od=25.0, width=8.5, rim_d=15.0), 'rear': dict(od=26.5, width=10.5, rim_d=15.0)}
LABELS = ['rim_face', 'rim_lip', 'tyre_sidewall_out', 'tread', 'tyre_sidewall_in', 'rim_back']


def specs():
    out = {}
    for name, ax, x in (('front', 'F', WB / 2), ('rear', 'R', -WB / 2)):
        t = TYRES[name]; tr = TRACK_F if name == 'front' else TRACK_R
        for side, sy in (('L', 1), ('R', -1)):
            out[ax + side] = dict(center=np.array([x, sy * tr / 2, t['od'] / 2]), outward=sy, **t)
    return out


def profile(od, width, rim_d, n=24):
    """Closed (r, y) profile, y positive = outboard. Returns points and a label per segment."""
    R = od / 2; rr = rim_d / 2 + 0.6; hw = width / 2; pts = []; lab = []
    def add(P, l):
        for p in P: pts.append(p); lab.append(l)
    face_y = hw - 1.6                                       # rim face recessed 1.6 in from the sidewall plane
    r = np.linspace(0.0, rr - 0.8, 10); add([(q, face_y - 0.15 * (q / rr) ** 2) for q in r], 0)          # dished face
    add([(rr - 0.5, face_y + 0.2), (rr - 0.1, face_y + 0.9), (rr, hw - 0.6)], 1)                         # rim lip
    # outer sidewall: bulged curve from the rim lip to the shoulder
    t = np.linspace(0, 1, n)
    rs = rr + t * (R - 1.2 - rr); ys = hw - 0.2 + 0.55 * np.sin(np.pi * t)
    add(list(zip(rs, ys)), 2)
    # tread with rounded shoulders
    a = np.linspace(0, np.pi / 2, 8); add([(R - 1.2 + 1.2 * np.sin(q), hw - 0.2 - 1.2 + 1.2 * np.cos(q)) for q in a], 3)
    yy = np.linspace(hw - 1.4, -hw + 1.4, 12); add([(R + 0.08 * (1 - (q / hw) ** 2), q) for q in yy[1:-1]], 3)
    a = np.linspace(np.pi / 2, np.pi, 8); add([(R - 1.2 + 1.2 * np.sin(q), -hw + 0.2 + 1.2 + 1.2 * np.cos(q)) for q in a], 3)
    rs = R - 1.2 - t * (R - 1.2 - rr); ys = -hw + 0.2 - 0.55 * np.sin(np.pi * t[::-1])
    add(list(zip(rs, ys)), 4)
    r = np.linspace(rr - 0.3, 0.0, 10); add([(q, -hw + 1.0) for q in r], 5)                                  # back of rim / hub
    return np.array(pts), np.array(lab)


def wheel_mesh(sp, nseg=96, with_uv=False):
    P, lab = profile(sp['od'], sp['width'], sp['rim_d'])
    # drop consecutive duplicates
    keep = np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6]; P, lab = P[keep], lab[keep]
    n = len(P); ang = np.linspace(0, 2 * np.pi, nseg, endpoint=False)
    r, y = P[:, 0], P[:, 1] * sp['outward']
    V = np.stack([np.outer(np.cos(ang), r), np.broadcast_to(y, (nseg, n)), np.outer(np.sin(ang), r)], -1).reshape(-1, 3)
    idx = np.arange(nseg * n).reshape(nseg, n); F = []; FL = []
    for i in range(nseg):
        j = (i + 1) % nseg
        for k in range(n - 1):
            a, b, c, d = idx[i, k], idx[i, k + 1], idx[j, k + 1], idx[j, k]
            F += [[a, b, c], [a, c, d]]; FL += [lab[k], lab[k]]
    m = trimesh.Trimesh(V + sp['center'], np.array(F), process=False)
    m.merge_vertices(); keepf = m.nondegenerate_faces(); m.update_faces(keepf); FL = np.array(FL)[keepf]
    m.remove_unreferenced_vertices()
    if m.volume < 0: m.invert()
    if not with_uv: return m, FL
    # planar side projection (viewed from outboard): one wheel atlas holds the rim face and the tyre sidewall
    d = m.vertices - sp['center']; od = sp['od'] + 0.4
    uv = np.c_[0.5 - sp['outward'] * d[:, 0] / od, 0.5 + d[:, 2] / od]
    return m, FL, uv


def wheel_texture(size=1024, od=26.9, rim_d=15.0, spokes=5):
    """Wheel atlas (planar, outboard view): orange 5-spoke rim with polished lip and centre nut, black tyre with
    GOODYEAR sidewall lettering (as on the photographed car; lettering drawn, not projected)."""
    from PIL import Image, ImageDraw, ImageFont
    import math
    img = Image.new('RGB', (size, size), (22, 22, 23)); d = ImageDraw.Draw(img)
    c = size / 2; px = size / od
    r_lip, r_face = (rim_d / 2 + 0.6) * px, (rim_d / 2 - 0.2) * px
    d.ellipse([c - r_lip, c - r_lip, c + r_lip, c + r_lip], fill=(200, 200, 204))          # polished lip
    d.ellipse([c - r_face, c - r_face, c + r_face, c + r_face], fill=(30, 28, 26))         # dark gaps between spokes
    poly = []
    for k in range(spokes):
        a = 2 * math.pi * k / spokes - math.pi / 2; w1, w2 = 0.36, 0.17
        pts = [(c + 1.6 * px * math.cos(a + s_), c + 1.6 * px * math.sin(a + s_)) for s_ in (-0.9, 0.9)]
        pts += [(c + r_face * math.cos(a + w2), c + r_face * math.sin(a + w2)), (c + r_face * math.cos(a - w2), c + r_face * math.sin(a - w2))]
        d.polygon([pts[0], pts[1], pts[2], pts[3]], fill=(236, 120, 32))
    d.ellipse([c - r_face, c - r_face, c + r_face, c + r_face], outline=(236, 120, 32), width=int(0.7 * px))   # outer ring
    d.ellipse([c - 2.4 * px, c - 2.4 * px, c + 2.4 * px, c + 2.4 * px], fill=(236, 120, 32))
    d.ellipse([c - 1.1 * px, c - 1.1 * px, c + 1.1 * px, c + 1.1 * px], fill=(205, 205, 210))               # knock-off nut
    # GOODYEAR lettering on the sidewall, twice around
    try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(1.15 * px))
    except Exception: font = ImageFont.load_default()
    r_txt = (rim_d / 2 + 0.6 + (od / 2 - rim_d / 2 - 0.6) * 0.5) * px
    word = 'GOODYEAR'
    for start in (-math.pi / 2, math.pi / 2):
        n = len(word); span = 0.95
        for i, ch in enumerate(word):
            a = start - span / 2 + span * (i + 0.5) / n
            tile = Image.new('RGBA', (int(1.6 * px), int(1.6 * px)), (0, 0, 0, 0)); td = ImageDraw.Draw(tile)
            td.text((tile.size[0] / 2, tile.size[1] / 2), ch, font=font, fill=(240, 240, 236, 255), anchor='mm')
            tile = tile.rotate(-math.degrees(a) - 90, resample=Image.BICUBIC)
            x, y = c + r_txt * math.cos(a), c + r_txt * math.sin(a)
            img.paste(tile, (int(x - tile.size[0] / 2), int(y - tile.size[1] / 2)), tile)
    return img


# ------------------------------------------------------------------------------------------- G2 wheels (geometry) --
LABELS2 = ['rim_well', 'rim_lip', 'tyre_sidewall_out', 'tread', 'tyre_sidewall_in', 'rim_back', 'spokes', 'nut']


def profile2(od, width, rim_d, n_side=9, grooves=4, polished_band=False):
    """Closed (r, y) profile for the G2 wheel: deep dark rim well (the spokes stand in it), chrome lip, bulged
    sidewalls and a tread with circumferential grooves. y positive = outboard."""
    R = od / 2; rr = rim_d / 2 + 0.6; hw = width / 2; pts = []; lab = []
    def add(P, l):
        for p in P: pts.append(p); lab.append(l)
    well = hw - 3.4
    add([(0.0, well)], 0)                                                                  # dark centre behind the spokes
    add([(rr - 2.4, well), (rr - 0.7, well + 0.6)], 1 if polished_band else 6)            # outer rim band (G4: polished dish)
    add([(rr - 0.45, hw - 1.0), (rr - 0.15, hw - 0.35), (rr + 0.25, hw - 0.25)], 1)        # polished lip
    t = np.linspace(0, 1, n_side)[1:]
    add(list(zip(rr + 0.25 + t * (R - 1.0 - rr - 0.25), hw - 0.25 + 0.5 * np.sin(np.pi * t))), 2)
    a = np.linspace(0, np.pi / 2, 4)[1:]; add([(R - 1.0 + 1.0 * np.sin(q), hw - 1.0 + 1.0 * np.cos(q)) for q in a], 3)
    # tread: grooves 0.35 in wide, 0.3 in deep
    span = 2 * (hw - 1.0); gw = 0.35; gc = np.linspace(-hw + 1.0, hw - 1.0, grooves + 2)[1:-1][::-1]
    for c in gc:
        add([(R, c + gw / 2 + 0.6), (R, c + gw / 2), (R - 0.3, c + gw / 2), (R - 0.3, c - gw / 2), (R, c - gw / 2)], 3)
    a = np.linspace(np.pi / 2, np.pi, 4); add([(R - 1.0 + 1.0 * np.sin(q), -hw + 1.0 + 1.0 * np.cos(q)) for q in a], 3)
    t = np.linspace(0, 1, n_side)[1:]
    add(list(zip(R - 1.0 - t * (R - 1.0 - rr), -hw + 0.25 - 0.5 * np.sin(np.pi * t))), 4)
    add([(rr - 0.3, -hw + 0.8), (0.0, -hw + 0.8)], 5)
    return np.array(pts), np.array(lab)


def wheel_solid(sp, nseg=40, spokes=5, spinner=False):
    """One closed wheel solid (revolved tyre + rim, with 5 tapered orange spokes, hub and centre nut united by
    manifold3d). Returns (trimesh, face labels into LABELS2)."""
    import manifold3d as mf
    P, lab = profile2(sp['od'], sp['width'], sp['rim_d'], polished_band=spinner)
    keep = np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6]; P, lab = P[keep], lab[keep]
    n = len(P); ang = np.linspace(0, 2 * np.pi, nseg, endpoint=False)
    r, y = P[:, 0], P[:, 1]
    V = np.stack([np.outer(np.cos(ang), r), np.broadcast_to(y, (nseg, n)), np.outer(np.sin(ang), r)], -1).reshape(-1, 3)
    idx = np.arange(nseg * n).reshape(nseg, n); F = []; FL = []
    for i in range(nseg):
        j = (i + 1) % nseg
        for k in range(n - 1):
            a, b, c, d = idx[i, k], idx[i, k + 1], idx[j, k + 1], idx[j, k]
            F += [[a, b, c], [a, c, d]]; FL += [lab[k], lab[k]]
    m = trimesh.Trimesh(V, np.array(F), process=False); m.merge_vertices()
    kf = m.nondegenerate_faces(); m.update_faces(kf); FL = np.array(FL)[kf]; m.remove_unreferenced_vertices()
    if m.volume < 0: m.invert()
    def M(mesh, labels):
        return mf.Manifold(mf.Mesh(vert_properties=mesh.vertices.astype(np.float32), tri_verts=mesh.faces.astype(np.uint32),
                                   face_id=np.asarray(labels).astype(np.uint32)))
    def L(man, l):
        o = man.to_mesh(); tm = trimesh.Trimesh(np.asarray(o.vert_properties)[:, :3], np.asarray(o.tri_verts), process=False)
        return M(tm, np.full(len(tm.faces), l))
    W = M(m, FL)
    hw = sp['width'] / 2; rr = sp['rim_d'] / 2 + 0.6; y0, y1 = hw - 3.5, hw - 1.25
    for kk in range(spokes):
        a0 = 2 * np.pi * kk / spokes + np.pi / 2
        pts = []
        for rad, half in ((1.8, 1.7), (rr - 0.55, 1.15)):
            for sgn in (-1, 1):
                ca, sa = np.cos(a0), np.sin(a0); tx, tz = -sa, ca
                px, pz = rad * ca + sgn * half * tx, rad * sa + sgn * half * tz
                for yy in (y0, y1 - (0.5 if rad > 2 else 0.0)):
                    pts.append((px, yy, pz))
        W = W + L(mf.Manifold.hull_points(np.array(pts, np.float32)), 6)
    hub = mf.Manifold.cylinder(height=y1 + 0.2 - y0, radius_low=2.5, radius_high=2.0, circular_segments=20).rotate([-90, 0, 0]).translate([0, y0, 0])
    nut = mf.Manifold.cylinder(height=1.0, radius_low=1.15, circular_segments=6).rotate([-90, 0, 0]).translate([0, y1 + 0.1, 0])
    if spinner:   # G4 centre cap: three-eared knock-off spinner (chrome), as on the car
        nut = mf.Manifold.cylinder(height=1.3, radius_low=1.35, radius_high=1.1, circular_segments=16).rotate([-90, 0, 0]).translate([0, y1 + 0.1, 0])
        for kk in range(3):
            a0 = 2 * np.pi * kk / 3 + np.pi / 6; ca, sa = np.cos(a0), np.sin(a0)
            pts = [(r_ * ca + w_ * -sa, yy, r_ * sa + w_ * ca) for r_, w_ in ((0.8, 0.32), (0.8, -0.32), (3.1, 0.2), (3.1, -0.2))
                   for yy in (y1 + 0.2, y1 + 0.75 if r_ > 1 else y1 + 1.2)]
            nut = nut + mf.Manifold.hull_points(np.array(pts, np.float32))
    W = W + L(hub, 6) + L(nut, 7)
    o = W.to_mesh(); V = np.asarray(o.vert_properties)[:, :3]; T = np.asarray(o.tri_verts).astype(np.int64)
    fl = np.asarray(o.face_id).astype(int)
    V = V * [1, sp['outward'], 1] + sp['center']
    if sp['outward'] < 0: T = T[:, ::-1]
    return trimesh.Trimesh(V, T, process=False), fl


def tyre_texture(size=1024, od=26.9, rim_d=15.0):
    """Planar sidewall atlas: black rubber with GOODYEAR lettering twice around (drawn, as on the photographed car)."""
    from PIL import Image, ImageDraw, ImageFont
    import math
    img = Image.new('RGB', (size, size), (24, 24, 25)); c = size / 2; px = size / od
    try: font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', int(1.15 * px))
    except Exception: font = ImageFont.load_default()
    r_txt = (rim_d / 2 + 0.6 + (od / 2 - rim_d / 2 - 0.6) * 0.5) * px
    for start in (-math.pi / 2, math.pi / 2):
        word = 'GOODYEAR'; n = len(word); span = 0.95
        for i, ch in enumerate(word):
            a = start - span / 2 + span * (i + 0.5) / n
            tile = Image.new('RGBA', (int(1.6 * px), int(1.6 * px)), (0, 0, 0, 0)); td = ImageDraw.Draw(tile)
            td.text((tile.size[0] / 2, tile.size[1] / 2), ch, font=font, fill=(236, 236, 232, 255), anchor='mm')
            tile = tile.rotate(-math.degrees(a) - 90, resample=Image.BICUBIC)
            x, y = c + r_txt * math.cos(a), c + r_txt * math.sin(a)
            img.paste(tile, (int(x - tile.size[0] / 2), int(y - tile.size[1] / 2)), tile)
    return img
