"""Landscape accessories kit v1 (2026-11-29): the architectural pieces a landscape assembly is built from
(planters, raised beds, edging, trellises, arbors, pergola, gazebo, benches, picnic table, fountains, bird bath,
lighting, fences, stone and retaining walls, pavers, garden bridge, irrigation heads, rain-garden basin).

Real-world sizes come from recon/landscape/SPECS.md (published retail and municipal sizes; estimates are marked there).
Every variant and every LOD is ONE closed solid (boolean union in manifold3d, same method as the farm kit,
recon/scenery/scn_farm_g1.py): nothing pokes through anything, no open edges. Crisp flat-shaded edges; each face takes
the colour of the piece it lies on. Metres, Y up, fronts face -Z, every piece stands on y = 0 (its ground line).

    pip install manifold3d trimesh scipy rtree
    python recon/landscape/lsc_hardscape_g1.py          -> host/public/models/data/lsc_hardscape_v1.glb
    python recon/landscape/lsc_hardscape_g1.py bench_park fence_picket_4ft    (just those, for a quick look)

The variant list (ids, sizes, categories) is also written to host/public/landscape/data/hardscape_catalog.json so the landscape library
screen and the assembly generator can place these pieces by id without opening the GLB.
"""
import json, math, os, sys
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'scenery'))
from scnlib import Kit, Part, s2l, fbm  # noqa: E402
from scn_farm_g1 import Build, lathe, prism, rot  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
OUT = os.path.join(ROOT, 'host', 'public', 'models', 'data')
IN = 0.0254
FT = 0.3048

C = dict(cedar=0xa86e48, cedarDk=0x7e5236, pine=0xc49a64, pineDk=0x8e6a40, white=0xeeeee8, conc=0xbdb6a8, concDk=0x8f887c,
         terra=0xb4643c, terraDk=0x8a4a2c, soil=0x4a3424, mulch=0x5a3a26, steel=0x3a3c40, steelDk=0x24262a, iron=0x1e1e22,
         brick=0x9a4a34, brickDk=0x7a3a28, stone=0x9a948a, stoneDk=0x6e6a62, stone2=0xa89c88, granite=0x8a8682,
         slate=0x5e6066, shingle=0x4e4a48, glass=0xf2e6b8, water=0x3e6a80, galv=0xa4aab0, green=0x2e3a2e, black=0x1a1a1a,
         rock=0x8c8478, rockLt=0xb0a898, rail=0x8a7a5e)


class HB(Build):
    """Build with landscape colouring: the farm kit darkens faces near the ground (soil splash on barns); flat
    hardscape lies on the ground, so keep only a mild weathering."""
    seed = 7

    def solid(self):
        # the farm kit's union nudges every piece by a fraction of a millimetre with seed 7; a few pieces here
        # (fieldstones, arched planks) still graze edge-on with that seed, so part() retries other seeds
        import scn_farm_g1 as farm
        real = np.random.default_rng
        farm.np.random.default_rng = lambda _s: real(self.seed)
        try: U, col = super().solid()
        finally: farm.np.random.default_rng = real
        cen = U.triangles_center
        ground = (.72 + .28 * np.clip(cen[:, 1] / 1.6, 0, 1))[:, None]
        col = col / ground
        return U, np.clip(col, 0, 1)

    def part(self):
        for seed in (7, 8, 9, 10, 11, 12, 13, 14):
            self.seed = seed
            parts, U = super().part()
            r = check(U)
            if r['pinched'] == 0 and r['bodies'] == 1: break
        return parts, U

    def cyl(self, x, z, r, y0, y1, col, sec=None, r2=None):
        r2 = r if r2 is None else r2
        return self.lathe([(0, y0), (r, y0), (r2, y1), (0, y1)], col, at=(x, 0, z), sec=sec)


def jitter(seed):
    return np.random.default_rng(seed)


# ------------------------------------------------------------------ planters and beds
def planter_square(lod):
    """cast concrete cube planter 24 in, soil 2 in below the rim"""
    B = HB(lod); s = 24 * IN; w = 1.75 * IN
    B.box((0, s / 2, 0), (s, s, s), C['conc'])
    B.box((0, s - .02, 0), (s + .03, .04, s + .03), C['concDk'])          # cap band
    B.box((0, s - .045, 0), (s - 2 * w, .02, s - 2 * w), C['soil'])     # soil sits just under the rim (sunk into the body)
    return B


def planter_pot_round(lod):
    """terracotta pot, 20 in across the rim"""
    B = HB(lod); r = 10 * IN; h = 17 * IN
    B.lathe([(0, 0), (r * .66, 0), (r * .70, .02), (r * .92, h - .07), (r * 1.04, h - .065), (r * 1.06, h), (0, h)], C['terra'])
    B.lathe([(0, h - .055), (r * .93, h - .055), (r * .93, h - .035), (0, h - .035)], C['soil'], at=(0, .036, 0))
    return B


def planter_trough(lod):
    """cedar planter box 48 x 16 x 16 in on four short feet"""
    B = HB(lod); L, D, H = 48 * IN, 16 * IN, 16 * IN; f = 1.5 * IN
    for sx in (-1, 1):
        for sz in (-1, 1): B.box((sx * (L / 2 - f), H / 2, sz * (D / 2 - f)), (2 * f, H, 2 * f), C['cedarDk'])
    for k in range(3):
        y = .06 + k * (H - .06) / 3 + (H - .06) / 6
        B.box((0, y, 0), (L - 2 * f + .01, (H - .06) / 3 - .006, D - .01), C['cedar'])
    B.box((0, H - .03, 0), (L - .06, .02, D - .05), C['soil'])
    B.box((0, H + .005, 0), (L + .02, .025, D + .02), C['cedarDk'])
    B.box((0, H - .012, 0), (L - .08, .03, D - .08), C['soil'])
    return B


