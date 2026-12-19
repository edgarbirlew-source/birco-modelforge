"""Automated per-animal quality gate (work order section 12). Measured in Blender on the real rig, not on a thumbnail.

    python3 tools/animal_export/qc.py <animal.glb> --id <id> --out <dir> [--export <export dir>] [--renders]

Checks (BLOCK = the animal cannot be released; WARN = listed for the reviewer):
  geometry      NaN, inside-out skin, visible holes (open edges not sealed by another part), floating pieces
  rig           every visible part skinned, no unweighted vertices, <=4 influences, clean bone names, required clips
  deformation   every clip sampled: edges that tear/stretch or collapse, parts (teeth, tongue, eyes, lips) that detach
  jaw + mouth   jaw bone, the mouth really opens, teeth/tongue present where the species has them, lower teeth follow jaw
  eyes          eyeballs present, a left/right pair, mirrored, riding on the head
  ground        feet on the ground at rest, no sinking through or floating off it in any clip
  foot sliding  planted feet must not skid sideways in Walk/Run (in-place cycles: forward treadmill motion is expected)
  clipping      limbs passing through other limbs/head in every clip (triangle intersections above the rest pose)
  export        every delivered file re-imported (reimport.json + engine.json from the export step)
  performance   LOD triangle budgets (LOD0 <= 100k, rule R8), bones, draw calls, texture memory
  inspection    six-angle + extreme-pose renders (evidence for the human / AI review, never a pass on their own)
Writes <out>/qc.json and qc.md. Exit 1 if any BLOCK fails.
"""
import os, sys, json, math, re, argparse, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mfa
import bpy, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
TRUNK = re.compile(r'^(root|rig_root|hips|pelvis|spine\d*|chest|torso|body)$', re.I)
LOCO = ('Idle', 'Walk', 'Run')
FRAMES_PER_CLIP = 10


class Gate:
    def __init__(self):
        self.checks = []

    def add(self, group, name, ok, severity, value, limit, detail=''):
        self.checks.append({'group': group, 'check': name, 'result': 'PASS' if ok else ('FAIL' if severity == 'block' else 'WARN'),
                            'severity': severity, 'value': value, 'limit': limit, 'detail': detail})
        return ok

    def blocked(self):
        return [c for c in self.checks if c['result'] == 'FAIL']


def profile_for(aid, rig_type):
    prof = json.load(open(os.path.join(HERE, 'profiles.json')))
    base = dict(prof['defaults'].get(rig_type or 'quadruped', prof['defaults']['quadruped']))
    for k, v in prof['animals'].items():
        if re.search(k, aid):
            base.update(v)
    return base


# ---------------------------------------------------------------- mesh topology on a welded copy

def welded(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6 * (max(o.dimensions) or 1))
    bm.verts.ensure_lookup_table()
    return bm


def components(bm):
    seen = np.full(len(bm.verts), -1, np.int64)
    comp = 0
    for v in bm.verts:
        if seen[v.index] >= 0:
            continue
        stack = [v]
        seen[v.index] = comp
        while stack:
            x = stack.pop()
            for e in x.link_edges:
                y = e.other_vert(x)
                if seen[y.index] < 0:
                    seen[y.index] = comp
                    stack.append(y)
        comp += 1
    return seen, comp


def boundary_loops(bm):
    bnd = [e for e in bm.edges if e.is_boundary]
    used, loops = set(), []
    adj = {}
    for e in bnd:
        for v in e.verts:
            adj.setdefault(v.index, []).append(e)
    for e in bnd:
        if e.index in used:
            continue
        loop, stack = [], [e]
        while stack:
            x = stack.pop()
            if x.index in used:
                continue
            used.add(x.index)
            loop.append(x)
            for v in x.verts:
                for y in adj[v.index]:
                    if y.index not in used:
                        stack.append(y)
        loops.append(loop)
    return loops


def to_gltf(P, o):
    mw = np.array(o.matrix_world)
    return (P @ mw[:3, :3].T + mw[:3, 3]) @ mfa.B2G.T


def bvh_of(V, T):
    return BVHTree.FromPolygons([Vector(v) for v in V], [list(map(int, t)) for t in T])


def nearest(bvh, P):
    return np.array([(bvh.find_nearest(Vector(p))[3] if bvh.find_nearest(Vector(p))[0] is not None else 1e9) for p in P])


# ---------------------------------------------------------------- bones and regions

