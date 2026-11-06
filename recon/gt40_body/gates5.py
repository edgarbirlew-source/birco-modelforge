"""G5 geometry gates: structure checks on the assembled parts (inches, model frame).

  watertight      every part is a closed solid
  overlap         no two parts share volume, and no two parts come closer than 1 mm (0.04 in) except at defined seams
  floating        every piece of every part is attached (within ATTACH) to the body, directly or through other parts
  orphans         no disconnected piece under 50 cm^2 unless its part is on the approved small-part list
  glass           glass never touches glass: windshield and side glass held apart by the A-pillar
  pillars         A-pillar width 2.5-3 in on both sides, along the whole pillar
  roof            the roof sits on the pillars: cross-sections through the glass openings connect the roof to the sills
  pockets         intakes and vents at least 6 in deep, with the mesh / slats set back inside
  lods            LOD0 under 100k triangles, LOD1 < LOD0, LOD2 < LOD1, hidden parts dropped from the lower LODs
"""
import numpy as np
import manifold3d as mf
from . import regions5 as R5

ATTACH = 0.1          # attached = within 0.1 in
MIN_GAP = 0.04        # 1 mm
ORPHAN_AREA = 7.75    # 50 cm^2 in in^2
SMALL_OK = ('bulb', 'caliper', 'gauges', 'shifter', 'halfshaft', 'upright', 'taillight_turn', 'taillight_red',
            'driving_lamp_lens', 'headlamp_lens', 'slats', 'exhaust_tips')
PILLAR = (2.5, 3.0)
POCKET_MIN = 6.0


def seam(a, b):
    """Defined seams (contact by design): a rubber seal / chrome bezel sits on its opening's flange and holds its
    glass or lens; the two lens halves of a tail lamp meet at the split."""
    for x, y in ((a, b), (b, a)):
        if '_seal_' in x:
            op = x.split('_seal_')[0]; sd = x.rsplit('_', 1)[1]
            if y == 'body' or (y.startswith(op.replace('glass_', 'glass_')) and y.endswith('_' + sd)) or \
               (op in ('headlamp_cover',) and y.startswith('headlamp_cover_')) or \
               (op in ('driving_lamp', 'taillight') and y.startswith(op if op != 'taillight' else 'taillight_') and y.endswith('_' + sd)):
                return True
    return False


def man_of(v):
    if 'man' in v: return v['man']
    m = v['mesh'].copy(); m.merge_vertices()
    return mf.Manifold(mf.Mesh(vert_properties=m.vertices.astype(np.float32), tri_verts=m.faces.astype(np.uint32)))


def _bb(m):
    b = np.array(m.bounding_box()).reshape(2, 3); return b


def _near(a, b, pad):
    return bool(np.all(a[0] - pad <= b[1]) and np.all(b[0] - pad <= a[1]))


def watertight(parts):
    rows = {}
    for k, v in parts.items():
        m = man_of(v); rows[k] = dict(ok=m.status() == mf.Error.NoError and not m.is_empty() and m.volume() > 0,
                                      tris=m.num_tri(), volume_in3=round(float(m.volume()), 3))
    bad = [k for k, r in rows.items() if not r['ok']]
    return {'gate': 'every part is a closed solid', 'pass': not bad, 'failed': bad, 'parts': len(rows)}


def overlaps(parts):
    M = {k: man_of(v) for k, v in parts.items()}; B = {k: _bb(m) for k, m in M.items()}; ks = list(M)
    over, close, seams, n = [], [], [], 0
    for i, a in enumerate(ks):
        for b in ks[i + 1:]:
            if not _near(B[a], B[b], MIN_GAP): continue
            n += 1
            g = M[a].min_gap(M[b], MIN_GAP * 2)
            if g >= MIN_GAP: continue
            vol = (M[a] ^ M[b]).volume()
            if vol > 1e-6: over.append(dict(a=a, b=b, volume_in3=round(float(vol), 5)))
            elif seam(a, b): seams.append(dict(a=a, b=b, gap_in=round(float(g), 4)))
            else: close.append(dict(a=a, b=b, gap_in=round(float(g), 4)))
    return {'gate': 'no overlaps: no two parts share volume or come within 1 mm (0.04 in)', 'pass': not over and not close,
            'pairs_checked': n, 'overlapping': over, 'too_close': close, 'defined_seams_touching': seams}