def raised_bed_4x8(lod):
    """cedar raised bed 4 x 8 ft, 2 x 6 boards two high (11 in), 4 x 4 corner posts, soil 1 in below the top"""
    B = HB(lod); L, D, H = 8 * FT, 4 * FT, 11 * IN; t = 1.5 * IN; p = 3.5 * IN
    for y in (H / 4, 3 * H / 4):
        for sz in (-1, 1): B.box((0, y, sz * (D / 2 - t / 2)), (L, H / 2 - .004, t), C['cedar'])
        for sx in (-1, 1): B.box((sx * (L / 2 - t / 2), y, 0), (t, H / 2 - .004, D - 2 * t + .004), C['cedar'])
    for sx in (-1, 1):
        for sz in (-1, 1): B.box((sx * (L / 2 - t - p / 2 + .01), H / 2 + .01, sz * (D / 2 - t - p / 2 + .01)), (p, H + .02, p), C['cedarDk'])
    B.box((0, H - IN - .03, 0), (L - 2 * t + .004, .06, D - 2 * t + .004), C['soil'])
    return B


# ------------------------------------------------------------------ edging
def edging_steel(lod):
    """steel landscape edging, one 8 ft strip, 4 in deep of which 1 in shows (the rest sits below grade, kept so the
    piece is closed and stakes are visible in section)"""
    B = HB(lod); L = 8 * FT; t = .0032
    B.box((0, -1.5 * IN, 0), (L, 4 * IN, t * 2), C['steel'])
    B.box((0, .5 * IN, 0), (L, .004, t * 3), C['steelDk'])                 # rolled top lip
    for x in (-L / 2 + .15, 0, L / 2 - .15): B.box((x, -3.0 * IN, t + .002), (.03, 4 * IN, .006), C['steelDk'])
    return B


def edging_brick_soldier(lod):
    """brick edging, 8 ft run of 4 x 8 in pavers set on end (soldier course), 2 in proud of the lawn"""
    B = HB(lod); w, h, d = 3.9 * IN, 8 * IN, 2.36 * IN; n = int(8 * FT / (w + .004)); R = jitter(3)
    x0 = -n * (w + .004) / 2
    B.box((0, 2 * IN - h + .006, 0), (n * (w + .004) + .01, .02, d + .02), C['concDk'])   # mortar bed under the bricks joins the run into one piece
    for i in range(n):
        c = C['brick'] if R.random() > .3 else C['brickDk']
        B.box((x0 + (i + .5) * (w + .004), 2 * IN - h / 2, 0), (w, h, d), c, R=rot(R.normal() * .01))
    return B


def edging_stone(lod):
    """natural stone edging: a row of rounded fieldstones 6 to 9 in long along 8 ft"""
    B = HB(lod); x = -4 * FT; R = jitter(5); sec = (10, 7, 5)[lod]
    B.box((0, -.03, 0), (8 * FT - .1, .06, .09), C['soil'])
    while x < 4 * FT - .12:
        l = R.uniform(6, 9) * IN; h = R.uniform(3, 5) * IN
        m = trimesh.creation.icosphere(subdivisions=(2, 1, 1)[lod])
        m.vertices *= [l / 2, h / 2, R.uniform(4, 6) * IN / 2]
        m.vertices += R.normal(size=m.vertices.shape) * .006
        B.put(trimesh.convex.convex_hull(m.vertices), C['stone'] if R.random() > .4 else C['stoneDk'], rot(R.normal() * .15), (x + l / 2, h * .32, 0))
        x += l * .92
    return B


# ------------------------------------------------------------------ trellis, arbor, pergola, gazebo
def trellis_panel(lod):
    """cedar lattice trellis 2 x 6 ft on two stakes"""
    B = HB(lod); W, H = 2 * FT, 6 * FT; s = .75 * IN; y0 = .3
    B.box((-W / 2, (H + y0) / 2, 0), (1.5 * IN, H + y0, 1.5 * IN), C['cedarDk'])
    B.box((W / 2, (H + y0) / 2, 0), (1.5 * IN, H + y0, 1.5 * IN), C['cedarDk'])
    for k in range(1, 4): B.box((-W / 2 + k * W / 4, y0 + H / 2, 0), (s, H, s), C['cedar'])
    for k in range(13): B.box((0, y0 + .04 + k * (H - .08) / 12, s * .9), (W, s, s), C['cedar'])
    return B


def arbor_arch(lod):
    """garden arbor: 4 x 4 posts, 48 in clear width, 7 ft 6 in tall, curved top rails and side lattice"""
    B = HB(lod); W, H, D = 48 * IN, 90 * IN, 24 * IN; p = 3.5 * IN
    for sx in (-1, 1):
        for sz in (-1, 1): B.box((sx * (W / 2 + p / 2), H * .44, sz * D / 2), (p, H * .88, p), C['white'])
        for k in range(8): B.box((sx * (W / 2 + p / 2), .35 + k * .2, 0), (1.0 * IN, .03, D), C['white'])
    n = (14, 9, 6)[lod]
    for sz in (-1, 1):
        for i in range(n):
            a0, a1 = math.pi * i / n, math.pi * (i + 1) / n; R0 = W / 2 + p
            p0 = np.array([-R0 * math.cos(a0), H * .86 + .25 * math.sin(a0), sz * D / 2])
            p1 = np.array([-R0 * math.cos(a1), H * .86 + .25 * math.sin(a1), sz * D / 2])
            mid = (p0 + p1) / 2; d = p1 - p0; L = np.linalg.norm(d)
            B.box(mid, (L + .03, 5.5 * IN, 1.5 * IN), C['white'], R=rot(roll=math.atan2(d[1], d[0])))
    for k in range(7):
        x = -W / 2 - p + k * (W + 2 * p) / 6
        y = H * .86 + .25 * math.sin(math.acos(np.clip(x / (W / 2 + p), -1, 1))) + .06
        B.box((x, y, 0), (1.5 * IN, 1.5 * IN, D + .3), C['white'])
    return B


