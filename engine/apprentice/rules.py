"""Apprentice geometry rules: each rule is a general detector (and, only where the fix cannot change the intended
shape, an automatic repair). They were derived from owner corrections on the F-350 (see apprentice/corrections/), but
none of them contains F-350 coordinates, part names or dimensions: they read any parts GLB in one coordinate system
(metres, y up).

A rule returns issues: dict(rule, category, parts, where, measure, severity, repairable).
`repair` changes geometry only for issues marked repairable and returns a change log. Everything else goes to the
owner list. Thresholds are module constants so a test can name them."""
import numpy as np
import trimesh
from scipy.spatial import cKDTree
from collections import defaultdict
from .geom import Part, first_hits, refine, scene_mesh, with_material, WHEEL_PREFIX, group_of

PEN_MM = 12.0            # overlap deeper than this is a defect (shallower = seated contact)
FRAG_AREA = 0.005        # m2: a disconnected piece smaller than this, clear of everything by FRAG_GAP, is floating
FRAG_GAP = 0.005         # m
PUSH_FADE = 0.06         # m: the overlap push fades to zero this far from the penetrating region
MOVE_SHARE_MAX = 0.30    # an overlap repair may move at most this share of a part's vertices
ATTACH_GAP = 0.005       # m: a part farther than this from every other part is not attached
SPAN_MAX = 0.5           # ...and may reshape at most this share of the moved part's area
HOLE_PERIM = 0.30        # m: holes up to this perimeter are filled automatically
NEEDLE_ASPECT = 40.0
POCKET_DEPTH = 0.12      # m: a probe that goes this much deeper than its neighbourhood is a gap/slot
PROBE_STEP = 0.03        # m
GROUND_BAND = 0.12       # share of the object's height above its lowest point where side probes are not judged
                         # (the open space under a body is not a defect)
KNIFE_DEG = 160.0        # fold angle beyond which an edge is a knife edge (sheet folded back on itself)
KNIFE_MIN_LEN = 0.02
FACET_DEG = 20.0         # a large face whose neighbours turn this much is a visible facet on a curved panel
FACET_AREA = 0.004       # m2
SYM_P95_MM = 5.0


def _issue(rule, cat, parts, where, measure, severity='defect', repairable=False, **kw):
    d = dict(rule=rule, category=cat, parts=list(parts), where=None if where is None else np.round(np.asarray(where, float), 3).tolist(),
             measure=measure, severity=severity, repairable=repairable); d.update(kw); return d


# ------------------------------------------------------------------ MF-R006 open boundaries (after weld)
def boundary_loops(m):
    e = m.edges_sorted; idx = trimesh.grouping.group_rows(e, require_count=1)
    if not len(idx): return []
    be = e[idx]; adj = defaultdict(list)
    for a, b in be: adj[a].append(b); adj[b].append(a)
    seen = set(); out = []
    for a, b in be:
        if (min(a, b), max(a, b)) in seen: continue
        loop = [a]; prev, cur = a, b
        while True:
            seen.add((min(prev, cur), max(prev, cur))); loop.append(cur)
            nx = [x for x in adj[cur] if x != prev and (min(cur, x), max(cur, x)) not in seen]
            if not nx: break
            prev, cur = cur, nx[0]
            if cur == a: seen.add((min(prev, cur), max(prev, cur))); break
        P = m.vertices[loop]; out.append((len(loop), float(np.linalg.norm(np.diff(np.vstack([P, P[:1]]), axis=0), axis=1).sum()), P.mean(0)))
    return out


def r006_open(parts, **_):
    out = []
    for n, p in parts.items():
        for ne, per, c in boundary_loops(p.welded):
            out.append(_issue('MF-R006', 'open_boundary', [n], c, dict(edges=ne, perimeter_m=round(per, 3)),
                              repairable=per <= HOLE_PERIM))
    return out


def _knives(m):
    if len(m.faces) < 2: return 0
    return int((m.face_adjacency_angles > np.radians(KNIFE_DEG)).sum())


def fix_r006(parts, issues):
    """fill small holes, one welded piece at a time. Transfer-test lesson (Chevy, unseen): a small boundary loop on a
    single-sided panel is the panel's outline, not a hole, and filling it folds a cap back onto the panel (128 new
    knife edges). So a piece is filled only if the fill adds no knife edge and leaves fewer loops."""
    log = []
    for n in sorted({i['parts'][0] for i in issues if i['repairable']}):
        p = parts[n]; pieces = p.welded.split(only_watertight=False, repair=False); out = []; filled = 0; refused = 0
        for c in pieces:
            lb = boundary_loops(c)
            if not lb or min(x[1] for x in lb) > HOLE_PERIM: out.append(c); continue
            w = c.copy(); trimesh.repair.fill_holes(w)
            if len(boundary_loops(w)) < len(lb) and _knives(w) <= _knives(c):
                out.append(w); filled += len(lb) - len(boundary_loops(w))
            else:
                out.append(c); refused += 1
        if filled:
            p.set_mesh(with_material(trimesh.util.concatenate(out), p.mesh))
        log.append(dict(rule='MF-R006', part=n, loops_filled=filled, pieces_refused=refused))
    return log