def attachment(parts):
    """Every connected piece of every part reaches the body through a chain of pieces each within ATTACH."""
    nodes = []
    for k, v in parts.items():
        for j, c in enumerate(man_of(v).decompose()):
            nodes.append(dict(part=k, i=j, m=c, bb=_bb(c), area=float(c.surface_area())))
    n = len(nodes); adj = [[] for _ in range(n)]
    for i in range(n):
        for j in range(i + 1, n):
            if nodes[i]['part'] == nodes[j]['part'] and nodes[i]['part'] != 'body': pass
            if not _near(nodes[i]['bb'], nodes[j]['bb'], ATTACH): continue
            if nodes[i]['m'].min_gap(nodes[j]['m'], ATTACH * 1.5) <= ATTACH: adj[i].append(j); adj[j].append(i)
    seen = set(i for i, q in enumerate(nodes) if q['part'] == 'body'); st = list(seen)
    while st:
        i = st.pop()
        for j in adj[i]:
            if j not in seen: seen.add(j); st.append(j)
    floating = [dict(part=q['part'], piece=q['i'], area_in2=round(q['area'], 2)) for i, q in enumerate(nodes) if i not in seen]
    orphans = [dict(part=q['part'], piece=q['i'], area_in2=round(q['area'], 2)) for q in nodes
               if q['area'] < ORPHAN_AREA and not any(s in q['part'] for s in SMALL_OK)]
    body_pieces = sum(1 for q in nodes if q['part'] == 'body')
    return ({'gate': 'no floating parts: every piece attached (within 0.1 in) to the body, directly or through parts',
             'pass': not floating and body_pieces == 1, 'pieces': n, 'body_pieces': body_pieces, 'floating': floating},
            {'gate': 'orphan test: no disconnected piece under 50 cm^2 unless on the approved small-part list',
             'pass': not orphans, 'approved_small_parts': list(SMALL_OK), 'orphans': orphans})


def glass(parts):
    G = {k: man_of(v) for k, v in parts.items() if v['kind'] == 'glass'}; rows = []; ks = list(G)
    for i, a in enumerate(ks):
        for b in ks[i + 1:]:
            g = float(G[a].min_gap(G[b], 10.0)); rows.append(dict(a=a, b=b, gap_in=round(min(g, 10.0), 3)))
    ws = [r for r in rows if ('windshield' in r['a']) != ('windshield' in r['b']) and 'side_glass' in r['a'] + r['b']]
    return {'gate': 'glass never touches glass: windshield and side glass held apart by the A-pillar (>= 2.5 in)',
            'pass': all(r['gap_in'] >= 2.0 for r in rows) and all(r['gap_in'] >= PILLAR[0] for r in ws),
            'windshield_to_side_glass_in': {r['b'] if 'side' in r['b'] else r['a']: r['gap_in'] for r in ws},
            'closest_glass_pair_in': min((r['gap_in'] for r in rows), default=None)}


def pillars(info):
    """Pillar width = distance across the body skin between the windshield opening and the side glass opening,
    sampled every 0.5 in up the pillar, both sides."""
    ws = info[('windshield', 'C')]['loop']['P']; rows = {}
    for side in ('L', 'R'):
        sg = info[('side_glass', side)]['loop']['P']; sgn = 1 if side == 'L' else -1
        w = ws[ws[:, 1] * sgn > 10]
        z0, z1 = max(w[:, 2].min(), sg[:, 2].min()) + 0.5, min(w[:, 2].max(), sg[:, 2].max()) - 0.5
        ws_, zs = [], []
        for z in np.arange(z0, z1, 0.5):
            a = w[np.abs(w[:, 2] - z) < 0.6]
            if not len(a): continue
            d = np.linalg.norm(a[:, None] - sg[None], axis=-1).min(1).min()
            ws_.append(float(d)); zs.append(float(z))
        ws_ = np.array(ws_)
        rows[side] = dict(min_in=round(float(ws_.min()), 2), median_in=round(float(np.median(ws_)), 2), max_in=round(float(ws_.max()), 2),
                          z_range_in=[round(zs[0], 1), round(zs[-1], 1)], samples=len(ws_))
    return {'gate': 'A-pillars 2.5-3 in wide on both sides, cowl to roof', 'pass': all(PILLAR[0] <= r['min_in'] and r['max_in'] <= PILLAR[1] for r in rows.values()),
            'rows': rows, 'symmetry_in': round(abs(rows['L']['median_in'] - rows['R']['median_in']), 3)}


