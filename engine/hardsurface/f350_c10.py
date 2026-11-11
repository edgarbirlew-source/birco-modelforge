"""Candidate C10 (fused, owner spec 2026-11-05 03:38Z): C9 with the joints rebuilt at named seams.
The AI mesh (bent onto the hand-built shape, engine/fuse/fit_ai.py) supplies the coverage map that says which joints are
open (engine/fuse/coverage.py); the joints themselves are rebuilt from the hand-built parts' own geometry, because
bridge pieces cut from the AI surface came out crumpled (runs C10a/C10b, rejected). C5..C9 are not changed.

usage: python f350_c10.py C9.glb C10.glb REPORT.json
"""
import sys, os, json
import numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..'))
from engine.apprentice import geom
import f350_c as C
from interface import tuck_behind, behind_line


def bumper_ends(parts, log):
    """seam bumper_to_fender_L/R: the wing end boxes were convex hulls of five marks (folded triangles); rebuilt as a
    plate box lofted through three sections on the same marks."""
    C.END_BOX = 'loft'
    new = C.bumper_c5()[0]
    old = parts['bumper_F_0']
    new = geom.with_material(new, old.mesh)
    log['bumper_ends'] = dict(faces_before=int(len(old.welded.faces)), faces_after=int(len(new.faces)))
    old.set_mesh(new)
    C.END_BOX = 'hull'


def lamp_tops(parts, log):
    """seam headlamp_opening_L/R (owner screenshots: white strips/triangles above the outer lamp corners): a 7 mm
    ledge of the old body's fender flange runs up to 3 cm ahead of the new fender top and lamp. Tuck every body vertex
    in the lamp-top corner behind the fender top / lamp / lamp-closing wall, seen from the front."""
    b = parts['body_3cd43a']; m = b.welded; lg = {}
    for sd, s in (('L', -1), ('R', 1)):
        shown = trimesh.util.concatenate([parts[n].welded for n in (f'fender_top_{sd}_0', f'light_head_{sd}_0', f'body_lamp_close_{sd}')])
        region = lambda V, s=s: (s * V[:, 0] > 0.75) & (V[:, 1] > 0.74) & (V[:, 1] < 0.97) & (V[:, 2] < -0.25)
        m, lg[sd] = tuck_behind(m, shown, region)
    b.set_mesh(geom.with_material(m, b.mesh)); log['lamp_tops'] = lg


def lamp_under_fender(parts, log):
    """seam headlamp_opening_L/R, hood_to_fender (owner: "headlamp boxes poking above the fender and hood line"): the
    lamp housing, lens and side surround may not rise above the fender top or the hood. Seen from above, every lamp
    vertex that pokes up through them is tucked 4 mm under them."""
    lg = {}
    for sd in ('L', 'R'):
        shown = trimesh.util.concatenate([parts[n].welded for n in (f'fender_top_{sd}_0', 'hood_0', 'grille_shroud_0')])
        for n in (f'light_head_{sd}_0', f'light_head_{sd}_1', f'lamp_surround_{sd}_1', f'body_lamp_close_{sd}'):
            p = parts[n]; m, lg[n] = tuck_behind(p.welded, shown, lambda V: V[:, 1] > 0.70, view=(0.0, -1.0, 0.0), clear=0.004, reach=0.08)
            p.set_mesh(geom.with_material(m, p.mesh))
    log['lamp_under_fender'] = lg


def front_edge(m, x_lo, x_hi, dz=0.03, y_lo=-9, y_hi=9, s=1):
    """per-x front-most z of a part (s=+1 right side, -1 left), sampled every dz metres of |x|."""
    V = m.vertices; xs = np.arange(x_lo, x_hi + 1e-9, dz); zs = []
    for x in xs:
        k = (abs(s * V[:, 0] - x) < dz) & (V[:, 1] > y_lo) & (V[:, 1] < y_hi)
        zs.append(V[k, 2].min() if k.any() else np.nan)
    zs = np.array(zs); ok = ~np.isnan(zs)
    return xs[ok], zs[ok]


def flange_behind_fender(parts, log):
    """seam headlamp_opening_L/R (owner: torn flaps above the outer lamp corners): the old body's fender flange at
    hood height still reaches 5-9 cm ahead of the fender top. The fender top's own front edge is the seam line; every
    body vertex of the lamp-top corner ahead of it moves 5 mm behind it."""
    b = parts['body_3cd43a']; m = b.welded; lg = {}
    for sd, s in (('L', -1), ('R', 1)):
        fx, fz = front_edge(parts[f'fender_top_{sd}_0'].welded, 0.62, 0.90, s=s)
        region = lambda V, s=s: (s * V[:, 0] > 0.74) & (V[:, 1] > 0.72) & (V[:, 1] < 0.97) & (V[:, 2] < 0.0)
        m, lg[sd] = behind_line(m, region, fx, fz, pin_moved=True) if s > 0 else _behind_mirror(m, region, fx, fz)
        lg[sd]['line'] = [[round(float(a), 3), round(float(c), 3)] for a, c in zip(fx, fz)]
    b.set_mesh(geom.with_material(m, b.mesh)); log['flange_behind_fender'] = lg


