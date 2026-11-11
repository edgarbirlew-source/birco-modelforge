"""Shared-interface operations (general: no vehicle names, coordinates or sizes).

Owner directive 2026-11-05 ("STOP RECURRING DEFECTS", step 4): where two parts meet, rebuild the meeting surface from
geometry both share, instead of patching one surface on its own.

conform_contact  a mounted part (mirror foot, bracket, trim) takes the shape of the surface it sits on: every vertex
                 of its contact side is moved along the mount direction onto the host surface, minus a small
                 clearance. The contact face then IS the host surface (offset), so the two cannot open a pocket or
                 run into each other, whatever the host's curvature.
give_way         two parts whose surfaces lie on top of each other (closer than a few millimetres, facing the same
                 way: the renderer shows one flickering surface) are separated by moving the one that should be hidden
                 behind the one that should show, by a fixed clearance, through the fold-safe move. Nothing is added.
"""
import numpy as np
import trimesh


def _vertex_normals(m):
    return np.asarray(trimesh.Trimesh(m.vertices, m.faces, process=False).vertex_normals)


def conform_contact(part, host, direction, clear=0.0015, reach=0.25, facing=0.5, keep_shape=None):
    """part, host: trimesh (world space). direction: unit vector from the part toward the host.
    Vertices whose normal faces the host (dot(n, direction) > facing) are moved along `direction` to the host surface
    minus `clear`, if the host is within `reach`. keep_shape: optional boolean mask of vertices never moved.
    Returns (new part, log)."""
    d = np.asarray(direction, float); d /= np.linalg.norm(d)
    m = part.copy(); V = np.asarray(m.vertices, float).copy()
    vn = _vertex_normals(m)
    sel = (vn @ d) > facing
    if keep_shape is not None: sel &= ~np.asarray(keep_shape, bool)
    idx = np.where(sel)[0]
    I = trimesh.ray.ray_triangle.RayMeshIntersector(host)
    # cast from slightly behind the vertex so a host surface that already touches it is found
    o = V[idx] - d * 0.02
    loc, ir, _ = I.intersects_location(o, np.tile(d, (len(idx), 1)), multiple_hits=False)
    moved = 0; worst = 0.0
    for p, k in zip(loc, ir):
        v = idx[k]; t = float((p - V[v]) @ d)
        if -0.02 < t - clear <= reach:
            V[v] = V[v] + d * (t - clear); moved += 1; worst = max(worst, abs(t - clear))
    m.vertices = V
    return m, dict(contact_vertices=int(len(idx)), moved=moved, largest_move_m=round(worst, 4))


def give_way(hidden, shown, clear=0.004, near=0.003, dot=0.9):
    """hidden: welded trimesh (closed, outward normals) that must go behind `shown` where they coincide.
    Returns (new hidden mesh, log)."""
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from deform import displace
    V = np.asarray(hidden.vertices, float); vn = _vertex_normals(hidden)
    cp, dist, tri = trimesh.proximity.closest_point(shown, V)
    sn = shown.face_normals[tri]
    sel = (dist < near) & (np.abs((vn * sn).sum(1)) > dot)
    D = np.zeros_like(V); D[sel] = -vn[sel] * clear
    # one ring of neighbours takes part of the move, so the edge of the moved patch does not step
    for _ in range(2):
        nbD = np.zeros_like(D); cnt = np.zeros(len(V))
        for a, b in hidden.edges_unique:
            nbD[a] += D[b]; nbD[b] += D[a]; cnt[a] += 1; cnt[b] += 1
        ring = (~sel) & (cnt > 0) & (np.linalg.norm(nbD, axis=1) > 0)
        D[ring] = 0.5 * nbD[ring] / cnt[ring, None]
    out, lg = displace(hidden, D, pinned=sel)
    lg.update(coincident_vertices=int(sel.sum()), clearance_m=clear)
    return out, lg


