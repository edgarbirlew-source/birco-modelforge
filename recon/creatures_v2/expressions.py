"""Animal facial expression system (ModelForge, Master Animal Library section 6).

python3 expressions.py rigged_in.glb out.glb [--profile=mammal|herbivore|reptile|beak] [--ears=auto|none]
        [--eyes=x,y,z,r] [--lid=1.2] [--earcut=.55] [--report=report.json]

Runs LAST on a finished, rigged animal (after finish -> mouth -> Rig it -> skin_detail). It keeps every mesh, bone,
material and clip already in the file and adds:
  1. Morph targets (blendshapes) on the skinned meshes, ARKit names where one fits so the Workbench face panel can drive them:
     jawOpen, mouthClose, eyeBlink/Squint/Wide/Droop L+R, browDown L+R, browInnerUp, browOuterUp L+R, noseSneer L+R,
     mouthUpperUp L+R, mouthLowerDown L+R, mouthSmile/Frown/Stretch L+R, mouthPucker, mouthFunnel, cheekPuff,
     tongueOut, throatSwallow, nostrilFlare, eyesLookLeft/Right/Up/Down, ears Back/Forward/Droop L+R (mammals).
     Left and Right are the animal's own left and right.
  2. An 'eyelids' mesh (upper + lower lid per eye, skinned to the head bone, painted from the skin round the eye) that the
     blink / squint / wide / droop targets close and open, so eyes can shut for blinking and sleeping.
  3. An expression library stored in the scene extras (faceRig.expressions): every face in the work order in a realistic
     set (what the species can really do) and a cartoon set (exaggerated), plus 15 dialogue mouth shapes (visemes).
  4. Clips that animate only the face weights: 'Face <name>' (realistic), 'Cartoon <name>', and moving ones
     (Blink, Chew, Eat, Swallow, Drink, Pant, Yawn, Sleep, Growl, Roar, Look around, Talk), so a game or film tool that
     only plays clips still gets every face. Morph targets and clips are plain glTF, so they survive GLB export.
"""
import sys, json
import numpy as np
from gltfio import Glb

A = dict(a.split('=', 1) for a in sys.argv[3:] if a.startswith('--') and '=' in a)
A = {k[2:]: v for k, v in A.items()}
PROFILE = A.get('profile', 'mammal')


def nz(v): return v / (np.linalg.norm(v) + 1e-12)


def g(d, R):
    x = np.clip(1 - (d / R) ** 2, 0, 1); return x * x


def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def rot(v, k, th):
    """rotate vectors v (n,3) about unit axis k by th radians"""
    c, s = np.cos(th), np.sin(th)
    return v * c + np.cross(k, v) * s + np.outer(v @ k, k) * (1 - c)


gl = Glb(sys.argv[1]); J = gl.j
mouth = (J.get('extras') or {}).get('mouth')
if not mouth: sys.exit('no extras.mouth (run mouth.py and Rig it first)')
H = np.array(mouth['hinge'], float); T = np.array(mouth['tip'], float); gape = np.radians(mouth.get('gape_deg', 25))
skin = J['skins'][0]; jn = [J['nodes'][i]['name'] for i in skin['joints']]
JAW, HEAD = jn.index('jaw'), jn.index('head')

# ---------- meshes ----------
M = []
for ni, n in enumerate(J['nodes']):
    if 'mesh' not in n: continue
    if any(k in n for k in ('matrix', 'translation', 'rotation', 'scale')): sys.exit('mesh node with a transform: ' + n['name'])
    pr = J['meshes'][n['mesh']]['primitives'][0]; at = pr['attributes']
    P = gl.acc(at['POSITION']).astype(float)
    if 'JOINTS_0' in at:
        jj = gl.acc(at['JOINTS_0']).astype(int); ww = gl.acc(at['WEIGHTS_0']).astype(float)
        wj = (ww * (jj == JAW)).sum(1); wh = (ww * ((jj == HEAD) | (jj == JAW))).sum(1)
    else:
        wj = np.zeros(len(P)); wh = np.zeros(len(P))
    M.append(dict(node=ni, name=n['name'], mesh=n['mesh'], P=P, wj=wj, wh=wh, prim=pr))
byname = {m['name']: m for m in M}
body = byname['body']

# ---------- head frame ----------
up = np.array([0, 1., 0]); fwd = T - H; fwd[1] = 0; fwd = nz(fwd); left = np.cross(up, fwd)   # left = the animal's left
s = float(np.dot(T - H, fwd))   # hinge to snout tip


def loc(P):
    d = P - H; return d @ fwd, d @ up, d @ left


a_c = float(np.dot(np.array([0, 0, mouth['corner_z']]) - np.array([0, 0, H[2]]), fwd)) if abs(fwd[2]) > .9 else .3 * s
# lip line: least squares through the jaw seam of the body (points half on the jaw)
aB, hB, lB = loc(body['P'])
seam = (body['wj'] > .25) & (body['wj'] < .75) & (aB > a_c - .1 * s)
if seam.sum() > 30:
    c1, c0 = np.polyfit(aB[seam], hB[seam], 1)
else:
    c0, c1 = 0.0, float(np.dot(T - H, up)) / s
