"""Turn a licensed (or evaluation) source vehicle into a kit base: game frame, named parts, own materials, mounts.

usage: python engine/kit/prep_base.py SOURCE.glb library/bases/<base_id>/prep.json

Generic: everything vehicle-specific is in prep.json (material -> role map, nose direction, target length, budgets).
Steps
 1. bake every source node to world space, scale uniformly to target length, turn the nose to -Z.
 2. map each source material to a role; drop 'remove:*' roles (badges, plates, lettering) and log each removal.
 3. split wheel geometry (roles tire/rim) into connected pieces and give each piece to the nearest wheel slot
    (slots found from the tyre pieces: two axles, left/right, inner/outer duals). Rear duals form one node per side.
 4. game frame: ground y = 0 at tyre bottom, origin midway between the axles, x centred.
 5. decimate to the game budgets (body <= body_tris shared by water filling, each wheel node <= wheel_tris).
 6. replace every source material with our own untextured PBR material (no source pixels survive).
 7. find mounts: roof, front bumper, bed floor, hitch, hubs, axles (ray casts on the built mesh).
 8. write base.glb (nodes: body_*, cabin_interior, chassis_frame, axle_F/R, wheel_FL/FR/RL/RR, mount_* empties) and
    base.json (frame, axles, wheels, mounts, removals, per-node hashes, triangle counts).
"""
import sys, os, json, hashlib, math
import numpy as np, trimesh, fast_simplification as fsimp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glb
import parts as kitparts

SPRUNG = ('paint', 'chrome', 'trim', 'chassis', 'lamp_clear', 'lamp_red', 'lamp_amber', 'interior', 'glass')
NODE_OF_ROLE = {'paint': 'body_shell', 'chrome': 'body_brightwork', 'trim': 'body_trim', 'glass': 'body_glass',
                'lamp_clear': 'body_lamps', 'lamp_red': 'body_lamps', 'lamp_amber': 'body_lamps',
                'interior': 'cabin_interior', 'chassis': 'chassis_frame'}
# our own materials (names matter: the game repaints materials whose name contains "paint")
BASE_MATERIALS = {
    'paint_body': {'color': [0.05, 0.05, 0.06, 1], 'metallic': 0.6, 'roughness': 0.32, 'clearcoat': 1.0},
    'brightwork': {'color': [0.75, 0.76, 0.78, 1], 'metallic': 0.7, 'roughness': 0.25},
    'trim_black': {'color': [0.03, 0.03, 0.035, 1], 'metallic': 0.0, 'roughness': 0.7},
    'glass': {'color': [0.08, 0.1, 0.12, 0.55], 'metallic': 0.0, 'roughness': 0.05, 'alpha': 'BLEND', 'double': True},
    'lamp_clear': {'color': [0.7, 0.72, 0.75, 1], 'metallic': 0.3, 'roughness': 0.08, 'emissive': [0.12, 0.12, 0.13]},
    'lamp_red': {'color': [0.6, 0.02, 0.02, 1], 'metallic': 0.0, 'roughness': 0.2, 'emissive': [0.35, 0.0, 0.0]},
    'lamp_amber': {'color': [1.0, 0.55, 0.05, 1], 'metallic': 0.0, 'roughness': 0.2, 'emissive': [0.6, 0.3, 0.0]},
    'interior': {'color': [0.12, 0.12, 0.13, 1], 'metallic': 0.0, 'roughness': 0.85},
    'chassis': {'color': [0.04, 0.04, 0.04, 1], 'metallic': 0.3, 'roughness': 0.75},
    'tire': {'color': [0.035, 0.035, 0.035, 1], 'metallic': 0.0, 'roughness': 0.92, 'double': True},
    'rim': {'color': [0.8, 0.81, 0.82, 1], 'metallic': 0.7, 'roughness': 0.25, 'double': True},
}
MAT_OF_ROLE = {'paint': 'paint_body', 'chrome': 'brightwork', 'trim': 'trim_black', 'glass': 'glass', 'lamp_clear': 'lamp_clear',
               'lamp_red': 'lamp_red', 'lamp_amber': 'lamp_amber', 'interior': 'interior', 'chassis': 'chassis', 'axle': 'chassis',
               'tire': 'tire', 'rim': 'rim'}


