"""Kit assembler: base + recipe -> game-ready GLB, plus fit checks. Generic (any base built by prep_base.py).

  python engine/kit/assemble.py build  RECIPE.json OUT.glb [REPORT.json]
  python engine/kit/assemble.py reload IN.glb OUT.glb          (rebuild from the recipe stored inside a kit GLB)

Recipe (birco-kit-recipe/1): base {id, version, glb_sha256}, paint {material: {color, metallic, roughness, clearcoat}},
wheels {tyre_diameter_m, tyre_width_m, rim_diameter_m} | "base", suspension {lift_m}, accessories [{id, mount, offset,
params}], decals [{id, side, anchor, shape, color}]. Everything the build needs is in the recipe, so the same recipe
always gives the same file (sha256 checked by tests/kit_test.py).

The base mesh is never edited: base nodes are copied as they are (their geometry hashes are checked), the lift moves
the whole sprung group by a node translation, and accessories/decals are separate nodes that can be removed."""
import sys, os, json, hashlib, math, copy
import numpy as np, trimesh
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import glb, parts, decals as decalmod

KIT_VERSION = '0.1.0'


def load_base(base_id):
    d = os.path.join(ROOT, 'library', 'bases', base_id)
    info = json.load(open(os.path.join(d, 'base.json')))
    J, nodes, _ = glb.read(os.path.join(d, info['glb']))
    mats = {}
    for m in J['materials']:
        p = m['pbrMetallicRoughness']
        o = {'color': p.get('baseColorFactor', [1, 1, 1, 1]), 'metallic': p.get('metallicFactor', 1.0), 'roughness': p.get('roughnessFactor', 1.0)}
        if 'emissiveFactor' in m: o['emissive'] = m['emissiveFactor']
        if 'alphaMode' in m: o['alpha'] = m['alphaMode']
        if m.get('doubleSided'): o['double'] = True
        cc = m.get('extensions', {}).get('KHR_materials_clearcoat')
        if cc: o['clearcoat'] = cc['clearcoatFactor']
        mats[m['name']] = o
    return info, J, nodes, mats


def hexrgb(h):
    h = h.lstrip('#'); return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def mesh_of(nodes, names, offset_of):
    vs, fs, o = [], [], 0
    for n in names:
        for p in nodes[n]['prims']:
            vs.append(np.asarray(p['pos']) + offset_of(n)); fs.append(np.asarray(p['idx']) + o); o += len(p['pos'])
    return trimesh.Trimesh(np.vstack(vs), np.vstack(fs), process=False)


