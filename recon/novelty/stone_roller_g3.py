# Stone Age Roller v3 (2026-11-28): smoother hide canopy (3x finer drape). References: recon/novelty/SPECS.md. v2 notes follow.
# Stone Age Roller v2 (library ccc_stone_roller, game slot 62_stone_roller): the game's prehistoric roller car rebuilt the
# ModelForge way. Identity kept from the game file (car-game assets/vehicles/stone_roller.glb, catalog build 2026-11-12):
# two chiselled stone rollers (small front, big rear) on a lashed log frame, a plank floor open at the front for running feet,
# a stone bench with a backrest, a branch steering column with a stone wheel, four crooked poles holding a striped hide canopy
# with a scalloped skirt. Same size and stance: 3.95 m long, front roller r 0.40 x 1.25 m at y 1.30, rear roller r 0.62 x 1.75 m
# at y -1.12. No characters or lettering (the game notes this look as REVIEW / not cleared).
# Crisp character: rollers are cut stone with flat chisel facets and hard arrises, chamfered rims and a carved ring on each end;
# logs have bark furrows and pale end grain with growth rings; planks are sawn boards with bevelled edges; ropes are wound lashings.
# usage: python3 stone_roller_g1.py out.glb [--q=1] [--noao]
import os, sys, math, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nvkit import *

OUT, Q, AO, ARGS = args()
G.reset(); SC = G.SC
RNG = random.Random(62)
S = dict(name='stone_roller', FA=1.30, RA=-1.12, RF=0.40, RR=0.62, WF=1.25, WRr=1.75)
mat('paint_body', (204, 62, 50), 0.0, 0.85)                         # v4 (sheet 15_flintstones_car): red canopy: paint shop / Workbench picker recolour this
mat('canopy_stripe_satin', (172, 46, 38), 0.0, 0.88)                   # v4: darker red, not brown
mat('wood_bark_satin', (66, 44, 26), 0.0, 0.85)
mat('wood_bark_dark', (44, 30, 18), 0.0, 0.9)
mat('wood_endgrain_satin', (186, 140, 88), 0.0, 0.7)
mat('wood_ring_dark', (120, 82, 46), 0.0, 0.75)
mat('wood_plank_satin', (140, 96, 54), 0.0, 0.7)
mat('wood_plank_dark_satin', (112, 74, 40), 0.0, 0.72)
mat('stone_grey_satin', (98, 92, 84), 0.0, 0.85)
mat('stone_dark_satin', (70, 66, 60), 0.0, 0.9)
mat('stone_pale_satin', (122, 116, 106), 0.0, 0.85)                  # v4: was stone_light_satin; the game reads '_light' as a lamp and lit it white (release review)
mat('rope_satin', (168, 140, 90), 0.0, 0.9)
mat('wood_seat_satin', (168, 118, 66), 0.0, 0.7)                     # v4: wood bench (sheet)
mat('wood_seat_dark', (120, 80, 44), 0.0, 0.75)