def _behind_mirror(m, region, fx, fz):
    """left side: same line on |x| (the u axis is mirrored by working on a flipped copy)."""
    V = np.asarray(m.vertices).copy(); V[:, 0] *= -1
    f = trimesh.Trimesh(V, m.faces, process=False)
    out, lg = behind_line(f, lambda W: region(W * np.array([-1, 1, 1])), fx, fz, pin_moved=True)
    W = np.asarray(out.vertices).copy(); W[:, 0] *= -1
    return trimesh.Trimesh(W, m.faces, process=False), lg


def one_paint(parts, log):
    """owner mark 1 ("hood/front black and flat", "black void between hood, grille and fenders"): the 20 panels built
    since C5 (hood, fender tops, scoop, vents, lamp closing walls) carried a second paint_black_gloss with metallic 0, so
    under the viewer's environment light they rendered as a flat black hole next to the body's metallic 0.7 paint.
    One paint for the whole truck: every paint_black_gloss part takes the body's material."""
    ref = parts['body_3cd43a'].mesh.visual.material; changed = []
    for n, p in parts.items():
        mat = getattr(p.mesh.visual, 'material', None)
        if mat is not None and mat.name == ref.name and mat is not ref and (mat.metallicFactor, mat.roughnessFactor) != (ref.metallicFactor, ref.roughnessFactor):
            p.set_mesh(_remat(p, ref)); changed.append(n)
    log['one_paint'] = dict(material=ref.name, metallic=float(ref.metallicFactor), roughness=float(ref.roughnessFactor), parts=sorted(changed))


def _remat(p, ref):
    m = p.mesh.copy(); m.visual = trimesh.visual.TextureVisuals(uv=getattr(p.mesh.visual, "uv", None), material=ref); return m


def seat(parts, group, hosts, clear=0.0005):
    """rigid move of a part group straight onto its parent: the closest pair of points between them is brought to
    `clear` apart. Shape and size of the group are untouched (no stretching)."""
    G = trimesh.util.concatenate([parts[n].welded for n in group]); H = trimesh.util.concatenate([parts[h].welded for h in hosts])
    P, _ = trimesh.sample.sample_surface_even(G, 3000, seed=3); P = np.vstack([P, G.vertices])
    c, d, _ = trimesh.proximity.closest_point(H, P)
    i = int(np.argmin(d)); v = c[i] - P[i]; L = float(np.linalg.norm(v))
    t = v * (1 - clear / L) if L > clear else np.zeros(3)
    for n in group:
        m = parts[n].mesh.copy(); m.apply_translation(t); parts[n].set_mesh(m)
    return dict(gap_before_mm=round(1000 * L, 1), moved_mm=round(1000 * float(np.linalg.norm(t)), 1), direction=np.round(t / max(1e-9, np.linalg.norm(t)), 2).tolist())


def mounts(parts, log):
    """no floating parts (owner: mirrors floating, cab lights floating): every part the contact test found loose is
    moved rigidly onto its parent: mirror glass and lens onto the mirror head, exhaust tip onto the pipe, rear wheel-well
    liners up onto the bed floor."""
    lg = {}
    for sd in ('L', 'R'):
        for k in ('2', '3'):
            lg[f'mirror_{sd}_{k}'] = seat(parts, [f'mirror_{sd}_{k}'], [f'mirror_{sd}_0'])
        lg[f'well_liner_{sd}_0'] = seat(parts, [f'well_liner_{sd}_0'], ['body_a74ea7', 'body_3cd43a', f'fender_R{sd}_dbbb7a' if sd == 'L' else 'fender_RR_bb1218'])
    lg['exhaust_ee0daf'] = seat(parts, ['exhaust_ee0daf'], ['exhaust_484f0c'])
    log['mounts'] = lg


