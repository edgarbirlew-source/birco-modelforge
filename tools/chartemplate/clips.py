"""Procedural moves for the template skeleton. Every bone rests with no rotation,
so a local rotation is expressed in world axes (x right of the character's left,
y up, z forward). Arm targets are given as directions so any rest pose works."""
import numpy as np


def qaxis(axis, ang):
    a = np.asarray(axis, float); a = a / np.linalg.norm(a)
    return np.r_[a * np.sin(ang / 2), np.cos(ang / 2)]          # x y z w


def qmul(a, b):
    x1, y1, z1, w1 = a; x2, y2, z2, w2 = b
    return np.array([w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
                     w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
                     w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
                     w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2])


def qinv(q):
    return np.r_[-q[:3], q[3]]


def qrot(q, v):
    p = np.r_[v, 0.0]
    return qmul(qmul(q, p), qinv(q))[:3]


def arc(a, b):
    a = np.asarray(a, float) / np.linalg.norm(a); b = np.asarray(b, float) / np.linalg.norm(b)
    c = np.cross(a, b); d = float(np.dot(a, b))
    if d < -0.9999:
        return qaxis([0, 0, 1], np.pi)
    q = np.r_[c, 1 + d]
    return q / np.linalg.norm(q)


def deg(x):
    return np.radians(x)


class Rig:
    def __init__(self, bones, pivots, parent):
        self.bones = bones
        self.P = {b: np.array(p) for b, p in zip(bones, pivots)}
        self.parent = parent

    def rest_dir(self, b, child):
        d = self.P[child] - self.P[b]
        return d / np.linalg.norm(d)

    def arm(self, side, target_dir, flex=0.0, twist=0.0):
        """World target direction for the upper arm, elbow flexion in degrees."""
        ua, fa = 'upperarm.' + side, 'forearm.' + side
        d0 = self.rest_dir(ua, fa)
        qa = arc(d0, target_dir)
        if twist:
            qa = qmul(qaxis(target_dir, deg(twist)), qa)
        hinge = np.cross(d0, [0, 0, 1.0])
        qf = qaxis(hinge, deg(flex))
        return {ua: qa, fa: qf}

    def leg(self, side, thigh=0.0, knee=0.0, foot=0.0, out=0.0):
        """Angles in degrees: thigh forward is positive, knee bend positive."""
        r = {'thigh.' + side: qmul(qaxis([0, 0, 1], deg(out if side == 'L' else -out)), qaxis([1, 0, 0], -deg(thigh))),
             'shin.' + side: qaxis([1, 0, 0], deg(knee)),
             'foot.' + side: qaxis([1, 0, 0], -deg(foot))}
        return r


def merge(*ds):
    out = {}
    for d in ds:
        for k, v in d.items():
            out[k] = qmul(v, out[k]) if k in out and v.shape == (4,) else v
    return out