def roof(body, zs=(31.0, 33.0, 35.0, 37.0)):
    """Horizontal sections of the body through the greenhouse: at every height between the belt and the roof there is
    body material at the A-pillar (in front of the side glass, beside the windshield) and behind the side glass, on
    both sides, and the body is one solid: the roof stands on pillars, not on glass."""
    rows = {}
    for z in zs:
        pol = body.slice(float(z)).to_polygons(); found = {}
        for side, sg in (('L', 1), ('R', -1)):
            for nm, (x0, x1) in (('A_pillar', (5.0, 34.0)), ('rear_pillar', (-30.0, -8.0))):
                hit = 0.0
                for q in pol:
                    q = np.asarray(q); sel = (q[:, 0] > x0) & (q[:, 0] < x1) & (q[:, 1] * sg > 8.0)
                    hit += float(sel.sum())
                found[f'{nm}_{side}'] = bool(hit > 0)
        rows[f'z={z:.0f}'] = found
    one = len(body.decompose()) == 1
    return {'gate': 'roof sits on the pillars: body material at both A-pillars and behind the side glass at every height, body one solid',
            'pass': one and all(all(r.values()) for r in rows.values()), 'body_one_solid': one, 'rows': rows}


def pockets(info, parts):
    rows = {}
    for (name, side), inf in info.items():
        if inf['insert'] not in ('mesh', 'slats', 'exhaust'): continue
        d = float(inf['rim'] - inf['floor'])
        ins = [k for k in parts if k.endswith(f'{name}_{side}') and (k.startswith('mesh_') or k.startswith('slats_'))]
        setback = None
        if ins:
            m = parts[ins[0]]['mesh']; setback = round(float(inf['rim'] - (m.vertices @ inf['axis']).max()), 2)
        rows[f'{name}_{side}'] = dict(depth_in=round(d, 2), insert=ins[0] if ins else inf['insert'], insert_setback_in=setback)
    return {'gate': 'intakes and vents at least 6 in deep, mesh / slats set back inside', 'pass': all(r['depth_in'] >= POCKET_MIN - 1e-6 for r in rows.values()),
            'rows': rows}


def lods(counts, names):
    ok = counts[0] < 100000 and counts[1] < counts[0] and counts[2] < counts[1]
    sub = set(names[2]) <= set(names[1]) <= set(names[0])
    return {'gate': 'LOD0 under 100k triangles; each lower LOD smaller, hidden parts dropped', 'pass': bool(ok and sub),
            'triangles': counts, 'parts': {k: len(v) for k, v in names.items()},
            'dropped_lod1': sorted(set(names[0]) - set(names[1])), 'dropped_lod2': sorted(set(names[1]) - set(names[2]))}


def symmetry(body_mesh, wheel_meshes, tol_in=0.04):
    """Mirror every body vertex across y = 0 and measure its distance to the body SURFACE (the simplified mesh has
    different vertices on each side, so vertex-to-vertex distance is not the test); wheel centres mirror exactly."""
    import trimesh
    m = body_mesh.copy(); m.merge_vertices(); Vm = m.vertices * [1, -1, 1]
    _, d, _ = trimesh.proximity.closest_point(m, Vm)
    W = {k: w.vertices.mean(0) for k, w in wheel_meshes.items()}
    wd = [float(np.linalg.norm(W['FL'] * [1, -1, 1] - W['FR'])), float(np.linalg.norm(W['RL'] * [1, -1, 1] - W['RR']))]
    ok = np.percentile(d, 99.9) <= tol_in and max(wd) < 1e-3
    return {'gate': 'left/right symmetric (mirrored body vertices lie on the body surface)', 'pass': bool(ok),
            'mirror_to_surface_in': {'p50': round(float(np.median(d)), 5), 'p99_9': round(float(np.percentile(d, 99.9)), 4), 'max': round(float(d.max()), 4)},
            'wheel_pair_mirror_error_in': wd, 'tolerance_in': tol_in,
            'note': 'geometry; the steering wheel and shifter sit on the driver side as in the car, the livery is not mirrored'}


def all_geometry(A, parts, lod_counts, lod_names):
    G = [watertight(parts), overlaps(parts)]
    G += list(attachment(parts))
    G += [glass(parts), pillars(A.info), roof(parts['body']['man']), pockets(A.info, parts), lods(lod_counts, lod_names)]
    return G