def role_of(matname, roles):
    for pre, r in sorted(roles.items(), key=lambda x: -len(x[0])):
        if matname.startswith(pre): return r
    return None


DROPPED = []


def simplify(v, f, n, crumb=1e-4):
    if len(f) <= n: return v, f
    goal = n
    for _ in range(8):   # the simplifier stops early on many small disconnected pieces (tread blocks): aim lower until it fits
        v2, f2 = fsimp.simplify(np.asarray(v, np.float32), np.asarray(f, np.int32), target_reduction=max(0.0, 1 - goal / len(f)))
        if len(f2) <= n: return v2, f2
        goal = int(goal * 0.8 * n / len(f2))
    # still above target: drop only crumbs under 1 cm2 (tread blocks, lettering dust); never whole parts
    m = trimesh.Trimesh(v2, f2, process=False)
    lab = trimesh.graph.connected_component_labels(m.face_adjacency, len(f2))
    area = np.bincount(lab, weights=m.area_faces)
    keep = area[lab] >= crumb if len(f2) > n else np.ones(len(f2), bool)
    DROPPED.append({'faces': int((~keep).sum()), 'pieces': int((area < crumb).sum()) if len(f2) > n else 0, 'area_m2': float(area[area < crumb].sum()) if len(f2) > n else 0.0})
    return v2, f2[keep]


def shade(v, f, angle_deg=40):
    """split vertices along creases sharper than angle so hard edges stay hard, return pos, nrm, idx"""
    m = trimesh.Trimesh(v, f, process=False)
    try:
        s = trimesh.graph.smooth_shade(m, angle=math.radians(angle_deg))
        return np.asarray(s.vertices, np.float32), np.asarray(s.vertex_normals, np.float32), np.asarray(s.faces, np.uint32)
    except Exception:
        return np.asarray(m.vertices, np.float32), np.asarray(m.vertex_normals, np.float32), np.asarray(m.faces, np.uint32)


