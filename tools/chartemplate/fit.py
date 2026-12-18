"""Fit the template body to a character spec (heights in metres, sole at y=0).

fit_params() measures the aged base once; apply() deforms any vertex array of the
same topology with the frozen parameters, so morph targets carry over exactly."""
import numpy as np
import body as B_

BI = {b: i for i, b in enumerate(B_.BONES)}


def umeyama(src, dst):
    """Similarity transform (s, R, t) with dst ~= s R src + t."""
    ms, md = src.mean(0), dst.mean(0)
    a, b = src - ms, dst - md
    U, S, Vt = np.linalg.svd(b.T @ a / len(src))
    D = np.eye(3)
    if np.linalg.det(U @ Vt) < 0:
        D[2, 2] = -1
    R = U @ D @ Vt
    s = np.trace(np.diag(S) @ D) / ((a ** 2).sum() / len(src))
    return s, R, md - s * R @ ms


def fit_params(base, spec):
    V = base.V.copy()
    W = base.W
    p = {}
    p['y0'] = V[base.body_vid, 1].min()
    V[:, 1] -= p['y0']
    P = base.pivots(V)
    p['s0'] = s0 = spec['neck_base'] / P[BI['neck'], 1]
    V *= s0
    P = base.pivots(V)
    t = np.zeros((len(B_.BONES), 3))
    for side in 'LR':
        t[BI['shin.' + side], 1] = spec['knee'] - P[BI['shin.' + side], 1]
        t[BI['thigh.' + side], 1] = spec['hip_joint'] - P[BI['thigh.' + side], 1]
        t[BI['foot.' + side], 1] = spec.get('ankle', P[BI['foot.' + side], 1]) - P[BI['foot.' + side], 1]
    t[BI['hips']] = t[BI['thigh.L']]
    p['legs'] = {}
    for side in 'LR':
        old = [0.0, P[BI['foot.' + side], 1], P[BI['shin.' + side], 1], P[BI['thigh.' + side], 1]]
        new = [0.0, spec.get('ankle', old[1]), spec['knee'], spec['hip_joint']]
        p['legs'][side] = (np.array(old), np.array(new) - np.array(old))
        for b in ('thigh', 'shin', 'foot'):
            t[BI[b + '.' + side]] = t[BI['hips']]
    y0, y1 = P[BI['hips'], 1], P[BI['neck'], 1]
    for b in ('spine', 'chest'):
        f = (P[BI[b], 1] - y0) / (y1 - y0)
        t[BI[b]] = (1 - f) * t[BI['hips']]
    for side, sg in (('L', 1), ('R', -1)):
        ua = BI['upperarm.' + side]
        dy = spec['shoulder_joint'] - P[ua, 1]
        dx = sg * spec['shoulder_joint_x'] - P[ua, 0]
        t[BI['shoulder.' + side]] = [dx * 0.4, dy * 0.5, 0]
        t[ua] = [dx, dy, 0]
        fa, ha = BI['forearm.' + side], BI['hand.' + side]
        d1 = P[fa] - P[ua]; d2 = P[ha] - P[fa]
        newf = P[ua] + t[ua] + d1 / np.linalg.norm(d1) * spec['upperarm_len']
        t[fa] = newf - P[fa]
        t[ha] = newf + d2 / np.linalg.norm(d2) * spec['forearm_len'] - P[ha]
    # joints are vertex averages over blended skin, so correct the arm chain until it lands
    for _ in range(8):
        P2 = base.pivots(V + W @ t)
        for side, sg in (('L', 1), ('R', -1)):
            ua = BI['upperarm.' + side]
            r = np.array([sg * spec['shoulder_joint_x'], spec['shoulder_joint'], P2[ua, 2]]) - P2[ua]
            for b in ('upperarm', 'forearm', 'hand'):
                t[BI[b + '.' + side]] += r
            t[BI['shoulder.' + side]] += r * 0.5
    p['t'] = t
    p['piv0'] = P
    V = V + bone_delta(V, W, p) + leg_delta(W, V, p)
    p['neck_k'] = spec.get('neck_thick', 1.0)
    p['neck_axis'] = base.pivots(V)[BI['neck']]
    V = neck_thick(V, W, p)
    P = base.pivots(V)
    p['ph'] = P[BI['head']]
    p['S'] = np.array(spec['head_scale'], float)
    p['SJ'] = np.array(spec.get('jaw_scale', spec['head_scale']), float)
    p['yjaw'] = (base.joint(base.skel['bones']['jaw']['tail'], V)[1],
                 base.joint(base.skel['bones']['eye.L']['head'], V)[1])
    V = head_scale(V, W, p)
    p['eyes'] = []
    for g in ('helper-l-eye', 'helper-r-eye'):
        ev = V[base.group_verts(g)]
        c = ev.mean(0); r = np.linalg.norm(ev - c, axis=1).mean()
        p['eyes'].append((c, r * spec.get('eye_region', 2.4)))
    p['eye_k'] = spec.get('eye_scale', 1.0)
    V = eye_grow(V, p)
    chin = base.joint(base.skel['bones']['jaw']['tail'], V)
    p['dy_head'] = spec['chin'] - chin[1]
    return p