line = lambda a: c0 + c1 * a
near_c = seam & (np.abs(aB - a_c) < .12 * s)
wc = float(np.percentile(np.abs(lB[near_c]), 90)) if near_c.sum() > 5 else .25 * s   # half width of the mouth at the corners
sn = (np.abs(aB - .6 * s) < .06 * s) & (np.abs(lB) < wc) & (body['wj'] < .2)
snoutH = float(np.percentile(hB[sn] - line(aB[sn]), 95)) if sn.sum() > 5 else .4 * s   # snout height above the lip line
jw = (np.abs(aB - .6 * s) < .06 * s) & (np.abs(lB) < wc) & (body['wj'] > .8)
jawH = float(np.percentile(line(aB[jw]) - hB[jw], 95)) if jw.sum() > 5 else .3 * s

# ---------- eyes ----------
eyes = []   # (side +1 left / -1 right, centre, radius, look axis)
if A.get('eyes'):
    x, y, z, r = map(float, A['eyes'].split(','))
    for sd in (1, -1):
        c = np.array([x * sd if abs(left[0]) > .9 else x, y, z]); c = H + fwd * np.dot(c - H, fwd) + up * np.dot(c - H, up) + left * abs(np.dot(c - H, left)) * sd
        bn = gl.acc(body['prim']['attributes']['NORMAL']); near = np.linalg.norm(body['P'] - c, axis=1) < 1.5 * r
        n = nz(bn[near].mean(0)) if near.sum() > 3 else nz(left * sd * .8 + fwd * .45)
        eyes.append((sd, c - n * .35 * r, r, n))   # painted eye only: a glossy eyeball is added, sunk 35% into the skin
elif 'eyes' in byname:
    E = byname['eyes']['P']; n2 = len(E) // 2
    for blk in (E[:n2], E[n2:]):
        c = blk.mean(0); r = float(np.linalg.norm(blk - c, axis=1).mean()); look = nz(blk[0] - c)
        if np.dot(look, (c - H) @ left * left) < 0 and abs(np.dot(look, fwd)) < .2: look = nz(c - H - fwd * np.dot(c - H, fwd) - up * np.dot(c - H, up))
        eyes.append((1 if np.dot(c - H, left) > 0 else -1, c, r, look))
eyes.sort(key=lambda e: -e[0])
NEW_EYES = bool(A.get('eyes')) and 'eyes' not in byname

# ---------- skin deformation fields ----------
TARGETS = []
def T_(name): TARGETS.append(name)
for nme in ['jawOpen', 'mouthClose']: T_(nme)
if eyes:
    for b in ['eyeBlink', 'eyeSquint', 'eyeWide', 'eyeDroop']: T_(b + 'Left'); T_(b + 'Right')
    for b in ['browDownLeft', 'browDownRight', 'browInnerUp', 'browOuterUpLeft', 'browOuterUpRight']: T_(b)
LIPS = PROFILE != 'beak'
for b in ['noseSneerLeft', 'noseSneerRight']: T_(b)
if LIPS:
    for b in ['mouthUpperUp', 'mouthLowerDown', 'mouthSmile', 'mouthFrown', 'mouthStretch']: T_(b + 'Left'); T_(b + 'Right')
    for b in ['mouthPucker', 'mouthFunnel', 'cheekPuff']: T_(b)
T_('tongueOut'); T_('throatSwallow'); T_('nostrilFlare')
if eyes and ('eyes' in byname or NEW_EYES):
    for b in ['eyesLookLeft', 'eyesLookRight', 'eyesLookUp', 'eyesLookDown']: T_(b)

# ears: points of the head well above the eyes, outside the middle of the skull
EARS = A.get('ears', 'none' if PROFILE in ('reptile', 'beak') else 'auto') != 'none'
ear = {}
if EARS and eyes:   # an ear = the highest head point out to one side, standing clear above the top of the skull
    eyeH = np.mean([np.dot(e[1] - H, up) for e in eyes]); eyeA = np.mean([np.dot(e[1] - H, fwd) for e in eyes])
    hm = (body['wj'] < .05) & (aB > eyeA - .9 * s) & (aB < eyeA + .2 * s) & (hB > eyeH)
    maxL = np.abs(lB[hm]).max()
    for sd in (1, -1):
        cand = np.nonzero(hm & (lB * sd > .3 * maxL))[0]
        if not len(cand): continue
        k = cand[np.argmax(hB[cand])]; tipH = hB[k]
        mid = hm & (np.abs(lB) < .12 * maxL) & (np.abs(aB - aB[k]) < .12 * s); skull = np.percentile(hB[mid], 98) if mid.sum() > 10 else eyeH
        base = skull - .15 * (tipH - skull) if A.get('earbase') is None else eyeH + float(A['earbase']) * (tipH - eyeH)
        if tipH - base < .08 * s: continue
        piv = H + fwd * aB[k] + up * base + left * lB[k]
        ear[sd] = (piv, base, tipH, (aB[k], lB[k]), 1.5 * (tipH - base))
    if ear:
        for b in ['earsBack', 'earsForward', 'earsDroop']: T_(b + 'Left'); T_(b + 'Right')


def side_mask(l, sd, w):   # 1 on side sd, fading across the midline over width w
    return smooth(.5 + sd * l / (2 * w))


