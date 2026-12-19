# Map any Rig-it humanoid into "Milo frame": the raw coordinates the Milo fix thresholds were tuned in.
# Only used to decide which points are head, top, shorts, arms and so on; real positions are never moved by it.
# Heights are matched piecewise between the rig's own joints (feet, knees, hips, chest, neck, head) and the
# mesh's bottom and top; width and depth scale by shoulder width around the hips. For Milo itself this is the identity.
# LIFEUCATE_FRAME=0 turns it off (identity) for any model.
import os, numpy as np
from load import joint_world
MILO = dict(bottom=-0.853, foot=-0.7975, shin=-0.5075, hips=-0.17, chest=0.148, neck=0.313, head=0.384, top=0.846,
            shoulder=0.187, cx=-0.004, cz=0.028)

def landmarks(g, P):
    W = joint_world(g); nm = {g['nodes'][j]['name']: W[j] for j in g['skins'][0]['joints']}
    y = lambda *k: float(np.mean([nm[i][1] for i in k]))
    return dict(bottom=float(P[:, 1].min()), foot=y('foot.L', 'foot.R'), shin=y('shin.L', 'shin.R'), hips=y('hips'),
                chest=y('chest'), neck=y('neck'), head=y('head'), top=float(P[:, 1].max()),
                shoulder=float((nm['upperarm.L'][0] - nm['upperarm.R'][0]) / 2), cx=float(nm['hips'][0]), cz=float(nm['hips'][2]))

KEYS = ['bottom', 'foot', 'shin', 'hips', 'chest', 'neck', 'head', 'top']

class Frame:
    def __init__(self, g, P):
        self.L = landmarks(g, P)
        self.off = os.environ.get('LIFEUCATE_FRAME', '1') == '0' or all(abs(self.L[k] - MILO[k]) < 2e-3 for k in MILO)
        self.s = MILO['shoulder'] / self.L['shoulder']
    def to_milo(self, P):
        if self.off: return P
        Q = np.array(P, dtype=np.float64).copy(); L = self.L
        Q[:, 1] = np.interp(P[:, 1], [L[k] for k in KEYS], [MILO[k] for k in KEYS],
                            left=None, right=None)
        lo = P[:, 1] < L['bottom']; hi = P[:, 1] > L['top']  # beyond the mesh (never for its own points)
        Q[lo, 1] = MILO['bottom'] + (P[lo, 1] - L['bottom']); Q[hi, 1] = MILO['top'] + (P[hi, 1] - L['top'])
        Q[:, 0] = MILO['cx'] + (P[:, 0] - L['cx']) * self.s; Q[:, 2] = MILO['cz'] + (P[:, 2] - L['cz']) * self.s
        return Q.astype(P.dtype)
    def from_milo(self, Q):
        if self.off: return Q
        P = np.array(Q, dtype=np.float64).copy(); L = self.L
        P[:, 1] = np.interp(Q[:, 1], [MILO[k] for k in KEYS], [L[k] for k in KEYS])
        P[:, 0] = L['cx'] + (Q[:, 0] - MILO['cx']) / self.s; P[:, 2] = L['cz'] + (Q[:, 2] - MILO['cz']) / self.s
        return P.astype(Q.dtype)
    def band(self):
        # head-weight band: neck joint to a little above the head joint (Milo 0.31 to 0.40)
        L = self.L; return L['neck'], L['head'] + 0.23 * (L['head'] - L['neck'])