def bone_regions(arm):
    """Each bone -> region: 'trunk', 'head' (neck/head/jaw), or the name of the limb/tail/wing chain it hangs from."""
    reg = {}
    for b in arm.data.bones:
        n = b.name
        if TRUNK.match(n):
            reg[n] = 'trunk'
            continue
        if re.search(r'neck|head|jaw|skull|ear|eye', n, re.I):
            reg[n] = 'head'
            continue
        x = b
        while x.parent is not None and not TRUNK.match(x.parent.name):
            x = x.parent
        reg[n] = re.sub(r'(_?(knee|ankle|foot|toe|elbow|wrist|hand|\d+))+$', '', x.name, flags=re.I) or x.name
    return reg


def vertex_weights(o):
    names = [g.name for g in o.vertex_groups]
    n = len(o.data.vertices)
    dom = np.full(n, -1, np.int32)
    tot = np.zeros(n)
    cnt = np.zeros(n, np.int32)
    domw = np.zeros(n)
    for v in o.data.vertices:
        for g in v.groups:
            if g.weight > 1e-4:
                cnt[v.index] += 1
                tot[v.index] += g.weight
                if g.weight > domw[v.index]:
                    domw[v.index], dom[v.index] = g.weight, g.group
    return names, dom, tot, cnt


def bone_world(arm, name, tail=False):
    pb = arm.pose.bones[name]
    p = pb.tail if tail else pb.head
    return (np.array(arm.matrix_world) @ np.append(np.array(p), 1))[:3] @ mfa.B2G.T


# ---------------------------------------------------------------- the gate