def skin_field(name, P, wj, wh, part):
    """delta for skin-like parts (body, lips, mouth, throat, eyelids)"""
    a, h, l = loc(P); D = np.zeros_like(P); headw = np.clip(wh, 0, 1)
    upper = (1 - smooth((wj - .3) / .4)); lower = smooth((wj - .3) / .4)
    lip_d = h - line(a)
    sd = 1 if name.endswith('Left') else -1 if name.endswith('Right') else 0
    base = name[:-4] if sd == 1 else name[:-5] if sd == -1 else name
    if base == 'jawOpen':
        return wj[:, None] * (rot(P - H, left, gape) + H - P)
    if base == 'mouthClose':   # lips meet while the jaw is open: lower lip back up, upper lip down
        nearl = g(lip_d, .35 * max(snoutH, jawH)) * (a > a_c - .15 * s)
        jd = rot(P - H, left, gape) + H - P
        return -.75 * (lower * nearl)[:, None] * jd + (upper * nearl)[:, None] * (-up * .05 * s)
    if base.startswith('brow') and eyes:
        out = np.zeros_like(P)
        for esd, c, r, n in eyes:
            if sd and esd != sd: continue
            Rb = max(2.2 * r, .2 * s); inward = -left * esd
            B = c + up * (r + .35 * Rb) + fwd * .1 * Rb
            if base == 'browDown':
                out += g(np.linalg.norm(P - B, axis=1), Rb)[:, None] * (-up * .30 * Rb + inward * .12 * Rb + fwd * .10 * Rb)
            elif base == 'browInnerUp':
                Bi = B + inward * .45 * Rb; out += g(np.linalg.norm(P - Bi, axis=1), Rb)[:, None] * (up * .32 * Rb)
            elif base == 'browOuterUp':
                Bo = B - inward * .45 * Rb; out += g(np.linalg.norm(P - Bo, axis=1), Rb)[:, None] * (up * .30 * Rb)
        return out * (headw * upper)[:, None]
    if base in ('eyeSquint', 'eyeWide') and eyes:   # the skin round the eye follows the lids a little
        out = np.zeros_like(P)
        for esd, c, r, n in eyes:
            if esd != sd: continue
            Rb = max(2.2 * r, .2 * s)
            if base == 'eyeSquint':
                Cc = c - up * (r + .3 * Rb) + fwd * .2 * Rb; out += g(np.linalg.norm(P - Cc, axis=1), Rb)[:, None] * (up * .18 * Rb)
                B = c + up * (r + .35 * Rb); out += g(np.linalg.norm(P - B, axis=1), Rb)[:, None] * (-up * .10 * Rb)
            else:
                B = c + up * (r + .35 * Rb); out += g(np.linalg.norm(P - B, axis=1), Rb)[:, None] * (up * .2 * Rb)
        return out * (headw * upper)[:, None]
    if base == 'noseSneer':
        a0 = .62 * s; Cn = H + fwd * a0 + up * (line(a0) + .75 * snoutH) + left * sd * .35 * wc
        w = g(np.linalg.norm(P - Cn, axis=1), .32 * s) * (.55 + .45 * np.cos(2 * np.pi * (a - a0) / (.11 * s)))   # bunched wrinkles
        return (w * upper * headw)[:, None] * (up * .05 * s - fwd * .035 * s)
    if base == 'mouthUpperUp':   # lift the upper lip over the canines (snarl, teeth showing)
        w = g(a - .72 * s, .38 * s) * np.clip(1 - lip_d / (.55 * snoutH), 0, 1) ** 1.5 * smooth((lip_d + .06 * s) / (.05 * s)) * side_mask(l, sd, .25 * wc)
        return (w * upper * headw)[:, None] * (up * .16 * snoutH + fwd * .02 * s)
    if base == 'mouthLowerDown':
        w = g(a - .7 * s, .4 * s) * np.clip(1 + lip_d / (.5 * jawH), 0, 1) ** 1.5 * smooth((.06 * s - lip_d) / (.05 * s)) * side_mask(l, sd, .25 * wc)
        return (w * lower)[:, None] * (-up * .14 * jawH)
    Cc = H + fwd * a_c + up * line(a_c) + left * sd * wc
    if base == 'mouthSmile':
        return (g(np.linalg.norm(P - Cc, axis=1), .32 * s) * headw)[:, None] * (up * .07 * s - fwd * .05 * s)
    if base == 'mouthFrown':
        return (g(np.linalg.norm(P - Cc, axis=1), .32 * s) * headw)[:, None] * (-up * .06 * s)
    if base == 'mouthStretch':
        return (g(np.linalg.norm(P - Cc, axis=1), .36 * s) * headw)[:, None] * (-fwd * .08 * s + left * sd * .02 * s)
    if base in ('mouthPucker', 'mouthFunnel'):
        w = g(lip_d, .3 * max(snoutH, jawH)) * smooth((a - a_c + .1 * s) / (.25 * s)) * headw
        d = -left * (l * .28)[:, None] + fwd * .04 * s
        if base == 'mouthFunnel': d = d * .6 + up * .04 * s * np.sign(lip_d + 1e-9)[:, None]
        return w[:, None] * d
    if base == 'cheekPuff':
        out = np.zeros_like(P)
        for esd in (1, -1):
            Cc = H + fwd * (a_c - .05 * s) + up * (line(a_c) + .25 * snoutH) + left * esd * wc
            out += g(np.linalg.norm(P - Cc, axis=1), .4 * s)[:, None] * (left * esd * .06 * s)
        return out * headw[:, None]
    if base == 'nostrilFlare':
        Cn = H + fwd * .97 * s + up * (line(.97 * s) + .55 * snoutH)
        w = g(np.linalg.norm(P - Cn, axis=1), .22 * s) * upper * headw
        return w[:, None] * (left * (np.sign(l) * .02 * s)[:, None] + up * .008 * s)
    if base == 'throatSwallow':
        Ct = H + fwd * (a_c - .45 * s) + up * (line(a_c) - 1.1 * jawH)
        w = g(np.linalg.norm(P - Ct, axis=1), .45 * s) * (lip_d < 0)
        return w[:, None] * (-up * .05 * s + fwd * .01 * s)
    if base in ('earsBack', 'earsForward', 'earsDroop') and sd in ear:
        piv, base, tipH, (ea, el), Rc = ear[sd]
        w = smooth((h - base) / (.3 * (tipH - base))) * smooth((1.35 - np.hypot(a - ea, l - el) / Rc) / .5) * (wj < .05)
        if part != 'body': return D
        if base == 'earsBack': th, k = -1.0, left
        elif base == 'earsForward': th, k = .5, left
        else: th, k = (-1.0 if sd == 1 else 1.0), fwd
        return w[:, None] * (rot(P - piv, k, th) + piv - P)
    return D