def pergola_10x10(lod):
    """cedar pergola 10 x 10 ft: 6 x 6 posts, 2 x 8 double beams, 2 x 6 rafters at 16 in, 2 x 2 top slats, 8 ft clear"""
    B = HB(lod); S = 10 * FT; p = 5.5 * IN; Hc = 8 * FT; inset = .3
    for sx in (-1, 1):
        for sz in (-1, 1): B.box((sx * (S / 2 - inset), Hc / 2 + .05, sz * (S / 2 - inset)), (p, Hc + .1, p), C['cedarDk'])
    by = Hc + 3.6 * IN
    for sz in (-1, 1):
        for o in (-1, 1): B.box((0, by, sz * (S / 2 - inset) + o * (p / 2 + .75 * IN - .01)), (S + .3, 7.25 * IN, 1.5 * IN), C['cedar'])
    nr = int(S / (16 * IN)) + 1
    for i in range(nr):
        x = -S / 2 + .05 + i * (S - .1) / (nr - 1)
        B.box((x, by + 5.5 * IN, 0), (1.5 * IN, 5.5 * IN, S + .4), C['cedar'])
    for k in range(9): B.box((0, by + 8.6 * IN, -S / 2 + .2 + k * (S - .4) / 8), (S + .2, 1.5 * IN, 1.5 * IN), C['cedarDk'])
    return B


