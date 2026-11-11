"""G5 assembly ("real"): a body with structure and thickness, and real parts in and behind it.

Body: the G4 surface as a solid with
  * a cabin cavity: the skin is SKIN thick around the cabin (doors, roof, pillars, bulkheads), so the window openings
    show the panel's thickness;
  * every opening cut with a rolled (quarter-round) edge that folds inward: windshield, side glass, rear glass, lamp
    buckets, grilles, intakes, vents, louvres, exhaust panel; pockets are at least 6 in deep where they are intakes;
  * panel-gap grooves along the shut lines (doors with the roof cut, front and rear clams, front lid, fuel doors);
  * deeper wheel wells (the well wall sits RN.TUB_EXTRA inboard of the tyre), black liners.
Parts (closed solids, each clear of the others and attached within ATTACH): glass and rubber seals in every window,
headlamp / driving lamp / tail lamp assemblies, wire-mesh panels and slats set back in the pockets, exhaust tips,
hollow wheels with brake discs, calipers, uprights, wishbones, coil-overs, half shafts, transaxle, exhaust pipes and
mufflers, seats, dash, gauges, steering wheel, shifter, roll bar.
"""
import numpy as np, trimesh
import manifold3d as mf
from . import build, regions as RG, regions5 as R5
from ..parts import surface as SF, lamps as LP, running as RN, cabin as CB, inserts as IS

LABELS5 = ['paint', 'lip', 'edge', 'pocket', 'pocket_floor', 'cabin_trim', 'wheelhouse', 'gap', 'floor_pan', 'mirror',
           'mirror_glass', 'lamp_bucket']
LID5 = {k: i for i, k in enumerate(LABELS5)}
PAINTED = ('paint', 'lip', 'edge')
LOD5 = {0: dict(ns=150, nu=132, wheel_seg=24, h=0.6, grooves=True, detail=2, glass_in=2.6, glass_edge=0.7, simplify=0.011),
        1: dict(ns=104, nu=92, wheel_seg=22, h=0.9, grooves=True, detail=1, glass_in=3.0, glass_edge=0.9, simplify=0.015),
        2: dict(ns=66, nu=58, wheel_seg=16, h=1.3, grooves=False, detail=0, glass_in=4.5, glass_edge=1.3, simplify=0.03),
        # G6 game LOD: LOD0 with a coarser flat-area simplify (the bake carries the surface detail)
        'g6': dict(ns=150, nu=132, wheel_seg=24, h=0.6, grooves=True, detail=2, glass_in=2.6, glass_edge=0.7, simplify=0.02),
        # G6 high-detail source for baking and stills (not a game LOD): dense skin, fine opening walls, no simplify
        'hi': dict(ns=1100, nu=940, wheel_seg=96, h=0.15, grooves=True, detail=2, glass_in=0.8, glass_edge=0.2, simplify=0.0)}
SKIN = 0.35
CLEAR = 0.06
CAB_X = (-13.0, 31.8)
GLASS = dict(seal=(-0.045, -0.33, 0.08, 0.55), glass=(-0.375, 0.22, 0.42))           # levels and depths (inches)
COVER = dict(seal=(-0.045, -0.14, 0.03, 0.22), glass=(-0.185, 0.05, 0.17))
LENS = dict(seal=(-0.045, -0.255, 0.04, 0.32), glass=(-0.30, 0.10, 0.50))