def rigid_field(name, P, wj, part):
    """teeth, tongue, inside of the mouth: only the jaw (and tongue) move"""
    if name == 'jawOpen':
        return wj[:, None] * (rot(P - H, left, gape) + H - P)
    if name == 'tongueOut' and part == 'tongue':
        a, h, l = loc(P); t = np.clip((a - a.min()) / (np.ptp(a) + 1e-9), 0, 1)
        return fwd * (.42 * s * t ** 1.3)[:, None] - up * (.10 * s * t ** 2)[:, None] - left * (l * .15 * t)[:, None]
    if name == 'mouthClose' and part in ('teeth',):
        return np.zeros_like(P)
    return np.zeros_like(P)


def eye_field(name, P):
    out = np.zeros_like(P)
    if not name.startswith('eyesLook'): return out
    for esd, c, r, n in eyes:
        m = np.linalg.norm(P - c, axis=1) < 1.5 * r
        k, th = {'eyesLookLeft': (up, .32), 'eyesLookRight': (up, -.32), 'eyesLookUp': (left, -.22), 'eyesLookDown': (left, .22)}[name]
        out[m] = rot(P[m] - c, k, th) + c - P[m]
    return out


# ---------- eyelids ----------
LID = float(A.get('lid', 1.2))
lid_states = {'open': (62, -58), 'eyeBlink': (-10, -2), 'eyeSquint': (30, -32), 'eyeWide': (80, -70), 'eyeDroop': (24, -58)}
NR, NB, BM = 7, 28, np.radians(88)


def lid_points(c, r, n, state, which):
    uu = nz(up - np.dot(up, n) * n); xx = np.cross(n, uu)
    ue, le = lid_states[state]; P, N = [], []
    for R, sgn in ((LID * r, 1), ((LID - .1) * r, -1)) if which == 'up' else (((LID - .05) * r, 1), ((LID - .15) * r, -1)):
        root, edge = (np.radians(100), np.radians(ue)) if which == 'up' else (np.radians(-100), np.radians(le))
        for i in range(NR + 1):
            al = root + (edge - root) * i / NR
            for jb in range(NB + 1):
                be = -BM + 2 * BM * jb / NB
                d = np.cos(be) * (np.cos(al) * n + np.sin(al) * uu) + np.sin(be) * xx
                P.append(c + R * d); N.append(d * sgn)
    return np.array(P), np.array(N)


def lid_faces(base, which):
    F = []; row = NB + 1; sheet = (NR + 1) * row
    for sh, flip in ((0, False), (sheet, True)):
        for i in range(NR):
            for jb in range(NB):
                a0 = base + sh + i * row + jb; b0 = a0 + row
                q = [(a0, b0, b0 + 1), (a0, b0 + 1, a0 + 1)]
                if (which == 'up') == flip: q = [(x, z, y) for x, y, z in q]
                F += q
    for jb in range(NB):   # rolled edge joining the two sheets
        o = base + NR * row + jb; i_ = o + sheet
        q = [(o, i_, i_ + 1), (o, i_ + 1, o + 1)]
        if which != 'up': q = [(x, z, y) for x, y, z in q]
        F += q
    return F


lids = None
if eyes:
    LP, LN, LF, LT = [], [], [], {}
    for esd, c, r, n in eyes:
        for which in ('up', 'lo'):
            base = sum(len(p) for p in LP); p0, n0 = lid_points(c, r, n, 'open', which)
            LP.append(p0); LN.append(n0); LF += lid_faces(base, which)
            for st in ('eyeBlink', 'eyeSquint', 'eyeWide', 'eyeDroop'):
                nm = st + ('Left' if esd == 1 else 'Right')
                p1, n1 = lid_points(c, r, n, st, which)
                LT.setdefault(nm, []).append((base, p1 - p0, n1 - n0))
    LPa, LNa = np.vstack(LP), np.vstack(LN)
    # paint: the median skin colour in a ring round the eyes, sampled from the body texture
    lid_col = [.3, .25, .2]
    bat = body['prim']['attributes']; mat = J['materials'][body['prim']['material']]
    ti = mat.get('pbrMetallicRoughness', {}).get('baseColorTexture', {}).get('index')
    if 'TEXCOORD_0' in bat and ti is not None:
        import io
        from PIL import Image
        im = J['images'][J['textures'][ti]['source']]; bv = J['bufferViews'][im['bufferView']]
        img = np.asarray(Image.open(io.BytesIO(bytes(gl.bin[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]))).convert('RGB'), float) / 255
        BUV = gl.acc(bat['TEXCOORD_0']); bp = body['P']
        dmin = np.min([np.linalg.norm(bp - e[1], axis=1) / e[2] for e in eyes], 0); ring = (dmin > 1.7) & (dmin < 3.2)
        if ring.sum() > 5:
            uv = BUV[ring] % 1; px = img[(uv[:, 1] * (img.shape[0] - 1)).astype(int), (uv[:, 0] * (img.shape[1] - 1)).astype(int)]
            lid_col = (np.median(px, 0) ** 2.2 * .85).tolist()   # texture is sRGB, the colour factor is linear
    lids = dict(P=LPa, N=LNa, F=np.array(LF, np.uint32), T=LT, UV=None, col=lid_col)