def give_behind(hidden, shown, clear=0.003, near=0.003, dot=0.9, depth=0.03, pin=True, rings=2, towards=None):
    """Like give_way, for a shown part with thickness (glass slab, seal): a skin vertex lying on or inside it moves to
    the far side of the whole slab plus `clear`, toward the hidden part's own centre (the cabin side), instead of
    along its own normal. A skin with two layers (outer paint, inner face) then goes behind the slab with both
    layers, rather than its inner layer being pushed out through the glass.
    Returns (new hidden mesh, log)."""
    import sys, os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from deform import displace
    V = np.asarray(hidden.vertices, float); vn = _vertex_normals(hidden)
    cp, dist, tri = trimesh.proximity.closest_point(shown, V)
    sn = shown.face_normals[tri]
    sel = (dist < near) & (np.abs((vn * sn).sum(1)) > dot)
    idx = np.where(sel)[0]
    c = V.mean(0) if towards is None else np.asarray(towards, float)      # the cabin side: the hidden part's centre, or a given point
    u = sn[idx] * np.sign(((c - V[idx]) * sn[idx]).sum(1))[:, None]        # slab normal, pointing to the cabin side
    I = trimesh.ray.ray_triangle.RayMeshIntersector(shown)
    o = V[idx] - u * depth
    loc, ir, _ = I.intersects_location(o, u, multiple_hits=True)
    far = np.full(len(idx), -np.inf)
    for p, k in zip(loc, ir):
        t = float((p - V[idx[k]]) @ u[k])
        if -depth < t < depth: far[k] = max(far[k], t)
    move = np.where(np.isfinite(far), np.maximum(far, 0) + clear, clear)
    D = np.zeros_like(V); D[idx] = u * move[:, None]
    for _ in range(2):
        nbD = np.zeros_like(D); cnt = np.zeros(len(V))
        for a, b in hidden.edges_unique:
            nbD[a] += D[b]; nbD[b] += D[a]; cnt[a] += 1; cnt[b] += 1
        ring = (~sel) & (cnt > 0) & (np.linalg.norm(nbD, axis=1) > 0)
        D[ring] = 0.5 * nbD[ring] / cnt[ring, None]
    out, lg = displace(hidden, D, pinned=sel if pin else None, rings=rings)
    lg.update(coincident_vertices=int(sel.sum()), clearance_m=clear, largest_move_m=round(float(move.max()) if len(move) else 0, 4))
    return out, lg


def tuck_behind(hidden, shown, region, view=(0.0, 0.0, 1.0), clear=0.005, rings=2, reach=0.05):
    """Seam rule (C10, 2026-11-05): where a hidden-side part pokes out ahead of the part that should own the visible
    edge (seen along `view`), move its vertices back along `view` until they sit `clear` behind the shown surface.
    hidden: welded trimesh; shown: trimesh (the owners of the visible edge, concatenated); region(V) -> bool mask of the
    vertices allowed to move. A vertex moves only if a ray along `view` through its (x, y) hits `shown` behind it, so
    nothing outside the shown part's outline is touched, and only pokes up to `reach` deep move. Fold-safe (deform.displace). Returns (mesh, log)."""
    from deform import displace
    V = np.asarray(hidden.vertices, float); d = np.asarray(view, float); d /= np.linalg.norm(d)
    sel = np.where(region(V))[0]
    D = np.zeros_like(V)
    if len(sel):
        ray = trimesh.ray.ray_triangle.RayMeshIntersector(shown)
        o = V[sel] - d * 3.0
        loc, ri, _ = ray.intersects_location(o, np.repeat(d[None], len(sel), 0), multiple_hits=False)
        for p, i in zip(loc, ri):
            v = V[sel[i]]; s = (p - v) @ d          # >0: the shown surface is behind the vertex: the vertex pokes out
            if -clear < s < reach: D[sel[i]] = d * (s + clear)   # only a local poke, never a far surface
    moved = int((np.linalg.norm(D, axis=1) > 0).sum())
    out, lg = displace(hidden, D, rings=rings)
    lg.update(vertices_moved=moved, largest_move_mm=round(1000 * float(np.linalg.norm(D, axis=1).max()), 1))
    return out, lg


def behind_line(hidden, region, line_u, line_w, u_axis=0, w_axis=2, clear=0.005, rings=2, pin_moved=False):
    """Seam built from a shared edge line: every vertex of `hidden` inside `region` that lies ahead of the line
    w = line(u) (smaller w) moves back to line(u) + clear along the w axis; the move is tapered by `displace`
    (fold-safe). line_u / line_w sample the line (sorted by u); outside the samples the line is held flat."""
    from deform import displace
    V = np.asarray(hidden.vertices, float); D = np.zeros_like(V)
    sel = np.where(region(V))[0]
    if len(sel):
        w = np.interp(V[sel, u_axis], line_u, line_w) + clear
        d = w - V[sel, w_axis]; m = d > 0
        D[sel[m], w_axis] = d[m]
    mv = np.linalg.norm(D, axis=1) > 0; moved = int(mv.sum())
    # pin_moved: the moved vertices keep their full move (a hidden flange must end behind the line even where that
    # squeezes it); only the untouched neighbours absorb the taper
    out, lg = displace(hidden, D, rings=rings, pinned=mv if pin_moved else None)
    lg.update(vertices_moved=moved, largest_move_mm=round(1000 * float(np.abs(D).max()), 1))
    return out, lg