# ------------------------------------------------------------------ MF-R007 degenerate / needle triangles
def r007_degenerate(parts, **_):
    out = []
    for n, p in parts.items():
        w = p.welded; f = w.faces
        collapsed = (f[:, 0] == f[:, 1]) | (f[:, 1] == f[:, 2]) | (f[:, 0] == f[:, 2])
        area = w.area_faces; zero = collapsed | (area < 1e-12)
        e = np.linalg.norm(w.vertices[f[:, [1, 2, 0]]] - w.vertices[f], axis=2)
        asp = e.max(1) ** 2 / np.maximum(2 * area, 1e-18)
        needles = (~zero) & (asp > NEEDLE_ASPECT)
        if zero.any():
            out.append(_issue('MF-R007', 'degenerate_faces', [n], w.triangles_center[zero].mean(0), dict(count=int(zero.sum())), repairable=True))
        if needles.any():
            out.append(_issue('MF-R007', 'stretched_triangles', [n], w.triangles_center[needles].mean(0),
                              dict(count=int(needles.sum()), worst_aspect=round(float(asp[needles].max()), 1)), severity='warning'))
    return out


def fix_r007(parts, issues):
    log = []
    for i in issues:
        if not i['repairable']: continue
        n = i['parts'][0]; p = parts[n]; w = p.welded.copy(); f = w.faces
        keep = ~((f[:, 0] == f[:, 1]) | (f[:, 1] == f[:, 2]) | (f[:, 0] == f[:, 2]) | (w.area_faces < 1e-12))
        nb = len(boundary_loops(w)); w.update_faces(keep); w.remove_unreferenced_vertices()
        if len(boundary_loops(w)) <= nb:            # removing them must not open the surface
            p.set_mesh(with_material(w, p.mesh)); log.append(dict(rule='MF-R007', part=n, removed=int((~keep).sum())))
    return log


# ------------------------------------------------------------------ MF-R008 floating fragments (judged after weld)
def r008_floating(parts, **_):
    """C6 lesson: 8 'single-face fragments' were really pieces of a welded frame; removing them opened 6 holes.
    So connectivity is judged on the welded mesh, and a piece is floating only if it is also clear of every other
    piece and part."""
    out = []
    allm, idx, names = scene_mesh(parts, skip=())
    tb = allm.triangles.min(1), allm.triangles.max(1)
    for n, p in parts.items():
        if n.startswith(WHEEL_PREFIX): continue
        cs = p.welded.split(only_watertight=False, repair=False)
        if len(cs) < 2: continue
        tot = sum(c.area for c in cs)
        pi = names.index(n)
        for c in cs:
            if c.area >= FRAG_AREA or c.area > 0.02 * tot: continue
            lo, hi = c.bounds[0] - 2 * FRAG_GAP - 0.05, c.bounds[1] + 2 * FRAG_GAP + 0.05
            # only nearby faces of other parts and of this part's other pieces (one global tree per piece was too slow)
            near = (idx != pi) & np.all(tb[1] >= lo, 1) & np.all(tb[0] <= hi, 1)
            ms = [trimesh.Trimesh(allm.triangles[near].reshape(-1, 3), np.arange(near.sum() * 3).reshape(-1, 3), process=False)] if near.any() else []
            for x in cs:
                if x is c: continue
                tn = np.all(x.triangles.max(1) >= lo, 1) & np.all(x.triangles.min(1) <= hi, 1)
                if tn.any(): ms.append(trimesh.Trimesh(x.triangles[tn].reshape(-1, 3), np.arange(tn.sum() * 3).reshape(-1, 3), process=False))
            d = trimesh.proximity.closest_point(trimesh.util.concatenate(ms), c.vertices)[1].min() if ms else np.inf
            if d > FRAG_GAP:
                out.append(_issue('MF-R008', 'floating_fragment', [n], c.centroid, dict(area_m2=round(float(c.area), 5), clearance_mm=round(float(d) * 1000, 1)),
                                  repairable=True, faces=int(len(c.faces))))
    return out


def fix_r008(parts, issues):
    log = []
    by = defaultdict(list)
    for i in issues:
        if i['repairable']: by[i['parts'][0]].append(np.array(i['where']))
    for n, cents in by.items():
        p = parts[n]; cs = p.welded.split(only_watertight=False, repair=False)
        keep = [c for c in cs if not any(np.linalg.norm(c.centroid - w) < 1e-3 for w in cents)]
        if len(keep) < len(cs):
            p.set_mesh(with_material(trimesh.util.concatenate(keep), p.mesh)); log.append(dict(rule='MF-R008', part=n, removed=len(cs) - len(keep)))
    return log