def quarter_glass(parts, log):
    """seam quarter_glass_L/R (owner mark 2: black triangle / open hole at the small window by the A-pillar): between
    the windshield seal and the front door glass the cab side was bare body paint, up to 35 cm wide at the belt line.
    A glass pane fills it: front edge = the A-pillar line (windshield seal rear edge + the 7 cm pillar width the
    upper pillar already has), rear edge = the door glass front edge less a 4 mm division gap, bottom = belt line.
    The pane follows the body side 3 mm outboard, 4 mm thick, closed."""
    from shapely.geometry import Polygon
    seal = parts['windshield_seal'].welded.vertices; g = parts['cab_glass'].welded.vertices
    body = trimesh.util.concatenate([parts[n].welded for n in ('body_3cd43a', 'door_trim')])
    R = trimesh.ray.ray_triangle.RayMeshIntersector(body); lg = {}
    for sd, s in (('L', -1), ('R', 1)):
        # door glass front edge: the two foremost glass vertices on this side (bottom and top of the edge)
        G = g[(s * g[:, 0] > 0.8) & (g[:, 2] < 1.6)]
        lo = G[np.argmin(G[:, 1])]; hi = G[np.argmax(G[:, 1])]
        ys = np.arange(lo[1] + 0.006, hi[1] - 0.004, 0.01)
        gz = lo[2] + (ys - lo[1]) / (hi[1] - lo[1]) * (hi[2] - lo[2]) - 0.004
        pz = []
        for y in ys:
            k = (s * seal[:, 0] > 0.6) & (np.abs(seal[:, 1] - y) < 0.012)
            pz.append(seal[k, 2].max() + 0.07 if k.any() else np.inf)
        pz = np.array(pz); ok = gz - pz > 0.006
        ys, gz, pz = ys[ok], gz[ok], pz[ok]
        poly = Polygon(list(zip(pz, ys)) + list(zip(gz[::-1], ys[::-1]))).buffer(0)
        pane = trimesh.creation.extrude_polygon(poly, 0.004)          # (z, y) plane, thickness along +w
        P = pane.vertices.copy(); zz, yy, w = P[:, 0], P[:, 1], P[:, 2]
        org = np.c_[np.full(len(P), 2.5 * s), yy, zz]; dirs = np.tile([-s, 0, 0], (len(P), 1))
        loc, ri, _ = R.intersects_location(org, dirs, multiple_hits=False)
        bx = np.full(len(P), np.nan); bx[ri] = loc[:, 0]
        bx = np.where(np.isnan(bx), np.nanmedian(bx), bx)
        X = bx + s * (0.003 + w)
        q = trimesh.Trimesh(np.c_[X, yy, zz], pane.faces, process=False)
        q.fix_normals()
        q.visual = trimesh.visual.TextureVisuals(material=parts['cab_glass'].mesh.visual.material)
        name = f'quarter_glass_{sd}'
        parts[name] = geom.Part(name, q)
        lg[sd] = dict(area_cm2=round(poly.area * 1e4, 1), height_mm=round(1000 * float(ys.max() - ys.min()), 1),
                      widest_mm=round(1000 * float((gz - pz).max()), 1), faces=int(len(q.faces)))
    log['quarter_glass'] = lg


def glass_material(parts, log):
    """owner mark 2 (black triangle in the front door glass): the cab and shell glass carried metallic 0.6 with
    roughness 0.03, i.e. a dark mirror; in the viewer's room light a hard black reflection appeared as a triangle in the
    door glass. Glass is a dielectric: metallic 0 (it still reflects at grazing angles), same tint and roughness."""
    lg = {}
    for n in ('cab_glass', 'shell_glass', 'quarter_glass_L', 'quarter_glass_R'):
        if n not in parts: continue
        p = parts[n]; mat = p.mesh.visual.material.copy() if hasattr(p.mesh.visual.material, 'copy') else p.mesh.visual.material
        before = float(mat.metallicFactor or 0); mat.metallicFactor = 0.0
        m = p.mesh.copy(); m.visual = trimesh.visual.TextureVisuals(uv=getattr(p.mesh.visual, 'uv', None), material=mat); p.set_mesh(m)
        lg[n] = dict(metallic_before=before, metallic_after=0.0, roughness=float(mat.roughnessFactor or 0))
    log['glass_material'] = lg


STEPS = [one_paint, mounts, quarter_glass, glass_material, bumper_ends, lamp_tops, lamp_under_fender, flange_behind_fender]


def main(src, dst, rep):
    parts, scene = geom.load(src)
    log = {}
    for s in STEPS: s(parts, log)
    geom.save(parts, scene, dst)
    json.dump(dict(base=src, steps=[s.__name__ for s in STEPS], log=log), open(rep, 'w'), indent=1, default=float)
    print(json.dumps(log, default=float)[:1500])


if __name__ == '__main__':
    main(*sys.argv[1:4])