def seams5(b):
    """G5 shut lines (continuous fields): the door's front edge follows the A-pillar's rear edge above the belt."""
    zf = b.f['zf']; S = RG.panel_lines(b)

    def smin(a, c, k=0.6): return -RG.smax(-a, -c, k=k)

    def door(P, N):
        x, y, z = P[..., 0], np.abs(P[..., 1]), P[..., 2]
        xf = smin(np.full_like(x, 26.5), R5.GH['sg_front'] - (z - 30.5) * R5.GH['sg_rake'] + 1.25)   # inside the A-pillar
        return RG.smax(x - xf, -13.2 - x, 9.5 - z, 8.5 - y, k=0.8)

    def front_clam(P, N):
        x, y = P[..., 0], np.abs(P[..., 1]); return RG.smax(x - 27.6, x - (33.0 - 0.010 * y ** 2), k=0.5)

    def fuel(P, N):
        x, z = P[..., 0], P[..., 2]
        return RG.smax(np.hypot(x + 16.3, z - 22.4) - 1.55, RG.facing(np.abs(N), 1, 1, 0.5), k=0.2)

    return {'door': door, 'front_clam': front_clam, 'rear_clam': S['rear_clam'], 'front_lid': S['front_lid'], 'fuel_door': fuel}


def _mesh(man):
    o = man.to_mesh(); V = np.asarray(o.vert_properties); T = np.asarray(o.tri_verts).astype(np.int64)
    fid = np.asarray(o.face_id).astype(int) if len(T) else np.zeros(0, int)
    return V, T, fid


def _tm(man):
    V, T, _ = _mesh(man); return trimesh.Trimesh(V[:, :3], T, process=False)


def body_solid(b, ns, nu):
    ST, F = build.grid(b, ns, nu)
    m = trimesh.Trimesh(b.eval(ST[:, 0], ST[:, 1]), F, process=False)
    m, _, st = build.weld(m, np.zeros(len(F), int), ST)
    if m.volume < 0: m.invert()
    N = build.surface_normals(b, st[:, 0], st[:, 1]); bad = ~np.isfinite(N).all(1); N[bad] = m.vertex_normals[bad]
    Nf = m.face_normals; C = m.triangles_center
    lab = np.where((Nf[:, 2] < -0.6) & (C[:, 2] < 9.0), LID5['floor_pan'], LID5['paint'])
    return m, lab, st, N


def offset_solid(m, N, d, label, box=None):
    """The body surface moved d along its normals (d < 0 inward) as a solid, optionally intersected with a box."""
    o = SF.to_manifold(m.vertices + d * N, m.faces, np.full(len(m.faces), label), np.full((len(m.vertices), 2), -1.0))
    if box is not None:
        lo, hi = np.array(box[0], float), np.array(box[1], float)
        o = o ^ mf.Manifold.cube((hi - lo).tolist()).translate(lo.tolist())
    return o


def tub_cutter(sp):
    c = sp['center']; Ra = sp['od'] / 2 + 1.6; y_in = abs(c[1]) - sp['width'] / 2 - RN.TUB_EXTRA; zc = c[2] + 0.6
    cyl = mf.Manifold.cylinder(height=40.0, radius_low=Ra, circular_segments=96).rotate([-90, 0, 0])
    box = mf.Manifold.cube([2 * Ra, 40.0, zc + 10.0]).translate([-Ra, 0, -(zc + 10.0)])
    t = (cyl + box).translate([c[0], y_in, zc])
    if sp['outward'] < 0: t = t.mirror([0, 1, 0])
    V, T, _ = _mesh(t)
    return SF.to_manifold(V[:, :3], T, np.full(len(T), LID5['wheelhouse']), np.full((len(V), 2), -1.0)), (Ra, zc - c[2])


def mirrors():
    out = None
    for sgn in (1, -1):
        head = mf.Manifold.sphere(1.0, 24).scale([1.4, 2.1, 1.25]).translate([23.6, sgn * 29.8, 32.4])
        foot = mf.Manifold.hull(mf.Manifold.sphere(1.0, 16).scale([1.7, 0.9, 0.8]).translate([24.0, sgn * 28.4, 30.1])
                               + mf.Manifold.sphere(1.0, 16).scale([0.9, 0.7, 0.5]).translate([23.7, sgn * 29.5, 31.6]))
        face = (mf.Manifold.cylinder(height=0.8, radius_low=1.0, circular_segments=24).rotate([0, -90, 0])
                .scale([1.0, 1.65, 0.92]).translate([22.55, sgn * 29.8, 32.4]))
        for m_, l in ((head + foot, 'mirror'),):
            V, T, _ = _mesh(m_); q = SF.to_manifold(V[:, :3], T, np.full(len(T), LID5[l]), np.full((len(V), 2), -1.0))
            out = q if out is None else out + q
        V, T, _ = _mesh(face); fq = SF.to_manifold(V[:, :3], T, np.full(len(T), LID5['mirror_glass']), np.full((len(V), 2), -1.0))
        out = out - fq
    return out