def rough_ring(c, ax, r, n, amp, rng, base=None):
    """section ring of n points round axis ax at c; per-angle radius noise (furrows) kept in base so rings line up along a log"""
    ax = np.asarray(ax, float); ax /= np.linalg.norm(ax)
    up = np.array([0, 0, 1.0]) if abs(ax[2]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(ax, up); u /= np.linalg.norm(u); w = np.cross(ax, u)
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    k = base if base is not None else np.ones(n)
    return np.array([c + r * k[i] * (1 + amp * (rng.random() - 0.5)) * (math.cos(a[i]) * u + math.sin(a[i]) * w) for i in range(n)])


def log(p0, p1, r, rng, n=12, step=0.12, bend=0.02, cap0=True, cap1=True):
    """a barked log: furrowed section (alternating ridges / furrows along its length), gentle bend, pale end grain with rings.
    returns (bark VF, endgrain VF, ring VF)"""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); L = np.linalg.norm(p1 - p0); ax = (p1 - p0) / L
    m = max(3, int(L / step) + 1)
    base = np.array([1.0 + (0.07 if i % 2 else -0.05) + 0.03 * (rng.random() - 0.5) for i in range(n)])
    off = np.cross(ax, [0, 0, 1.0]) if abs(ax[2]) < 0.9 else np.array([1.0, 0, 0]); off /= np.linalg.norm(off)
    bz = np.array([0, 0, 1.0]) if abs(ax[2]) < 0.9 else off
    rings = []
    for i in range(m):
        t = i / (m - 1); c = p0 + (p1 - p0) * t + (off * math.sin(t * math.pi) * bend + bz * math.sin(t * math.pi * 2) * bend * 0.5)
        rr = r * (1.0 + 0.05 * math.sin(t * 7.0 + rng.random()))
        rings.append(rough_ring(c, ax, rr, n, 0.04 if 0 < i < m - 1 else 0.0, rng, base))
    bark = loft(rings)
    eg = []; rg = []
    for idx, sgn in ((0, -1), (m - 1, 1)):
        if (idx == 0 and not cap0) or (idx == m - 1 and not cap1): continue
        R_ = rings[idx]; c = R_.mean(0)
        inner = c + (R_ - c) * 0.86 + ax * sgn * 0.004                  # bark rim stands a touch proud of the cut face
        Vg, Fg = loft([R_, inner], closed_c=True)
        Fg = Fg if sgn > 0 else [tuple(reversed(f)) for f in Fg]
        eg.append((Vg, Fg))
        Vc = np.vstack([inner, c[None] + ax * sgn * 0.004]); nn_ = len(inner)
        Fc = [(i, (i + 1) % nn_, nn_) if sgn > 0 else ((i + 1) % nn_, i, nn_) for i in range(nn_)]
        eg.append((Vc, Fc))
        for fr in (0.30, 0.58):                                           # growth rings: thin dark bands on the cut face
            a = np.linspace(0, 2 * np.pi, 20, endpoint=False)
            u = (R_[0] - c); u /= np.linalg.norm(u); w = np.cross(ax, u)
            rr = np.linalg.norm(R_ - c, axis=1).mean() * 0.86 * fr
            A = np.array([c + ax * sgn * 0.006 + rr * (math.cos(t) * u + math.sin(t) * w) for t in a])
            B = np.array([c + ax * sgn * 0.006 + (rr + 0.008) * (math.cos(t) * u + math.sin(t) * w) for t in a])
            Vr, Fr = loft([A, B]); rg.append((Vr, Fr if sgn > 0 else [tuple(reversed(f)) for f in Fr]))
    return bark, eg, rg