# ---------- write the targets ----------
report = {'profile': PROFILE, 'targets': TARGETS, 'snout': round(s, 4), 'mouth_half_width': round(wc, 4), 'snout_height': round(snoutH, 4),
          'jaw_height': round(jawH, 4), 'eyes': [[e[0], np.round(e[1], 4).tolist(), round(e[2], 4)] for e in eyes], 'ears': {str(k): np.round(v[0], 3).tolist() for k, v in ear.items()}, 'moved': {}}
if NEW_EYES:
    from eyeball import eyeball_part
    eb = eyeball_part([(e[1], e[3]) for e in eyes], eyes[0][2], A.get('iris', 'dark'))
    import io
    buf = io.BytesIO(); eb['tex'].save(buf, 'PNG'); J.setdefault('images', []).append({'bufferView': gl.add_view(buf.getvalue()), 'mimeType': 'image/png'})
    J.setdefault('textures', []).append({'source': len(J['images']) - 1}); J['materials'].append({'name': 'eyes', 'pbrMetallicRoughness': {'baseColorTexture': {'index': len(J['textures']) - 1}, 'metallicFactor': 0, 'roughnessFactor': eb['rough']}})
    ne = len(eb['P']); jt = np.zeros((ne, 4), np.uint8); jt[:, 0] = HEAD; wt = np.zeros((ne, 4), np.float32); wt[:, 0] = 1
    at = {'POSITION': gl.add_acc(eb['P'].astype(np.float32), 5126, 'VEC3', 34962, True), 'NORMAL': gl.add_acc(eb['N'].astype(np.float32), 5126, 'VEC3', 34962),
          'TEXCOORD_0': gl.add_acc(eb['UV'].astype(np.float32), 5126, 'VEC2', 34962), 'JOINTS_0': gl.add_acc(jt, 5121, 'VEC4', 34962), 'WEIGHTS_0': gl.add_acc(wt, 5126, 'VEC4', 34962)}
    J['meshes'].append({'name': 'eyes', 'primitives': [{'attributes': at, 'indices': gl.add_acc(eb['F'].ravel(), 5125, 'SCALAR', 34963), 'material': len(J['materials']) - 1}]})
    J['nodes'].append({'name': 'eyes', 'mesh': len(J['meshes']) - 1, 'skin': 0}); en = len(J['nodes']) - 1
    par = next((p for p in J['nodes'] if body['node'] in p.get('children', [])), None)
    (par.setdefault('children', []) if par else J['scenes'][J.get('scene', 0)]['nodes']).append(en)
    M.append(dict(node=en, name='eyes', mesh=len(J['meshes']) - 1, P=eb['P'].astype(float), wj=np.zeros(ne), wh=np.ones(ne), prim=J['meshes'][-1]['primitives'][0]))

RIGID = ('teeth', 'tongue', 'mouth_back', 'nostrils')
for m in M:
    tg = []
    for nm in TARGETS:
        if m['name'] == 'eyes': d = eye_field(nm, m['P'])
        elif m['name'] in RIGID or m['name'].startswith('beak_inside'):
            d = rigid_field(nm, m['P'], m['wj'], m['name'])
            if m['name'] == 'tongue' and nm != 'tongueOut': d = d + (rigid_field(nm, m['P'], m['wj'], 'x') if nm != 'jawOpen' else 0)
        else:
            d = skin_field(nm, m['P'], m['wj'], m['wh'], m['name'])
        report['moved'].setdefault(nm, 0); report['moved'][nm] += int((np.abs(d).max(1) > 1e-6).sum())
        tg.append({'POSITION': gl.add_sparse_vec3(d)})
    me = J['meshes'][m['mesh']]
    for pr in me['primitives']: pr['targets'] = tg
    me['weights'] = [0.0] * len(TARGETS); me.setdefault('extras', {})['targetNames'] = TARGETS