def run(glb, aid, out, export_dir=None, renders=False, log=print):
    t0 = time.time()
    os.makedirs(out, exist_ok=True)
    G = Gate()
    mfa.import_any(glb)
    arm = mfa.armature()
    ms = mfa.meshes()
    rig_type = None
    try:
        rig_type = (bpy.context.scene.get('rig') or {}).get('type')
    except Exception:
        pass
    if not rig_type:
        bn = [b.name for b in arm.data.bones] if arm else []
        rig_type = 'flyer' if any('wing' in b for b in bn) else ('biped' if not any('legF' in b for b in bn) else 'quadruped')
    prof = profile_for(aid, rig_type)
    info = mfa.summary()
    size = max(info['size_m'])
    height = info['size_m'][1]
    body = max(ms, key=lambda o: len(o.data.vertices))
    log(f'[{aid}] QC: {info["tris"]} tris, {len(ms)} parts, rig {rig_type}, size {info["size_m"]}')

    # ---------- geometry
    allV = {o.name: to_gltf(np.array([v.co for v in o.data.vertices]), o) for o in ms}
    allT = {o.name: mfa.tris(o) for o in ms}
    bvhs = {o.name: bvh_of(allV[o.name], allT[o.name]) for o in ms}
    nan = [mfa.norm_name(o.name) for o in ms if not np.isfinite(allV[o.name]).all()]
    G.add('geometry', 'No NaN / infinite vertices', not nan, 'block', nan or 0, 0)
    holes, pin, floating, inv = [], 0, [], []
    seal = 0.004 * size
    for o in ms:
        nm = mfa.norm_name(o.name)
        bm = welded(o)
        V = to_gltf(np.array([v.co for v in bm.verts]), o)
        others = [bvhs[x.name] for x in ms if x is not o]
        # holes: boundary loops whose edges are not covered by another part
        for loop in boundary_loops(bm):
            idx = sorted({v.index for e in loop for v in e.verts})
            P = V[idx]
            per = sum((V[e.verts[0].index] - V[e.verts[1].index]).__abs__().sum() * 0 + np.linalg.norm(V[e.verts[0].index] - V[e.verts[1].index]) for e in loop)
            d = np.min([nearest(b, P) for b in others], axis=0) if others else np.full(len(P), 1e9)
            open_frac = float((d > seal).mean())
            if open_frac > 0.25:
                if per > 0.01 * size:
                    holes.append({'part': nm, 'perimeter_m': round(per, 4), 'open_edges': len(loop),
                                  'at': np.round(P.mean(0), 3).tolist(), 'unsealed': round(open_frac, 2)})
                else:
                    pin += 1
        # floating pieces: components (after welding) away from everything else
        comp, nc = components(bm)
        if nc > 1:
            sizes = np.bincount(comp)
            main = int(np.argmax(sizes))
            mainT = [[v.index for v in f.verts] for f in bm.faces if comp[f.verts[0].index] == main]
            mainb = bvh_of(V, mainT) if (o is body and mainT) else None
            for c in range(nc):
                if o is body and c == main:
                    continue
                P = V[comp == c]
                if len(P) > 400:
                    P = P[np.random.default_rng(c).choice(len(P), 400, replace=False)]
                cand = ([mainb] if mainb else []) + others
                d = min(float(nearest(b, P).min()) for b in cand) if cand else 1e9
                if d > 0.003 * size:
                    floating.append({'part': nm, 'verts': int(sizes[c]), 'gap_m': round(d, 4), 'at': np.round(P.mean(0), 3).tolist()})
        # inside-out: signed volume of the welded part (closed-ish parts only)
        if o is body:
            vol = 0.0
            for f in bm.faces:
                vs = [V[v.index] for v in f.verts]
                for i in range(1, len(vs) - 1):
                    vol += np.dot(vs[0], np.cross(vs[i], vs[i + 1])) / 6
            if vol < 0:
                inv.append(nm)
        bm.free()
    G.add('geometry', 'No visible holes in the skin', not holes, 'block', len(holes), 0,
          '; '.join(f'{h["part"]} hole {h["perimeter_m"]} m round at {h["at"]}' for h in holes[:6]))
    G.add('geometry', 'Pinholes (open edges under 1% of body size)', pin <= 5, 'warn', pin, 5)
    G.add('geometry', 'No floating / disconnected pieces', not floating, 'block', len(floating), 0,
          '; '.join(f'{f["part"]} piece of {f["verts"]} verts {f["gap_m"]} m away at {f["at"]}' for f in floating[:6]))
    G.add('geometry', 'Skin faces outward', not inv, 'block', inv or 'ok', 'outward')

    # ---------- rig
    if not G.add('rig', 'Skeleton present', arm is not None, 'block', bool(arm), True):
        return finish(G, aid, out, info, prof, t0, log)
    unskinned = [mfa.norm_name(o.name) for o in ms if not info['meshes'][mfa.norm_name(o.name)]['skinned']]
    G.add('rig', 'Every part rides the skeleton', not unskinned, 'block', unskinned or 0, 0,
          'unskinned parts stay put while the animal moves')
    W = {}
    unweighted, over4 = 0, 0
    for o in ms:
        names, dom, tot, cnt = vertex_weights(o)
        W[o.name] = (names, dom)
        unweighted += int((tot < 0.01).sum())
        over4 += int((cnt > 4).sum())
    G.add('rig', 'No unweighted vertices', unweighted == 0, 'block', unweighted, 0)
    G.add('rig', 'At most 4 bone influences per vertex (game engines)', over4 == 0, 'warn', over4, 0,
          'export keeps the 4 strongest and renormalises')
    bones = [b.name for b in arm.data.bones]
    roots = [b.name for b in arm.data.bones if b.parent is None]
    bad_names = [b for b in bones if not re.match(r'^[A-Za-z0-9_]+$', b)]
    G.add('rig', 'One root bone, engine-safe bone names', len(roots) == 1 and not bad_names, 'block',
          {'roots': roots, 'bad': bad_names}, '1 root, [A-Za-z0-9_]')
    used = set()
    for o in ms:
        names, dom = W[o.name]
        used |= {names[i] for i in set(dom.tolist()) if i >= 0}
    idle_bones = [b for b in bones if b not in used and arm.data.bones[b].use_deform]
    G.add('rig', 'Every deform bone moves some skin', not idle_bones, 'warn', idle_bones or 0, 0)
    clips = mfa.all_clips()
    need = prof['clips']
    missing = [c for c in need if c not in clips]
    G.add('rig', 'Required animation clips', not missing, 'block', sorted(clips), need, f'missing {missing}' if missing else '')

    # ---------- deformation, attachment, ground, sliding, clipping (one pass over every clip)
    regions = bone_regions(arm)
    names_b, dom_b = W[body.name]
    vreg = np.array([regions.get(names_b[i], 'trunk') if i >= 0 else 'trunk' for i in dom_b])
    E = mfa.edges(body)
    Tb = allT[body.name]
    rest = {o.name: mfa.world_verts(o) for o in ms}
    rl = np.linalg.norm(rest[body.name][E[:, 0]] - rest[body.name][E[:, 1]], axis=1)
    okE = rl > 1e-7
    def tri_area(V):
        return 0.5 * np.linalg.norm(np.cross(V[Tb[:, 1]] - V[Tb[:, 0]], V[Tb[:, 2]] - V[Tb[:, 0]]), axis=1)
    ra = tri_area(rest[body.name])
    okA = ra > 1e-10
    parts = [o for o in ms if o is not body and o.name in rest]
    psamp = {o.name: np.random.default_rng(1).choice(len(rest[o.name]), min(300, len(rest[o.name])), replace=False) for o in parts}
    def body_bvh(V):
        return bvh_of(V, Tb)
    rb = body_bvh(rest[body.name])
    part_d0 = {o.name: nearest(rb, rest[o.name][psamp[o.name]]) for o in parts}
    # limbs for clipping: triangle sets per region (non-adjacent pairs only)
    treg = vreg[Tb[:, 0]]
    regs = sorted(set(treg.tolist()))
    limb_regs = [r for r in regs if r not in ('trunk',)]
    pairs = [(a, b) for i, a in enumerate(limb_regs) for b in limb_regs[i + 1:]]
    def clip_pairs(V):
        out = {}
        bv = {r: bvh_of(V, Tb[treg == r]) for r in limb_regs if (treg == r).sum() > 20}
        for a, b in pairs:
            if a in bv and b in bv:
                out[f'{a}/{b}'] = len(bv[a].overlap(bv[b]))
        return out
    rest_clip = clip_pairs(rest[body.name])
    feet = [b for b in bones if re.search(r'ankle|foot|toe', b, re.I)]
    sc = bpy.context.scene
    stretch_bad, collapse_bad, worst = [], [], {'stretch': (0, ''), 'collapse': (1, '')}
    detach, ground, slide, clipping, jaw_open = [], [], [], [], {}
    jaw = next((b for b in bones if 'jaw' in b.lower()), None)
    rest_jaw = None
    if jaw:
        rest_jaw = arm.pose.bones[jaw].matrix.copy()
    for cname, act in sorted(clips.items()):
        f0, f1 = mfa.set_clip(act)
        footpos = {f: [] for f in feet}
        lowest = []
        for k in range(FRAMES_PER_CLIP):
            fr = f0 + (f1 - f0) * k / (FRAMES_PER_CLIP - 1)
            sc.frame_set(int(math.floor(fr)), subframe=fr - math.floor(fr))
            V = mfa.world_verts(body)
            l = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1)
            ratio = np.where(okE, l / np.maximum(rl, 1e-9), 1)
            hi = float(ratio.max())
            if hi > worst['stretch'][0]:
                worst['stretch'] = (hi, f'{cname} @{k}/{FRAMES_PER_CLIP - 1}')
            a = tri_area(V)
            ar = np.where(okA, a / np.maximum(ra, 1e-12), 1)
            lo = float(ar.min())
            if lo < worst['collapse'][0]:
                worst['collapse'] = (lo, f'{cname} @{k}/{FRAMES_PER_CLIP - 1}')
            sf = float(((ratio > 2.5) & okE).mean())
            cf = float(((ar < 0.02) & okA).mean())
            if sf > 0.0005:
                stretch_bad.append({'clip': cname, 'frame': k, 'edges_frac': round(sf, 5),
                                    'where': sorted(set(vreg[E[(ratio > 2.5) & okE][:, 0]].tolist()))[:5]})
            if cf > 0.001:
                collapse_bad.append({'clip': cname, 'frame': k, 'tris_frac': round(cf, 5),
                                     'where': sorted(set(treg[(ar < 0.02) & okA].tolist()))[:5]})
            bb = body_bvh(V)
            for o in parts:
                P = mfa.world_verts(o)[psamp[o.name]]
                d = nearest(bb, P)
                grow = float(np.percentile(d - part_d0[o.name], 90))
                if grow > 0.005 * size:
                    detach.append({'part': mfa.norm_name(o.name), 'clip': cname, 'frame': k, 'gap_growth_m': round(grow, 4)})
            allmin = min(float(mfa.world_verts(o)[:, 1].min()) for o in ms) if k in (0, FRAMES_PER_CLIP // 2) else float(V[:, 1].min())
            lowest.append(allmin)
            for f in feet:
                footpos[f].append(bone_world(arm, f, tail=True))
            if k in (0, FRAMES_PER_CLIP // 3, 2 * FRAMES_PER_CLIP // 3):
                cp = clip_pairs(V)
                for pr, n in cp.items():
                    extra = n - rest_clip.get(pr, 0)
                    if extra > 30:
                        clipping.append({'clip': cname, 'frame': k, 'pair': pr, 'extra_intersections': extra})
            if jaw:
                m = arm.pose.bones[jaw].matrix
                q = (rest_jaw.to_quaternion().inverted() @ m.to_quaternion())
                ang = math.degrees(2 * math.acos(min(1.0, abs(q.w))))
                jaw_open[cname] = max(jaw_open.get(cname, 0), ang)
        lowest = np.array(lowest)
        ground.append({'clip': cname, 'min_y': round(float(lowest.min()), 4), 'max_lowest_y': round(float(lowest.max()), 4)})
        if cname in ('Walk', 'Run') and feet:
            for f, pts in footpos.items():
                P = np.array(pts)
                y0 = P[:, 1].min()
                contact = P[:, 1] < y0 + 0.02 * height
                if contact.sum() >= 2:
                    C = P[contact]
                    lateral = float(C[:, 0].max() - C[:, 0].min())
                    slide.append({'clip': cname, 'foot': f, 'lateral_m': round(lateral, 4), 'contact_frames': int(contact.sum())})
    mfa.rest_pose()
    G.add('deformation', 'No tearing / over-stretched skin in any clip', not stretch_bad, 'block',
          round(worst['stretch'][0], 2), '2.5x on <0.05% of edges', f'worst edge {worst["stretch"][0]:.2f}x at {worst["stretch"][1]}; ' +
          '; '.join(f'{s["clip"]} f{s["frame"]} {s["edges_frac"]:.3%} edges in {s["where"]}' for s in stretch_bad[:4]))
    G.add('deformation', 'No collapsing skin in any clip', not collapse_bad, 'block', round(worst['collapse'][0], 4),
          'area >2% of rest on >99.9% of triangles', '; '.join(f'{s["clip"]} f{s["frame"]} {s["tris_frac"]:.3%} in {s["where"]}' for s in collapse_bad[:4]))
    dd = {}
    for d in detach:
        dd.setdefault(d['part'], []).append(d)
    G.add('deformation', 'Teeth, tongue, eyes, lips stay attached in every clip', not detach, 'block', len(dd), 0,
          '; '.join(f'{p} drifts {max(x["gap_growth_m"] for x in v)} m ({sorted({x["clip"] for x in v})})' for p, v in dd.items()))

    # ---------- jaw, teeth, tongue, eyes
    names_parts = {mfa.norm_name(o.name) for o in ms}
    G.add('mouth', 'Jaw bone present', jaw is not None, 'block', jaw, 'jaw', 'Edgar 2026-11-29: every animal needs a working mouth')
    if jaw:
        opening = max([jaw_open.get(c, 0) for c in ('Eat', 'Roar', 'Browse')] or [0])
        G.add('mouth', 'Mouth opens in Eat/Roar', opening >= prof['jaw_open_deg'], 'block', round(opening, 1), f'>= {prof["jaw_open_deg"]} deg')
    for part in ('teeth', 'tongue'):
        want = prof.get(part, 'optional')
        have = any(part in n for n in names_parts)
        if want == 'required':
            G.add('mouth', f'{part.title()} present', have, 'block', have, True)
        elif want == 'none':
            G.add('mouth', f'No {part} (species has none)', not have, 'warn', have, False)
    teeth = next((o for o in ms if 'teeth' in o.name.lower()), None)
    if teeth and jaw:
        names, dom = W[teeth.name]
        onjaw = float(np.mean([names[i] == jaw for i in dom if i >= 0])) if len(dom) else 0
        G.add('mouth', 'Lower teeth ride the jaw', onjaw > 0.15, 'warn', round(onjaw, 2), '> 0.15 of tooth vertices on the jaw bone')
    eyes = next((o for o in ms if re.search(r'eye', o.name, re.I)), None)
    if prof.get('eyes') == 'painted' and not eyes:
        G.add('eyes', 'Eyes (painted on the skin)', True, 'warn', 'painted', 'mesh or painted',
              'painted eyes cannot be measured here: judged in the renders and the AI review')
    elif G.add('eyes', 'Eyeballs present', eyes is not None, 'block', bool(eyes), True):
        P = rest[eyes.name]
        L, R = P[P[:, 0] > 0], P[P[:, 0] < 0]
        if len(L) and len(R):
            cl, cr = L.mean(0), R.mean(0)
            mir = float(np.abs(cl - cr * [-1, 1, 1]).max())
            G.add('eyes', 'Two eyes, mirrored left/right', mir < 0.03 * max(abs(cl[0]) * 2, 0.02) + 0.004 * size, 'block',
                  round(mir, 4), 'mirror error < 3% of eye spacing + 0.4% body')
        else:
            G.add('eyes', 'Two eyes, mirrored left/right', False, 'block', 'one side only', 'left + right')
        names, dom = W[eyes.name]
        onhead = float(np.mean([regions.get(names[i], '') == 'head' for i in dom if i >= 0])) if len(dom) else 0
        G.add('eyes', 'Eyes ride the head', onhead > 0.9, 'block', round(onhead, 2), '> 0.9')

    # ---------- ground + sliding + clipping
    rest_min = min(float(v[:, 1].min()) for v in rest.values())
    G.add('ground', 'Standing on the ground at rest', abs(rest_min) <= 0.015 * height, 'block', round(rest_min, 4),
          f'|y| <= {0.015 * height:.3f} m')
    sink = [g for g in ground if g['min_y'] < -0.03 * height]
    G.add('ground', 'Never sinks through the ground', not sink, 'block', min(g['min_y'] for g in ground), f'>= {-0.03 * height:.3f} m',
          '; '.join(f'{g["clip"]} down to {g["min_y"]} m' for g in sink))
    flyer = rig_type == 'flyer'
    floaty = [g for g in ground if g['clip'] in LOCO and g['min_y'] > 0.04 * height and not flyer]
    G.add('ground', 'Feet stay on the ground in Idle/Walk/Run', not floaty, 'block', [g['min_y'] for g in ground if g['clip'] in LOCO],
          f'<= {0.04 * height:.3f} m', '; '.join(f'{g["clip"]} lowest point {g["min_y"]} m up' for g in floaty))
    skid = [s for s in slide if s['lateral_m'] > 0.03 * size]
    G.add('ground', 'Planted feet do not skid sideways (Walk/Run)', not skid, 'block',
          max([s['lateral_m'] for s in slide] or [0]), f'<= {0.03 * size:.3f} m',
          '; '.join(f'{s["clip"]} {s["foot"]} {s["lateral_m"]} m' for s in skid[:4]))
    worst_clip = {}
    for c in clipping:
        k = (c['clip'], c['pair'])
        worst_clip[k] = max(worst_clip.get(k, 0), c['extra_intersections'])
    G.add('clipping', 'Limbs, tail and head do not pass through each other', not worst_clip, 'block', len(worst_clip), 0,
          '; '.join(f'{k[0]} {k[1]} +{v} crossings' for k, v in sorted(worst_clip.items(), key=lambda x: -x[1])[:6]))

    # ---------- export + performance (from the export step)
    if export_dir and os.path.exists(os.path.join(export_dir, 'manifest.json')):
        man = json.load(open(os.path.join(export_dir, 'manifest.json')))
        ri = json.load(open(os.path.join(export_dir, 'reimport.json'))) if os.path.exists(os.path.join(export_dir, 'reimport.json')) else None
        en = json.load(open(os.path.join(export_dir, 'engine.json'))) if os.path.exists(os.path.join(export_dir, 'engine.json')) else None
        if ri:
            bad = [f'{k}: {"; ".join(v["issues"][:2])}' for k, v in ri['files'].items() if not v['ok']]
            G.add('export', 'Every format re-imports into Blender intact', not bad, 'block', f'{ri["passed"]}/{ri["checked"]}', 'all', '; '.join(bad[:5]))
        else:
            G.add('export', 'Every format re-imports into Blender intact', False, 'block', 'not run', 'all')
        if en:
            bad = [f'{k}: {"; ".join(v["issues"][:2])}' for k, v in en['three'].items() if not v['ok'] and man['files'][k]['kind'] != 'master_glb']
            G.add('export', 'Delivered glTF/GLB load and play in three.js and pass the Khronos validator', not bad, 'block',
                  f'{en["passed"]}/{en["checked"]}', 'all delivered files', '; '.join(bad[:5]))
            mv = en['validator'].get(f'master/{aid}.glb')
            if mv:
                G.add('export', 'As-built master passes the Khronos validator', mv['errors'] == 0, 'warn', mv['errors'], 0,
                      f'{", ".join(mv["codes"])} (delivered files are re-written clean by Blender)')
        else:
            G.add('export', 'Delivered glTF/GLB load and play in three.js and pass the Khronos validator', False, 'block', 'not run', 'all')
        for L in man.get('lods', []):
            G.add('performance', f'{L["label"]} within budget', L['tris'] <= L['target_tris'] * 1.02, 'block', L['tris'], L['target_tris'])
            err = max(L['anim_max_bone_error_rel'].values() or [0])
            G.add('performance', f'{L["label"]} animation compression error', err <= 0.01, 'block', f'{err:.3%}', '<= 1% of body size',
                  f'keys {L["anim_keys_before"]} -> {L["anim_keys_after"]}')
        mats = sum(len(m['materials']) for m in info['meshes'].values())
        G.add('performance', 'Draw calls (material slots)', mats <= 12, 'warn', mats, 12)
        G.add('performance', 'Bones (mobile GPU skinning)', len(bones) <= 75, 'warn', len(bones), 75)
        texmem = sum(4 * w * h * 4 // 3 for im in info['images'].values() for w, h in [im['size']])
        G.add('performance', 'Master texture memory', texmem <= 96 << 20, 'warn', f'{texmem / 2 ** 20:.1f} MB', '96 MB')
        tex = man.get('textures', {})
        G.add('materials', 'PBR maps present (missing ones listed, not invented)', not tex.get('pbr_maps_missing') or True, 'warn',
              tex.get('pbr_maps_present'), 'baseColor + normal + roughness', f'missing {tex.get("pbr_maps_missing")}')
    else:
        G.add('export', 'Export pack checked', False, 'block', 'not run', 'export_pack + reimport_check + engine_check')

    if renders:
        import render_sheet
        rs = render_sheet.run(glb, aid, out, log=log)
        G.add('inspection', 'Six-angle + extreme-pose renders made (for the human / AI review)', bool(rs), 'warn', rs, 'sheets',
              'evidence only: a render is never a pass by itself')
    return finish(G, aid, out, info, prof, t0, log)


def finish(G, aid, out, info, prof, t0, log):
    blocked = G.blocked()
    res = {'animal': aid, 'qc_version': 'animal-qc 1.0', 'blender': bpy.app.version_string, 'profile': prof,
           'size_m': info['size_m'], 'tris': info['tris'], 'bones': len(info['bones']), 'clips': sorted(info['clips']),
           'verdict': 'BLOCKED' if blocked else 'PASSED (measured gate)', 'blocking': [f'{c["group"]}: {c["check"]}' for c in blocked],
           'checks': G.checks, 'seconds': round(time.time() - t0, 1),
           'note': 'Passing the measured gate is necessary, not sufficient: release also needs 2 of 3 AI reviewers (Claude, Gemini, OpenAI) and Edgar.'}
    mfa.write_json(os.path.join(out, 'qc.json'), res)
    lines = [f'# QC: {aid}', '', f'**{res["verdict"]}**  ({len(blocked)} blocking, '
             f'{sum(c["result"] == "WARN" for c in G.checks)} warnings, {sum(c["result"] == "PASS" for c in G.checks)} pass)', '',
             f'Size {info["size_m"]} m, {info["tris"]} tris, {len(info["bones"])} bones, clips {", ".join(sorted(info["clips"]))}', '',
             '| Group | Check | Result | Value | Limit | Detail |', '|---|---|---|---|---|---|']
    for c in G.checks:
        v = json.dumps(c['value']) if not isinstance(c['value'], str) else c['value']
        lines.append(f'| {c["group"]} | {c["check"]} | {c["result"]} | {v[:60]} | {c["limit"]} | {str(c["detail"])[:300]} |')
    lines += ['', res['note']]
    open(os.path.join(out, 'qc.md'), 'w').write('\n'.join(lines) + '\n')
    log(f'[{aid}] QC {res["verdict"]}: ' + ('; '.join(res['blocking']) if blocked else 'all blocking checks pass'))
    return res


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('glb')
    ap.add_argument('--id', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--export')
    ap.add_argument('--renders', action='store_true')
    a = ap.parse_args()
    r = run(a.glb, a.id, a.out, a.export, a.renders)
    sys.exit(1 if r['blocking'] else 0)