def build(recipe):
    info, J, bnodes, mats = load_base(recipe['base']['id'])
    if recipe['base'].get('glb_sha256') and recipe['base']['glb_sha256'] != info['glb_sha256']:
        raise SystemExit('recipe pins base %s but base.glb is %s' % (recipe['base']['glb_sha256'][:12], info['glb_sha256'][:12]))
    log = []
    # ---- materials: base set + recipe paint (geometry untouched: MF-R002)
    for mn, p in recipe.get('paint', {}).items():
        if mn not in mats: raise SystemExit('paint names unknown material ' + mn)
        m = mats[mn]
        if 'color' in p: m['color'] = hexrgb(p['color']) + [m['color'][3] if len(m['color']) > 3 else 1.0]
        for k in ('metallic', 'roughness', 'clearcoat'):
            if k in p: m[k] = p[k]
    # ---- wheels and ride height
    W = info['wheels']; r0 = W['wheel_FL']['radius']
    wcfg = recipe.get('wheels', 'base')
    if wcfg == 'base':
        r1 = r0
    else:
        r1 = wcfg['tyre_diameter_m'] / 2
    lift = float(recipe.get('suspension', {}).get('lift_m', 0.0))
    dy_unsprung = r1 - r0                    # bigger tyres raise the axles
    dy_sprung = dy_unsprung + lift           # the lift raises the body on top of that
    out = []; base_hash = {}
    for name, n in bnodes.items():
        nn = {'name': name, 'parent': n['parent'], 't': list(n['t']), 'extras': copy.deepcopy(n['extras']), 'prims': n['prims']}
        if name == 'sprung': nn['t'] = [0.0, dy_sprung, 0.0]
        if name == 'unsprung': nn['t'] = [0.0, dy_unsprung, 0.0]
        if n['prims']: base_hash[name] = glb.geom_hash(n['prims'])
        if name.startswith('wheel_') and wcfg != 'base':
            w = W[name]
            side = -1 if w['center'][0] < 0 else 1
            k = wcfg['tyre_width_m'] / w['tyre_width']                 # duals spread with the tyre width
            pr = parts.wheel_assembly(r1, wcfg['tyre_width_m'], wcfg['rim_diameter_m'] / 2, [x * k for x in w['duals_x']], side, w['steer'])
            prims = []
            for mname, (v, f) in pr.items():
                tm = trimesh.Trimesh(v, f, process=False)
                prims.append({'pos': np.asarray(v, np.float32), 'nrm': np.asarray(tm.vertex_normals, np.float32), 'idx': f, 'mat': {'tire': 'tire', 'rim': 'rim', 'lug': 'rim'}[mname]})
            nn['prims'] = prims
            nn['extras'] = {'birco_component': name, 'birco_variant': 'tyre_%.3fm_x_%.3fm' % (2 * r1, wcfg['tyre_width_m'])}
            # inner face stays where the base tyre's inner face was; a wider tyre grows outward
            span0 = w['span_x'][1] - w['span_x'][0]
            spacer = wcfg.get('rear_spacer_m', 0.0) if not w['steer'] else wcfg.get('front_spacer_m', 0.0)   # wheel spacers push the wheel out
            nn['t'] = [w['center'][0] + side * (span0 * (k - 1) / 2 + spacer), w['center'][1], w['center'][2]]
        out.append(nn)
    names = {n['name']: n for n in out}
    sprung_names = [n['name'] for n in out if n['parent'] == 'sprung' and n['prims']]
    body_names = [n for n in sprung_names if n != 'cabin_interior']
    shell = mesh_of(bnodes, ['body_shell'], lambda n: 0)            # base frame (unlifted) for mounts and decals
    body0 = mesh_of(bnodes, body_names, lambda n: 0)
    ray = trimesh.ray.ray_triangle.RayMeshIntersector(body0)

    def skin_y(x, z):
        loc, _, _ = ray.intersects_location([[x, 6.0, z]], [[0, -1, 0]], multiple_hits=False)
        return float(loc[0][1]) if len(loc) else None
    # ---- accessories
    acc_report = []
    for a in recipe.get('accessories', []):
        rec = json.load(open(os.path.join(ROOT, 'accessories', a['id'] + '.json')))
        mount = info['mounts'][a.get('mount', rec['mounting_point'])]
        if rec['category'] not in mount['accepts'] and rec.get('category') != 'lift_kit':
            raise SystemExit(f"{a['id']} ({rec['category']}) does not fit {a.get('mount')}")
        P = {**rec.get('params', {}), **a.get('params', {})}
        off = np.array(a.get('offset', [0, 0, 0]), float)
        if rec['category'] == 'roof_lightbar':
            mp = np.array(mount['pos']) + off
            sx = P.get('bracket_x_m', P['length_m'] / 2 - 0.08)
            # foot pad (70 x 90 mm) rests on the highest skin point under it
            sy = [max(skin_y(mp[0] + s * sx + dx, mp[2] + dz) for dx in (-0.035, 0, 0.035) for dz in (-0.045, 0, 0.045)) - mp[1] for s in (-1, 1)]
            geo, feet = parts.lightbar(P['length_m'], P['height_m'], P['depth_m'], P['cells'], sy, P['clearance_m'], sx)
            node = {'name': 'acc_' + a['id'], 'parent': 'sprung', 't': mp.tolist(), 'prims': [],
                    'extras': {'birco_component': 'acc_' + a['id'], 'birco_accessory': a['id'], 'mount': a.get('mount', rec['mounting_point']), 'offset': off.tolist()}}
            for mname, (v, f) in geo.items():
                tm = trimesh.Trimesh(v, f, process=False)
                sm = trimesh.graph.smooth_shade(tm, angle=math.radians(30))
                node['prims'].append({'pos': np.asarray(sm.vertices, np.float32), 'nrm': np.asarray(sm.vertex_normals, np.float32), 'idx': np.asarray(sm.faces, np.uint32), 'mat': mname})
            out.append(node); acc_report.append({'id': a['id'], 'node': node['name'], 'mount': node['extras']['mount'], 'feet': feet, 'mount_pos': mp.tolist()})
        elif rec['category'] == 'lift_kit':
            if abs(lift - P['lift_m']) > 1e-6:
                raise SystemExit(f"lift kit {a['id']} is {P['lift_m']} m but suspension.lift_m is {lift}")
            # spacers at the frame rails over each axle: top on the frame, height = lift (they sit where the body was)
            node = {'name': 'acc_' + a['id'], 'parent': 'sprung', 't': [0, 0, 0], 'prims': [], 'extras': {'birco_component': 'acc_' + a['id'], 'birco_accessory': a['id'], 'mount': 'mount_suspension_F/R'}}
            fr = mesh_of(bnodes, ['chassis_frame'], lambda n: 0); fray = trimesh.ray.ray_triangle.RayMeshIntersector(fr)
            spacers = []
            for wn in ('wheel_FL', 'wheel_FR', 'wheel_RL', 'wheel_RR'):
                c = W[wn]['center']; x = math.copysign(P['rail_x_m'], c[0])
                loc, _, _ = fray.intersects_location([[x, c[1], c[2]]], [[0, 1, 0]], multiple_hits=False)
                ybot = float(loc[0][1]) if len(loc) else c[1] + 0.25
                v, f = parts.box([x - P['block_w_m'] / 2, ybot - lift, c[2] - P['block_d_m'] / 2], [x + P['block_w_m'] / 2, ybot, c[2] + P['block_d_m'] / 2])
                tm = trimesh.Trimesh(v, f, process=False)
                node['prims'].append({'pos': v, 'nrm': np.asarray(tm.vertex_normals, np.float32), 'idx': f, 'mat': 'chassis'})
                spacers.append({'wheel': wn, 'x': x, 'frame_bottom_y': ybot, 'height': lift})
            out.append(node); acc_report.append({'id': a['id'], 'node': node['name'], 'spacers': spacers})
        elif rec['category'] == 'camper_shell':
            # built for this base's bed from the base's own proportions (BIRCO parametric bases only)
            if 'proportions' not in info:
                raise SystemExit('camper_shell needs a parametric base (base.json proportions)')
            import body_hd
            Pb = info['proportions']
            geo = body_hd.camper_shell(Pb, P)
            node = {'name': 'acc_' + a['id'], 'parent': 'sprung', 't': [0, 0, 0], 'prims': [],
                    'extras': {'birco_component': 'acc_' + a['id'], 'birco_accessory': a['id'], 'mount': a.get('mount', rec['mounting_point'])}}
            for role, m in geo.items():
                v, f = body_hd.tri(m); v = body_hd.to_game(v, Pb) + off
                tm = trimesh.Trimesh(v, f, process=False)
                sm = trimesh.graph.smooth_shade(tm, angle=math.radians(35))
                node['prims'].append({'pos': np.asarray(sm.vertices, np.float32), 'nrm': np.asarray(sm.vertex_normals, np.float32), 'idx': np.asarray(sm.faces, np.uint32),
                                      'mat': {'paint': 'paint_body', 'glass': 'glass'}[role]})
            out.append(node); acc_report.append({'id': a['id'], 'node': node['name'], 'mount': node['extras']['mount']})
        else:
            raise SystemExit('no builder for category ' + rec['category'])
        for k, v in rec.get('materials', {}).items():
            mats[k] = {kk: (hexrgb(vv) + [1.0] if kk == 'color' else (hexrgb(vv) if kk == 'emissive' else vv)) for kk, vv in v.items()}
    # ---- decals (flat vector geometry on the paint, no textures)
    dec_report = []
    if recipe.get('decals'):
        node = {'name': 'decals', 'parent': 'sprung', 't': [0, 0, 0], 'prims': [], 'extras': {'birco_component': 'decals'}}
        for d in recipe['decals']:
            r = decalmod.project(shell, d, d.get('offset_m', 0.003))
            mname = 'decal_' + d['color'].lstrip('#')
            mats[mname] = {'color': hexrgb(d['color']) + [1.0], 'metallic': d.get('metallic', 0.3), 'roughness': d.get('roughness', 0.45)}
            node['prims'].append({'pos': r['pos'], 'nrm': r['nrm'], 'idx': r['idx'], 'mat': mname})
            dec_report.append({'id': d['id'], 'missed_rays': r['missed'], 'max_edge_stretch': None if r['max_edge_stretch'] is None else round(r['max_edge_stretch'], 3), 'max_depth_step_m': None if r['max_depth_step_m'] is None else round(r['max_depth_step_m'], 4), 'max_off_surface_m': None if r['max_off_surface_m'] is None else round(r['max_off_surface_m'], 4), 'vertices': r['vertices'], 'area_m2': round(r['area_m2'], 4),
                               'triangles': len(r['idx']), 'depth_span_m': round(r['depth_span_m'], 4)})
        out.append(node)
    for n in out:
        if n['prims']:
            n['extras'] = {**n.get('extras', {}), 'birco_geom_hash': glb.geom_hash(n['prims']),
                           'birco_mat_hash': glb.mat_hash({p['mat']: mats[p['mat']] for p in n['prims']})}
    used = {p['mat'] for n in out for p in n['prims']}
    mats = {k: v for k, v in mats.items() if k in used}
    ctx = {'info': info, 'bnodes': bnodes, 'nodes': out, 'mats': mats, 'r0': r0, 'r1': r1, 'lift': lift,
           'dy_sprung': dy_sprung, 'dy_unsprung': dy_unsprung, 'base_hash': base_hash, 'accessories': acc_report, 'decals': dec_report}
    return ctx


