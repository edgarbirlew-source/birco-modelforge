"""ModelForge parametric tree generator (tree library lane, 2026-11-29).

One generator, species presets in species.json. A tree is grown as a skeleton of stems (trunk, scaffold limbs, branches,
twigs) inside a species crown envelope, then meshed at several levels of detail:
  lod0  close-up: full skeleton, root flare, branch collars, folded two-sided leaf-spray cards (front/underside art)
  lod1  mid:      thin twigs dropped, fewer ring sides, fewer and larger sprays
  lod2  far:      limbs only + big sprays
  lod3  billboard: crossed cards with a rendered picture of lod0 (made by bake.py)
Parts per LOD: bark, leaves (and bloom where the species flowers); the billboard is one part.
Node names <tree>__lod<k>__<part> (car-game src/mfkit.js convention). Wind attributes _WIND_A/_WIND_B/_WIND_C follow the
plant-variation lane's convention (core/flora): A = branch pivot xyz + phase, B = leaf pivot xyz + phase (w=-1 on wood),
C = level, stiffness, trunk bend weight, mass.

Usage: build_tree(species_id, seed=1, overrides=None) -> Tree ; Tree.lod(k) -> {part: Mesh}
Overrides (from the variation lane's resolveVariant().params): height_m, canopy_width_m, trunk_dbh_m, leaf_density,
lean_deg, lean_azimuth_deg, form ('forest' | 'landscape'), season ('summer'|'bloom'|'fruit'|'winter').
"""
import json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SPECIES = json.load(open(os.path.join(HERE, 'species.json')))
UP = np.array([0.0, 1.0, 0.0])


def nrm(v):
    v = np.asarray(v, float); l = np.linalg.norm(v)
    return v / l if l > 1e-12 else v


def perp_frame(t):
    t = nrm(t); a = np.array([1.0, 0, 0]) if abs(t[0]) < .9 else np.array([0, 0, 1.0])
    a = nrm(np.cross(t, a)); b = np.cross(t, a)
    return a, b


def rot(v, axis, ang):
    """rotate v about unit axis (Rodrigues)"""
    axis = nrm(axis); c, s = math.cos(ang), math.sin(ang)
    return v * c + np.cross(axis, v) * s + axis * np.dot(axis, v) * (1 - c)


# ---------------------------------------------------------------- crown envelope
def shape_ratio(shape, pos):
    """crown radius (0..1 of max) at relative height pos (0 = crown base, 1 = top)"""
    pos = min(max(pos, 0.0), 1.0)
    if shape in ('pyramidal', 'pyramidal_dense', 'conical'):
        return .12 + .88 * (1 - pos) ** .95 * min(1, pos * 6 + .5)
    if shape == 'oval':
        return .2 + .8 * math.sin(math.pi * pos) ** .8
    if shape == 'oval_tall':
        return .25 + .75 * math.sin(math.pi * (pos * .9 + .05)) ** .7
    if shape == 'pine_crown':
        return .3 + .7 * math.sin(math.pi * min(1, pos * .85 + .1)) ** .6
    if shape == 'spreading':
        return .45 + .55 * math.sqrt(max(0.0, 1 - pos ** 2))
    if shape in ('rounded', 'layered'):
        return .15 + .85 * math.sin(math.pi * pos) ** .55
    return .2 + .8 * math.sin(math.pi * pos)


class Stem:
    __slots__ = ('pts', 'rad', 'level', 'parent', 'kids', 'attach_h', 'phase', 'base', 'leafy', 'uvk', 'len')

    def __init__(self, level, parent=None):
        self.pts, self.rad, self.level, self.parent, self.kids = [], [], level, parent, []
        self.attach_h = 0.0; self.phase = 0.0; self.leafy = False; self.uvk = 1; self.len = 0.0

    def finish(self, tile):
        P = np.array(self.pts); self.pts = P; self.rad = np.array(self.rad)
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1); self.len = float(seg.sum())
        self.base = P[0]
        self.uvk = max(1, int(round(2 * math.pi * self.rad[0] / tile)))

    def at(self, t):
        """point, tangent, radius at fraction t of the length"""
        P = self.pts; seg = np.linalg.norm(np.diff(P, axis=0), axis=1); c = np.concatenate([[0], np.cumsum(seg)])
        s = t * c[-1]; i = min(len(seg) - 1, int(np.searchsorted(c, s, 'right') - 1)); i = max(i, 0)
        f = (s - c[i]) / max(seg[i], 1e-9)
        return P[i] * (1 - f) + P[i + 1] * f, nrm(P[i + 1] - P[i]), self.rad[i] * (1 - f) + self.rad[i + 1] * f