# ------------------------------------------------------------------ MF-R009 overlaps, both directions
def visible_share(parts, step=0.02):
    """probe hits per square metre for each part from the six axis views: how much of a part an observer can see"""
    M, idx, names = scene_mesh(parts)
    lo, hi = M.bounds; hits = np.zeros(len(names))
    for ax in range(3):
        u, w = [k for k in range(3) if k != ax]
        gu, gw = np.meshgrid(np.arange(lo[u], hi[u], step), np.arange(lo[w], hi[w], step))
        for sgn in (1, -1):
            o = np.zeros((gu.size, 3)); o[:, u] = gu.ravel(); o[:, w] = gw.ravel(); o[:, ax] = (lo[ax] - 1) if sgn > 0 else (hi[ax] + 1)
            d = np.zeros_like(o); d[:, ax] = sgn
            tri, _ = first_hits(M, o, d); np.add.at(hits, idx[tri[tri >= 0]], 1)
    return {n: hits[i] * step * step / max(parts[n].mesh.area, 1e-9) for i, n in enumerate(names)}


def pair_depth(na, ma, nb, mb, n=300):
    """deepest penetration between two closed meshes, sampled both ways: (inside part, outer part, depth m, point, share)"""
    best = None
    for (xa, mx), (xb, my) in (((na, ma), (nb, mb)), ((nb, mb), (na, ma))):
        pts, _ = trimesh.sample.sample_surface_even(mx, n, seed=1)
        try:
            ins = my.contains(pts)
        except Exception:
            continue
        if ins.mean() <= 0.02: continue
        d = trimesh.proximity.closest_point(my, pts[ins])[1]
        if best is None or d.max() > best[2]: best = (xa, xb, float(d.max()), pts[ins][np.argmax(d)], float(ins.mean()))
    return best


def r009_overlap(parts, locked=(), **_):
    """C5 lesson: a one-way sample (A inside B) depends on part order and missed 19-25 mm overlaps. Both directions
    are sampled and the deeper one is reported."""
    vis = None
    closed = [(n, p.welded) for n, p in parts.items() if p.welded.is_watertight and len(p.welded.faces) > 20 and not n.startswith(WHEEL_PREFIX)]
    out = []
    for i, (na, ma) in enumerate(closed):
        for nb, mb in closed[i + 1:]:
            if group_of(na) == group_of(nb): continue
            if not (np.all(ma.bounds[0] < mb.bounds[1]) and np.all(mb.bounds[0] < ma.bounds[1])): continue
            best = pair_depth(na, ma, nb, mb)
            if best and best[2] * 1000 > PEN_MM:
                a, b = best[0], best[1]
                # the part that gives way is the one an observer sees less of (C6 lesson: lower the hidden lamp
                # housing, not the visible fender top); a tie goes to the smaller part; a locked part never moves
                vis = vis if vis is not None else visible_share(parts)
                va, vb = vis.get(a, 0.0), vis.get(b, 0.0)
                if abs(va - vb) < 0.05 * max(va, vb, 1e-9):
                    va, vb = abs(parts[a].welded.volume), abs(parts[b].welded.volume)
                mover = a if va <= vb else b
                if mover in locked: mover = b if mover == a else a
                out.append(_issue('MF-R009', 'overlap', [a, b], best[3], dict(depth_mm=round(best[2] * 1000, 1), share_inside=round(best[4], 3)),
                                  repairable=best[2] < 0.035 and mover not in locked, mover=mover))
    return out


def _push(v, sel_pts, nrm, need):
    """move vertices by need*nrm with a smoothstep falloff over PUSH_FADE around sel_pts (shape-preserving: a dent or
    a lift, never a projection that flattens the region into slivers)"""
    r = cKDTree(sel_pts).query(v)[0]; t = np.clip(1 - r / PUSH_FADE, 0, 1)
    return v + np.outer(t * t * (3 - 2 * t) * need, nrm)


