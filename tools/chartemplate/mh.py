"""Read the MakeHuman CC0 base mesh, targets, skeleton and weights.

MakeHuman assets (makehumancommunity/makehuman, data/ folder) were released
as CC0 in September 2020 (Data Collection AB, Joel Palmius, Jonas Hauquier).
Set MH_DIR to the makehuman/data folder of a checkout.
"""
import os, json, numpy as np

MH_DIR = os.environ.get('MH_DIR', '/home/claude/mh/src/makehuman/data')


def load_obj(path=None):
    path = path or os.path.join(MH_DIR, '3dobjs', 'base.obj')
    V, VT, F, FT, G = [], [], [], [], []
    g = None
    for line in open(path):
        if line.startswith('v '):
            V.append([float(x) for x in line.split()[1:4]])
        elif line.startswith('vt '):
            VT.append([float(x) for x in line.split()[1:3]])
        elif line.startswith('g '):
            g = line.split()[1]
        elif line.startswith('f '):
            ids = [p.split('/') for p in line.split()[1:]]
            F.append([int(p[0]) - 1 for p in ids])
            FT.append([int(p[1]) - 1 if len(p) > 1 and p[1] else -1 for p in ids])
            G.append(g)
    return np.array(V), np.array(VT), F, FT, G


def load_target(rel):
    p = os.path.join(MH_DIR, 'targets', rel)
    idx, d = [], []
    for line in open(p):
        if not line.strip() or line[0] == '#':
            continue
        a = line.split()
        idx.append(int(a[0])); d.append([float(x) for x in a[1:4]])
    return np.array(idx, int), np.array(d)


def apply_targets(V, items):
    V = V.copy()
    for rel, w in items:
        if abs(w) < 1e-9:
            continue
        i, d = load_target(rel)
        if len(i) == 0:
            continue
        V[i] += w * d
    return V


def load_skel():
    return json.load(open(os.path.join(MH_DIR, 'rigs', 'default.mhskel')))


def load_weights():
    return json.load(open(os.path.join(MH_DIR, 'rigs', 'default_weights.mhw')))['weights']