class Tree:
    def __init__(self, sid, seed=1, overrides=None):
        self.sid, self.seed = sid, seed
        self.sp = sp = json.loads(json.dumps(SPECIES[sid]))
        T = sp['tree']; o = overrides or {}
        self.rng = np.random.default_rng(seed * 7919 + 13)
        self.H = o.get('height_m', T['height']) * self.rng.uniform(.93, 1.07)
        k = self.H / T['height']
        self.spread = o.get('canopy_width_m', T['spread'] * k) * self.rng.uniform(.92, 1.08)
        self.dbh = o.get('trunk_dbh_m', T['dbh'] * k ** 1.2)
        self.form = o.get('form', 'landscape')
        if self.form == 'forest':        # forest-grown: taller clear bole, narrow crown pushed up
            self.spread *= .65; T['trunk_frac'] = min(.6, T['trunk_frac'] + .2)
        self.season = o.get('season', 'summer')
        self.leaf_density = o.get('leaf_density', 1.0) * T.get('leaf_density', 1.0)
        self.lean = math.radians(o.get('lean_deg', math.degrees(T.get('lean', .03)) * self.rng.uniform(.3, 1.2)))
        self.lean_az = math.radians(o.get('lean_azimuth_deg', self.rng.uniform(0, 360)))
        self.T = T; self.tile = sp['bark']['tile_m']
        self.crown_base = T['trunk_frac'] * self.H
        self.R = self.spread / 2
        self.stems = []
        self.grow()

    # -------------------------------------------------------- envelope
    def env_r(self, y):
        if y < self.crown_base * .7:
            if self.T['shape'] == 'spreading': return self.R * .95      # live oak limbs reach out low and wide
            return self.R * .35 if not self.T.get('leader') else self.R * .2
        pos = (y - self.crown_base) / max(.1, self.H - self.crown_base)
        if pos > 1: return 0.0
        return self.R * shape_ratio(self.T['shape'], pos)

    def inside(self, p, slack=1.0):
        r = math.hypot(p[0] - self.cx[0], p[2] - self.cx[1])
        return p[1] <= self.H * slack + .05 and r <= self.env_r(p[1]) * slack + .05

    # -------------------------------------------------------- growth
    def grow_stem(self, level, p0, d0, length, r0, parent, attach_h, tip_r=None, gravi=0.0, curve=10.0, droop=0.0,
                  envelope=True, seglen=None):
        rng = self.rng
        s = Stem(level, parent); s.attach_h = attach_h; s.phase = rng.random()
        nseg = max(3, int(length / (seglen or max(.08, length / 14))))
        nseg = min(nseg, 40 if level == 0 else 18 if level == 1 else 9 if level == 2 else 4)
        dl = length / nseg; p = np.array(p0, float); d = nrm(d0)
        tip_r = tip_r if tip_r is not None else max(.003, r0 * .18)
        s.pts.append(p.copy()); s.rad.append(r0)
        wob = nrm(rng.normal(size=3))
        for i in range(1, nseg + 1):
            t = i / nseg
            # tortuosity + gravitropism (+ droop for heavy limbs that sag then turn up at the tip)
            wob = nrm(wob + rng.normal(size=3) * .6)
            d = nrm(d + wob * math.radians(curve) * .5 + UP * (gravi - droop * (1 - t) * 1.2 + droop * t * .5) * dl * 3 / max(length, .5))
            q = p + d * dl
            if envelope and level > 0 and not self.inside(q, 1.0 + .08 * rng.normal()):
                if i > 2 or level >= 2:
                    break
            p = q
            s.pts.append(p.copy())
            s.rad.append(r0 + (tip_r - r0) * (t ** .9))
        if len(s.pts) < 2:
            return None
        s.finish(self.tile)
        # radius to the true end (stem may have been cut by the envelope)
        n = len(s.pts); s.rad = np.array([r0 + (tip_r - r0) * (i / (n - 1)) ** .9 for i in range(n)])
        self.stems.append(s)
        if parent is not None: parent.kids.append(s)
        return s

    def grow(self):
        T, rng, H = self.T, self.rng, self.H
        self.cx = (0.0, 0.0)
        lean_d = nrm(np.array([math.sin(self.lean) * math.cos(self.lean_az), math.cos(self.lean), math.sin(self.lean) * math.sin(self.lean_az)]))
        r0 = self.dbh / 2
        leader = T.get('leader', True)
        trunk_len = H * (.97 if leader else T['trunk_frac'] + .06)
        trunk = self.grow_stem(0, (0, -.25, 0), lean_d, trunk_len + .25, r0 * 1.05, None, 0, tip_r=(.012 if leader else r0 * .55),
                               gravi=.02, curve=T['curve'][0], envelope=False, seglen=.25)
        self.trunk = trunk
        lens = T['len_ratio']; nb = T['branches']; downs = T['down']; curves = T['curve']; gr = T['gravi']
        lvl1 = []
        if not leader:   # decurrent: trunk splits into scaffold limbs
            ns = int(rng.integers(T['scaffolds'][0], T['scaffolds'][1] + 1))
            az0 = rng.uniform(0, 2 * math.pi)
            for i in range(ns):
                t = rng.uniform(.82, .99)
                p, tg, r = trunk.at(t)
                az = az0 + i * 2 * math.pi / ns + rng.normal(0, .25)
                ang = math.radians(rng.uniform(*T['scaffold_angle']))
                d = nrm(np.array([math.sin(ang) * math.cos(az), math.cos(ang), math.sin(ang) * math.sin(az)]))
                L = T['scaffold_len'] * max(self.R / max(math.sin(ang), .4), (H - p[1]) * .9) * rng.uniform(.8, 1.1)
                rs = r * math.sqrt(1.0 / ns) * rng.uniform(.95, 1.15) * 1.25
                s = self.grow_stem(1, p - tg * r * .3, d, L, min(rs, r * .85), trunk, p[1], gravi=.05, curve=curves[1] * .8,
                                   droop=T.get('droop', 0) * rng.uniform(.6, 1.3), envelope=True, seglen=.3)
                if s: lvl1.append(s)
            # a few low laterals on the trunk below the split
            for i in range(int(rng.integers(0, 3))):
                t = rng.uniform(.55, .8); p, tg, r = trunk.at(t)
                az = rng.uniform(0, 2 * math.pi); ang = math.radians(rng.uniform(50, 75))
                d = nrm(np.array([math.sin(ang) * math.cos(az), math.cos(ang), math.sin(ang) * math.sin(az)]))
                s = self.grow_stem(1, p, d, self.R * .7, r * .35, trunk, p[1], gravi=.05, curve=curves[1], droop=T.get('droop', 0) * .6)
                if s: lvl1.append(s)
        else:            # excurrent: laterals along the leader, sized by the crown envelope
            n = nb[1]
            whorl = T.get('whorls', False)
            az = rng.uniform(0, 2 * math.pi)
            opp = self.sp.get('arrange') == 'opposite'
            k = 0
            while k < n:
                pos = k / n
                y = self.crown_base + (H * .97 - self.crown_base) * (pos ** .9)
                t = y / (trunk_len + .25)
                group = int(rng.integers(3, 6)) if whorl else (2 if opp else 1)
                for g in range(group):
                    a = az + g * 2 * math.pi / group + rng.normal(0, .2)
                    p, tg, r = trunk.at(min(.99, t + rng.normal(0, .004)))
                    down = math.radians(downs[1] + rng.normal(0, 8)) * (1.0 - .45 * pos)   # top branches angle upward
                    d = nrm(np.array([math.sin(down) * math.cos(a), math.cos(down), math.sin(down) * math.sin(a)]))
                    er = self.env_r(y + 1.0)
                    L = max(.5, er * 1.15 / max(math.sin(down), .35)) * rng.uniform(.85, 1.1)
                    rr = min(r * .7, max(.012, r0 * .42 * (L / (self.R * 1.1)) ** 1.1))
                    s = self.grow_stem(1, p, d, L, rr, trunk, p[1], gravi=gr[1], curve=curves[1], droop=T.get('droop', 0))
                    if s: lvl1.append(s)
                    k += 1
                az += math.radians(137.5) if not opp else math.radians(90)
        # deeper levels
        prev = lvl1
        for lev in range(2, T['levels']):
            cur = []
            for par in prev:
                n = max(1, int(round(nb[lev] * min(1.6, max(.4, par.len / (self.R * .6 if lev == 2 else self.R * .25))))))
                az = rng.uniform(0, 2 * math.pi); opp = self.sp.get('arrange') == 'opposite'
                for i in range(n):
                    t = .15 + .82 * ((i + rng.uniform(.2, .8)) / n)
                    p, tg, r = par.at(t)
                    if r < .004: continue
                    az += math.radians(137.5) if not opp else (math.pi if i % 2 else math.radians(90))
                    a, b = perp_frame(tg)
                    side = a * math.cos(az) + b * math.sin(az)
                    side = nrm(side + UP * .25)                      # lateral shoots favour the light
                    down = math.radians(downs[lev] + rng.normal(0, 10))
                    d = nrm(tg * math.cos(down) + side * math.sin(down))
                    L = par.len * lens[lev] * (1 - .45 * t) * rng.uniform(.75, 1.15)
                    if L < .08: continue
                    rr = min(r * .75, max(.004, r * (L / max(par.len, .1)) ** .7 * .9))
                    s = self.grow_stem(lev, p, d, L, rr, par, par.attach_h if par.level >= 1 else p[1], gravi=gr[lev], curve=curves[lev])
                    if s: cur.append(s)
            prev = cur
        for s in prev: s.leafy = True
        # the last two levels carry foliage (outer parts of the penultimate level as well)
        self.leaf_stems = [s for s in self.stems if s.level >= T['levels'] - 2 and s.level > 0]
        if self.sp.get('foliage') == 'needle':
            self.leaf_stems = [s for s in self.stems if s.level >= 1]

    # -------------------------------------------------------- meshing
    def lod(self, k):
        """k = 0/1/2 -> dict part -> Mesh"""
        cfg = [dict(min_r=.009, sides=(24, 8, 4), step=1, spray_n=1.0, spray_s=1.0, cap=3400),
               dict(min_r=.015, sides=(14, 6, 4), step=2, spray_n=.33, spray_s=1.35, cap=1600),
               dict(min_r=.05, sides=(8, 5, 3), step=3, spray_n=.08, spray_s=1.65, cap=440)][k]
        bark = Mesh(); leaves = Mesh(); bloom = Mesh()
        for s in self.stems:
            if s.rad[0] < cfg['min_r'] and s.level > 0: continue
            sides = cfg['sides'][0] if s.level == 0 else cfg['sides'][1] if s.rad[0] > .03 else cfg['sides'][2]
            step = cfg['step'] if s.level > 0 else 1
            if k == 0 and s.level >= 2:
                step = 2
            self.mesh_stem(bark, s, sides, step)
        self.mesh_foliage(leaves, bloom, cfg['spray_n'], cfg['spray_s'], k, cfg['cap'])
        out = {'bark': bark, 'leaves': leaves}
        if bloom.n: out['bloom'] = bloom
        return out

    def trunk_bend(self, s):
        return (s.attach_h if s.level else 0) / self.H

    def mesh_stem(self, m, s, sides, step):
        P = s.pts; R = s.rad; n = len(P)
        idx = list(range(0, n, step))
        if idx[-1] != n - 1: idx.append(n - 1)
        T = self.T; flare = T.get('flare', .3); lobes = T.get('lobes', 4); r0 = self.dbh / 2
        pa = None; rings = []
        vacc = 0.0; prev = None
        pivot = np.zeros(3) if s.level == 0 else s.base
        for j, i in enumerate(idx):
            p = P[i]
            if prev is not None: vacc += np.linalg.norm(p - prev)
            prev = p
            t = P[min(n - 1, i + 1)] - P[max(0, i - 1)]
            a, b = perp_frame(t)
            if pa is not None:
                tn = nrm(t); a = nrm(pa - np.dot(pa, tn) * tn); b = np.cross(tn, a)
            pa = a
            ring = []
            r = R[i]
            if s.level > 0:          # branch collar
                r = r * (1 + .35 * math.exp(-vacc / max(R[0] * 2.5, .01)))
            for q in range(sides + 1):
                th = q / sides * 2 * math.pi
                rr = r
                if s.level == 0:     # root flare with buttress lobes
                    h = p[1]
                    f = math.exp(-max(h, 0) / (r0 * 1.1))
                    rr = r * (1 + flare * 1.3 * f + (.45 * flare * f) * max(0, math.cos(lobes * th + self.seed)) ** 2)
                    rr *= 1 + .025 * math.sin(th * 3 + h * 2.3)
                dvec = a * math.cos(th) + b * math.sin(th)
                pos = p + dvec * rr
                ao = self.ao_wood(pos, s)
                u = q / sides * s.uvk; v = vacc / self.tile
                ring.append(m.v(pos, dvec, (ao, ao, ao), (u, v),
                                wa=(*pivot, s.phase), wb=(0, 0, 0, -1.0),
                                wc=(s.level, max(0, 1 - .3 * s.level), (pos[1] / self.H) if s.level == 0 else self.trunk_bend(s), min(1, R[0] * 4))))
            rings.append(ring)
        for j in range(len(rings) - 1):
            for q in range(sides):
                m.quad(rings[j][q], rings[j][q + 1], rings[j + 1][q + 1], rings[j + 1][q])
        self.mesh_stem_cap(m, s, rings[0][:-1], P[0], P[1] - P[0], tip=False)
        self.mesh_stem_cap(m, s, rings[-1][:-1], P[-1], P[-1] - P[-2], tip=True)

    def mesh_stem_cap(self, m, s, rim, origin, direction, *, tip):
        # Separate UVs and normals keep the cut end distinct from the cylindrical bark chart.
        axis = nrm(direction)
        normal = axis if tip else -axis
        a, b = perp_frame(direction)
        positions = np.asarray([m.P[vertex] for vertex in rim])
        uv = (positions - origin) @ np.stack((a, b)).T / self.tile + .5
        rim_indices = [m.v(m.P[vertex], normal, m.C[vertex], coord,
                           wa=m.A[vertex], wb=m.B[vertex], wc=m.W[vertex])
                       for vertex, coord in zip(rim, uv)]
        centre = origin + axis * s.rad[-1] * .5 if tip else origin
        wind = list(m.W[rim[0]])
        if s.level == 0:
            wind[2] = centre[1] / self.H
        color = np.mean([m.C[vertex] for vertex in rim], axis=0)
        hub = m.v(centre, normal, color, (.5, .5), wa=m.A[rim[0]], wb=m.B[rim[0]], wc=wind)
        for before, after in zip(rim_indices, rim_indices[1:] + rim_indices[:1]):
            first, second = (before, after) if tip else (after, before)
            m.tri(first, second, hub)

    def ao_wood(self, p, s):
        base = .55 + .45 * min(1, max(0, p[1]) / max(self.crown_base, 1))
        if s.level > 0:
            base *= self.crown_shade(p)
        return base

    def crown_shade(self, p):
        """0.45 deep inside the crown .. 1 at the surface (baked ambient occlusion)"""
        er = max(self.env_r(p[1]), .3)
        rr = math.hypot(p[0], p[2]) / er
        top = (p[1] - self.crown_base) / max(.1, self.H - self.crown_base)
        d = min(1.0, max(rr, max(top, 0.0) ** 1.5))
        return .5 + .5 * d ** 1.2

    def mesh_foliage(self, leaves, bloom, nfac, sfac, lodk, cap=6500):
        sp = self.sp; rng = np.random.default_rng(self.seed * 31 + lodk)
        cell = sp['cell_m'] * sfac
        fol = sp.get('foliage', 'broadleaf')
        if self.season == 'winter' and sp['habit'] == 'deciduous':
            return
        bloom_frac = .35 if (self.season == 'bloom' and sp.get('bloom')) else .12 if sp.get('fruit') else 0
        if sp.get('bloom') and self.season == 'summer' and sp['bloom']['kind'] == 'magnolia':
            bloom_frac = .05     # magnolia flowers through early summer
        # spray spacing along leafy stems: dense enough to close the crown
        spacing = sp['cell_m'] * .55 / max(.2, self.leaf_density)
        todo = []
        for s in self.leaf_stems:
            L = s.len
            if L < .05: continue
            start = .25 if s.level < self.T['levels'] - 1 else .05
            if fol == 'needle':
                start = .55 if s.level == 1 else .3    # pines: foliage in tufts at the ends of shoots
            cnt = (L * (1 - start)) / spacing * nfac
            nn = int(cnt) + (1 if rng.random() < cnt - int(cnt) else 0)
            for i in range(nn):
                t = start + (1 - start) * (1 - (rng.random() ** 1.6)) if fol == 'needle' else start + (1 - start) * rng.random()
                p, tg, r = s.at(t)
                todo.append((bool(bloom_frac and rng.random() < bloom_frac), p, tg, cell * rng.uniform(.85, 1.15), s, False))
            p, tg, r = s.at(1.0)           # always a tuft at the tip
            todo.append((False, p, tg, cell * rng.uniform(.9, 1.1), s, True))
        if len(todo) > cap:               # triangle budget: keep an even random subset, enlarge to keep the crown closed
            keep = rng.choice(len(todo), cap, replace=False); grow = min(1.18, math.sqrt(len(todo) / cap) ** .6)
            todo = [todo[i][:3] + (todo[i][3] * grow,) + todo[i][4:] for i in sorted(keep)]
        for (bl, p, tg, size, s, tip) in todo:
            self.card(leaves, bloom if bl else None, p, tg, size, rng, s, fol, tip=tip)

    def card(self, leaves, bloom, p, tg, size, rng, s, fol, tip=False):
        """folded two-sided spray card. up axis = shoot direction (twig grows up the texture)"""
        out = np.array([p[0], 0, p[2]]); out = nrm(out) if np.linalg.norm(out) > .1 else nrm(rng.normal(size=3) * [1, 0, 1])
        if fol == 'needle':
            up = nrm(tg * 1.0 + UP * .35 + rng.normal(size=3) * .25) if not tip else nrm(tg + UP * .4)
        else:
            up = nrm(tg * .6 + out * .5 + UP * .2 + rng.normal(size=3) * .45)
        side = nrm(np.cross(up, rng.normal(size=3) + UP * .5))
        face = np.cross(side, up)
        if np.dot(face, UP) < -0.3: face = -face; side = -side      # leaves face the sky more than the ground
        fold = math.radians(rng.uniform(15, 35))
        h = size; w = size * .5
        base = p - up * h * .04
        # shading normal: blend card normal with direction out of the crown (volume lighting)
        radial = nrm(np.array([p[0], (p[1] - (self.crown_base + self.H) * .5) * .6, p[2]]) + UP * .3)
        shade = self.crown_shade(p)
        cols = (shade, shade, shade)
        cells = [(0, 0), (1, 0), (0, 1), (1, 1)]   # atlas cells (col,row): 0 front, 1 back, 2 bloom/fruit, 3 front b
        fc = 2 if bloom is not None else (3 if rng.random() < .5 else 0)
        m = bloom if bloom is not None else leaves
        pv = tuple(p) + (rng.random(),)
        wa = (*s.base, s.phase); wc = (3, .2, self.trunk_bend(s), .05)
        # two halves folded along the midline
        L = side * w * math.cos(fold) + face * w * math.sin(fold)
        Rr = -side * w * math.cos(fold) + face * w * math.sin(fold)
        quads = [(base + L, base, base + up * h, base + up * h + L, (0.0, .5)), (base, base + Rr, base + up * h + Rr, base + up * h, (.5, 1.0))]
        cx, cy = cells[fc]
        for (a, b, c, d, (u0, u1)) in quads:
            fn = nrm(np.cross(b - a, d - a))
            n_ = nrm(radial * .65 + fn * .35 + UP * .15)
            uv = lambda uu, vv: ((cx + uu) * .5, (cy + 1 - vv) * .5)
            ia = m.v(a, n_, cols, uv(u0, 0), wa=wa, wb=pv, wc=wc); ib = m.v(b, n_, cols, uv(u1, 0), wa=wa, wb=pv, wc=wc)
            ic = m.v(c, n_, cols, uv(u1, 1), wa=wa, wb=pv, wc=wc); id_ = m.v(d, n_, cols, uv(u0, 1), wa=wa, wb=pv, wc=wc)
            m.quad(ia, ib, ic, id_)


class Mesh:
    def __init__(self):
        self.P, self.N, self.C, self.U, self.A, self.B, self.W, self.I = [], [], [], [], [], [], [], []

    @property
    def n(self): return len(self.P)

    def v(self, p, n, c, uv, wa=(0, 0, 0, 0), wb=(0, 0, 0, -1), wc=(0, 1, 0, 0)):
        self.P.append(p); self.N.append(n); self.C.append(c); self.U.append(uv)
        self.A.append(wa); self.B.append(wb); self.W.append(wc)
        return len(self.P) - 1

    def tri(self, a, b, c): self.I += [a, b, c]

    def quad(self, a, b, c, d): self.I += [a, b, c, a, c, d]

    @property
    def tris(self): return len(self.I) // 3

    def arrays(self):
        return dict(P=np.array(self.P, np.float32), N=np.array([nrm(x) for x in self.N], np.float32),
                    C=np.array(self.C, np.float32), U=np.array(self.U, np.float32), A=np.array(self.A, np.float32),
                    B=np.array(self.B, np.float32), W=np.array(self.W, np.float32), I=np.array(self.I, np.uint32))


def build_tree(sid, seed=1, overrides=None):
    return Tree(sid, seed, overrides)