def fix_r009(parts, issues):
    """separate two overlapping closed parts by moving the less visible one (see r009_overlap). Two cases:
    - the mover's surface is inside the other part: lift that region out along the other part's outward normal;
    - the other part's surface is inside the mover: dent the mover inward under it (C6: housing lowered under fender).
    The region is refined first (large faces cannot follow a local push, C6 housing lesson), the push fades out
    smoothly, and the result is checked: no new collapsed faces, holes or slivers, else the repair is undone."""
    log = []
    for i in issues:
        if not i['repairable']: continue
        a, b = i['parts']; mv = i['mover']; other = b if mv == a else a
        P = parts[mv]; O = parts[other].welded; m0 = P.welded
        Om = O; Mm = m0
        a_in = O.contains(m0.vertices); b_in = m0.contains(O.vertices)
        share = max(a_in.mean(), b_in.mean())
        pen = np.vstack([m0.vertices[a_in], O.vertices[b_in], np.atleast_2d(i['where'])])
        if share > MOVE_SHARE_MAX:
            # C5 lesson (brake-light frame filling the cab glass): when much of one part is inside the other, it is a
            # misplaced or wrong part, not a seating error. It goes to the owner.
            log.append(dict(rule='MF-R009', moved=None, part=mv, out_of=other, refused='much of one part is inside the other: misplaced or wrong part',
                            share_inside=round(float(share), 3), depth_before_mm=i['measure']['depth_mm'])); continue
        lo, hi = pen.min(0) - PUSH_FADE, pen.max(0) + PUSH_FADE
        m = refine(m0, lambda c: np.all((c > lo) & (c < hi), axis=1), 0.02)
        v0 = m.vertices.copy(); cands = []
        # (1) lift: the mover's surface is inside the other part, push it out along the other part's outward normal
        v = v0.copy(); n1 = 0
        for _ in range(3):
            ins = O.contains(v)
            if not ins.any(): break
            cp, d, tri = trimesh.proximity.closest_point(O, v[ins])
            nrm = O.face_normals[tri].mean(0); nrm /= np.linalg.norm(nrm) + 1e-12
            v = _push(v, v[ins], nrm, float(((cp - v[ins]) @ nrm).max()) + 0.003); n1 += int(ins.sum())
        if n1: cands.append(('lift', v, n1))
        # (2) clamp: the other part passes through the mover (a panel edge through a hidden housing, C6). Along each
        # axis direction, mover vertices beyond the other part's near side come back to 3 mm short of it, fading out
        # sideways over PUSH_FADE.
        pin = np.vstack([O.vertices, trimesh.sample.sample_surface_even(O, 4000, seed=2)[0]])
        pin = pin[m0.contains(pin)]
        if len(pin):
            for ax in range(3):
                for sg in (1, -1):
                    d = np.zeros(3); d[ax] = sg; u = [k for k in range(3) if k != ax]
                    lim = float((pin @ d).min()) - 0.003
                    r = cKDTree(pin[:, u]).query(v0[:, u])[0]; t = np.clip(1 - r / PUSH_FADE, 0, 1)
                    h = v0 @ d; wgt = t * t * (3 - 2 * t); top = float(h[wgt > 0.99].max()) if (wgt > 0.99).any() else lim
                    if top <= lim: continue
                    # compress, do not flatten: heights from base to top are scaled into base..lim, so the walls get
                    # shorter but keep their triangle order (a hard clamp collapses the top row into slivers)
                    base = lim - 2 * (top - lim); sc = (lim - base) / (top - base)
                    over = np.where(h > base, (h - base) * (1 - sc), 0) * wgt
                    if over.max() > 0: cands.append((f'clamp {"+-"[sg < 0]}{"xyz"[ax]}', v0 - np.outer(over, d), int((over > 1e-4).sum())))
        ok = []
        for how, vv, k in cands:
            aft = pair_depth(mv, trimesh.Trimesh(vv, m.faces, process=False), other, O)
            if aft is None or aft[2] * 1000 <= PEN_MM: ok.append((float(np.linalg.norm(vv - v0, axis=1).max()), how, vv, k))
        if not ok:
            log.append(dict(rule='MF-R009', moved=None, part=mv, out_of=other, refused='no lift or clamp clears the overlap',
                            depth_before_mm=i['measure']['depth_mm'])); continue
        _, how, v, moved = min(ok, key=lambda x: x[0])
        mm = trimesh.Trimesh(v, m.faces, process=False)
        sh = np.linalg.norm(v - m.vertices, axis=1) > 0.001
        moved_area = float(m.area_faces[sh[m.faces].any(1)].sum() / max(m.area, 1e-12))
        if moved_area > SPAN_MAX:
            log.append(dict(rule='MF-R009', moved=None, part=mv, out_of=other, refused='the repair would reshape most of the part',
                            moved_area_share=round(moved_area, 2), depth_before_mm=i['measure']['depth_mm'])); continue
        q0, q1 = _quality(m), _quality(mm)        # judged against the refined copy: refinement alone does not change shape
        if q1['degenerate'] > q0['degenerate'] or q1['open_loops'] > q0['open_loops'] or q1['needles'] > q0['needles'] * 1.1 + 10:
            log.append(dict(rule='MF-R009', moved=None, part=mv, out_of=other, refused='repair would damage the mesh', before=q0, after=q1,
                            depth_before_mm=i['measure']['depth_mm'])); continue
        P.set_mesh(with_material(mm, P.mesh))
        log.append(dict(rule='MF-R009', moved=mv, out_of=other, how=how, vertices_moved=moved, faces_added=int(len(m.faces) - len(m0.faces)), depth_before_mm=i['measure']['depth_mm'],
                        max_shift_mm=round(float(np.linalg.norm(v - m.vertices, axis=1).max()) * 1000, 1), quality=q1))
    return log