def main(src, cfg_path):
    cfg = json.load(open(cfg_path)); out_dir = os.path.dirname(os.path.abspath(cfg_path))
    raw = open(src, 'rb').read(); src_sha = hashlib.sha256(raw).hexdigest()
    s = trimesh.load(src)
    lo, hi = s.bounds; ax = 2  # length axis
    k = cfg['target_length_m'] / (hi[ax] - lo[ax])
    R = np.eye(4) if cfg.get('nose', '+z') == '-z' else trimesh.transformations.rotation_matrix(np.pi, [0, 1, 0])
    by_role = {}; removed = []
    for n in s.graph.nodes_geometry:
        T, g = s.graph[n]; m = s.geometry[g]
        mn = getattr(getattr(m.visual, 'material', None), 'name', '') or ''
        r = role_of(mn, cfg['roles'])
        if r is None: raise SystemExit(f'material {mn} (node {n}) has no role in prep.json')
        if r.startswith('remove'):
            removed.append({'node': n, 'material': mn, 'reason': r.split(':', 1)[1], 'triangles': int(len(m.faces))}); continue
        v = trimesh.transform_points(m.vertices, T) * k
        v = trimesh.transform_points(v, R)
        by_role.setdefault(r, []).append((v, np.asarray(m.faces)))

    def compact(v, f):
        u, inv = np.unique(f.reshape(-1), return_inverse=True)
        return v[u], inv.reshape(-1, 3)

    def cat(lst):
        vs, fs, o = [], [], 0
        for v, f in lst: vs.append(v); fs.append(f + o); o += len(v)
        return (np.vstack(vs), np.vstack(fs)) if vs else (np.zeros((0, 3)), np.zeros((0, 3), int))

    # ---- wheel slots from tyre pieces
    tv, tf = cat(by_role['tire'])
    tm = trimesh.Trimesh(tv, tf, process=False)
    lab = trimesh.graph.connected_component_labels(tm.face_adjacency, len(tf))
    ground = float(tv[:, 1].min())
    fc = tv[tf].mean(1)
    zs = fc[:, 2]; zmid = 0.5 * (zs.min() + zs.max())
    slots = []
    for front in (True, False):
        sel = (zs < zmid) if front else (zs >= zmid)          # nose is -Z: front axle has the smaller z
        for side in (-1, 1):
            s2 = sel & (np.sign(fc[:, 0]) == side)
            xs = np.abs(fc[s2, 0])
            groups = [s2]
            if not front and cfg.get('rear_duals'):              # duals: inner and outer tyre split at the middle of the span
                thr = 0.5 * (xs.min() + xs.max())
                groups = [s2 & (np.abs(fc[:, 0]) < thr), s2 & (np.abs(fc[:, 0]) >= thr)]
            for gi, gsel in enumerate(groups):
                pv = tv[np.unique(tf[gsel])]
                a, b = pv.min(0), pv.max(0)
                slots.append({'axle': 'F' if front else 'R', 'side': 'L' if side < 0 else 'R',
                              'dual': None if len(groups) == 1 else ('inner', 'outer')[gi],
                              'c': ((a + b) / 2).tolist(), 'r': float((b[1] - a[1]) / 2), 'w': float(b[0] - a[0])})
    # left = -x when the nose points -Z and Y is up (driver side on a US truck)
    cz = {a: np.mean([sl['c'][2] for sl in slots if sl['axle'] == a]) for a in 'FR'}
    origin = np.array([0.0, ground, 0.5 * (cz['F'] + cz['R'])])
    xc = np.mean([sl['c'][0] for sl in slots]); origin[0] = xc
    for r in by_role:
        by_role[r] = [(v - origin, f) for v, f in by_role[r]]
    for sl in slots: sl['c'] = (np.array(sl['c']) - origin).tolist()
    wheel_name = lambda sl: f"wheel_{sl['axle']}{sl['side']}"

    # ---- assign wheel geometry pieces (tyre + rim) to the nearest slot
    wheel_parts = {}
    for role in ('tire', 'rim'):
        v, f = cat(by_role[role])
        mm = trimesh.Trimesh(v, f, process=False)
        lab = trimesh.graph.connected_component_labels(mm.face_adjacency, len(f))
        fcen = v[f].mean(1)
        centers = np.array([sl['c'] for sl in slots])
        for c in np.unique(lab):
            sel = lab == c; p = fcen[sel].mean(0)
            d = np.linalg.norm((centers - p) * [1.0, 1.0, 1.0], axis=1); j = int(np.argmin(d))
            if d[j] > slots[j]['r'] * 1.25:              # axle tubes and diff: unsprung, but not part of a wheel
                by_role.setdefault('axle', []).append(compact(v, f[sel])); continue
            wheel_parts.setdefault(wheel_name(slots[j]), {}).setdefault(role, []).append(compact(v, f[sel]))

    emit(by_role, wheel_parts, slots, wheel_name, cfg, out_dir, {'source_sha256': src_sha, 'scale_factor': k, 'removed': removed})


