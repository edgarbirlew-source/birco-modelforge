import numpy as np
def sm(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
J = dict(hips=(0, 41.25, 0), spine=(0, 52.0, -1.0), chest=(0, 68.0, -1.0), neck=(0, 87.0, -0.6), head=(0, 90.9, 0.0),
         shoulder=(11.0, 78.1, -2.0), elbow=(17.8, 61.9, -3.6), hand=(19.1, 50.0, -1.0), thigh=(7.6, 41.25, 0.0), knee=(7.4, 23.75, -0.5), foot=(8.5, 10.0, -1.0))
def bones_table():
    t = {'root': (0, 0, 0)}
    for k in ('hips', 'spine', 'chest', 'neck', 'head'): t[k] = J[k]
    for s, sg in (('l', 1), ('r', -1)):
        for k in ('shoulder', 'elbow', 'hand', 'thigh', 'knee', 'foot'):
            x, y, z = J[k]; t[f'{k}_{s}'] = (sg * x, y, z)
    t['sock_head_top'] = (0, 125.0, 0.0); t['sock_back'] = (0, 74.0, -10.5); t['sock_hip_l'] = (14.5, 44.0, 0); t['sock_hip_r'] = (-14.5, 44.0, 0)
    t['sock_ear_l'] = (14.4, 97.5, -4.4); t['sock_ear_r'] = (-14.4, 97.5, -4.4); t['sock_seat'] = (0, 36.0, -8.0)
    return t
def spine_w(y):
    a = sm((y - 44) / 10); b = sm((y - 60) / 10); c = sm((y - 82) / 6)
    return {'hips': 1 - a, 'spine': a * (1 - b), 'chest': a * b * (1 - c), 'neck': a * b * c}
def weights(part, P):
    """P (n,3) cm -> list of [[bone, w], ...]"""
    out = []
    side = 'l' if part.endswith('_l') else 'r'
    for p in P:
        y = p[1]
        if part == 'head':
            w = sm((y - 90.6) / 2.2); d = {'head': w}
            if w < 1: d['neck'] = 1 - w
        elif part.startswith('ear'): d = {'head': 1.0}
        elif part == 'neck':
            if y < 87.5: d = {'chest': sm((87.5 - y) / 4.0), 'neck': 1 - sm((87.5 - y) / 4.0)}
            else: h = sm((y - 88.5) / 3.5); d = {'neck': 1 - h, 'head': h}
        elif part == 'torso': d = spine_w(y)
        elif part.startswith('arm'):
            wh = 1 - sm((y - 49.0) / 4.0); ws = sm((y - 58.9) / 6); we = max(0.0, 1 - ws - wh)
            c = sm((y - 74) / 8) * 0.75 * ws
            d = {'shoulder_' + side: ws - c, 'elbow_' + side: we, 'hand_' + side: wh, 'chest': c}
        elif part.startswith('leg'):
            k = sm((y - 20.75) / 6); f = 1 - sm((y - 8.0) / 4)
            wt = k; wk = (1 - k) * (1 - f); wf = (1 - k) * f
            h = sm((y - 36) / 6)
            d = {'thigh_' + side: wt * (1 - h), 'hips': wt * h, 'knee_' + side: wk, 'foot_' + side: wf}
        elif part.startswith('shoe'): d = {'foot_' + side: 1.0}
        else: d = {'root': 1.0}
        out.append([[k, round(float(v), 4)] for k, v in d.items() if v > 1e-3])
    return out