def _quality(m):
    """mesh-damage guard used by every geometric repair: a repair that adds collapsed faces, holes or slivers is undone"""
    f = m.faces; a = m.area_faces
    zero = (f[:, 0] == f[:, 1]) | (f[:, 1] == f[:, 2]) | (f[:, 0] == f[:, 2]) | (a < 1e-10)
    e = np.linalg.norm(m.vertices[f[:, [1, 2, 0]]] - m.vertices[f], axis=2)
    asp = e.max(1) ** 2 / np.maximum(2 * a, 1e-18)
    return dict(degenerate=int(zero.sum()), needles=int(((~zero) & (asp > NEEDLE_ASPECT)).sum()), open_loops=len(boundary_loops(m)))


# ------------------------------------------------------------------ MF-R010 inverted closed parts
def r010_inverted(parts, **_):
    return [_issue('MF-R010', 'inverted_normals', [n], p.welded.centroid, dict(volume_m3=round(float(p.welded.volume), 6)), repairable=True)
            for n, p in parts.items() if p.welded.is_watertight and p.welded.volume < 0]


def fix_r010(parts, issues):
    log = []
    for i in issues:
        n = i['parts'][0]; w = parts[n].welded.copy(); w.invert(); parts[n].set_mesh(with_material(w, parts[n].mesh)); log.append(dict(rule='MF-R010', part=n))
    return log


# ------------------------------------------------------------------ MF-R011 gaps, slots and see-through holes
def r011_gaps(parts, views=('front', 'left', 'right', 'top', 'rear'), **_):
    """probe the assembled object with parallel rays on a grid from each view. A probe that runs POCKET_DEPTH deeper
    than the median of its eight neighbours (all of which hit) looks into a slot or pocket between panels; a probe
    that hits nothing while its four direct neighbours hit is a see-through hole. Wheels are kept in the probe (they
    are what you see through a wheel arch) and any cluster touching a wheel is dropped: wheel arches are meant to be
    open. This was learned from C6: the slot under each headlamp, the lamp-to-flare pocket, the flare leg's gap."""
    M, idx, names = scene_mesh(parts)
    lo, hi = M.bounds; ctr = (lo + hi) / 2; span = hi - lo
    wheel_idx = {i for i, n in enumerate(names) if n.startswith(WHEEL_PREFIX)}
    axes = {'front': (2, -1), 'rear': (2, 1), 'left': (0, -1), 'right': (0, 1), 'top': (1, 1)}
    out = []
    for v in views:
        ax, sgn = axes[v]; o_ax = [k for k in range(3) if k != ax]
        u = np.arange(lo[o_ax[0]] + PROBE_STEP / 2, hi[o_ax[0]], PROBE_STEP); w = np.arange(lo[o_ax[1]] + PROBE_STEP / 2, hi[o_ax[1]], PROBE_STEP)
        U, Wg = np.meshgrid(u, w, indexing='ij'); O = np.zeros(U.shape + (3,))
        O[..., o_ax[0]] = U; O[..., o_ax[1]] = Wg; O[..., ax] = ctr[ax] + sgn * (span[ax] / 2 + 1.0)
        D = np.zeros(3); D[ax] = -sgn
        tri, pts = first_hits(M, O.reshape(-1, 3), np.tile(D, (O.shape[0] * O.shape[1], 1)))
        depth = np.where(tri >= 0, np.abs(pts[:, ax] - O.reshape(-1, 3)[:, ax]), np.nan).reshape(U.shape)
        part = np.where(tri >= 0, idx[np.maximum(tri, 0)], -1).reshape(U.shape)
        hit = ~np.isnan(depth); flag = np.zeros(U.shape, bool); thru = np.zeros(U.shape, bool)
        for i in range(1, U.shape[0] - 1):
            for j in range(1, U.shape[1] - 1):
                nb = depth[i - 1:i + 2, j - 1:j + 2].copy(); nb[1, 1] = np.nan
                if np.isnan(nb).sum() > 1: continue
                if hit[i, j]:
                    ref = np.nanmedian(nb)
                    if 2 <= i < U.shape[0] - 2 and 2 <= j < U.shape[1] - 2:     # the 5x5 ring also sees slots 2 probes wide
                        ring = depth[i - 2:i + 3, j - 2:j + 3].copy(); ring[1:4, 1:4] = np.nan
                        if np.isnan(ring).sum() <= 9 + 2: ref = min(ref, np.nanmedian(ring))
                    if depth[i, j] - ref > POCKET_DEPTH: flag[i, j] = True
                elif hit[i - 1, j] and hit[i + 1, j] and hit[i, j - 1] and hit[i, j + 1]:
                    thru[i, j] = True
        from scipy import ndimage
        if ax != 1:   # horizontal probes: ignore the band just above the ground
            yv = U if o_ax[0] == 1 else Wg
            low = yv < lo[1] + GROUND_BAND * span[1]; flag[low] = False; thru[low] = False
        lab, nlab = ndimage.label(flag | thru)
        for k in range(1, nlab + 1):
            cells = lab == k
            ii, jj = np.where(ndimage.binary_dilation(cells, iterations=1))
            border = {names[q] for q in part[ii, jj] if q >= 0}
            if any(part[ii, jj][x] in wheel_idx for x in range(len(ii)) if part[ii, jj][x] >= 0): continue
            c = np.zeros(3); c[o_ax[0]] = U[cells].mean(); c[o_ax[1]] = Wg[cells].mean(); c[ax] = ctr[ax] + sgn * span[ax] / 2
            ext = float(np.nanmax(np.where(cells, depth, np.nan)) - np.nanmedian(depth[ii, jj])) if flag[cells].any() else None
            minor = cells.sum() == 1 and not thru[cells].any() and (ext is None or ext < 0.05)   # one probe on an outline edge
            out.append(_issue('MF-R011', 'see_through' if thru[cells].any() else 'gap_pocket', sorted(border), c,
                              dict(view=v, cells=int(cells.sum()), area_cm2=round(float(cells.sum()) * PROBE_STEP ** 2 * 1e4, 1),
                                   extra_depth_m=None if ext is None else round(ext, 3)), severity='note' if minor else 'defect'))
    return out