def apply(base, p, V=None):
    V = (base.V if V is None else V).copy()
    W = base.W
    V[:, 1] -= p['y0']
    V *= p['s0']
    V = V + bone_delta(V, W, p) + leg_delta(W, V, p)
    V = neck_thick(V, W, p)
    wh = W[:, BI['head']:BI['head'] + 1]
    V = head_scale(V, W, p)
    V = eye_grow(V, p)
    wn = W[:, BI['neck']:BI['neck'] + 1] * 0.5 + wh
    V[:, 1:2] += wn * p['dy_head']
    return V


def bone_delta(V, W, p):
    """Move each bone's skin by that bone's shift. Along the arm the shift is spread by
    position along the bone instead of by skin weight: shortening the upper arm moves the
    forearm toward the shoulder, and where the source mesh's elbow weights change quickly a
    weight blend pushed the forearm skin back inside the upper arm (a visible step at the
    elbow). Spreading it along the bone keeps the skin in order."""
    t = p['t']
    D = W @ t
    piv = p.get('piv0')
    if piv is None:
        return D
    for s in 'LR':
        ids = [BI['upperarm.' + s], BI['forearm.' + s], BI['hand.' + s]]
        wa = W[:, ids].sum(1)
        m = wa > 1e-6
        if not m.any():
            continue
        a, b, c = piv[ids[0]], piv[ids[1]], piv[ids[2]]
        X = V[m]
        d1 = b - a; d2 = c - b
        s1 = np.clip(((X - a) @ d1) / (d1 @ d1), 0, 1)
        s2 = np.clip(((X - b) @ d2) / (d2 @ d2), 0, 1)
        f1 = t[ids[0]] + s1[:, None] * (t[ids[1]] - t[ids[0]])
        f2 = t[ids[1]] + s2[:, None] * (t[ids[2]] - t[ids[1]])
        # which side of the elbow, softened over 1 cm so the two halves meet smoothly
        u = np.clip(0.5 + ((X - b) @ (d1 / np.linalg.norm(d1))) / 0.02, 0, 1)
        u = u * u * (3 - 2 * u)
        Darm = (1 - u)[:, None] * f1 + u[:, None] * f2
        D[m] += wa[m, None] * Darm - W[m][:, ids] @ t[ids]
    return D


def leg_delta(W, V, p):
    """Smooth height remap of each leg through sole, ankle, knee and hip."""
    d = np.zeros_like(V)
    for side in 'LR':
        old, dl = p['legs'][side]
        wl = sum(W[:, BI[b + '.' + side]] for b in ('thigh', 'shin', 'foot'))
        d[:, 1] += wl * (np.interp(V[:, 1], old, dl) - dl[-1])
    return d


def eye_grow(V, p):
    """Enlarge each eye region (socket, lids, brow ridge) about the eye centre."""
    k = p.get('eye_k', 1.0)
    if k == 1.0:
        return V
    V = V.copy()
    for c, R in p['eyes']:
        r = np.linalg.norm(V - c, axis=1) / R
        w = np.clip(1 - r, 0, 1)
        w = w * w * (3 - 2 * w)
        V += (w * (k - 1))[:, None] * (V - c)
    return V


def head_scale(V, W, p):
    """Scale the head about its pivot: cranium by S, lower face by SJ, blended chin to eyes."""
    wh = W[:, BI['head']:BI['head'] + 1]
    y0, y1 = p['yjaw']
    t = np.clip((V[:, 1] - y0) / (y1 - y0), 0, 1)[:, None]
    t = t * t * (3 - 2 * t)
    S = p['SJ'] * (1 - t) + p['S'] * t
    return V + wh * ((V - p['ph']) * (S - 1))


def neck_thick(V, W, p):
    """Thicken the neck sideways and front to back about its own axis."""
    k = p.get('neck_k', 1.0)
    if k == 1.0:
        return V
    wn = W[:, BI['neck']]
    d = V - p['neck_axis']
    d[:, 1] = 0
    return V + (wn * (k - 1))[:, None] * d