def pose_frame(rig, name, t):
    """Return (rotations dict, hips offset, morph weights dict) at time t."""
    s = np.sin; c = np.cos; pi = np.pi
    m = {}
    off = np.zeros(3)
    down = lambda sg: np.array([0.16 * sg, -1, 0.03])
    if name == 'Idle':
        b = s(2 * pi * t / 3.2)
        r = merge(rig.arm('L', down(1) + [0.02 * b, 0, 0], flex=12), rig.arm('R', down(-1) - [0.02 * b, 0, 0], flex=12),
                  {'chest': qaxis([1, 0, 0], deg(1.2 * b)), 'hips': qaxis([0, 0, 1], deg(1.2 * s(2 * pi * t / 4.8))),
                   'head': qaxis([0, 1, 0], deg(3 * s(2 * pi * t / 6.4))), 'neck': qaxis([1, 0, 0], deg(-1.0 * b))})
        m['eyeBlinkLeft'] = m['eyeBlinkRight'] = blink(t, 2.4)
        return r, off, m
    if name in ('Walk', 'Run'):
        run = name == 'Run'
        per = 0.75 if run else 1.1
        ph = 2 * pi * t / per
        A = 38 if run else 24
        r = merge(rig.leg('L', A * s(ph), (75 if run else 30) * max(0, s(ph - 1.6)) + (25 if run else 6), 8 * s(ph)),
                  rig.leg('R', A * s(ph + pi), (75 if run else 30) * max(0, s(ph + pi - 1.6)) + (25 if run else 6), 8 * s(ph + pi)),
                  armswing(rig, 'L', -A * 0.9 * s(ph), 80 if run else 18),
                  armswing(rig, 'R', -A * 0.9 * s(ph + pi), 80 if run else 18),
                  {'spine': qaxis([1, 0, 0], deg(10 if run else 3)),
                   'chest': qaxis([0, 1, 0], deg((8 if run else 5) * s(ph))),
                   'hips': qaxis([0, 1, 0], deg(-(6 if run else 4) * s(ph)))})
        off[1] = (0.025 if run else 0.012) * abs(s(ph)) - (0.03 if run else 0.012)
        m['eyeBlinkLeft'] = m['eyeBlinkRight'] = blink(t, 1.9)
        return r, off, m
    if name == 'Wave':
        w = s(2 * pi * t / 0.7)
        r = merge(rig.arm('L', down(1), flex=10),
                  rig.arm('R', np.array([-0.85, 0.55, 0.25]), flex=70 + 22 * w, twist=-20),
                  {'head': qaxis([0, 0, 1], deg(-6)), 'chest': qaxis([0, 0, 1], deg(-3))})
        m['mouthSmileLeft'] = m['mouthSmileRight'] = 0.8
        m['eyeBlinkLeft'] = m['eyeBlinkRight'] = blink(t, 1.6)
        return r, off, m
    if name == 'Cheer':
        k = 0.5 - 0.5 * c(2 * pi * t / 0.8)
        r = merge(rig.arm('L', np.array([0.42, 1, 0.12]), flex=15 + 10 * k),
                  rig.arm('R', np.array([-0.42, 1, 0.12]), flex=15 + 10 * k),
                  rig.leg('L', 12 * k, 25 * k, 0), rig.leg('R', 12 * k, 25 * k, 0),
                  {'head': qaxis([1, 0, 0], deg(-10)), 'spine': qaxis([1, 0, 0], deg(-3))})
        off[1] = 0.05 * s(pi * (t % 0.8) / 0.8) - 0.02 * k
        m['jawOpen'] = 0.35; m['mouthSmileLeft'] = m['mouthSmileRight'] = 1.0
        return r, off, m
    if name == 'Point':
        e = min(1, t / 0.4)
        r = merge(rig.arm('L', down(1), flex=10),
                  rig.arm('R', down(-1) * (1 - e) + np.array([-0.2, 0.1, 1.0]) * e, flex=8),
                  {'head': qaxis([0, 1, 0], deg(-12 * e)), 'chest': qaxis([0, 1, 0], deg(-10 * e))})
        m['eyeBlinkLeft'] = m['eyeBlinkRight'] = blink(t, 1.3)
        return r, off, m
    if name == 'Talk':
        b = s(2 * pi * t / 3.2)
        g = s(2 * pi * t / 1.6)
        r = merge(rig.arm('L', down(1), flex=15 + 8 * max(0, g)),
                  rig.arm('R', down(-1) + np.array([-0.25 * max(0, g), 0.2 * max(0, g), 0.5 * max(0, g)]), flex=30 + 40 * max(0, g)),
                  {'head': qmul(qaxis([1, 0, 0], deg(3 * s(2 * pi * t / 0.9))), qaxis([0, 1, 0], deg(5 * b))),
                   'chest': qaxis([1, 0, 0], deg(1.0 * b))})
        m['jawOpen'] = max(0.0, 0.42 * abs(s(2 * pi * t / 0.42)) * (0.6 + 0.4 * s(2 * pi * t / 1.3)))
        m['mouthFunnel'] = 0.3 * max(0, s(2 * pi * t / 0.9))
        m['eyeBlinkLeft'] = m['eyeBlinkRight'] = blink(t, 2.1)
        return r, off, m
    if name == 'Sit':
        e = min(1, t / 0.6)
        r = merge(rig.leg('L', 88 * e, 88 * e, 0, out=4), rig.leg('R', 88 * e, 88 * e, 0, out=4),
                  rig.arm('L', down(1) * (1 - e) + np.array([0.34, -0.72, 0.55]) * e, flex=30 * e),
                  rig.arm('R', down(-1) * (1 - e) + np.array([-0.34, -0.72, 0.55]) * e, flex=30 * e),
                  {'spine': qaxis([1, 0, 0], deg(4 * e))})
        off[1] = -e * (rig.P['thigh.L'][1] - rig.P['shin.L'][1]) * 0.95
        off[2] = -e * 0.03
        m['eyeBlinkLeft'] = m['eyeBlinkRight'] = blink(t, 2.2)
        return r, off, m
    if name == 'Climb':
        ph = 2 * pi * t / 1.4
        a = 0.5 + 0.5 * s(ph)
        r = merge(rig.arm('L', np.array([0.25, 0.4 + 0.6 * a, 0.45]), flex=20 + 50 * (1 - a)),
                  rig.arm('R', np.array([-0.25, 0.4 + 0.6 * (1 - a), 0.45]), flex=20 + 50 * a),
                  rig.leg('L', 15 + 55 * (1 - a), 20 + 80 * (1 - a), 0),
                  rig.leg('R', 15 + 55 * a, 20 + 80 * a, 0),
                  {'spine': qaxis([1, 0, 0], deg(6)), 'head': qaxis([1, 0, 0], deg(-12))})
        off[1] = 0.04 * s(2 * ph)
        return r, off, m
    raise KeyError(name)


def armswing(rig, side, ang, flex):
    sg = 1 if side == 'L' else -1
    d = np.array([0.16 * sg, -1, 0.03])
    q = qaxis([1, 0, 0], deg(-ang))
    return rig.arm(side, qrot(q, d), flex=flex)


def blink(t, every, dur=0.16):
    x = (t % every) / dur
    return float(np.clip(1 - abs(2 * x - 1), 0, 1)) if x < 1 else 0.0


CLIPS = {'Idle': 3.2, 'Walk': 1.1, 'Run': 0.75, 'Wave': 1.4, 'Cheer': 1.6, 'Point': 1.6,
         'Talk': 3.2, 'Sit': 2.0, 'Climb': 1.4}