# ------------------------------------------------------------------ MF-R012 knife edges (projecting strips, flaps)
def r012_knife(parts, **_):
    """a thin sheet or wedge sticking out of a panel shows as edges whose two faces fold back on each other (dihedral
    beyond KNIFE_DEG). Reported per part as clusters with their length; flag only (the intended surface is unknown)."""
    out = []
    for n, p in parts.items():
        if n.startswith(WHEEL_PREFIX): continue
        w = p.welded
        if len(w.faces) < 2: continue
        ang = np.degrees(w.face_adjacency_angles)
        sel = ang > KNIFE_DEG
        if not sel.any(): continue
        e = w.face_adjacency_edges[sel]; L = np.linalg.norm(w.vertices[e[:, 0]] - w.vertices[e[:, 1]], axis=1)
        keep = L > KNIFE_MIN_LEN
        if not keep.any(): continue
        mids = w.vertices[e[keep]].mean(1)
        # cluster edges within 5 cm
        from scipy.cluster.hierarchy import fcluster, linkage
        lab = fcluster(linkage(mids, 'single'), 0.05, 'distance') if len(mids) > 1 else np.array([1])
        for k in np.unique(lab):
            s = lab == k
            out.append(_issue('MF-R012', 'knife_edge', [n], mids[s].mean(0), dict(edges=int(s.sum()), length_m=round(float(L[keep][s].sum()), 3)), severity='warning'))
    return out


# ------------------------------------------------------------------ MF-R013 unchanged parts stay unchanged
def _same_shape(a, b, tol=1e-5):
    """hash rounding can flip on float noise from a file round trip (C7: wheels under a parent frame moved 0.2 um and
    changed hash); equal topology and every vertex within 10 um counts as unchanged"""
    va, vb = np.asarray(a.mesh.vertices), np.asarray(b.mesh.vertices)
    if va.shape != vb.shape or len(a.mesh.faces) != len(b.mesh.faces): return False
    return bool(np.abs(va - vb).max() < tol and np.array_equal(np.asarray(a.mesh.faces), np.asarray(b.mesh.faces)))


def r013_unchanged(parts, baseline=None, change_set=None, **_):
    """C4 lesson (design drift) and the owner's 'unwanted changes to previously correct geometry': any part outside the
    declared change set whose geometry hash differs from the baseline is an unwanted change. Repair = restore it."""
    if baseline is None or change_set is None: return []
    out = []
    import fnmatch
    inset = lambda n: any(fnmatch.fnmatch(n, pat) for pat in change_set)
    for n, p in parts.items():
        if inset(n): continue
        if n not in baseline:
            out.append(_issue('MF-R013', 'unexpected_new_part', [n], p.welded.centroid, {}, severity='defect'))
        elif baseline[n].ghash() != p.ghash() and not _same_shape(baseline[n], p):
            out.append(_issue('MF-R013', 'unwanted_change', [n], p.welded.centroid, {}, repairable=True))
    for n in baseline:
        if n not in parts and not inset(n):
            out.append(_issue('MF-R013', 'unexpected_removal', [n], baseline[n].welded.centroid, {}, repairable=True))
    return out