def gazebo_octagon_12(lod):
    """12 ft octagon gazebo: 8 posts, deck 8 in high, rails 36 in, eave 8 ft, shingle roof to 12 ft 6 in with cupola"""
    B = HB(lod); R = 6 * FT; H = 8 * FT; peak = 12.5 * FT; deck = 8 * IN
    oct_ = [(R * math.cos(math.pi / 8 + k * math.pi / 4), R * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    B.put(prism(oct_, -deck / 2, deck / 2), C['pine'], rot(pitch=-math.pi / 2), (0, deck / 2, 0))
    for k in range(8):
        a = math.pi / 8 + k * math.pi / 4; x, z = R * .96 * math.cos(a), R * .96 * math.sin(a)
        B.box((x, (H + deck) / 2, z), (5.5 * IN, H - deck + .02, 5.5 * IN), C['white'], R=rot(yaw=-a))
        if k == 6: continue                                                     # entry opening faces -Z
        b = math.pi / 8 + (k + .5) * math.pi / 4; L = 2 * R * math.sin(math.pi / 8) * .96
        cx, cz = R * .93 * math.cos(math.pi / 8) * math.cos(b), R * .93 * math.cos(math.pi / 8) * math.sin(b)
        for y in (deck + .1, deck + 36 * IN):
            B.box((cx, y, cz), (L, 3.5 * IN, 1.5 * IN), C['white'], R=rot(yaw=-b + math.pi / 2))
        for j in range(1, 9):
            t = j / 9 - .5
            B.box((cx - math.sin(b) * t * L, deck + .1 + (36 * IN - .1) / 2, cz + math.cos(b) * t * L), (1.25 * IN, 36 * IN - .1, 1.25 * IN), C['white'])
    ro = [(R * 1.12 * math.cos(math.pi / 8 + k * math.pi / 4), R * 1.12 * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    B.box((0, H + .05, 0), (2 * R * .9, .12, .12), C['white']); B.box((0, H + .05, 0), (.12, .12, 2 * R * .9), C['white'])
    ring = [(x, H, z) for x, z in ro] + [(x * .97, H + .1, z * .97) for x, z in ro] + [(0, peak - .9, 0)]
    B.put(trimesh.convex.convex_hull(np.array(ring)), C['shingle'])
    cup = [(.55 * math.cos(math.pi / 8 + k * math.pi / 4), .55 * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]
    B.put(prism(cup, -.45, .25), C['white'], rot(pitch=-math.pi / 2), (0, peak - 1.05, 0))
    top = [(x * 1.3, peak - .82, z * 1.3) for x, z in cup] + [(0, peak, 0)]
    B.put(trimesh.convex.convex_hull(np.array(top)), C['shingle'])
    return B


# ------------------------------------------------------------------ seating
def bench_park(lod):
    """park bench 72 in long, seat 18 in high and 20 in deep, back to 33 in; cast-iron ends, wood slats"""
    B = HB(lod); L, D, Hs, Hb = 72 * IN, 20 * IN, 18 * IN, 33 * IN
    for sx in (-L / 2 + .12, L / 2 - .12):
        B.box((sx, Hs / 2, -D / 2 + .06), (.05, Hs, .06), C['iron'])
        B.box((sx, Hs / 2, D / 2 - .1), (.05, Hs, .06), C['iron'])
        B.box((sx, Hs - .03, 0), (.05, .05, D), C['iron'])
        B.box((sx, (Hs + Hb) / 2, D / 2 - .06), (.05, Hb - Hs + .02, .05), C['iron'], R=rot(pitch=.18))
        B.box((sx, .62, -D / 2 + .1), (.05, .04, .3), C['iron'])                 # arm
        B.box((sx, .42 + .1, -D / 2 + .1 - .11), (.05, .2, .04), C['iron'])
    for k in range(4): B.box((0, Hs + .006, -D / 2 + .05 + k * (D - .1) / 3), (L, 1.0 * IN, 3.5 * IN), C['cedar'])
    for k in range(3):
        y = Hs + .14 + k * .12; z = D / 2 - .06 + (y - (Hs + Hb) / 2) * math.tan(.18) - .035
        B.box((0, y, z), (L, 3.5 * IN, 1.0 * IN), C['cedar'], R=rot(pitch=.18))
    return B


def bench_backless(lod):
    """backless stone bench 60 x 16 x 18 in on two plinths"""
    B = HB(lod); L, D, H = 60 * IN, 16 * IN, 18 * IN
    B.box((0, H - .05, 0), (L, .1, D), C['granite'])
    for sx in (-1, 1): B.box((sx * (L / 2 - .25), (H - .1) / 2 + .01, 0), (.3, H - .1 + .02, D - .06), C['concDk'])
    return B


def picnic_table(lod):
    """6 ft picnic table: top 30 in high, 29 in wide, attached benches 17 in high"""
    B = HB(lod); L, W, Ht, Hs = 6 * FT, 29 * IN, 30 * IN, 17 * IN; Wt = 60 * IN
    for k in range(5): B.box((0, Ht - .02, -W / 2 + (k + .5) * W / 5), (L, 1.5 * IN, W / 5 - .01), C['pine'])
    for sz in (-1, 1):
        for k in range(2): B.box((0, Hs - .02, sz * (Wt / 2 - .12) + (k - .5) * .14), (L, 1.5 * IN, .135), C['pine'])
    for sx in (-1, 1):
        x = sx * (L / 2 - .35)
        for sz in (-1, 1):
            B.box((x, Ht / 2, sz * .28), (1.5 * IN, Ht + .04, 3.5 * IN), C['pineDk'], R=rot(roll=0, pitch=-sz * .55))
        B.box((x, Hs - .07, 0), (1.5 * IN, 3.5 * IN, Wt), C['pineDk'])
        B.box((x, Ht - .07, 0), (1.5 * IN, 3.5 * IN, W - .04), C['pineDk'])
    return B


# ------------------------------------------------------------------ water features
def fountain_tiered(lod):
    """three-tier cast-stone fountain: 6 ft basin 18 in high, total height about 6 ft"""
    B = HB(lod); R0 = 3 * FT
    B.lathe([(0, 0), (R0, 0), (R0, .46), (R0 - .1, .46), (R0 - .1, .14), (0, .14)], C['conc'])
    B.lathe([(0, .14), (R0 - .1, .14), (R0 - .1, .38), (0, .38)], C['water'], at=(0, .001, 0))
    B.lathe([(0, .3), (.16, .3), (.11, .9), (.18, 1.05), (0, 1.05)], C['concDk'])
    B.lathe([(0, 1.02), (.12, 1.02), (.75, 1.12), (.78, 1.22), (.7, 1.22), (0, 1.16)], C['conc'])
    B.lathe([(0, 1.1), (.68, 1.17), (.68, 1.2), (0, 1.2)], C['water'], at=(0, .001, 0))
    B.lathe([(0, 1.15), (.1, 1.15), (.07, 1.5), (.12, 1.6), (0, 1.6)], C['concDk'])
    B.lathe([(0, 1.57), (.08, 1.57), (.45, 1.66), (.47, 1.74), (.4, 1.74), (0, 1.7)], C['conc'])
    B.lathe([(0, 1.68), (.06, 1.68), (.04, 1.9), (.09, 1.96), (0, 1.96)], C['concDk'])
    return B


def bird_bath(lod):
    """pedestal bird bath, 24 in bowl, 28 in tall"""
    B = HB(lod)
    B.lathe([(0, 0), (.2, 0), (.2, .05), (.08, .12), (.06, .55), (.1, .6), (0, .6)], C['conc'])
    B.lathe([(0, .58), (.1, .58), (.3, .66), (.31, .71), (.27, .71), (0, .67)], C['conc'])
    B.lathe([(0, .66), (.265, .69), (.265, .70), (0, .70)], C['water'], at=(0, .001, 0))
    return B


def rain_garden_basin(lod):
    """rain garden bowl, 10 ft across: a ring berm 6 in high around a 6 in deep dish lined with river rock.
    The ground surface is part of the piece (a disc 12 ft across) so it sits on any lawn."""
    B = HB(lod); R = 5 * FT; Rg = 6 * FT; sec = (40, 24, 14)[lod]
    B.lathe([(0, -.25), (Rg, -.25), (Rg, 0), (R + .4, .15), (R, .08), (R * .6, -.08), (0, -.12), (0, -.25)][:-1] + [(0, -.12)], C['mulch'], sec=sec)
    R2 = jitter(11)
    for i in range((60, 30, 14)[lod]):
        a = R2.uniform(0, 2 * math.pi); r = R * .62 * math.sqrt(R2.uniform(0, 1))
        s = R2.uniform(.05, .12); m = trimesh.creation.icosphere(subdivisions=1); m.vertices *= [s, s * .55, s * .8]
        B.put(trimesh.convex.convex_hull(m.vertices + R2.normal(size=m.vertices.shape) * s * .1), C['rock'] if R2.random() > .4 else C['rockLt'],
              rot(yaw=R2.uniform(0, 6)), (r * math.cos(a), -.12 + .08 * (r / R) ** 2 + s * .12, r * math.sin(a)))
    return B


# ------------------------------------------------------------------ lighting
def path_light(lod):
    """low-voltage path light, 18 in tall, 7 in hat"""
    B = HB(lod)
    B.cyl(0, 0, .012, -.15, .38, C['black'], sec=8)
    B.lathe([(0, .34), (.035, .34), (.04, .40), (0, .40)], C['glass'])
    B.lathe([(0, .395), (.09, .4), (.07, .44), (.01, .46), (0, .46)], C['black'])
    return B


def bollard_light(lod):
    """square LED bollard, 30 in tall, 6 in square"""
    B = HB(lod); s = 6 * IN; h = 30 * IN
    B.box((0, h / 2 - .04, 0), (s, h - .08, s), C['steelDk'])
    B.box((0, h - .12, 0), (s - .02, .1, s + .004), C['glass'])
    B.box((0, h - .05, 0), (s + .01, .08, s + .01), C['steelDk'])
    B.box((0, .01, 0), (s + .04, .02, s + .04), C['steelDk'])
    return B


def lamp_post(lod):
    """residential post light: 3 in post 7 ft tall with a lantern head, about 8 ft 4 in overall"""
    B = HB(lod)
    B.lathe([(0, 0), (.11, 0), (.11, .08), (.06, .2), (0, .2)], C['iron'])
    B.cyl(0, 0, 1.5 * IN, .15, 7 * FT, C['iron'], sec=10)
    B.lathe([(0, 7 * FT - .02), (.11, 7 * FT), (.09, 7 * FT + .04), (0, 7 * FT + .04)], C['iron'])
    B.box((0, 7 * FT + .2, 0), (.17, .32, .17), C['glass'])
    for sx in (-1, 1):
        for sz in (-1, 1): B.box((sx * .09, 7 * FT + .2, sz * .09), (.02, .34, .02), C['iron'])
    B.put(trimesh.convex.convex_hull(np.array([(x, 7 * FT + .36, z) for x in (-.15, .15) for z in (-.15, .15)] + [(0, 7 * FT + .52, 0)])), C['iron'])
    return B


def street_light(lod):
    """street light: 25 ft round tapered pole, 6 ft arm, cobra-head luminaire (typical US residential street)"""
    B = HB(lod); H = 25 * FT
    B.lathe([(0, 0), (.22, 0), (.22, .5), (0, .5)], C['concDk'])
    B.cyl(0, 0, .09, .45, H, C['galv'], r2=.055, sec=12)
    B.rod((0, H - .25, 0), (6 * FT + .05, H - .13, 0), .035, C['galv'], sec=10)
    B.put(trimesh.convex.convex_hull(np.array([(6 * FT - .2 + x, H - .25 + y, z) for x in (0, .75) for y in (0, .14) for z in (-.17, .17)] + [(6 * FT + .7, H - .17, 0)])), C['galv'])
    B.box((6 * FT + .17, H - .255, 0), (.5, .03, .26), C['glass'])
    return B


# ------------------------------------------------------------------ fences (one 8 ft bay with its posts)
def fence_privacy_6ft(lod):
    """6 x 8 ft dog-ear privacy fence bay: 4 x 4 posts at 8 ft, three 2 x 4 rails, 5.5 in pickets"""
    B = HB(lod); L, H = 8 * FT, 6 * FT; p = 3.5 * IN
    for x in (-L / 2, L / 2): B.box((x, (H + .05) / 2, 0), (p, H + .05, p), C['pineDk'])
    for y in (.25, H / 2, H - .25): B.box((0, y, p / 2 + .75 * IN - .01), (L, 3.5 * IN, 1.5 * IN), C['pine'])
    n = int(L / (5.5 * IN))
    for i in range(n):
        x = -L / 2 + (i + .5) * L / n
        B.put(prism([(-2.7 * IN, .05), (2.7 * IN, .05), (2.7 * IN, H - .05), (1.6 * IN, H), (-1.6 * IN, H), (-2.7 * IN, H - .05)], 0, .016), C['pine'],
              at=(x, 0, p / 2 + 1.5 * IN - .014))
    return B


def fence_picket_4ft(lod):
    """white picket fence bay 4 x 8 ft (36 in pickets 3.5 in wide, 2 in gaps, posts 48 in with caps)"""
    B = HB(lod); L, H = 8 * FT, 36 * IN; p = 3.5 * IN
    for x in (-L / 2, L / 2):
        B.box((x, 24 * IN, 0), (p, 48 * IN, p), C['white']); B.box((x, 48 * IN + .02, 0), (p + .02, .04, p + .02), C['white'])
    for y in (.2, H - .15): B.box((0, y, p / 2 + .75 * IN - .01), (L, 3.5 * IN, 1.5 * IN), C['white'])
    n = int(L / (5.5 * IN))
    for i in range(n):
        x = -L / 2 + (i + .5) * L / n
        B.put(prism([(-1.75 * IN, .06), (1.75 * IN, .06), (1.75 * IN, H - .07), (0, H), (-1.75 * IN, H - .07)], 0, .016), C['white'], at=(x, 0, p / 2 + 1.5 * IN - .014))
    return B


def fence_split_rail(lod):
    """split-rail fence, 10 ft rails, 2 rails, round posts 4 ft"""
    B = HB(lod); L = 10 * FT
    for x in (-L / 2, L / 2): B.cyl(x, 0, .075, 0, 4 * FT, C['rail'], sec=(9, 7, 5)[lod])
    for y in (.55, 1.0):
        B.put(prism([(-.06, -.04), (.06, -.05), (.07, .04), (-.02, .06)], -L / 2 - .1, L / 2 + .1), C['rail'], rot(yaw=math.pi / 2), (0, y, 0))
    return B


def fence_wrought_iron(lod):
    """black steel ornamental fence, 4 x 8 ft panel: 2 in posts, 3 rails, 5/8 in pickets at 4 in with spear tips"""
    B = HB(lod); L, H = 8 * FT, 4 * FT
    for x in (-L / 2, L / 2):
        B.box((x, (H + .1) / 2, 0), (2 * IN, H + .1, 2 * IN), C['iron'])
        B.lathe([(0, H + .08), (.04, H + .08), (.02, H + .16), (0, H + .2)], C['iron'], at=(x, 0, 0), sec=8)
    for y in (.12, H - .3, H - .08): B.box((0, y, 0), (L, 1 * IN, 1 * IN), C['iron'])
    n = int(L / (4 * IN))
    for i in range(1, n):
        x = -L / 2 + i * L / n
        B.box((x, (H + .02) / 2 + .02, 0), (.016, H - .02, .016), C['iron'])
        B.put(trimesh.convex.convex_hull(np.array([(x + a, H - .01, b) for a in (-.016, .016) for b in (-.016, .016)] + [(x, H + .1, 0)])), C['iron'])
    return B


def fence_chain_link(lod):
    """galvanised chain-link fence bay 4 x 10 ft: 2 3/8 in posts, top rail; the woven mesh is a thin closed sheet with
    the diamond pattern in its colour (a wire-by-wire mesh would cost 20k+ triangles a bay)"""
    B = HB(lod); L, H = 10 * FT, 4 * FT
    for x in (-L / 2, L / 2):
        B.cyl(x, 0, 1.19 * IN, 0, H + .04, C['galv'], sec=10)
        B.lathe([(0, H + .03), (.04, H + .03), (.035, H + .07), (0, H + .09)], C['galv'], at=(x, 0, 0), sec=10)
    B.rod((-L / 2, H - .02, 0), (L / 2, H - .02, 0), .83 * IN, C['galv'], sec=10)

    B.rod((-L / 2, .04, 0), (L / 2, .04, 0), .004, C['galv'], sec=6)                          # bottom tension wire
    # the woven 2 in diamond mesh is a see-through textured panel (alpha mask), as games and archviz do: modelled
    # wire by wire it costs 70k triangles a bay. The panel is its own thin closed box beside the frame solid.
    p = Part('mesh', 'chainlink'); x0, x1, y0, y1, z0, z1 = -L / 2, L / 2, .04, H - .02, .016, .019
    bx = trimesh.creation.box(bounds=[(x0, y0, z0), (x1, y1, z1)])
    for f, nf in zip(bx.faces, bx.face_normals):
        ids = [p.v(bx.vertices[i], nf, [1, 1, 1], ((bx.vertices[i][0] - x0) / (x1 - x0), 1 - (bx.vertices[i][1] - y0) / (y1 - y0))) for i in f]
        p.tri(*ids)
    B.extra = [p]
    return B


# ------------------------------------------------------------------ walls
def stone_wall_dry(lod):
    """dry-stacked fieldstone wall, 8 ft long, 30 in high, 20 in thick at the base with a slight batter"""
    B = HB(lod); L, H, T = 8 * FT, 30 * IN, 20 * IN; R = jitter(21); y = 0.0
    course = 0
    while y < H - .05:
        h = R.uniform(4.5, 7) * IN; x = -L / 2 + (R.uniform(0, .15) if course % 2 else 0); t = T - y * .25
        while x < L / 2 - .05:
            l = min(R.uniform(10, 18) * IN, L / 2 - x)
            if l < .1: break
            m = trimesh.creation.box(extents=(l, h, t)); m = m.subdivide() if lod == 0 else m
            m.vertices += R.normal(size=m.vertices.shape) * [.012, .008, .01]
            B.put(trimesh.convex.convex_hull(m.vertices), C['stone2'] if R.random() > .5 else C['stoneDk'], rot(yaw=R.normal() * .02), (x + l / 2, y + h / 2, 0))
            x += l - .01
        y += h - .012; course += 1
    B.box((0, y - .02, 0), (L - .02, .05, T * .55), C['stoneDk'])
    return B


def retaining_wall_block(lod):
    """segmental retaining wall: 18 x 8 x 12 in rock-face blocks, 4 courses (32 in), running bond, cap course"""
    B = HB(lod); bl, bh, bd = 18 * IN, 8 * IN, 12 * IN; L = 8 * FT; R = jitter(31)
    for c in range(4):
        off = (c % 2) * bl / 2; x = -L / 2 - off; z = c * .02                    # each course sets back 3/4 in
        while x < L / 2:
            a, b = max(x, -L / 2), min(x + bl, L / 2)
            if b - a > .02:
                m = trimesh.creation.box(extents=(b - a + .004, bh + .004, bd))
                if lod == 0: m = m.subdivide()
                fr = m.vertices[:, 2] < -bd / 2 + 1e-6
                m.vertices[fr, 2] -= np.abs(R.normal(size=fr.sum())) * .008
                B.put(trimesh.convex.convex_hull(m.vertices), C['concDk'] if R.random() > .5 else C['conc'], at=((a + b) / 2, c * bh + bh / 2, z))
            x += bl
    B.box((0, 4 * bh + 1.5 * IN, .08), (L, 3 * IN, 13 * IN), C['conc'])
    return B


# ------------------------------------------------------------------ paving
def paver_brick_herringbone(lod):
    """4 x 4 ft patch of 4 x 8 in clay pavers (2 3/8 in) in 90-degree herringbone on a sand bed"""
    B = HB(lod); S = 4 * FT; u = 3.94 * IN; R = jitter(41); g = .003; t = 2.36 * IN
    B.box((0, -t / 2 - .01, 0), (S, .02, S), C['conc'])
    n = int(S / u) + 2
    for i in range(-n, n):
        for j in range(-n, n):
            # 90-degree herringbone on a u grid: horizontal 2u x u bricks where (i - j) % 4 == 0, vertical u x 2u where == 3
            if (i - j) % 4 == 0: x0, z0, x1, z1 = i * u, j * u, (i + 2) * u, (j + 1) * u
            elif (i - j) % 4 == 3: x0, z0, x1, z1 = i * u, j * u, (i + 1) * u, (j + 2) * u
            else: continue
            x0, z0, x1, z1 = max(x0, -S / 2), max(z0, -S / 2), min(x1, S / 2), min(z1, S / 2)    # bricks cut at the patch edge
            if x1 - x0 < .02 or z1 - z0 < .02: continue
            B.box(((x0 + x1) / 2, -t / 2 + .002, (z0 + z1) / 2), (x1 - x0 - g, t, z1 - z0 - g), C['brick'] if R.random() > .35 else C['brickDk'])
    return B


def paver_running_bond(lod):
    """4 x 4 ft patch of 4 x 8 in concrete pavers in running bond"""
    B = HB(lod); S = 4 * FT; w, d, t = 8 * IN, 4 * IN, 2.36 * IN; R = jitter(43); g = .003
    B.box((0, -t / 2 - .01, 0), (S, .02, S), C['conc'])
    nz = int(S / d)
    for j in range(nz):
        off = (j % 2) * w / 2; x = -S / 2 - off
        while x < S / 2:
            a, b = max(x, -S / 2), min(x + w, S / 2)
            if b - a > .03: B.box(((a + b) / 2, -t / 2 + .002, -S / 2 + (j + .5) * d), (b - a - g, t, d - g), C['concDk'] if R.random() > .5 else C['stone'])
            x += w
    return B


def paver_square_slab(lod):
    """4 x 4 ft patch of 24 x 24 in concrete slabs, 2 in thick"""
    B = HB(lod); s = 24 * IN; t = 2 * IN
    B.box((0, -t / 2 - .01, 0), (2 * s, .02, 2 * s), C['concDk'])
    for x in (-s / 2, s / 2):
        for z in (-s / 2, s / 2): B.box((x, -t / 2 + .002, z), (s - .006, t, s - .006), C['conc'])
    return B


def stepping_stone(lod):
    """one flagstone stepping stone about 18 in across, 2 1/2 in thick, set 1 in proud of the soil (paths are laid
    in an assembly, 24 in on centre, so each stone stays its own movable piece)"""
    B = HB(lod); R = jitter(51); sec = (14, 10, 7)[lod]; r = 9 * IN
    pts = [(r * (1 + .12 * R.normal()) * math.cos(a), r * (1 + .12 * R.normal()) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, sec, endpoint=False)]
    B.put(prism(pts, -.04, .025), C['slate'], rot(pitch=-math.pi / 2))
    return B


# ------------------------------------------------------------------ bridge
def bridge_garden_arched(lod):
    """arched cedar garden bridge, 8 ft span, 36 in walkway, rails 30 in above the deck, arch 14 in"""
    B = HB(lod); L, W, rise = 8 * FT, 36 * IN, 14 * IN; n = (16, 10, 7)[lod]
    y = lambda x: rise * (1 - (2 * x / L) ** 2)
    for sz in (-1, 1):
        for i in range(n):
            x0, x1 = -L / 2 + i * L / n, -L / 2 + (i + 1) * L / n
            a = math.atan2(y(x1) - y(x0), x1 - x0); xm = (x0 + x1) / 2
            B.box((xm, y(xm) + .04, sz * W / 2), (x1 - x0 + .04, 7.25 * IN, 1.5 * IN), C['cedarDk'], R=rot(roll=a))
            B.box((xm, y(xm) + 30 * IN, sz * (W / 2 + .02)), (x1 - x0 + .04, 3.5 * IN, 1.5 * IN), C['cedar'], R=rot(roll=a))
        for i in range(5):
            x = -L / 2 + .15 + i * (L - .3) / 4
            B.box((x, y(x) + 15 * IN + .04, sz * (W / 2 + .02)), (3.5 * IN, 30 * IN, 3.5 * IN), C['cedarDk'])
    m = int(L / (5.9 * IN))
    for i in range(m):
        x = -L / 2 + (i + .5) * L / m; a = math.atan(-8 * rise * x / L ** 2)
        B.box((x, y(x) + .11, 0), (5.5 * IN, 1.0 * IN, W + .1), C['cedar'], R=rot(roll=a))
    return B


# ------------------------------------------------------------------ irrigation
def sprinkler_spray_popup(lod):
    """4 in pop-up spray head shown popped up: 1.75 in body set at grade, riser 4 in, nozzle"""
    B = HB(lod)
    B.cyl(0, 0, .022, -.15, .005, C['black'], sec=12)
    B.lathe([(0, -.005), (.03, -.005), (.03, .008), (0, .008)], C['black'], sec=14)
    B.cyl(0, 0, .011, 0, .1, 0x5a5a5a, sec=10)
    B.lathe([(0, .095), (.014, .095), (.014, .115), (0, .12)], 0xc07a30, sec=10)
    return B


def sprinkler_rotor(lod):
    """gear-drive rotor head at grade (cover 2 in across) with the riser up 4 in"""
    B = HB(lod)
    B.cyl(0, 0, .032, -.2, .004, C['black'], sec=14)
    B.lathe([(0, -.006), (.04, -.006), (.04, .008), (0, .01)], C['black'], sec=16)
    B.cyl(0, 0, .02, 0, .1, 0x5a5a5a, sec=12)
    B.box((.0, .09, -.018), (.012, .012, .01), 0x3060a0)
    return B


def valve_box(lod):
    """standard irrigation valve box at grade: 14 x 19 in green lid"""
    B = HB(lod)
    B.box((0, -.15, 0), (19 * IN, .3, 14 * IN), C['green'])
    B.box((0, .006, 0), (19 * IN + .02, .012, 14 * IN + .02), C['green'])
    B.box((0, .013, 0), (.2, .004, .05), 0x3a4a3a)
    return B


VARIANTS = [
    # id, builder, category, sub, title
    ('planter_square', planter_square, 'planters', 'container', 'Concrete planter 24 in'),
    ('planter_pot_round', planter_pot_round, 'planters', 'container', 'Terracotta pot 20 in'),
    ('planter_trough', planter_trough, 'planters', 'container', 'Cedar planter box 4 ft'),
    ('raised_bed_4x8', raised_bed_4x8, 'planters', 'raised bed', 'Cedar raised bed 4 x 8 ft'),
    ('edging_steel', edging_steel, 'edging', 'steel', 'Steel edging 8 ft'),
    ('edging_brick_soldier', edging_brick_soldier, 'edging', 'brick', 'Brick soldier edging 8 ft'),
    ('edging_stone', edging_stone, 'edging', 'stone', 'Fieldstone edging 8 ft'),
    ('trellis_panel', trellis_panel, 'structures', 'trellis', 'Cedar trellis 2 x 6 ft'),
    ('arbor_arch', arbor_arch, 'structures', 'arbor', 'Garden arbor 4 ft'),
    ('pergola_10x10', pergola_10x10, 'structures', 'pergola', 'Cedar pergola 10 x 10 ft'),
    ('gazebo_octagon_12', gazebo_octagon_12, 'structures', 'gazebo', 'Octagon gazebo 12 ft'),
    ('bench_park', bench_park, 'furniture', 'bench', 'Park bench 6 ft'),
    ('bench_backless', bench_backless, 'furniture', 'bench', 'Stone bench 5 ft'),
    ('picnic_table', picnic_table, 'furniture', 'table', 'Picnic table 6 ft'),
    ('fountain_tiered', fountain_tiered, 'water features', 'fountain', 'Three-tier fountain'),
    ('bird_bath', bird_bath, 'water features', 'bird bath', 'Bird bath'),
    ('rain_garden_basin', rain_garden_basin, 'water features', 'rain garden', 'Rain garden basin 10 ft'),
    ('path_light', path_light, 'lighting', 'path', 'Path light 18 in'),
    ('bollard_light', bollard_light, 'lighting', 'bollard', 'LED bollard 30 in'),
    ('lamp_post', lamp_post, 'lighting', 'post', 'Lamp post 8 ft'),
    ('street_light', street_light, 'lighting', 'street', 'Street light 25 ft'),
    ('fence_privacy_6ft', fence_privacy_6ft, 'fences', 'wood', 'Privacy fence 6 ft (8 ft bay)'),
    ('fence_picket_4ft', fence_picket_4ft, 'fences', 'wood', 'Picket fence 3 ft (8 ft bay)'),
    ('fence_split_rail', fence_split_rail, 'fences', 'wood', 'Split-rail fence (10 ft bay)'),
    ('fence_wrought_iron', fence_wrought_iron, 'fences', 'metal', 'Ornamental steel fence 4 ft (8 ft bay)'),
    ('fence_chain_link', fence_chain_link, 'fences', 'metal', 'Chain-link fence 4 ft (10 ft bay)'),
    ('stone_wall_dry', stone_wall_dry, 'walls', 'stone', 'Dry-stack stone wall 30 in (8 ft)'),
    ('retaining_wall_block', retaining_wall_block, 'walls', 'retaining', 'Block retaining wall 32 in (8 ft)'),
    ('paver_brick_herringbone', paver_brick_herringbone, 'paving', 'brick', 'Brick pavers, herringbone (4 x 4 ft)'),
    ('paver_running_bond', paver_running_bond, 'paving', 'concrete', 'Concrete pavers, running bond (4 x 4 ft)'),
    ('paver_square_slab', paver_square_slab, 'paving', 'concrete', 'Concrete slabs 24 in (4 x 4 ft)'),
    ('stepping_stone', stepping_stone, 'paving', 'stone', 'Flagstone stepping stone 18 in'),
    ('bridge_garden_arched', bridge_garden_arched, 'structures', 'bridge', 'Arched garden bridge 8 ft'),
    ('sprinkler_spray_popup', sprinkler_spray_popup, 'irrigation', 'spray', 'Pop-up spray head 4 in'),
    ('sprinkler_rotor', sprinkler_rotor, 'irrigation', 'rotor', 'Rotor sprinkler head'),
    ('valve_box', valve_box, 'irrigation', 'valve', 'Irrigation valve box'),
]


def chainlink_png():
    """2 in diamond chain-link pattern over a 10 x 4 ft panel: galvanised wire, transparent holes (alpha mask)"""
    from PIL import Image, ImageDraw
    import io
    W, Hh = 2048, 820; px = W / (10 * FT / (2 * IN))            # pixels per 2 in diamond
    im = Image.new('RGBA', (W, Hh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    k = -Hh
    while k < W + Hh:
        d.line([(k, Hh), (k + Hh, 0)], fill=(170, 176, 182, 255), width=3); d.line([(k, 0), (k + Hh, Hh)], fill=(150, 156, 162, 255), width=3)
        k += px
    b = io.BytesIO(); im.save(b, 'PNG'); return b.getvalue()


def check(U):
    from trimesh.grouping import group_rows
    m = trimesh.Trimesh(U.vertices, U.faces, process=False); m.merge_vertices(digits_vertex=5)
    e = m.edges_sorted; op = len(group_rows(e, require_count=1)); pin = sum(1 for x in group_rows(e) if len(x) > 2)
    return dict(watertight=bool(U.is_watertight), volume_positive=bool(U.volume > 0), bodies=len(U.split(only_watertight=False)),
                open=op, pinched=pin, tris=len(U.faces))


def main(only=None):
    K = Kit('lsc_hardscape'); K.mat('farm', .8); K.mat('chainlink', .5, .6, tex=chainlink_png(), mask=True, double=True)
    x = 0.; report = {}; bad = []; cat = []
    for vid, fn, category, sub, title in VARIANTS:
        if only and vid not in only: continue
        lods = []; dims = None
        for lod in (0, 1, 2):
            Bo = fn(lod); parts, U = Bo.part(); parts = parts + getattr(Bo, 'extra', []); lods.append(parts); r = check(U); report[f'{vid}__lod{lod}'] = r
            ok = r['watertight'] and r['volume_positive'] and r['bodies'] == 1 and r['pinched'] == 0
            if not ok: bad.append(f'{vid}__lod{lod}')
            if lod == 0:
                lo, hi = U.bounds; dims = dict(w=round(float(hi[0] - lo[0]), 3), h=round(float(hi[1] - max(lo[1], 0)), 3), d=round(float(hi[2] - lo[2]), 3),
                                               below_grade=round(float(max(0, -lo[1])), 3))
            print(f"{vid:24s} lod{lod} tris {r['tris']:6d} closed {r['watertight']} pieces {r['bodies']} pinched {r['pinched']} {'OK' if ok else 'PROBLEM'}", flush=True)
        ext = dims['w'] / 2
        x += ext; K.variant(vid, (x, 0, 0), lods, dict(title=title, category=category, lod_note='LOD1 and LOD2 stand behind LOD0'), lod_dz=max(4, dims['d'] * 2.5)); x += ext + 1.5
        cat.append(dict(id=f'lsc_hardscape#{vid}', node=vid, title=title, category=category, sub=sub, dims_m=dims,
                        tris=[report[f'{vid}__lod{k}']['tris'] for k in range(3)], status='finished-candidate', source='lsc_hardscape_v1.glb'))
    if only: path = os.path.join(HERE, 'out', 'lsc_hardscape_preview.glb'); os.makedirs(os.path.dirname(path), exist_ok=True)
    else: path = os.path.join(OUT, 'lsc_hardscape_v1.glb')
    n = K.write(path, dict(kit='lsc_hardscape', version=1))
    tot = sum(v['tris'] for v in report.values())
    print('file', path, n, 'bytes; triangles', tot, ';', 'ALL CLOSED, ONE PIECE EACH' if not bad else f'PROBLEMS: {bad}')
    if not only:
        with open(os.path.join(ROOT, 'host', 'public', 'landscape', 'data', 'hardscape_catalog.json'), 'w') as f:
            json.dump(dict(_doc='Written by recon/landscape/lsc_hardscape_g1.py. One entry per accessory; sizes are the LOD0 solid bounds in metres '
                                '(below_grade = depth buried under the ground line).', glb='data/lsc_hardscape_v1.glb', items=cat), f, indent=1)
        with open(os.path.join(HERE, 'check_report.json'), 'w') as f: json.dump(report, f, indent=0)
    return report, bad, tot


if __name__ == '__main__':
    main(sys.argv[1:] or None)
