"""Give a kit-built animal (recon/creatures: a head part with a loose jaw part under it) a real mouth before it is rigged.

    python3 kitmouth.py in.glb out.glb [--teeth=canine|peg|beak|none] [--lip=dark|skin] [--tongue=1]

The kit jaw is a closed solid tucked under the head, so opening it showed fur on both sides. This paints the inside:
  * roof of the mouth (head skin hidden by the closed jaw): dark red with palate ridges,
  * floor of the mouth (top of the jaw): dark red, with a pink tongue down the middle,
  * a thin dark lip line round both,
and adds teeth as hard pieces (material 'tooth') on the head and on the jaw, rooted just inside the lip line so they sit
hidden in the closed mouth: canine = incisors + long canines + cheek teeth (bears, wolves), peg = lower front teeth and flat
cheek teeth (deer, elk, moose), beak = small leaf teeth behind the front (plant-eating dinosaurs), none.
Run it on the unrigged GLB, then rig.py (which adds Eat/Browse/Roar for animals with a jaw).
"""
import json, struct, sys, math
import numpy as np
from rig import read_glb, acc_get, Rig, Writer, smooth

MOUTH = np.array([.16, .035, .035]); ROOF = np.array([.12, .025, .028]); TONGUE = np.array([.5, .15, .16])
LIP = np.array([.035, .03, .03]); TOOTH = np.array([.78, .73, .62])


def cone(base, tip, r, seg=10):
    """Closed tooth cone, base disc + side, with per-vertex normals."""
    a = tip - base; L = np.linalg.norm(a); a = a / L
    u = np.cross(a, [1, 0, 0] if abs(a[0]) < .9 else [0, 1, 0]); u /= np.linalg.norm(u); v = np.cross(a, u)
    ring = [base + r * (math.cos(t) * u + math.sin(t) * v) for t in np.linspace(0, 2 * math.pi, seg, endpoint=False)]
    V = np.array(ring + [tip, base - .3 * r * a]); F = []
    for i in range(seg):
        j = (i + 1) % seg; F += [(i, j, seg), (j, i, seg + 1)]
    N = V - (base + .35 * L * a); N /= np.linalg.norm(N, axis=1, keepdims=True)
    return V, np.array(F), N