def fix_r013(parts, issues, baseline=None, **_):
    log = []
    for i in issues:
        if not i['repairable']: continue
        n = i['parts'][0]; parts[n] = Part(n, baseline[n].mesh.copy(), parent=baseline[n].parent); log.append(dict(rule='MF-R013', restored=n, kind=i['category']))
    return log


# ------------------------------------------------------------------ MF-R014 left/right pairs
def _pairs(names):
    import re
    pairs = []
    for n in names:
        for a, b in (('_L', '_R'), ('L_', 'R_'), ('FL', 'FR'), ('RL', 'RR')):
            if a in n:
                m = n.replace(a, b, 1)
                if m in names and (n, m) not in pairs: pairs.append((n, m))
    return pairs


def r014_symmetry(parts, asymmetric=(), **_):
    out = []
    for a, b in _pairs(list(parts)):
        if a.startswith(WHEEL_PREFIX) or a in asymmetric or b in asymmetric: continue
        A, B = parts[a].welded, parts[b].welded
        if not len(A.faces) or not len(B.faces): continue
        pa, _ = trimesh.sample.sample_surface(A, 600, seed=2); pa[:, 0] *= -1
        d = trimesh.proximity.closest_point(B, pa)[1] * 1000
        p95 = float(np.percentile(d, 95))
        if p95 > SYM_P95_MM:
            out.append(_issue('MF-R014', 'asymmetric_pair', [a, b], A.centroid, dict(p95_mm=round(p95, 1)), severity='warning'))
    return out


# ------------------------------------------------------------------ MF-R015 visible facets on curved panels
def r015_facets(parts, **_):
    """large flat triangles whose neighbours turn sharply read as 'oversized triangular surfaces' on a curved panel
    (A-pillar lesson). Hard creases (> 60 deg) are deliberate and ignored."""
    out = []
    for n, p in parts.items():
        if n.startswith(WHEEL_PREFIX): continue
        w = p.welded
        if len(w.faces) < 4: continue
        ang = np.degrees(w.face_adjacency_angles); fa = w.face_adjacency
        soft = (ang > FACET_DEG) & (ang < 60)
        big = w.area_faces > FACET_AREA
        cand = np.zeros(len(w.faces), int)
        np.add.at(cand, fa[soft][:, 0], 1); np.add.at(cand, fa[soft][:, 1], 1)
        bad = big & (cand >= 2)
        if bad.sum() >= 2:
            out.append(_issue('MF-R015', 'coarse_facets', [n], w.triangles_center[bad].mean(0),
                              dict(faces=int(bad.sum()), area_m2=round(float(w.area_faces[bad].sum()), 3)), severity='warning'))
    return out


# ------------------------------------------------------------------ MF-R016 parts attached to nothing
def r016_detached(parts, **_):
    """C7 brief ('mirror assemblies must attach to both doors', 'disconnected-looking geometry'): a whole part whose
    nearest point to every other part is more than ATTACH_GAP away is not mounted. Wheels are exempt (they hang
    from their hubs in the game). Not repaired: where a part should attach is a design decision."""
    out = []
    allm, idx, names = scene_mesh(parts)
    tb = allm.triangles.min(1), allm.triangles.max(1)
    for k, n in enumerate(names):
        if n.startswith(WHEEL_PREFIX): continue
        w = parts[n].welded
        if not len(w.faces): continue
        lo, hi = w.bounds[0] - 0.2, w.bounds[1] + 0.2
        near = (idx != k) & np.all(tb[1] >= lo, 1) & np.all(tb[0] <= hi, 1)
        if not near.any():
            out.append(_issue('MF-R016', 'detached_part', [n], w.centroid, dict(gap_mm='>200'))); continue
        o = trimesh.Trimesh(allm.triangles[near].reshape(-1, 3), np.arange(near.sum() * 3).reshape(-1, 3), process=False)
        pts = np.vstack([w.vertices, trimesh.sample.sample_surface(w, 400, seed=3)[0]])
        g = float(trimesh.proximity.closest_point(o, pts)[1].min())
        if g > ATTACH_GAP:
            out.append(_issue('MF-R016', 'detached_part', [n], w.centroid, dict(gap_mm=round(g * 1000, 1))))
    return out


RULES = [  # (id, detector, repair or None, what it was learned from)
    ('MF-R006', r006_open, fix_r006),
    ('MF-R007', r007_degenerate, fix_r007),
    ('MF-R008', r008_floating, fix_r008),
    ('MF-R009', r009_overlap, fix_r009),
    ('MF-R010', r010_inverted, fix_r010),
    ('MF-R011', r011_gaps, None),
    ('MF-R012', r012_knife, None),
    ('MF-R013', r013_unchanged, fix_r013),
    ('MF-R014', r014_symmetry, None),
    ('MF-R015', r015_facets, None),
    ('MF-R016', r016_detached, None),
]


