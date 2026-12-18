"""Template body: MakeHuman CC0 base mesh aged to a child, re-proportioned to a
character spec, and mapped onto the ModelForge 19-bone humanoid skeleton.
"""
import numpy as np
import mh

BONES = ['hips', 'spine', 'chest', 'neck', 'head', 'upperarm.L', 'forearm.L', 'hand.L',
         'upperarm.R', 'forearm.R', 'hand.R', 'thigh.L', 'shin.L', 'foot.L',
         'thigh.R', 'shin.R', 'foot.R', 'shoulder.L', 'shoulder.R']
PARENT = {'hips': None, 'spine': 'hips', 'chest': 'spine', 'neck': 'chest', 'head': 'neck',
          'shoulder.L': 'chest', 'upperarm.L': 'shoulder.L', 'forearm.L': 'upperarm.L', 'hand.L': 'forearm.L',
          'shoulder.R': 'chest', 'upperarm.R': 'shoulder.R', 'forearm.R': 'upperarm.R', 'hand.R': 'forearm.R',
          'thigh.L': 'hips', 'shin.L': 'thigh.L', 'foot.L': 'shin.L',
          'thigh.R': 'hips', 'shin.R': 'thigh.R', 'foot.R': 'shin.R'}
# pivot of each bone = head joint of this MakeHuman bone
PIVOT = {'hips': 'spine05', 'spine': 'spine04', 'chest': 'spine02', 'neck': 'neck01', 'head': 'head',
         'shoulder.L': 'clavicle.L', 'upperarm.L': 'shoulder01.L', 'forearm.L': 'lowerarm01.L', 'hand.L': 'wrist.L',
         'shoulder.R': 'clavicle.R', 'upperarm.R': 'shoulder01.R', 'forearm.R': 'lowerarm01.R', 'hand.R': 'wrist.R',
         'thigh.L': 'upperleg01.L', 'shin.L': 'lowerleg01.L', 'foot.L': 'foot.L',
         'thigh.R': 'upperleg01.R', 'shin.R': 'lowerleg01.R', 'foot.R': 'foot.R'}


def mh_to_bone(n):
    s = n[-2:] if n[-2:] in ('.L', '.R') else ''
    b = n[:-2] if s else n
    if b in ('root', 'pelvis', 'spine05'):
        return 'hips'
    if b in ('spine04', 'spine03'):
        return 'spine'
    if b in ('spine02', 'spine01', 'breast'):
        return 'chest'
    if b.startswith('neck'):
        return 'neck'
    if b == 'clavicle':
        return 'shoulder' + s
    if b in ('shoulder01', 'upperarm01', 'upperarm02'):
        return 'upperarm' + s
    if b.startswith('lowerarm'):
        return 'forearm' + s
    if b in ('wrist',) or b.startswith('metacarpal') or b.startswith('finger'):
        return 'hand' + s
    if b.startswith('upperleg'):
        return 'thigh' + s
    if b.startswith('lowerleg'):
        return 'shin' + s
    if b == 'foot' or b.startswith('toe'):
        return 'foot' + s
    return 'head'   # head, jaw, eyes, tongue and all face muscles


def tri_quads(Q):
    Q = np.asarray(Q)
    return np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])


class Base:
    """The MakeHuman base with child age applied; all helper groups kept for fitting."""

    def __init__(self, age_child=0.7, extra_targets=()):
        V, VT, F, FT, G = mh.load_obj()
        items = [('macrodetails/caucasian-male-child.target', age_child),
                 ('macrodetails/caucasian-male-baby.target', 1 - age_child)]
        self.V_age = mh.apply_targets(V, items) * 0.1  # decimetres -> metres
        self.V = mh.apply_targets(self.V_age * 10, list(extra_targets)) * 0.1
        self.F, self.G = F, G
        self.groups = {}
        for f, g in zip(F, G):
            self.groups.setdefault(g, []).append(f)
        self.skel = mh.load_skel()
        body = np.array(self.groups['body'])
        self.body_vid = np.unique(body)
        remap = -np.ones(len(V), int); remap[self.body_vid] = np.arange(len(self.body_vid))
        self.body_quads = remap[body]
        self.remap = remap
        # weights
        W = np.zeros((len(V), len(BONES)))
        for name, lst in mh.load_weights().items():
            j = BONES.index(mh_to_bone(name))
            for vi, w in lst:
                W[vi, j] += w
        s = W.sum(1, keepdims=True); s[s == 0] = 1
        self.W = W / s

    def joint(self, mhname, V=None):
        V = self.V if V is None else V
        return V[self.skel['joints'][mhname]].mean(0)

    def pivots(self, V=None):
        return np.array([self.joint(self.skel['bones'][PIVOT[b]]['head'], V) for b in BONES])

    def group_verts(self, g):
        return np.unique(np.array(self.groups[g]))