def world_offset(ctx, name):
    by = {n['name']: n for n in ctx['nodes']}; t = np.zeros(3); n = by[name]
    while n is not None:
        t += np.array(n.get('t') or [0, 0, 0]); n = by.get(n['parent']) if n.get('parent') else None
    return t


def write(ctx, recipe, path):
    rsha = hashlib.sha256(json.dumps(recipe, sort_keys=True).encode()).hexdigest()
    extras = {'schema': 'birco-kit-assembly/1', 'kit_version': KIT_VERSION, 'recipe': recipe, 'recipe_sha256': rsha,
              'base': {'id': ctx['info']['base_id'], 'version': ctx['info']['version'], 'glb_sha256': ctx['info']['glb_sha256'], 'status': ctx['info']['status']},
              'not_a_certified_replica': True}
    size = glb.write(path, ctx['nodes'], ctx['mats'], extras)
    return size, hashlib.sha256(open(path, 'rb').read()).hexdigest()


# ------------------------------------------------------------------------------------------------ checks
def sample(mesh, n, seed=1):
    pts, _ = trimesh.sample.sample_surface(mesh, n, seed=seed)
    return pts


def checks(ctx, recipe):
    info = ctx['info']; nodes = {n['name']: n for n in ctx['nodes']}
    R = {}
    # body in world (lifted); interior excluded (it sits inside the cab)
    bnames = [n for n, v in nodes.items() if v['parent'] == 'sprung' and v['prims'] and n not in ('cabin_interior', 'decals') and not n.startswith('acc_')]
    body = mesh_of(nodes, bnames, lambda n: world_offset(ctx, n))
    bpts, bfi = trimesh.sample.sample_surface(body, 400000, seed=1); tree = cKDTree(bpts)
    face_owner = np.concatenate([[n] * int(sum(len(p['idx']) for p in nodes[n]['prims'])) for n in bnames])
    # 1. wheel clearance: steering sweep and bump travel
    steer = recipe.get('checks', {}).get('steer_info_deg', 40); game_steer = recipe.get('checks', {}).get('steer_deg', 25); bump = recipe.get('checks', {}).get('bump_m', 0.075)
    wheel_rows = []
    for wn in ('wheel_FL', 'wheel_FR', 'wheel_RL', 'wheel_RR'):
        w = nodes[wn]; c = world_offset(ctx, wn)
        tm = mesh_of(nodes, [wn], lambda n: 0)
        tyre_only = trimesh.Trimesh(*_cat([(p['pos'], p['idx']) for p in w['prims'] if p['mat'] == 'tire']), process=False)
        tp = sample(tyre_only, 30000)
        angles = list(range(-steer, steer + 1, 5)) if info['wheels'][wn]['steer'] else [0]
        worst = None
        for b in (0.0, bump):
            for a in angles:
                th = math.radians(a); Rm = np.array([[math.cos(th), 0, math.sin(th)], [0, 1, 0], [-math.sin(th), 0, math.cos(th)]])
                p = tp @ Rm.T + c + [0, b, 0]
                d, ii = tree.query(p, k=1)
                m = float(d.min())
                row = {'wheel': wn, 'steer_deg': a, 'bump_m': b, 'min_clearance_m': round(m, 4), 'nearest_part': str(face_owner[bfi[ii[int(np.argmin(d))]]])}
                wheel_rows.append(row)
                if worst is None or m < worst['min_clearance_m']: worst = row
    lim = recipe.get('checks', {}).get('min_clearance_m', 0.015)
    in_range = [r for r in wheel_rows if abs(r['steer_deg']) <= game_steer]
    worst_all = min(in_range, key=lambda r: r['min_clearance_m'])
    limits = {}
    for wn in ('wheel_FL', 'wheel_FR'):
        ok = [abs(r['steer_deg']) for r in wheel_rows if r['wheel'] == wn]
        bad = sorted({abs(r['steer_deg']) for r in wheel_rows if r['wheel'] == wn and r['min_clearance_m'] < lim})
        limits[wn] = {'max_clear_steer_deg_with_bump': (min(bad) - 5) if bad else max(ok),
                      'first_contact_part': next((r['nearest_part'] for r in sorted(wheel_rows, key=lambda r: abs(r['steer_deg'])) if r['wheel'] == wn and r['min_clearance_m'] < lim), None)}
    R['wheel_clearance'] = {'method': 'tyre surface samples vs body surface samples (KD-tree), steering about the wheel centre, bump = wheel up',
                            'limit_m': lim, 'steer_gate_deg': game_steer, 'steer_swept_deg': steer, 'bump_m': bump, 'worst_in_gate': worst_all,
                            'steer_limits': limits,
                            'per_wheel_worst_in_gate': {wn: min([r for r in in_range if r['wheel'] == wn], key=lambda r: r['min_clearance_m']) for wn in ('wheel_FL', 'wheel_FR', 'wheel_RL', 'wheel_RR')},
                            'rows': wheel_rows, 'pass': worst_all['min_clearance_m'] >= lim}
    # 2. accessories attach exactly (feet on the skin, no floating, no clipping)
    acc = []
    for a in ctx['accessories']:
        n = nodes[a['node']]; off = world_offset(ctx, a['node'])
        am = mesh_of(nodes, [a['node']], lambda _: off)
        if 'feet' in a:
            gaps = []; rb = trimesh.ray.ray_triangle.RayMeshIntersector(body)
            for f in a['feet']:
                pw = np.array(f) + off; g = []
                for dx in (-0.035, 0, 0.035):
                    for dz in (-0.045, 0, 0.045):
                        loc, _, _ = rb.intersects_location([[pw[0] + dx, pw[1] + 1.0, pw[2] + dz]], [[0, -1, 0]], multiple_hits=False)
                        g.append(float(pw[1] - loc[0][1]) if len(loc) else 9.0)
                gaps.append({'contact_gap_m': round(min(g), 5), 'max_gap_under_pad_m': round(max(g), 5)})
            # clipping: accessory sample points that are below the roof skin (inside the body)
            ap = sample(am, 20000)
            raysh = trimesh.ray.ray_triangle.RayMeshIntersector(body)
            o = ap + [0, 2.0, 0]
            tri, idx, loc = raysh.intersects_id(o, np.tile([0, -1, 0], (len(o), 1)), multiple_hits=False, return_locations=True)
            skin = np.full(len(ap), -np.inf); skin[idx] = loc[:, 1]
            below = ap[:, 1] < skin - 0.002
            a_bot = float(am.bounds[0][1]); bar_bottom_clear = None
            acc.append({'id': a['id'], 'foot_gap_to_skin_m': gaps, 'points_inside_body': int(below.sum()), 'samples': len(ap),
                        'rule': 'each pad touches the skin (min gap 0 +- 2 mm), largest gap under a pad <= 10 mm, no accessory point inside the body',
                        'pass': all(abs(g['contact_gap_m']) <= 0.002 and g['max_gap_under_pad_m'] <= 0.010 for g in gaps) and int(below.sum()) == 0})
        elif 'spacers' not in a:
            # camper shell: sits on the bed rails (bottom within -6 mm .. +2 mm of the rail top) and clears the cab back
            Pb = ctx['info']['proportions']; am = mesh_of(nodes, [a['node']], lambda n: world_offset(ctx, n))
            rail_top = Pb['bed_rail_y'] + Pb['tyre_radius'] + ctx['dy_sprung']
            gap = float(am.bounds[0][1] - rail_top)
            cab_back = Pb['cab_back_z'] - Pb['wheelbase'] / 2
            clear = float(am.bounds[0][2] - cab_back)
            acc.append({'id': a['id'], 'bottom_to_rail_top_m': round(gap, 4), 'clearance_to_cab_back_m': round(clear, 4),
                        'rule': 'shell bottom on the bed rails (-6 mm .. +2 mm), at least 15 mm clear of the cab back',
                        'pass': -0.006 <= gap <= 0.002 and clear >= 0.015})
        else:
            sp = a['spacers']
            acc.append({'id': a['id'], 'spacers': sp, 'pass': all(abs(s['height'] - ctx['lift']) < 1e-6 for s in sp),
                        'note': 'spacer top on the frame rail (ray cast), height = lift'})
    R['accessories'] = acc
    # 3. lift: measured height change of the body vs the base (body only, no accessories)
    base_body = mesh_of(ctx['bnodes'], [n for n in bnames if n in ctx['bnodes']], lambda n: 0)
    R['ride_height'] = {'lift_m': ctx['lift'], 'tyre_radius_change_m': round(ctx['r1'] - ctx['r0'], 4),
                        'expected_body_rise_m': round(ctx['dy_sprung'], 4),
                        'measured_body_rise_m': round(float(body.bounds[1][1] - base_body.bounds[1][1]), 4)}
    R['ride_height']['pass'] = abs(R['ride_height']['measured_body_rise_m'] - R['ride_height']['expected_body_rise_m']) <= 0.00635
    # 4. base unchanged
    same = {k: glb.geom_hash(nodes[k]['prims']) == v for k, v in ctx['base_hash'].items() if not k.startswith('wheel_') or recipe.get('wheels', 'base') == 'base'}
    R['base_unchanged'] = {'nodes_checked': len(same), 'all_equal': all(same.values()), 'changed': [k for k, v in same.items() if not v]}
    # 5. collision proxies (game has no per-part collision yet: these are recorded for it)
    allm = mesh_of(nodes, [n for n, v in nodes.items() if v['prims']], lambda n: world_offset(ctx, n))
    R['collision'] = {'overall_bounds_m': np.round(allm.bounds, 4).tolist(), 'overall_height_m': round(float(allm.bounds[1][1]), 4),
                      'base_height_m': round(float(mesh_of(ctx['bnodes'], [n for n, v in ctx['bnodes'].items() if v['prims']], lambda n: np.array(ctx['bnodes'][n]['t'])).bounds[1][1]), 4),
                      'proxies': {n: np.round(mesh_of(nodes, [n], lambda _: world_offset(ctx, n)).bounds, 4).tolist() for n in nodes if n.startswith('acc_')},
                      'ground_clearance_m': round(float(min(mesh_of(nodes, [n], lambda _: world_offset(ctx, n)).bounds[0][1] for n in bnames)), 4)}
    # 6. decals
    R['decals'] = {'items': ctx['decals'], 'textures_in_file': 0, 'rule': 'every vertex lands on its own side of the paint, and every edge midpoint and triangle centre stays within 3 mm of the paint (beyond the 3 mm lift-off): the decal does not bridge seams, gaps or creases',
                   'pass': all(d['missed_rays'] == 0 and d['max_off_surface_m'] is not None and d['max_off_surface_m'] <= 0.003 for d in ctx['decals'])}
    # 7. budgets
    tris = {n: int(sum(len(p['idx']) for p in v['prims'])) for n, v in nodes.items() if v['prims']}
    body_t = sum(t for n, t in tris.items() if not n.startswith('wheel_')); wheel_max = max(t for n, t in tris.items() if n.startswith('wheel_'))
    R['budget'] = {'triangles': tris, 'body_triangles': body_t, 'wheel_max_triangles': wheel_max, 'total': sum(tris.values()),
                   'limits': {'body': 60000, 'wheel': 7000, 'lod0_total': 100000},
                   'pass': body_t <= 60000 and wheel_max <= 7000 and sum(tris.values()) < 100000}
    return R


def _cat(lst):
    vs, fs, o = [], [], 0
    for v, f in lst: vs.append(np.asarray(v)); fs.append(np.asarray(f) + o); o += len(v)
    return np.vstack(vs), np.vstack(fs)


def main():
    cmd = sys.argv[1]
    if cmd == 'build':
        recipe = json.load(open(sys.argv[2])); out = sys.argv[3]
    elif cmd == 'reload':
        J, _, _ = glb.read(sys.argv[2]); recipe = J['asset']['extras']['recipe']; out = sys.argv[3]
    else:
        raise SystemExit(__doc__)
    ctx = build(recipe); size, sha = write(ctx, recipe, out)
    res = {'file': out, 'bytes': size, 'sha256': sha}
    if cmd == 'build' and len(sys.argv) > 4:
        res['checks'] = checks(ctx, recipe)
        json.dump(res, open(sys.argv[4], 'w'), indent=1)
    print(json.dumps({k: v for k, v in res.items() if k != 'checks'}))
    if 'checks' in res:
        c = res['checks']
        print(json.dumps({k: (v.get('pass') if isinstance(v, dict) else [x.get('pass') for x in v]) for k, v in c.items()}))


if __name__ == '__main__':
    main()