# ------------------------------------------------------------------ MF-R017 coincident surfaces (z-fighting)
COIN_GAP = 0.003         # m: two different parts' surfaces closer than this, facing the same way, show as one flickering
COIN_DOT = 0.9           # surface (the renderer cannot tell which is in front): the F-350 "V" in the front door glass
COIN_AREA = 0.002        # m2 (20 cm2): smaller patches are seated contact edges, not a visible defect
COIN_PER = 5e-4          # m2 per sample (5 cm2)


def _bary_sets(kmax=24):
    """fixed barycentric sample sets with 1..kmax points (low-discrepancy, the same in every run)"""
    out = [np.zeros((0, 3))]
    for k in range(1, kmax + 1):
        i = np.arange(k) + 0.5
        r1 = (i / k); r2 = (i * 0.6180339887) % 1.0; s = np.sqrt(r1)
        out.append(np.c_[1 - s, s * (1 - r2), s * r2])
    return out


_BARY = _bary_sets()


def r017_coincident(parts, **_):
    """F-350 lesson (register F350-D007, C6 to C8): the door skin and the door glass lay within a millimetre of each
    other over a V-shaped patch, so the paint showed through the glass. Sample every part's surface; a sample whose
    nearest point on ANOTHER part is closer than COIN_GAP, with the two faces pointing the same way, is coincident.
    Patches over COIN_AREA are reported per part pair. Flag only: which surface should give way is a design call."""
    allm, idx, names = scene_mesh(parts)
    keep = np.array([not names[i].startswith(WHEEL_PREFIX) for i in idx])
    if not keep.any(): return []
    area = allm.area_faces * keep
    per = COIN_PER                                     # m2 per sample, fixed (not scaled by the scene)
    # deterministic samples: each face gets k fixed barycentric points (k from its area), so an unchanged face gives
    # the same samples in every candidate and a comparison against a baseline is not disturbed by sampling noise
    k = np.clip(np.round(area / per).astype(int), 0, len(_BARY) - 1); k[(area > 0) & (k == 0)] = 1
    fis, pts, wts = [], [], []
    for kk in np.unique(k[k > 0]):
        f = np.where(k == kk)[0]; B = _BARY[kk]; T = allm.triangles[f]
        P = np.einsum('ij,fjk->fik', B, T).reshape(-1, 3)
        pts.append(P); fis.append(np.repeat(f, len(B))); wts.append(np.repeat(area[f] / len(B), len(B)))
    if not pts: return []
    fi = np.concatenate(fis); pts = np.vstack(pts); wt = np.concatenate(wts)
    tc = cKDTree(allm.triangles_center); out = []
    hits = defaultdict(list)
    fn = allm.face_normals
    for b0 in range(0, len(pts), 4000):                # in batches: a dense scan must not hold every neighbour list at once
        near = tc.query_ball_point(pts[b0:b0 + 4000], 0.08)
        for kb, cand in enumerate(near):
            k = b0 + kb
            own = idx[fi[k]]; cand = [c for c in cand if idx[c] != own and keep[c]]
            if not cand: continue
            tri = allm.triangles[cand]
            cp = trimesh.triangles.closest_point(tri, np.repeat(pts[k][None], len(cand), 0))
            d = np.linalg.norm(cp - pts[k], axis=1); j = int(np.argmin(d))
            if d[j] < COIN_GAP and fn[cand[j]] @ fn[fi[k]] > COIN_DOT:
                hits[tuple(sorted((names[own], names[idx[cand[j]]])))].append((pts[k], wt[k]))
    for pair, H in hits.items():
        P = np.array([h[0] for h in H]); Wt = np.array([h[1] for h in H]); a = Wt.sum() / 2   # sampled from both sides
        if a < COIN_AREA: continue
        # single-linkage clusters cut at 5 cm, as connected components of the 5 cm neighbour graph (the same
        # clusters as scipy linkage + fcluster, without its n^2 distance matrix)
        from scipy.sparse import coo_matrix
        from scipy.sparse.csgraph import connected_components
        pr = cKDTree(P).query_pairs(0.05, output_type='ndarray')
        G = coo_matrix((np.ones(len(pr)), (pr[:, 0], pr[:, 1])), shape=(len(P), len(P))) if len(pr) else coo_matrix((len(P), len(P)))
        lab = connected_components(G, directed=False)[1]
        for c in np.unique(lab):
            q = P[lab == c]; ac = Wt[lab == c].sum() / 2
            if ac < COIN_AREA: continue
            out.append(_issue('MF-R017', 'coincident_surfaces', list(pair), q.mean(0),
                              dict(area_cm2=round(ac * 1e4, 1), span_m=np.round(q.max(0) - q.min(0), 3).tolist()), severity='defect'))
    return out


RULES.append(('MF-R017', r017_coincident, None))
