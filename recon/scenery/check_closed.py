"""Closed-solid and overlap check for a scenery kit GLB (cacti v3, 2026-11-28).
For every variant and LOD: splits the 'plant' mesh into connected pieces (vertices welded by position) and counts
open edges (an edge used by one triangle = a hole you can see into) and pinched edges (used by more than two).
The big pieces must be closed; spines and petals (separate parts) are thin by design and only listed.

    python recon/scenery/check_closed.py host/public/models/data/scn_cacti_v3.glb
"""
import sys, json, collections
import numpy as np
import trimesh
from trimesh.grouping import group_rows


def winding(mesh, P):
    """generalised winding number of closed mesh at points P (about 1 inside, 0 outside)"""
    T = mesh.triangles; w = np.zeros(len(P))
    for s in range(0, len(T), 2000):
        A = T[None, s:s + 2000, 0] - P[:, None]; B = T[None, s:s + 2000, 1] - P[:, None]; C = T[None, s:s + 2000, 2] - P[:, None]
        a = np.linalg.norm(A, axis=2); b = np.linalg.norm(B, axis=2); c = np.linalg.norm(C, axis=2)
        det = (A * np.cross(B, C)).sum(2)
        den = a * b * c + (A * B).sum(2) * c + (B * C).sum(2) * a + (C * A).sum(2) * b
        w += (2 * np.arctan2(det, den)).sum(1)
    return w / (4 * np.pi)


def pieces(geom):
    m = trimesh.Trimesh(geom.vertices, geom.faces, process=False); m.merge_vertices(digits_vertex=5)
    out = []; meshes = m.split(only_watertight=False)
    for p in meshes:
        e = p.edges_sorted; g1 = group_rows(e, require_count=1); many = [x for x in group_rows(e) if len(x) > 2]
        out.append(dict(tris=len(p.faces), open=len(g1), pinched=len(many), area=float(p.area), inside_out=bool(len(g1) == 0 and p.volume < 0)))
    # floating: every piece must touch or sit in another one (gap under 1 cm) unless it is the only body
    from scipy.spatial import cKDTree
    floating = 0
    if len(meshes) > 1:
        lim = 60 if any(len(p.faces) >= 60 for p in meshes) else 0
        S = []; owner = []
        for i, p in enumerate(meshes):
            if len(p.faces) < lim: continue
            n = int(min(400000, max(200, p.area / (.006 ** 2))))
            pts, _ = trimesh.sample.sample_surface(p, n, seed=1); S.append(np.vstack([pts, p.vertices])); owner.append(np.full(len(S[-1]), i))
        S = np.vstack(S); owner = np.concatenate(owner); tree = cKDTree(S)
        for i, p in enumerate(meshes):
            dd, jj = tree.query(p.vertices, k=12, distance_upper_bound=.01)
            ok = np.isfinite(dd) & (owner[np.minimum(jj, len(owner) - 1)] != i)
            if ok.any(): continue
            inside = False  # buried in another piece (a cane rising out of the crown) counts as attached
            for j, q in enumerate(meshes):
                if j == i or len(q.faces) < lim: continue
                bb = q.bounds; m_ = np.all((p.vertices >= bb[0]) & (p.vertices <= bb[1]), axis=1)
                if m_.any() and (np.abs(winding(q, p.vertices[m_])) > .5).any(): inside = True; break
            if not inside:  # or something else grows out of this piece (the host body, a crown, a core)
                bb = p.bounds
                for j, q in enumerate(meshes):
                    if j == i: continue
                    m_ = np.all((q.vertices >= bb[0]) & (q.vertices <= bb[1]), axis=1)
                    if m_.any() and (np.abs(winding(p, q.vertices[m_][:400])) > .5).any(): inside = True; break
            if not inside: floating += 1
    # crossing: vertices of one structural piece (stem, cane, leaf: over 25 cm long) inside another one, outside the
    # host body it grows from. Small attachments (spine pads, fruit, flower centres) are meant to sit into the surface.
    big = sorted([i for i, p in enumerate(meshes) if len(p.faces) >= 60 and np.linalg.norm(p.extents) > .25], key=lambda i: -len(meshes[i].faces))
    crossing = 0
    if len(big) > 1:
        host = meshes[big[0]]
        for i in big[1:]:
            P = meshes[i].vertices
            P = P[np.abs(winding(host, P)) < .5]  # the part outside the crown/core it grows from
            if not len(P): continue
            for j in big[1:]:
                if j == i: continue
                bb = meshes[j].bounds
                m_ = np.all((P >= bb[0] - .01) & (P <= bb[1] + .01), axis=1)
                if m_.any(): crossing += int((np.abs(winding(meshes[j], P[m_])) > .5).sum())
    return out, floating, crossing


def main(path):
    sc = trimesh.load(path, force='scene')
    rep = collections.OrderedDict(); bad = 0
    for name, geom in sorted(sc.geometry.items()):
        if '__plant' not in name and not name.endswith('plant'): continue
        ps, floating, crossing = pieces(geom)
        holes = [p for p in ps if p['open'] or p['pinched']]; inv = sum(p['inside_out'] for p in ps)
        rep[name] = dict(pieces=len(ps), tris=sum(p['tris'] for p in ps), open_pieces=len(holes),
                         open_edges=sum(p['open'] for p in ps), pinched_edges=sum(p['pinched'] for p in ps),
                         biggest=max(p['tris'] for p in ps), inside_out=inv, floating=floating, crossing_vertices=crossing)
        bad += len(holes) + inv + floating + (1 if crossing else 0)
    for k, v in rep.items(): print(f"{k:34s} pieces {v['pieces']:4d}  open pieces {v['open_pieces']}  open edges {v['open_edges']}  pinched {v['pinched_edges']}  inside-out {v['inside_out']}  floating {v['floating']}  crossing {v['crossing_vertices']}")
    print('ALL CLOSED, NOTHING FLOATING OR CROSSING' if bad == 0 else f'{bad} problems')
    return rep, bad


if __name__ == '__main__':
    rep, bad = main(sys.argv[1])
    if len(sys.argv) > 2: json.dump(rep, open(sys.argv[2], 'w'), indent=1)
    sys.exit(1 if bad else 0)