if lids:
    n = len(lids['P']); at = {'POSITION': gl.add_acc(lids['P'].astype(np.float32), 5126, 'VEC3', 34962, True),
                             'NORMAL': gl.add_acc(lids['N'].astype(np.float32), 5126, 'VEC3', 34962)}
    if lids['UV'] is not None: at['TEXCOORD_0'] = gl.add_acc(lids['UV'], 5126, 'VEC2', 34962)
    # dark lash line along the lid edge, fading back over two rows
    row = np.repeat(np.arange(NR + 1), NB + 1); shade = np.where(row == NR, .18, np.where(row == NR - 1, .55, 1.0))
    col = np.tile(np.r_[shade, shade], n // (2 * len(shade)))
    at['COLOR_0'] = gl.add_acc(np.c_[col, col, col].astype(np.float32), 5126, 'VEC3', 34962)
    jt = np.zeros((n, 4), np.uint8); jt[:, 0] = HEAD; wt = np.zeros((n, 4), np.float32); wt[:, 0] = 1
    at['JOINTS_0'] = gl.add_acc(jt, 5121, 'VEC4', 34962); at['WEIGHTS_0'] = gl.add_acc(wt, 5126, 'VEC4', 34962)
    tg = []
    for nm in TARGETS:
        dP = np.zeros((n, 3)); dN = np.zeros((n, 3))
        for base, p, nn in lids['T'].get(nm, []): dP[base:base + len(p)] = p; dN[base:base + len(p)] = nn
        if nm.startswith('brow') or nm in ('eyeSquintLeft', 'eyeSquintRight', 'eyeWideLeft', 'eyeWideRight'):   # roots follow the brow skin
            sk = skin_field(nm, lids['P'], np.zeros(n), np.ones(n), 'eyelids')
            if nm.startswith('brow'): dP += sk
        if nm == 'jawOpen' or not (np.abs(dP).max() > 0): tg.append({'POSITION': gl.add_sparse_vec3(dP)}); continue
        tg.append({'POSITION': gl.add_sparse_vec3(dP), 'NORMAL': gl.add_sparse_vec3(dN)})
    # every primitive of a mesh needs the same attribute set in its targets: give POSITION-only targets a zero NORMAL
    for t in tg:
        if 'NORMAL' not in t: t['NORMAL'] = gl.add_sparse_vec3(np.zeros((n, 3)))
    J['materials'].append({'name': 'eyelids', 'pbrMetallicRoughness': {'baseColorFactor': lids['col'] + [1], 'metallicFactor': 0, 'roughnessFactor': .75}})
    lid_mat = len(J['materials']) - 1
    J['meshes'].append({'name': 'eyelids', 'primitives': [{'attributes': at, 'indices': gl.add_acc(lids['F'].ravel(), 5125, 'SCALAR', 34963),
                        'material': lid_mat, 'targets': tg}], 'weights': [0.0] * len(TARGETS), 'extras': {'targetNames': TARGETS}})
    J['nodes'].append({'name': 'eyelids', 'mesh': len(J['meshes']) - 1, 'skin': 0})
    lid_node = len(J['nodes']) - 1
    scn = J['scenes'][J.get('scene', 0)]
    par = next((p for p in J['nodes'] if body['node'] in p.get('children', [])), None)
    (par.setdefault('children', []) if par else scn['nodes']).append(lid_node)
    M.append(dict(node=lid_node, name='eyelids'))

# ---------- expression library ----------
def LR(base, v): return {base + 'Left': v, base + 'Right': v}


def W(*parts):
    o = {}
    for p in parts: o.update(p)
    return o


EX = {   # realistic mammal faces (weights 0..1); other profiles are scaled below
    'Neutral': {},
    'Relaxed': W(LR('eyeDroop', .35), LR('earsDroop', .25), {'jawOpen': .04}),
    'Friendly': W(LR('eyeSquint', .3), LR('mouthSmile', .3), LR('earsForward', .35), {'browInnerUp': .2}),
    'Affectionate': W(LR('eyeDroop', .6), LR('mouthSmile', .35), {'browInnerUp': .35}, LR('earsDroop', .35), {'jawOpen': .05}),
    'Happy': W(LR('mouthSmile', .5), {'jawOpen': .25, 'tongueOut': .15}, LR('eyeSquint', .35), LR('earsForward', .25)),
    'Excited': W(LR('eyeWide', .6), {'jawOpen': .45, 'tongueOut': .3}, LR('mouthSmile', .45), LR('earsForward', .8), LR('browOuterUp', .4)),
    'Curious': W(LR('earsForward', .9), LR('eyeWide', .35), {'browInnerUp': .3, 'browOuterUpLeft': .45, 'eyesLookLeft': .25}),
    'Confused': W({'browInnerUp': .5, 'browDownRight': .45, 'browOuterUpLeft': .55, 'earsForwardLeft': .6, 'earsBackRight': .4, 'mouthFrownRight': .3, 'eyeSquintRight': .3}),
    'Sad': W({'browInnerUp': .85}, LR('eyeDroop', .55), LR('mouthFrown', .5), LR('earsDroop', .75), LR('earsBack', .3), {'eyesLookDown': .4}),
    'Scared': W(LR('eyeWide', 1), {'browInnerUp': .75}, LR('browOuterUp', .3), LR('earsBack', 1), LR('mouthStretch', .55), {'jawOpen': .15}),
    'Surprised': W(LR('eyeWide', 1), LR('browOuterUp', .8), {'browInnerUp': .6, 'jawOpen': .45}, LR('earsForward', .85)),
    'Angry': W(LR('browDown', 1), LR('eyeSquint', .4), LR('noseSneer', .5), LR('mouthUpperUp', .3), LR('earsBack', .5)),
    'Aggressive': W(LR('browDown', 1), LR('noseSneer', .8), LR('mouthUpperUp', .75), LR('eyeSquint', .3), LR('earsBack', .85), {'jawOpen': .2}),
    'Defensive': W(LR('earsBack', 1), LR('browDown', .5), LR('eyeWide', .45), LR('mouthStretch', .6), LR('mouthUpperUp', .5), {'jawOpen': .3}),
    'Attack': W({'jawOpen': 1}, LR('mouthUpperUp', 1), LR('noseSneer', 1), LR('browDown', 1), LR('eyeSquint', .5), LR('earsBack', 1), LR('mouthStretch', .4)),
    'Threatening': W(LR('mouthUpperUp', .9), LR('noseSneer', .9), LR('browDown', .9), {'jawOpen': .35}, LR('earsBack', .7), LR('eyeWide', .2)),
    'Snarl': W(LR('mouthUpperUp', 1), LR('noseSneer', 1), LR('browDown', .7), {'jawOpen': .15}, LR('earsBack', .6), LR('eyeSquint', .4)),
    'Growl': W(LR('mouthUpperUp', .6), LR('noseSneer', .6), LR('browDown', .6), {'jawOpen': .1}, LR('earsBack', .5)),
    'Roar': W({'jawOpen': 1}, LR('mouthUpperUp', .8), LR('noseSneer', .6), LR('browDown', .6), LR('eyeSquint', .6), LR('mouthStretch', .5), LR('earsBack', .8)),
    'Mouth open': {'jawOpen': .8},
    'Mouth closed': {},
    'Mouth partly open': {'jawOpen': .35},
    'Teeth showing': W(LR('mouthUpperUp', .9), LR('mouthLowerDown', .8), LR('mouthStretch', .4), {'jawOpen': .08}),
    'Eating': {'jawOpen': .5, 'tongueOut': .1},
    'Chewing': {'jawOpen': .25, 'cheekPuff': .25},
    'Swallowing': W({'throatSwallow': 1}, LR('eyeSquint', .3)),
    'Drinking': {'jawOpen': .22, 'tongueOut': .7},
    'Panting': W({'jawOpen': .55, 'tongueOut': .8}, LR('mouthSmile', .3), LR('mouthStretch', .2)),
    'Yawning': W({'jawOpen': 1, 'tongueOut': .3, 'browInnerUp': .4}, LR('eyeBlink', 1), LR('earsBack', .6), LR('mouthStretch', .3)),
    'Sleeping': W(LR('eyeBlink', 1), LR('earsDroop', .5)),
    'Blinking': LR('eyeBlink', 1),
    'Squinting': LR('eyeSquint', 1),
    'Look left': {'eyesLookLeft': 1}, 'Look right': {'eyesLookRight': 1}, 'Look up': {'eyesLookUp': 1}, 'Look down': {'eyesLookDown': 1},
}
CARTOON_ADD = {   # extra character acting on top of the realistic face
    'Friendly': W(LR('mouthSmile', .7), {'browInnerUp': .5}), 'Affectionate': W(LR('mouthSmile', .7), {'browInnerUp': .7}),
    'Happy': W(LR('mouthSmile', 1), LR('browOuterUp', .5)), 'Excited': W(LR('mouthSmile', 1), LR('eyeWide', 1)),
    'Sad': W(LR('mouthFrown', 1), {'browInnerUp': 1}), 'Confused': {'browOuterUpLeft': 1, 'browDownRight': .9, 'mouthPucker': .4},
    'Curious': {'browOuterUpLeft': 1, 'eyesLookLeft': .5}, 'Surprised': {'mouthFunnel': .6}, 'Scared': LR('mouthFrown', .6),
    'Angry': LR('mouthFrown', .6), 'Sleeping': {'jawOpen': .08},
}
VIS = {   # dialogue mouth shapes (standard 15 viseme set)
    'sil': {}, 'PP': {'mouthClose': .7, 'jawOpen': .1}, 'FF': W({'jawOpen': .12}, LR('mouthUpperUp', .3)), 'TH': {'jawOpen': .15, 'tongueOut': .35},
    'DD': {'jawOpen': .2}, 'kk': W({'jawOpen': .3}, LR('mouthStretch', .2)), 'CH': {'jawOpen': .15, 'mouthFunnel': .5},
    'SS': W({'jawOpen': .08}, LR('mouthStretch', .5), LR('mouthUpperUp', .2), LR('mouthLowerDown', .2)), 'nn': {'jawOpen': .15},
    'RR': {'jawOpen': .2, 'mouthPucker': .4}, 'aa': {'jawOpen': .7}, 'E': W({'jawOpen': .35}, LR('mouthStretch', .5), LR('mouthSmile', .2)),
    'ih': W({'jawOpen': .25}, LR('mouthStretch', .3)), 'oh': {'jawOpen': .5, 'mouthFunnel': .7}, 'ou': {'jawOpen': .25, 'mouthPucker': .9},
}
# what each kind of animal can really do with its face (realistic set); the cartoon set may do everything
SCALE = {
    'mammal': {},
    'herbivore': {'mouthUpperUp': .25, 'noseSneer': .4, 'mouthSmile': .3, 'mouthStretch': .6, 'tongueOut': .7},
    'reptile': {'mouthSmile': 0, 'mouthFrown': 0, 'browInnerUp': .3, 'browOuterUp': .3, 'browDown': .6, 'noseSneer': .2, 'mouthUpperUp': .35, 'mouthStretch': .4, 'cheekPuff': 0},
    'beak': {'browInnerUp': .3, 'browOuterUp': .3, 'browDown': .6, 'noseSneer': 0, 'cheekPuff': 0},
}[PROFILE]


def scale_key(k):
    for b, v in SCALE.items():
        if k.startswith(b): return v
    return 1.0


def clean(d):
    return {k: round(float(min(1, v)), 3) for k, v in d.items() if k in TARGETS and v * 1 > 0}


real = {k: clean({kk: vv * scale_key(kk) for kk, vv in v.items()}) for k, v in EX.items()}
cart = {}
for k, v in EX.items():
    c = {kk: min(1, vv * 1.35) for kk, vv in v.items()}
    for kk, vv in CARTOON_ADD.get(k, {}).items(): c[kk] = max(c.get(kk, 0), vv)
    cart[k] = clean(c)
vis = {k: clean(v) for k, v in VIS.items()}
vis_c = {k: clean({kk: vv * 1.3 for kk, vv in v.items()}) for k, v in VIS.items()}

# ---------- clips (node weights only) ----------
morph_nodes = [m['node'] for m in M]


def vec(d): return [float(d.get(t, 0)) for t in TARGETS]


def add_clip(name, keys):
    """keys: [(time, {target: weight})]"""
    ts = np.array([k[0] for k in keys], np.float32); ws = np.array([vec(k[1]) for k in keys], np.float32).ravel()
    i_in = gl.add_acc(ts, 5126, 'SCALAR', minmax=True); i_out = gl.add_acc(ws, 5126, 'SCALAR')
    J.setdefault('animations', []).append({'name': name, 'samplers': [{'input': i_in, 'output': i_out, 'interpolation': 'LINEAR'}],
                                           'channels': [{'sampler': 0, 'target': {'node': n, 'path': 'weights'}} for n in morph_nodes]})


def mix(a, b, t): return {k: a.get(k, 0) * (1 - t) + b.get(k, 0) * t for k in set(a) | set(b)}


def hold(p): return [(0, {}), (.25, p), (1.0, p)]


clips = []
for k, p in real.items():
    add_clip('Face ' + k, hold(p)); clips.append('Face ' + k)
for k, p in cart.items():
    add_clip('Cartoon ' + k, hold(p)); clips.append('Cartoon ' + k)
bl = LR('eyeBlink', 1)
moving = {
    'Face Blink': [(0, {}), (.06, bl), (.1, bl), (.2, {})],
    'Face Chew': [(t * .2, {'jawOpen': .3 if i % 2 else .06, 'cheekPuff': .25 if i % 2 == 0 else .1}) for i, t in enumerate(range(9))],
    'Face Eat': [(0, {}), (.3, {'jawOpen': .75}), (.45, {'jawOpen': .1})] + [(.45 + .2 * i, {'jawOpen': .3 if i % 2 else .08, 'cheekPuff': .2}) for i in range(1, 8)],
    'Face Swallow': [(0, {}), (.25, W({'throatSwallow': 1, 'jawOpen': .02}, LR('eyeSquint', .3))), (.6, {})],
    'Face Drink': [(i * .2, {'jawOpen': .25 if i % 2 else .18, 'tongueOut': .8 if i % 2 else .1}) for i in range(9)],
    'Face Pant': [(i * .18, W({'jawOpen': .62 if i % 2 else .48, 'tongueOut': .85 if i % 2 else .75}, LR('mouthSmile', .3))) for i in range(9)],
    'Face Yawn': [(0, {}), (.8, mix({}, real['Yawning'], .6)), (1.4, real['Yawning']), (2.0, real['Yawning']), (2.6, W(LR('eyeDroop', .4))), (3.0, {})],
    'Face Sleep': [(0, real['Sleeping']), (1.5, W(real['Sleeping'], {'jawOpen': .05, 'nostrilFlare': .5})), (3.0, real['Sleeping'])],
    'Face Growl': [(0, {})] + [(.15 + i * .06, W(real['Growl'], {'jawOpen': .16 if i % 2 else .08})) for i in range(20)] + [(1.6, {})],
    'Face Roar': [(0, {}), (.25, W(real['Snarl'])), (.6, real['Roar']), (1.4, real['Roar']), (1.8, {})],
    'Face Look around': [(0, {}), (.6, {'eyesLookLeft': 1}), (1.4, {'eyesLookLeft': 1}), (1.6, W(bl, {'eyesLookLeft': .5})), (1.8, {}),
                         (2.4, {'eyesLookRight': 1}), (3.2, {'eyesLookRight': 1}), (3.8, {'eyesLookUp': .8}), (4.4, {})],
    'Face Idle': [(0, {}), (1.6, {}), (1.66, bl), (1.75, {}), (2.6, LR('earsForward', .4)), (3.2, {}), (3.9, {'nostrilFlare': .6}), (4.4, {})],
}
seq = ['sil', 'kk', 'E', 'nn', 'oh', 'sil', 'TH', 'E', 'RR', 'sil', 'FF', 'RR', 'E', 'nn', 'DD', 'sil']   # "hello there friend"
moving['Face Talk'] = [(i * .11, vis[v]) for i, v in enumerate(seq)]
moving['Cartoon Talk'] = [(i * .11, vis_c[v]) for i, v in enumerate(seq)]
for k, v in moving.items():
    add_clip(k, [(t, clean(p)) for t, p in v]); clips.append(k)

scn = J['scenes'][J.get('scene', 0)]; ex = scn.setdefault('extras', {})
ex['faceRig'] = {'made': 'ModelForge expressions.py', 'profile': PROFILE, 'up': up.tolist(), 'right': left.tolist(), 'front': fwd.tolist(), 'eyes': [],
                 'targets': TARGETS, 'expressions': {'realistic': real, 'cartoon': cart}, 'visemes': {'realistic': vis, 'cartoon': vis_c},
                 'clips': clips, 'notes': ['Left and Right in target names are the animal\'s own left and right.',
                                           'Realistic = what this kind of animal can do with its face; Cartoon = exaggerated acting.',
                                           'Visemes are the 15 standard dialogue mouth shapes (sil PP FF TH DD kk CH SS nn RR aa E ih oh ou).']}
rig = ex.get('rig')
if rig is not None:
    rig.setdefault('notes', []).append('Face: %d expression shapes, eyelids, %d face clips (realistic and cartoon), 15 talking mouth shapes.' % (len(TARGETS), len(clips)))
size = gl.save(sys.argv[2])
report.update(size=size, clips=len(clips), lid_triangles=0 if not lids else len(lids['F']))
if A.get('report'): json.dump(report, open(A['report'], 'w'), indent=1)
print(json.dumps({k: v for k, v in report.items() if k != 'moved'}), file=sys.stderr)
zero = [k for k, v in report['moved'].items() if v == 0]
if zero: print('WARNING targets that move nothing:', zero, file=sys.stderr)