def emit(by_role, wheel_parts, slots, wheel_name, cfg, out_dir, extra):
    """shared by prep_base (licensed/evaluation source) and body_hd (BIRCO parametric body): role meshes in the game
    frame -> nodes, decimation to budget, parametric wheels, mounts, base.glb + base.json"""
    def compact(v, f):
        u, inv = np.unique(f.reshape(-1), return_inverse=True)
        return v[u], inv.reshape(-1, 3)

    def cat(lst):
        vs, fs, o = [], [], 0
        for v, f in lst: vs.append(v); fs.append(f + o); o += len(v)
        return (np.vstack(vs), np.vstack(fs)) if vs else (np.zeros((0, 3)), np.zeros((0, 3), int))
    removed = extra.get('removed', [])
    # ---- group sprung roles into nodes, decimate with a shared body budget (water filling)
    groups = {}
    for r in SPRUNG:
        if r in by_role:
            groups.setdefault(NODE_OF_ROLE[r], []).append((MAT_OF_ROLE[r], cat(by_role[r])))
    axle_v, axle_f = cat(by_role.get('axle', []))
    if len(axle_f):   # split the axle mesh into front and rear by z
        fcz = axle_v[axle_f].mean(1)[:, 2]
        for a, sel in (('F', fcz < 0), ('R', fcz >= 0)):
            groups[f'axle_{a}'] = [('chassis', compact(axle_v, axle_f[sel]))]
    prim_list = [(n, mn, vf) for n, lst in groups.items() for mn, vf in lst]
    sizes = [len(vf[1]) for _, _, vf in prim_list]
    W = cfg['budget'].get('weights', {})            # visible paint keeps more detail than axles or the interior
    wts = [W.get(mn, 1.0) for _, mn, _ in prim_list]
    budget = cfg['budget']['body_tris']; lo_, hi_ = 0.0, float(max(sizes))
    for _ in range(60):
        cap = 0.5 * (lo_ + hi_)
        if sum(min(s_, cap * w_) for s_, w_ in zip(sizes, wts)) > budget: hi_ = cap
        else: lo_ = cap
    cap = lo_
    simp = {}
    for _ in range(6):                                   # the simplifier can miss its target: tighten the cap until the body fits
        simp = {i: simplify(v, f, int(min(len(f), cap * w_))) for i, ((n, mn, (v, f)), w_) in enumerate(zip(prim_list, wts))}
        tot = sum(len(f2) for _, f2 in simp.values())
        if tot <= budget: break
        cap *= 0.97 * budget / tot
    nodes = [{'name': 'vehicle', 'extras': {'birco_component': 'vehicle_root', 'base_id': cfg['base_id'], 'base_version': cfg['version']}},
             {'name': 'sprung', 'parent': 'vehicle', 'extras': {'birco_component': 'sprung_group'}},
             {'name': 'unsprung', 'parent': 'vehicle', 'extras': {'birco_component': 'unsprung_group'}}]
    per_node = {}
    for name in groups:
        prims = []
        for i, (n, mn, _) in enumerate(prim_list):
            if n != name: continue
            v2, f2 = simp[i]
            # drop unused vertices
            used = np.unique(f2); remap = -np.ones(len(v2), int); remap[used] = np.arange(len(used))
            p, nr, ix = shade(np.asarray(v2)[used], remap[f2])
            prims.append({'pos': p, 'nrm': nr, 'idx': ix, 'mat': mn})
        parent = 'unsprung' if name.startswith('axle') else 'sprung'
        nodes.append({'name': name, 'parent': parent, 'prims': prims, 't': [0, 0, 0]})
        per_node[name] = sum(len(p['idx']) for p in prims)
    # wheels: local coordinates about the wheel-pair centre
    wheels = {}; replaced = []
    for wn in sorted({wheel_name(sl) for sl in slots}):
        parts = wheel_parts.get(wn, {})
        sls = [sl for sl in slots if wheel_name(sl) == wn]
        a = np.min([np.array(sl['c']) - [sl['w'] / 2, sl['r'], sl['r']] for sl in sls], 0)
        b = np.max([np.array(sl['c']) + [sl['w'] / 2, sl['r'], sl['r']] for sl in sls], 0)
        c = (a + b) / 2; c[1] = np.mean([sl['c'][1] for sl in sls]); c[2] = np.mean([sl['c'][2] for sl in sls])
        # the source tyres/rims are replaced by BIRCO parametric wheels of the same size (own geometry, in budget,
        # and the size becomes a recipe parameter); the source wheel geometry is logged as replaced
        side = -1 if c[0] < 0 else 1; front = wn.startswith('wheel_F')
        duals_x = [float(sl['c'][0] - c[0]) for sl in sls]
        r_t = float(np.mean([sl['r'] for sl in sls])); w_t = float(np.mean([sl['w'] for sl in sls]))
        r_rim = cfg.get('rim_diameter_m', 0.4318) / 2
        parts_ = kitparts.wheel_assembly(r_t, w_t, r_rim, duals_x, side, front)
        prims = []
        for mname, (v, f) in parts_.items():
            p, nr, ix = shade(v, f, 50)
            prims.append({'pos': p, 'nrm': nr, 'idx': ix, 'mat': {'tire': 'tire', 'rim': 'rim', 'lug': 'rim'}[mname]})
        replaced.append({'node': wn, 'source_triangles': int(sum(len(f) for lst in parts.values() for _, f in lst)) if parts else 0,
                         'by': 'engine/kit/parts.py wheel_assembly', 'tyre_radius': round(r_t, 4), 'tyre_width': round(w_t, 4), 'rim_radius': r_rim})
        nodes.append({'name': wn, 'parent': 'unsprung', 't': c.tolist(), 'prims': prims,
                      'extras': {'birco_component': wn, 'duals': len(sls)}})
        per_node[wn] = sum(len(p['idx']) for p in prims)
        wheels[wn] = {'center': np.round(c, 4).tolist(), 'radius': round(float(np.mean([sl['r'] for sl in sls])), 4),
                      'tyre_width': round(float(np.mean([sl['w'] for sl in sls])), 4), 'duals': len(sls),
                      'steer': wn.startswith('wheel_F'), 'duals_x': [round(x, 4) for x in duals_x], 'rim_radius': r_rim, 'span_x': [round(float(a[0]), 4), round(float(b[0]), 4)]}
    # ---- mounts from the built (decimated) sprung mesh
    body_v, body_f = [], []; o = 0
    for n in nodes:
        if n.get('parent') == 'sprung' and n['name'] != 'cabin_interior':
            for p in n['prims']:
                body_v.append(p['pos']); body_f.append(p['idx'] + o); o += len(p['pos'])
    BM = trimesh.Trimesh(np.vstack(body_v), np.vstack(body_f), process=False)
    ray = trimesh.ray.ray_triangle.RayMeshIntersector(BM)

    def down(x, z, y0=5.0):
        loc, _, _ = ray.intersects_location([[x, y0, z]], [[0, -1, 0]], multiple_hits=False)
        return float(loc[0][1]) if len(loc) else None
    bmin, bmax = BM.bounds
    # roof: highest top surface along the centre line; cab roof = longest run within 6 cm of the max height
    zs_ = np.linspace(bmin[2], bmax[2], 220); hs = np.array([down(0.0, z) or 0 for z in zs_])
    top = hs.max(); roof = zs_[hs > top - 0.06]
    roof_z = float(0.5 * (roof.min() + roof.max()))
    # bed: behind the cab, the lowest top surface between rear axle +-1 m
    bed_sel = (zs_ > roof.max() + 0.4) & (zs_ < bmax[2] - 0.15)
    bed_floor = float(np.median(hs[bed_sel])) if bed_sel.any() else None
    bed_z = float(np.mean(zs_[bed_sel])) if bed_sel.any() else None
    fz = float(bmin[2]); rz = float(bmax[2])
    bw = np.vstack([p['pos'] for n in nodes if n['name'] in (cfg.get('bumper_nodes') or ['body_brightwork']) for p in n['prims']])
    sel = (bw[:, 2] < fz + 0.3) & (bw[:, 1] < 1.0) & (np.abs(bw[:, 0]) < 0.4)   # front bumper: low bumper parts at the nose
    bumper_top = float(bw[sel, 1].max()); fz = float(bw[sel, 2].min()) - 0.12
    mounts = {
        'mount_roof': {'pos': [0.0, round(down(0.0, roof_z), 4), round(roof_z, 4)], 'normal': [0, 1, 0], 'group': 'sprung',
                       'roof_span_z': [round(float(roof.min()), 4), round(float(roof.max()), 4)], 'accepts': ['roof_lightbar', 'roof_rack']},
        'mount_bumper_front': {'pos': [0.0, round(bumper_top, 4), round(fz + 0.12, 4)], 'normal': [0, 0, -1], 'group': 'sprung', 'accepts': ['bull_bar', 'winch', 'bumper_light']},
        'mount_bed': {'pos': [0.0, round(bed_floor, 4), round(bed_z, 4)] if bed_floor else None, 'normal': [0, 1, 0], 'group': 'sprung', 'accepts': ['bed_rack', 'toolbox', 'camper_shell']},
        'mount_hitch': {'pos': [0.0, round(float(wheels['wheel_RL']['center'][1]), 4), round(rz, 4)], 'normal': [0, 0, 1], 'group': 'sprung', 'accepts': ['hitch', 'tow_ball']},
    }
    for wn, w in wheels.items():
        mounts['mount_hub_' + wn[6:]] = {'pos': w['center'], 'normal': [1 if w['center'][0] > 0 else -1, 0, 0], 'group': 'unsprung', 'accepts': ['wheel', 'tire']}
    for a in 'FR':
        c = np.mean([wheels[w]['center'] for w in wheels if w[6] == a], 0)
        mounts['mount_suspension_' + a] = {'pos': np.round(c, 4).tolist(), 'normal': [0, 1, 0], 'group': 'unsprung',
                                           'accepts': ['lift_kit', 'leveling_kit'], 'note': 'axle centre; ride height = sprung offset'}
    for mn_, m in mounts.items():
        if m['pos'] is not None:
            nodes.append({'name': mn_, 'parent': m['group'], 't': m['pos'], 'extras': {'birco_mount': mn_, 'accepts': m['accepts']}})
    for n in nodes:
        if n.get('prims'):
            n.setdefault('extras', {}).update({'birco_component': n['name'], 'birco_version': cfg['version'], 'birco_geom_hash': glb.geom_hash(n['prims'])})
    path = os.path.join(out_dir, 'base.glb')
    size = glb.write(path, nodes, BASE_MATERIALS, {'base_id': cfg['base_id'], 'version': cfg['version'], 'status': cfg['status']})
    # measurements (body only, mirrors excluded where they stick out: report both)
    allv = np.vstack([p['pos'] + np.array(n.get('t', [0, 0, 0])) for n in nodes for p in n.get('prims', [])])
    ext = allv.max(0) - allv.min(0)
    shell = np.vstack([p['pos'] for n in nodes if n['name'] == 'body_shell' for p in n['prims']])
    wb = wheels['wheel_RL']['center'][2] - wheels['wheel_FL']['center'][2]
    track_f = wheels['wheel_FR']['center'][0] - wheels['wheel_FL']['center'][0]
    meas = {'length': round(float(ext[2]), 4), 'width_overall_incl_mirrors': round(float(ext[0]), 4),
            'width_body_shell': round(float(shell[:, 0].max() - shell[:, 0].min()), 4), 'height': round(float(ext[1]), 4),
            'wheelbase': round(float(wb), 4), 'track_front': round(float(track_f), 4),
            'tyre_diameter': round(2 * wheels['wheel_FL']['radius'], 4)}
    spec = cfg['spec_reference']
    meas_vs = {k2: {'model': meas[m2], 'spec': spec[k2], 'delta_pct': round(100 * (meas[m2] - spec[k2]) / spec[k2], 2)}
               for k2, m2 in (('L', 'length'), ('W', 'width_body_shell'), ('H', 'height'), ('WB', 'wheelbase'))}
    info = {'schema': 'birco-kit-base/1', 'base_id': cfg['base_id'], 'version': cfg['version'], 'status': cfg['status'],
            **{k_: v_ for k_, v_ in extra.items() if k_ != 'removed'}, 'frame': 'metres, +Y up, nose -Z, ground y=0, origin midway between axles, driver (left) side -X',
            'glb': 'base.glb', 'glb_sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest(), 'glb_bytes': size,
            'triangles': per_node, 'triangles_body': sum(v for k2, v in per_node.items() if not k2.startswith('wheel')),
            'triangles_total': sum(per_node.values()),
            'wheels': wheels, 'mounts': mounts, 'measurements': meas, 'vs_spec': meas_vs,
            'removed': removed, 'replaced': replaced, 'decimation_crumbs_dropped': {'faces': sum(d['faces'] for d in DROPPED), 'area_m2': round(sum(d['area_m2'] for d in DROPPED), 5)}, 'materials': list(BASE_MATERIALS), 'textures_from_source': 0,
            'groups': {'sprung': [n['name'] for n in nodes if n.get('parent') == 'sprung' and n.get('prims')],
                       'unsprung': [n['name'] for n in nodes if n.get('parent') == 'unsprung' and n.get('prims')]}}
    json.dump(info, open(os.path.join(out_dir, 'base.json'), 'w'), indent=1)
    print(json.dumps({k2: info[k2] for k2 in ('triangles', 'triangles_total', 'glb_bytes', 'measurements', 'vs_spec')}, indent=1))
    print('removed', [(r['node'], r['reason']) for r in removed])


if __name__ == '__main__':
    main(*sys.argv[1:3])