class Assembly:
    """Builds every LOD from one dense surface (contours, region fields) of body b."""
    def __init__(self, b, log=print):
        self.b = b; self.log = log
        self.ds = SF.DenseSurface(b, build.surface_normals)
        self.R = R5.build(b); self.S = seams5(b)
        self.f = {k: self.ds.field(fn) for k, fn in self.R.items()}
        self.loops = {k: self._largest(self.ds.loops(self.f[k])) for k in R5.OPENINGS}
        self.seam_paths = {}
        for k, fn in self.S.items():
            v = self.ds.field(fn); paths = []
            for lp in self.ds.loops(v, continuity=2.0):
                keep = lp['P'][:, 2] > 7.0                       # no grooves across the floor
                if keep.all(): paths.append((lp, lp['closed']))
                else:
                    idx = np.nonzero(keep)[0]
                    if not len(idx): continue
                    br = np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1)
                    if lp['closed'] and len(br) > 1 and br[0][0] == 0 and br[-1][-1] == len(keep) - 1:
                        br = [np.r_[br[-1], br[0]]] + br[1:-1]
                    for q in br:
                        if len(q) > 3: paths.append(({k_: lp[k_][q] for k_ in ('P', 'N', 'ST')}, False))
            self.seam_paths[k] = paths
        log(f'G5 surface: {len(self.ds.V)} dense vertices; openings {{{", ".join(f"{k}: {len(v)}" for k, v in self.loops.items())}}}; '
            f'seams {{{", ".join(f"{k}: {len(v)}" for k, v in self.seam_paths.items())}}}')

    @staticmethod
    def _largest(L):
        """Keep the largest closed loop on each side (left / right / centre): drops stray specks of a region."""
        best = {}
        for l in L:
            if not l['closed']: continue
            y = l['P'][:, 1].mean(); side = 'L' if y > 0.5 else ('R' if y < -0.5 else 'C')
            ln = float(np.linalg.norm(np.diff(l['P'], axis=0), axis=1).sum())
            if side not in best or ln > best[side][0]: best[side] = (ln, l)
        return [v[1] for v in best.values()]

    def level_loops(self, name, level, near):
        return [l for l in self.ds.loops(self.f[name], level=level) if np.linalg.norm(l['P'].mean(0) - near) < 8.0]

    def build(self, lod=0):
        p = LOD5[lod]; b = self.b; log = self.log; ds = self.ds
        m, lab, st, N = body_solid(b, p['ns'], p['nu'])
        body = SF.to_manifold(m.vertices, m.faces, lab, st)
        tri0 = len(m.faces)
        specs = b.wheel_specs
        tubs = {}; cut = []
        for k, sp in specs.items():
            c, tr_ = tub_cutter(sp); cut.append(c); tubs[k] = tr_
        body = body - mf.Manifold.batch_boolean(cut, mf.OpType.Add)
        cav = offset_solid(m, N, -SKIN, LID5['cabin_trim'], ([CAB_X[0], -40, 0.5], [CAB_X[1], 40, 50]))
        core_cab = offset_solid(m, N, -(SKIN + CLEAR), 0, ([CAB_X[0] + CLEAR, -40, 0.5], [CAB_X[1] - CLEAR, 40, 50]))
        body = body - cav
        parts = {}; info = {}
        cutters = []; MY = np.array([1.0, -1.0, 1.0])
        sideof = lambda lp: 'L' if lp['P'][:, 1].mean() > 0.5 else ('R' if lp['P'][:, 1].mean() < -0.5 else 'C')
        for name, (kind, depth, insert) in R5.OPENINGS.items():
            fn = self.R[name]; f = self.f[name]; done = {}
            for i, lp in sorted(enumerate(self.loops[name]), key=lambda t: 'LCR'.index(sideof(t[1]))):
                side = sideof(lp)
                if side == 'R' and 'L' in done:
                    # the right-hand opening is the left one mirrored: exact symmetry (independent contours differ by
                    # their sampling, a few hundredths of an inch)
                    c = done['L'][0].mirror([0, 1, 0]); iL = done['L'][1]
                    inf = dict(iL, axis=iL['axis'] * MY, P=iL['P'] * MY, N=iL['N'] * MY, O=iL['O'] * MY)
                    lp = dict(lp, P=iL['loop']['P'] * MY, N=iL['loop']['N'] * MY)
                    cutters.append(c); info[(name, side)] = dict(inf, loop=lp); continue
                inside = ds.V[(f < 0) & (np.linalg.norm(ds.V - lp['P'].mean(0), axis=1) < 40)]
                lamp = insert in ('headlamp', 'driving_lamp', 'taillight')
                lid = (LID5['lip'], LID5['edge'], LID5['pocket_floor']) if kind == 'window' else \
                      (LID5['lip'], LID5['lamp_bucket' if lamp else 'pocket'], LID5['lamp_bucket' if lamp else 'pocket_floor'])
                try:
                    c, inf = SF.opening_cutter(lp, fn, inside, lid, depth=depth, lip=0.2 if kind == 'window' else 0.18,
                                               walls='normal' if kind == 'window' else 'axis', h=p['h'])
                except RuntimeError as e:
                    raise RuntimeError(f'{name} loop {i}: {e}')
                cutters.append(c)
                info[(name, side)] = dict(loop=lp, kind=kind, depth=depth, insert=insert, **inf)
                done[side] = (c, info[(name, side)])
        body = body - mf.Manifold.batch_boolean(cutters, mf.OpType.Add)
        self.info = info
        log(f'  LOD{lod}: openings cut ({len(cutters)})')
        if p['grooves']:
            gl = []
            for k, paths in self.seam_paths.items():
                for path, closed in paths:
                    yc = float(path['P'][:, 1].mean())
                    if yc < -0.5: continue                        # right-hand shut lines: the left ones mirrored
                    sp_ = SF.simplify_path(path, tol=0.03, closed=closed, hmax={0: 3.0, 'g6': 3.0, 'hi': 0.6}.get(lod, 5.0))
                    g = SF.groove_cutter(sp_, closed=closed)
                    V, T, _ = _mesh(g); gm = SF.to_manifold(V[:, :3], T, np.full(len(T), LID5['gap']), np.full((len(V), 2), -1.0))
                    gl.append(gm)
                    if yc > 0.5: gl.append(gm.mirror([0, 1, 0]))
            body = body - mf.Manifold.batch_boolean(gl, mf.OpType.Add)
            log(f'  LOD{lod}: {len(gl)} panel-gap grooves')
        if not getattr(self, 'no_mirrors', False): body = body + mirrors()      # G6 fits its own chrome mirrors
        n0 = body.num_tri(); body = body.simplify(p['simplify'])      # merges flat / near-flat triangles (floor, cabin)
        if body.status() != mf.Error.NoError: raise RuntimeError(f'body: {body.status()}')
        log(f'  LOD{lod}: body simplified {n0} -> {body.num_tri()} triangles (tolerance {p["simplify"]} in)')
        parts['body'] = dict(man=body, kind='body')
        # ---- inserts in the openings
        det = p['detail']
        def band(name, lp_near, seal, glass, ax, pre, side, hin=p['glass_in'], hedge=p['glass_edge'], split=None):
            f = self.f[name]
            Lo = self.level_loops(name, seal[0], lp_near); Li = self.level_loops(name, seal[1], lp_near)
            Lg = self.level_loops(name, glass[0], lp_near)
            if Lo and Li:
                s_, _ = SF.band_solid(ds, f, Lo[0], Li[0], seal[2], seal[3], ax, h_in=hin, h_edge=hedge)
                parts[f'{pre}_seal_{side}'] = dict(man=_man(s_), kind='seal' if pre.startswith('glass') else 'chrome')
            g, _ = SF.band_solid(ds, f, Lg[0], None, glass[1], glass[2], ax, h_in=hin, h_edge=hedge)
            return _man(g)
        for (name, side), inf in info.items():
            ins = inf['insert']; ax = inf['axis']; lp = inf['loop']; ctr = lp['P'].mean(0)
            if ins == 'glass':
                parts[f'glass_{name}_{side}'] = dict(man=band(name, ctr, GLASS['seal'], GLASS['glass'], ax, f'glass_{name}', side), kind='glass')
            elif ins in ('headlamp', 'driving_lamp', 'taillight'):
                core = SF.pocket_core(inf['P'], inf['N'], ax, inf['floor'], CLEAR, lip=inf['lip'])
                w_floor = inf['floor'] - ctr @ ax
                if ins == 'headlamp':
                    parts[f'headlamp_cover_{side}'] = dict(man=band(name, ctr, COVER['seal'], COVER['glass'], ax, 'headlamp_cover', side), kind='glass')
                    if det >= 1:
                        lens = LP.lens_disc(ctr, ax, 2.9, -1.95, -1.55, core)
                        parts[f'headlamp_lens_{side}'] = dict(man=lens, kind='lamp_head_lens')
                        refl, bulb = LP.reflector_bulb(ctr, ax, 2.9, w_floor + CLEAR, -1.95 - CLEAR, core)
                        parts[f'headlamp_reflector_{side}'] = dict(man=refl, kind='reflector')
                        if det >= 2: parts[f'headlamp_bulb_{side}'] = dict(man=bulb, kind='bulb_head')
                else:
                    lens = band(name, ctr, LENS['seal'], LENS['glass'], ax, ins, side)
                    lv = _tm(lens).vertices; w_lens = float((lv @ ax).min() - ctr @ ax)
                    if ins == 'taillight':
                        up, dn = LP.halves(lens, ctr, [0, 0, 1.0])
                        parts[f'taillight_turn_{side}'] = dict(man=up, kind='lamp_turn_rear')
                        parts[f'taillight_red_{side}'] = dict(man=dn, kind='lamp_tail')
                    else:
                        parts[f'driving_lamp_lens_{side}'] = dict(man=lens, kind='lamp_drive')
                    if det >= 1:
                        R_ = 2.3 if ins == 'taillight' else 2.0
                        refl, bulb = LP.reflector_bulb(ctr, ax, R_, w_floor + CLEAR, w_lens - CLEAR, core, bulb_r=0.35)
                        parts[f'{ins}_reflector_{side}'] = dict(man=refl, kind='reflector')
                        if det >= 2: parts[f'{ins}_bulb_{side}'] = dict(man=bulb, kind='bulb_tail' if ins == 'taillight' else 'bulb_head')
            elif ins in ('mesh', 'slats', 'exhaust'):
                core = SF.pocket_core(inf['P'], inf['N'], ax, inf['floor'], CLEAR, lip=inf['lip'])
                rim = inf['rim']
                if ins == 'mesh':
                    parts[f'mesh_{name}_{side}'] = dict(man=IS.mesh_panel(core, ax, rim, setback=1.5), kind='mesh')
                elif ins == 'slats' and det >= 1:
                    s_ = IS.slats(core, ax, rim, along=[1.0, 0, 0])
                    if s_ is not None: parts[f'slats_{name}_{side}'] = dict(man=s_, kind='slats')
                elif ins == 'exhaust':
                    parts['exhaust_tips'] = dict(man=IS.tips(core, ax, rim, [(0, 2.4, 17.8), (0, -2.4, 17.8)], r=1.45), kind='exhaust')
        log(f'  LOD{lod}: {len(parts)} parts after inserts')
        # ---- running gear
        for k, sp in specs.items():
            wm, wl = RN.wheel(sp, nseg=p['wheel_seg'])
            parts[f'wheel_{k}'] = dict(mesh=wm, labels=wl, kind='wheel', spec=sp)
            Ra, dz = tubs[k]
            if det >= 1:
                roof = lambda xl, Ra=Ra, dz=dz: dz + np.sqrt(max(Ra ** 2 - xl ** 2, 0.0))
                for nm, (mm, ll) in RN.corner(sp, roof, driven=k.startswith('R')).items():
                    if det < 2 and nm in ('wishbones', 'halfshaft', 'coilover'): continue
                    parts[f'{nm}_{k}'] = dict(mesh=mm, labels=ll, kind=nm)
        # ---- cabin
        zf0 = float(b.g['zb'](0.0)) + SKIN
        cab = dict(floor_z=zf0 + CLEAR, seat_x=1.0, seat_y=10.5, dash_x=24.0, dash_z=25.0, wheel_y=10.5,
                   roof_z=float(b._ctop(0.0)) - SKIN, rear_x=CAB_X[0], half_w=30.0, sill_y=27.0)
        # keep-out: the cabin parts stay clear of the window seals and glass (plug from outside the skin down past the seal)
        plugs = []
        for (name, side), inf in info.items():
            if inf['kind'] != 'window': continue
            Lp = self.level_loops(name, 0.1, inf['loop']['P'].mean(0))
            if Lp:
                t_, _ = SF.band_solid(ds, self.f[name], Lp[0], None, -0.5, GLASS['seal'][3] + 2 * CLEAR, inf['axis'], h_in=p['glass_in'], h_edge=p['glass_edge'])
                plugs.append(_man(t_))
        if plugs: core_cab = core_cab - mf.Manifold.batch_boolean(plugs, mf.OpType.Add)
        for nm, mm in CB.build(cab, core_cab).items():
            if det < 1 and nm not in ('seats', 'dash'): continue
            if det < 2 and nm in ('gauges', 'shifter', 'shifter_lever'): continue
            parts[f'cabin_{nm}'] = dict(man=mm, kind=f'cabin_{nm}')
        # ---- underbody
        if det >= 2:
            shell = offset_solid(m, N, CLEAR, 0)
            for nm, mm in IS.underbody(shell, float(b.wheel_specs['RL']['center'][0]), b.x_tail, lambda x: float(b.g['zb'](x)), 0.0).items():
                parts[nm] = dict(man=mm, kind=nm)
        # right-hand inserts are the left-hand ones mirrored (exact symmetry)
        for k in list(parts):
            kl = k[:-2] + '_L'
            if k.endswith('_R') and kl in parts and 'man' in parts[k] and 'man' in parts[kl]:
                parts[k]['man'] = parts[kl]['man'].mirror([0, 1, 0])
        # finalise meshes (an insert clipped away entirely is reported and dropped, never kept as an empty part)
        for k in [k for k, v in parts.items() if 'man' in v and v['man'].is_empty()]:
            log(f'  LOD{lod}: WARNING {k} is empty after clipping, dropped'); del parts[k]
        for k, v in parts.items():
            if 'mesh' not in v:
                V, T, fid = _mesh(v['man']); v['mesh'] = trimesh.Trimesh(V[:, :3], T, process=False)
                v['labels'] = fid; v['props'] = V[:, 3:5] if V.shape[1] >= 5 else None
        log(f'  LOD{lod}: body {len(parts["body"]["mesh"].faces)} tris (surface {tri0}); total {sum(len(v["mesh"].faces) for v in parts.values())}')
        return parts


def _man(t):
    return mf.Manifold(mf.Mesh(vert_properties=t.vertices.astype(np.float32), tri_verts=t.faces.astype(np.uint32)))