def lashing(c, ax, r, width, turns=4, seg=8):
    """rope wound round a joint: a helix of rope tube"""
    ax = np.asarray(ax, float); ax /= np.linalg.norm(ax)
    up = np.array([0, 0, 1.0]) if abs(ax[2]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(ax, up); u /= np.linalg.norm(u); w = np.cross(ax, u)
    n = turns * 10; pts = []
    for i in range(n + 1):
        t = i / n; a = t * turns * 2 * math.pi
        pts.append(np.asarray(c) + ax * (t - 0.5) * width + (r + 0.012) * (math.cos(a) * u + math.sin(a) * w))
    return G.tube(np.array(pts), 0.013, 6, cap=True)


def drum(R, W, nfac, rng):
    """cut-stone roller along x: flat chisel facets of uneven size (hard arrises), chamfered rims, end faces with a carved ring
    groove and a raised hub round a wooden axle peg. Returns parts by material: grey, dark, light"""
    ang = np.sort(np.array([2 * math.pi * (k + 0.35 * (rng.random() - 0.5)) / nfac for k in range(nfac)]))
    rad = np.array([R * (0.95 + 0.06 * rng.random()) for _ in range(nfac)])
    ch = 0.05 * R / 0.5
    xs = [-W / 2, -W / 2 + ch, W / 2 - ch, W / 2]
    out = {'stone_grey_satin': [], 'stone_dark_satin': [], 'stone_pale_satin': []}
    # facets: each facet is its own flat quad strip (verts not shared between facets -> hard arris)
    for k in range(nfac):
        a0, a1 = ang[k], ang[(k + 1) % nfac] + (2 * math.pi if k == nfac - 1 else 0)
        r0, r1 = rad[k], rad[(k + 1) % nfac]
        P = lambda x, a, r: np.array([x, r * math.cos(a), r * math.sin(a)])
        Vf = []; Ff = []
        for i, x in enumerate(xs):
            sh = ch if i in (0, 3) else 0.0
            Vf += [P(x, a0, r0 - sh), P(x, a1, r1 - sh)]
        for i in range(3): b = 2 * i; Ff.append((b, b + 1, b + 3, b + 2))
        m = 'stone_dark_satin' if rng.random() < 0.35 else ('stone_pale_satin' if rng.random() < 0.25 else 'stone_grey_satin')
        out[m].append((np.array(Vf), Ff[1:2]))
        out['stone_grey_satin'].append((np.array(Vf), [Ff[0], Ff[2]]))      # chamfers
    # end faces: ring of the chamfer edge -> carved groove -> raised hub -> axle peg hole
    for sgn in (-1, 1):
        x = sgn * W / 2
        edge = np.array([[x, (rad[k] - ch) * math.cos(ang[k]), (rad[k] - ch) * math.sin(ang[k])] for k in range(nfac)])
        def circ(r, dx): return np.array([[x + sgn * dx, r * math.cos(a), r * math.sin(a)] for a in ang])
        rings = [edge, circ(R * 0.62, 0.0), circ(R * 0.60, -0.025), circ(R * 0.52, -0.025), circ(R * 0.50, 0.0), circ(R * 0.30, 0.012),
                 circ(R * 0.20, 0.018)]
        Ve, Fe = loft(rings)
        if sgn < 0: Fe = [tuple(reversed(f)) for f in Fe]
        nn_ = nfac
        out['stone_grey_satin'].append((Ve[:2 * nn_], Fe[:nn_]))
        Vg = Ve; out['stone_dark_satin'].append((Vg, Fe[nn_:4 * nn_]))         # the carved groove
        out['stone_pale_satin'].append((Vg, Fe[4 * nn_:]))                    # raised hub
    return out


root = empty(S['name'], None); body = empty('body', root)
PARTS = {}
def put(m, vf): PARTS.setdefault(m, []).append(vf)

# ------------------------------------------------------------------ log frame
LOGS = []
for s in (1, -1):
    LOGS.append(((s * 0.98, 1.88, 0.66), (s * 0.98, -1.80, 0.70), 0.10))
for y, z in ((1.85, 0.66), (0.55, 0.68), (-0.40, 0.69), (-1.75, 0.70)):   # v4.1: middle cross log moved back off the big roller (release review)
    LOGS.append(((-1.10, y, z + 0.0), (1.10, y, z), 0.085))
for p0, p1, r in LOGS:
    b, e, rg = log(p0, p1, r, RNG, n=int(14 * max(Q, 0.6)))
    put('wood_bark_satin', b)
    for v in e: put('wood_endgrain_satin', v)
    for v in rg: put('wood_ring_dark', v)
# axle hangers: short logs from the rails down to the roller pegs
for s in (1, -1):
    for y, z0, z1, r in ((S['FA'], 0.66, S['RF'], 0.07), (S['RA'], 0.70, S['RR'], 0.08)):
        x1 = s * (S['WF'] / 2 + 0.10) if y > 0 else s * (S['WRr'] / 2 + 0.10)
        b, e, rg = log((s * 0.98, y, z0 + 0.06), (x1, y, z1), r, RNG, n=10, step=0.08, bend=0.01, cap0=False)
        put('wood_bark_dark', b); [put('wood_endgrain_satin', v) for v in e]
    for y, z, r, x0 in ((S['FA'], S['RF'], 0.06, S['WF'] / 2 - 0.05), (S['RA'], S['RR'], 0.075, S['WRr'] / 2 - 0.05)):   # axle pegs
        b, e, rg = log((s * x0, y, z), (s * (x0 + 0.24), y, z), r, RNG, n=10, step=0.06, bend=0.0)
        put('wood_bark_dark', b); [put('wood_endgrain_satin', v) for v in e]; [put('wood_ring_dark', v) for v in rg]
# rope lashings at every rail / cross-log joint and on the hangers
ROPE = []
for s in (1, -1):
    for y, z in ((1.85, 0.66), (0.55, 0.68), (-0.40, 0.69), (-1.75, 0.70)):
        ROPE.append(lashing((s * 0.98, y, z), (0, 1, 0), 0.10, 0.22, turns=4))
        ROPE.append(lashing((s * 0.98, y, z), (1, 0, 0), 0.085, 0.20, turns=3))
for vf in ROPE: put('rope_satin', vf)

# ------------------------------------------------------------------ plank floor, bench, steering
PL = {0: [], 1: []}
for i in range(11):
    if i in (1, 2): continue                                       # open at the front: room to run your feet along the ground
    y = 1.55 - 0.27 * i; w = 0.12 + 0.02 * RNG.random(); z = 0.775 + 0.01 * RNG.random()
    V_, F_ = rbox((0, y, z), (1.84 + 0.04 * RNG.random(), 2 * w - 0.012, 0.055), 0.008, 3)
    V_ = np.asarray(V_); V_[:, 2] += 0.01 * (V_[:, 0] / 0.92) * (RNG.random() - 0.5)   # boards not quite flat
    if i >= 8: continue                                            # v4.1: no boards through the big rear roller (release review); RNG draws kept so the rest is unchanged
    PL[i % 2].append((V_, F_))
    for s in (1, -1):                                                # wooden pegs into the rails
        Vp_, Fp_ = lathe([(0.0, 0.032), (0.018, 0.032), (0.02, 0.022), (0.02, -0.02)], 8, 'z')
        put('wood_bark_dark', (np.asarray(Vp_) + [s * 0.86, y, z], Fp_))
for k, vfs in PL.items():
    for vf in vfs: put('wood_plank_satin' if k == 0 else 'wood_plank_dark_satin', vf)


def chisel_block(c, size, rng, rad=0.02, jit=0.012):
    V_, F_ = rbox(c, size, rad, 3); V_ = np.asarray(V_)
    V_ += (np.array([[rng.random() - 0.5 for _ in range(3)] for _ in range(len(V_))]) * jit) * (np.abs(V_ - np.asarray(c)) > np.asarray(size) / 2 * 0.8)
    return V_, F_


put('wood_seat_dark', chisel_block((0, -0.175, 0.91), (1.70, 0.55, 0.22), RNG))   # v4.1: bench 0.5 m forward, clear of the rear roller (release review)     # bench base (v4: wood bench, sheet)
put('wood_seat_satin', chisel_block((0, -0.19, 1.06), (1.76, 0.60, 0.08), RNG, 0.015))    # seat slab
put('wood_seat_satin', chisel_block((0, -0.53, 1.36), (1.70, 0.11, 0.50), RNG))           # backrest
b, e, rg = log((0, 0.92, 0.80), (0, 0.70, 1.20), 0.045, RNG, n=10, step=0.08, bend=0.01)   # branch steering column
put('wood_bark_satin', b); [put('wood_endgrain_satin', v) for v in e]
a = np.linspace(0, 2 * np.pi, 11, endpoint=False)
V_, F_ = lathe([(0.06, -0.035), (0.20, -0.035), (0.215, -0.01), (0.215, 0.01), (0.20, 0.035), (0.06, 0.035), (0.05, 0.0)], 11, 'y')
V_ = xf(V_, rotm('X', math.radians(-28)), (0, 0.66, 1.25))
put('stone_dark_satin', (V_, F_))                                                          # stone steering wheel (a ring)

# ------------------------------------------------------------------ poles and canopy
POLES = [(0.92, 0.90), (-0.92, 0.90), (0.92, -1.55), (-0.92, -1.55)]
for x, y in POLES:
    b, e, rg = log((x, y, 0.70), (x * 1.04, y, 2.08), 0.05, RNG, n=10, step=0.10, bend=0.035)
    put('wood_bark_satin', b); [put('wood_endgrain_satin', v) for v in e]
    put('rope_satin', lashing((x * 1.04, y, 1.98), (0, 0, 1), 0.05, 0.10, turns=3))
    put('rope_satin', lashing((x, y, 0.76), (0, 0, 1), 0.05, 0.10, turns=3))
    bk, ek, _ = log((x * 1.02, y, 1.86), (x * 1.18, y + (0.12 if y > 0 else -0.12), 2.06), 0.025, RNG, n=8, step=0.06, bend=0.0, cap0=False)   # forked twig
    put('wood_bark_dark', bk)

nx, ny = int(60 * max(Q, 0.6)), int(72 * max(Q, 0.6))          # v3: finer hide so it drapes smooth (v2 14 x 16 read faceted)
y0c, y1c = 1.15, -1.78
Gtop = np.zeros((ny + 1, nx + 1, 3))
for j in range(ny + 1):
    y = y0c + (y1c - y0c) * j / ny
    for i in range(nx + 1):
        x = -1.12 + 2.24 * i / nx
        u = abs(x) / 1.12
        # hide pulled tight over the four pole tops, sagging between them; a ridge down the middle where it lies over the cross pole
        sag = -0.10 * math.sin(math.pi * j / ny) ** 2 * (1 - u ** 2) - 0.05 * math.sin(math.pi * i / nx) * 0.3 + 0.06 * (1 - u) ** 6
        Gtop[j, i] = (x, y, 2.10 + sag - 0.16 * u ** 4)
N = np.zeros_like(Gtop); N[..., 2] = 1.0
stripe = lambda j: (j * 6 // ny) % 2
j = 0
while j < ny:                                                     # v3: one continuous sheet per colour band (v2 cut every row into its own slab)
    k = j
    while k < ny and stripe(k) == stripe(j): k += 1
    Vp, Fp = patch(Gtop[j:k + 1], 0.03, N[j:k + 1])
    put('paint_body' if stripe(j) == 0 else 'canopy_stripe_satin', (Vp, Fp))
    j = k
# scalloped skirts: points hanging down along each side and the front and back edges
SK = {'paint_body': [], 'canopy_stripe_satin': []}
for s in (1, -1):
    i = nx if s > 0 else 0
    sj = max(1, ny // 16)
    for j in range(0, ny - sj + 1, sj):                           # 16 scallops a side, as on v2, whatever the drape resolution
        a, b_ = Gtop[j, i], Gtop[j + sj, i]
        m = (a + b_) / 2 - [0, 0, 0.26]; d0 = a - [0, 0, 0.14]; d1 = b_ - [0, 0, 0.14]
        Vk = np.array([a, b_, d1, m, d0]); Vk2 = Vk + [s * 0.012, 0, 0]
        V2 = np.vstack([Vk, Vk2]); F2 = [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(k, (k + 1) % 5, 5 + (k + 1) % 5, 5 + k) for k in range(5)]
        if s < 0: F2 = [tuple(reversed(f)) for f in F2]
        SK['paint_body' if stripe(j) == 0 else 'canopy_stripe_satin'].append((V2, F2))
for j, edge in ((0, Gtop[0]), (ny, Gtop[ny])):
    sg = 1 if j == 0 else -1
    si = max(2, nx // 7)
    for i in range(0, nx, si):                                    # 7 scallops across each end, as on v2
        a, b_ = edge[i], edge[min(i + si, nx)]
        m = (a + b_) / 2 - [0, 0, 0.20]; d0 = a - [0, 0, 0.10]; d1 = b_ - [0, 0, 0.10]
        Vk = np.array([a, b_, d1, m, d0]); Vk2 = Vk + [0, sg * 0.012, 0]
        V2 = np.vstack([Vk, Vk2]); F2 = [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(k, (k + 1) % 5, 5 + (k + 1) % 5, 5 + k) for k in range(5)]
        SK['canopy_stripe_satin' if j == 0 else 'paint_body'].append((V2, F2))
for m, vfs in SK.items():
    for vf in vfs: put(m, vf)
# rawhide thongs tying the hide to each pole top
for x, y in POLES:
    put('rope_satin', lashing((x * 1.04, y, 2.07), (1, 0, 0), 0.03, 0.08, turns=2))

NAME = {'paint_body': 'canopy_hide', 'canopy_stripe_satin': 'canopy_stripes', 'wood_bark_satin': 'logs_bark', 'wood_bark_dark': 'logs_bark_dark',
        'wood_endgrain_satin': 'logs_end_grain', 'wood_ring_dark': 'logs_growth_rings', 'wood_plank_satin': 'floor_planks',
        'wood_plank_dark_satin': 'floor_planks_dark', 'stone_grey_satin': 'seat_stone', 'stone_pale_satin': 'seat_stone_pale',
        'stone_dark_satin': 'steer_stone_ring', 'rope_satin': 'rope_lashings', 'wood_seat_satin': 'seat_bench', 'wood_seat_dark': 'seat_bench_base'}
for m, vfs in PARTS.items():
    o = add(NAME[m], merge(*vfs), m, body, sharp=35)
    if m in ('paint_body', 'canopy_stripe_satin'): recalc(o)

# ------------------------------------------------------------------ rollers (each one node, spins about x)
for nm, y, R, W, nf in (('wheel_front', S['FA'], S['RF'], S['WF'], 14), ('wheel_rear', S['RA'], S['RR'], S['WRr'], 18)):
    parts = drum(R, W, nf, RNG)
    mats = list(parts); allp = []; mi = []
    for k, m in enumerate(mats):
        for V_, F_ in parts[m]: allp.append((V_, F_)); mi += [k] * len(F_)
    V_, F_ = merge(*allp)
    w = obj(nm, V_, F_, mats, mi=mi, parent=root, sharp=20)
    w.location = (0, y, R)

finish(OUT, {'vehicle': S['name']}, AO, fixed={'rope_': 0.9, 'logs_growth': 0.9, 'canopy_': 0.95}, blueprint='stone_roller_g1')