def main(src, dst, teeth='canine', lip='dark', tongue=1):
    J, B = read_glb(src)
    if J.get('skins'): sys.exit('rig.py output: run kitmouth on the unrigged GLB')
    R = Rig(J, B)
    if 'jaw' not in R.names: sys.exit('no jaw part')
    N_ = J['nodes']; idx = {n['name']: i for i, n in enumerate(N_)}

    def skin(n):
        for p in J['meshes'][N_[idx[n]]['mesh']]['primitives']:
            if J['materials'][p['material']]['name'] == 'skin': return p
    ph, pj = skin('head'), skin('jaw')
    wh, wj = R.world['head'], R.world['jaw']
    Vh = acc_get(J, B, ph['attributes']['POSITION']).astype(float) + wh; Nh = acc_get(J, B, ph['attributes']['NORMAL']).astype(float)
    Ch = acc_get(J, B, ph['attributes']['COLOR_0']).astype(float).copy(); Fh = acc_get(J, B, ph['indices']).reshape(-1, 3)
    Vj = acc_get(J, B, pj['attributes']['POSITION']).astype(float) + wj; Nj = acc_get(J, B, pj['attributes']['NORMAL']).astype(float)
    Cj = acc_get(J, B, pj['attributes']['COLOR_0']).astype(float).copy(); Fj = acc_get(J, B, pj['indices']).reshape(-1, 3)
    import trimesh
    jm = trimesh.Trimesh(Vj, Fj, process=False)
    hw = (Vj[:, 0].max() - Vj[:, 0].min()) / 2; hh = (Vj[:, 1].max() - Vj[:, 1].min()) / 2
    z0, z1 = Vj[:, 2].min(), Vj[:, 2].max(); jl = z1 - z0; cx = float(Vj[:, 0].mean())
    # roof: head skin inside / at the closed jaw, facing down
    sd = trimesh.proximity.signed_distance(jm, Vh)                 # + inside the jaw
    roof_w = smooth(-.12 * hw, .02 * hw, sd) * smooth(.45, .05, Nh[:, 1]) * smooth(z1 + .05 * jl, z1 - .15 * jl, Vh[:, 2])
    # floor: top of the jaw (under the head), facing up
    topy = Vj[:, 1] - (Vj[:, 1].min() + hh)
    floor_w = smooth(-.05, .25, Nj[:, 1]) * smooth(-.2 * hh, .25 * hh, topy) * smooth(z1, z1 - .2 * jl, Vj[:, 2])
    # colours: palate ridges on the roof, tongue down the middle of the floor
    rid = .75 + .25 * np.cos(2 * math.pi * (Vh[:, 2] - z0) / (.09 * jl)) ** 2
    roofC = ROOF[None] * rid[:, None]
    u = np.clip((Vj[:, 2] - z0) / jl, 0, 1)                      # 0 front .. 1 back
    Vf = Vj[floor_w > .5]                                         # tongue width: a share of the mouth floor's width at each z
    halfw = np.array([np.abs(Vf[np.abs(Vf[:, 2] - z) < .04 * jl, 0] - cx).max() if (np.abs(Vf[:, 2] - z) < .04 * jl).any() else hw for z in Vj[:, 2]])
    tw = smooth(.5, .3, np.abs(Vj[:, 0] - cx) / (halfw + 1e-6)) * smooth(.03, .12, u) * smooth(.85, .65, u) * (1 if tongue else 0)
    floorC = MOUTH[None] * (1 - tw[:, None]) + TONGUE[None] * tw[:, None]
    Ch[:, :3] = Ch[:, :3] * (1 - roof_w[:, None]) + roofC * roof_w[:, None]
    Cj[:, :3] = Cj[:, :3] * (1 - floor_w[:, None]) + floorC * floor_w[:, None]
    if lip == 'dark':                                               # thin dark lip band just outside each edge
        lh = smooth(0, .25, roof_w) * smooth(.9, .4, roof_w) * smooth(.1, -.1, Nh[:, 1] - .3)
        lj = smooth(0, .25, floor_w) * smooth(.9, .4, floor_w)
        Ch[:, :3] = Ch[:, :3] * (1 - lh[:, None]) + LIP * lh[:, None]; Cj[:, :3] = Cj[:, :3] * (1 - lj[:, None]) + LIP * lj[:, None]

    # teeth: rows inside the lip line. rim(z, side) = lip x at that z, inset a little
    def rim(V, w, z, s):
        m = (w > .5) & (np.abs(V[:, 2] - z) < .035 * jl) & ((V[:, 0] - cx) * s > 0)
        if not m.any(): return None
        k = np.argmax(np.abs(V[m, 0] - cx)); return V[m][k]
    upper, lower = [], []                                           # (base, tip, radius)
    th = 2 * hh                                                     # jaw depth: sets tooth size
    def row(kind):
        if kind == 'canine':
            return [(.03, .10, .05, 'inc'), (.08, .10, .05, 'inc'), (.15, .30, .085, 'can'),
                    (.28, .12, .06, 'cheek'), (.38, .14, .065, 'cheek'), (.48, .16, .07, 'cheek'), (.58, .15, .07, 'cheek')]
        if kind == 'peg':
            # lower front teeth only: the long kit snout sits above a thin jaw, so cheek teeth would show in the gap
            return [(.03, .1, .045, 'inc'), (.07, .1, .045, 'inc'), (.11, .09, .045, 'inc')]
        if kind == 'beak':
            return [(f, .08, .04, 'cheek') for f in np.linspace(.22, .62, 8)]
        return []
    for f, ln, rr, typ in row(teeth):
        z = z0 + f * jl
        for s in (1, -1):
            for (V, w, out, dirn) in ((Vh, roof_w, upper, -1), (Vj, floor_w, lower, 1)):
                if teeth == 'peg' and dirn < 0: continue          # deer/elk/moose: no upper front teeth; upper cheek teeth stay unseen
                p = rim(V, w, z, s)
                if p is None: continue
                base = p.copy(); base[0] = cx + (p[0] - cx) * (.78 if typ != 'inc' else .7)
                mj = np.abs(Vj[:, 2] - z) < .04 * jl                                # stay inside the jaw's width, so a
                if mj.any():                                                         # closed mouth hides the teeth
                    jx = np.abs(Vj[mj, 0] - cx).max() * .72; base[0] = cx + np.clip(base[0] - cx, -jx, jx)
                base[1] += -dirn * .06 * th
                L = ln * th * (1.1 if dirn < 0 else .9); tip = base + np.array([0, dirn * L, -.15 * L if typ == 'can' else 0])
                if dirn < 0:                                     # upper teeth end inside the closed jaw, never below its outline
                    for _ in range(8):
                        if jm.contains(tip[None])[0]: break
                        tip = base + (tip - base) * .85
                out.append((base, tip, rr * th))
    W = Writer(J, B)

    def put(V, C, prim):
        prim['attributes']['COLOR_0'] = W.acc(np.clip(C, 0, 1).astype(np.float32), 'VEC4', target=34962)
    put(Vh, Ch, ph); put(Vj, Cj, pj)
    J['materials'].append(dict(name='tooth', pbrMetallicRoughness=dict(baseColorFactor=[1, 1, 1, 1], metallicFactor=0.0, roughnessFactor=.35)))
    mt = len(J['materials']) - 1
    for part, lst in (('head', upper), ('jaw', lower)):
        if not lst: continue
        Vs, Fs, Ns, o = [], [], [], 0
        for b, t, r in lst:
            V, F, Nn = cone(b, t, r); Vs.append(V); Fs.append(F + o); Ns.append(Nn); o += len(V)
        V = np.concatenate(Vs) - R.world[part]; F = np.concatenate(Fs).astype(np.uint32); Nn = np.concatenate(Ns)
        C = np.c_[np.tile(TOOTH, (len(V), 1)), np.ones(len(V))]
        prim = dict(attributes=dict(POSITION=W.acc(V.astype(np.float32), 'VEC3', mm=True, target=34962),
                                    NORMAL=W.acc(Nn.astype(np.float32), 'VEC3', target=34962),
                                    COLOR_0=W.acc(C.astype(np.float32), 'VEC4', target=34962)),
                    indices=W.acc(F.ravel(), 'SCALAR', 5125, 34963), material=mt)
        J['meshes'][N_[idx[part]]['mesh']]['primitives'].append(prim)
    ex = J['scenes'][0].setdefault('extras', {}); ex['mouth'] = dict(teeth=teeth, upper=len(upper), lower=len(lower), source='kitmouth.py')
    W.save(dst)
    return len(upper), len(lower), int((roof_w > .5).sum()), int((floor_w > .5).sum())


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]; o = dict(x[2:].split('=', 1) for x in sys.argv[1:] if x.startswith('--'))
    print(main(a[0], a[1], o.get('teeth', 'canine'), o.get('lip', 'dark'), int(o.get('tongue', 1))))
