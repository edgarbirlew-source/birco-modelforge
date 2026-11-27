# Sky Hopper for Cross Country Chaos (car-game slot 43_sky_hopper), built the hot rod / monster truck / ATV way: analytic
# surfaces, real separate parts, baked AO, no textures, no photo pixels, no badges. Original design: a low sports coupe that
# lifts off on four ducted fans carried on swept outriggers over the wheels. Crisp shoulder crease and rocker line, squared
# arches, flat hood with a sharp edge, fastback glass canopy with a painted roof spine, black intake mesh, slim lamp-kit
# headlamps, full-width tail light bar, diffuser. Fan rotors are their own nodes (rotor_fan_fl/fr/rl/rr: the game spins
# rotor_* about the up axis). Same footprint and wheel centres as the game car: 4.6 m long, 2.5 m wide over the fans.
#
# Blender axes: +Y nose, +Z up, X right; exported Y-up (nose -Z, the game frame).
# usage: python3 skyhopper_g1.py out.glb [--q=1.0] [--noao] [--paint=r,g,b]
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sedan')); sys.path.insert(0, os.path.join(HERE, '..', 'kit'))
import bpy, bmesh
import numpy as np
import mfgeom as G
from mfgeom import P, loft, lathe, merge, obj, mat, patch
import lampkit as LK
import vkit as K

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = [a for a in ARGS if a.endswith('.glb')][0]
AO = '--noao' not in ARGS
_qa = [a for a in ARGS if a.startswith('--q=')]; Q = float(_qa[0][4:]) if _qa else 1.0
_ca = [a for a in ARGS if a.startswith('--paint=')]
PAINT = (58, 134, 255)           # the game's Sky Hopper accent blue (vehicles.js paint.second 0x3a86ff)
if _ca: PAINT = tuple(int(c) for c in _ca[0][8:].split(','))
n_ = lambda k, lo=4: max(lo, int(round(k * Q)))

G.reset(); SC = G.SC
mat('paint_body', PAINT, 0.45, 0.2)
mat('mech_carbon', (30, 30, 33), 0.3, 0.3)                  # splitter, diffuser, sills, outrigger fairings
mat('mech_duct_liner', (58, 60, 64), 0.6, 0.4)
mat('mech_fan_blade', (40, 40, 43), 0.2, 0.45)
mat('mech_gunmetal', (74, 76, 80), 0.8, 0.42)
mat('mech_guard_wire', (200, 203, 208), 1.0, 0.25)
mat('mech_vent_black', (32, 32, 34), 0.0, 0.7)
mat('glass', (30, 38, 46), 0.4, 0.03)
_gb = G.MATS['glass'].node_tree.nodes['Principled BSDF']; _gb.inputs['Alpha'].default_value = 0.88
try: G.MATS['glass'].surface_render_method = 'BLENDED'
except Exception: pass
mat('rubber_tyre', (40, 40, 41), 0.0, 0.9)
mat('rim_black', (40, 40, 44), 0.6, 0.3)
mat('polished_alu', (215, 218, 222), 1.0, 0.18)
mat('chrome', (235, 237, 240), 1.0, 0.08)
mat('caliper_yellow', (240, 190, 20), 0.2, 0.3)
mat('light_tail', (190, 14, 18), 0.0, 0.2, emit=(150, 8, 10))
mat('lamp_fan_glow', (90, 200, 255), 0.0, 0.3, emit=(60, 170, 255), estr=1.6)
LK.materials(master=False)

PARTS = {}
def put(name, VF, m, parent='body', sharp=None):
    if name in PARTS: PARTS[name][0].append(VF)
    else: PARTS[name] = ([VF], m, parent, sharp)

# ------------------------------------------------------------------ spec
YN, YS = 2.30, -2.30
WX, WY, WZ, TR, TW, RIM = 0.85, 1.45, 0.36, 0.36, 0.30, 0.245
RA = 0.44
HW = P([(-2.30, 0.78), (-2.1, 0.90), (-1.6, 0.955), (0.0, 0.93), (1.4, 0.955), (1.95, 0.88), (2.2, 0.72), (2.30, 0.58)])
SHO = P([(-2.3, 0.70), (-1.4, 0.72), (0.0, 0.66), (1.4, 0.70), (2.3, 0.60)])          # shoulder crease
DECK = P([(-2.3, 0.80), (-1.6, 0.86), (-0.9, 0.83), (0.8, 0.80), (1.6, 0.78), (2.15, 0.70), (2.3, 0.62)])
ZB = 0.17
CROWN = 0.025


def arch_z(y):
    z = -1.0
    for yc in (WY, -WY):
        d = abs(y - yc) / RA
        if d < 1: z = max(z, WZ + RA * (1 - d ** 3.0) ** (1 / 3.0))
    return z


def deck_z(x, y):
    hw = float(HW(y)); xe = hw - 0.07; ze = float(DECK(y)); ax = abs(x)
    return float(np.interp(ax, [0, xe * 0.6, xe - 0.02, xe], [ze + CROWN, ze + CROWN * 0.7, ze + 0.003, ze - 0.008]))


def body_ring(y):
    hw = float(HW(y)); zs = float(SHO(y)); ze = float(DECK(y)); xe = hw - 0.07; za = arch_z(y)
    zb = ZB + 0.10 * max(0.0, (y - 1.9) / 0.4) + 0.12 * max(0.0, (-2.0 - y) / 0.3)
    lo = lambda z: max(z, za)
    right = [(0.0, zb), (hw - 0.12, zb), (hw - 0.05, lo(zb + 0.03)), (hw - 0.05, lo(zb + 0.10)), (hw - 0.04, lo(zb + 0.115)),    # sill step (crisp rocker line)
             (hw - 0.006, lo(zs - 0.12)), (hw, lo(zs - 0.01)), (hw, max(zs, za + 0.005)), (hw - 0.01, max(zs + 0.012, za + 0.01)),    # flared side to the shoulder crease
             (xe + 0.004, ze - 0.012), (xe, ze), (xe * 0.6, ze + CROWN * 0.7), (xe * 0.28, ze + CROWN * 0.95)]
    zz = np.maximum.accumulate([p[1] for p in right[:9]])
    right = [(p[0], float(z)) for p, z in zip(right[:9], zz)] + right[9:]
    loop = right + [(0.0, ze + CROWN)] + [(-x, z) for x, z in right[::-1][:-1]]
    return np.array([(x, y, z) for x, z in loop])


def body():
    ys = list(np.linspace(YS, YN, n_(64, 32)))
    for yc in (WY, -WY): ys += list(yc + np.linspace(-RA - 0.01, RA + 0.01, n_(30, 16))) + [yc - RA - 0.004, yc + RA + 0.004]
    ys += [YS + 0.01, YS + 0.03, YN - 0.01, YN - 0.03]
    rings = [body_ring(y) for y in np.unique(np.round(ys, 4))]
    return K.section_loft(rings)


def liners():
    out = []
    for yc in (WY, -WY):
        a = np.linspace(0, math.pi, n_(20, 12)); rings = []
        for x in np.linspace(-0.92, 0.92, 9):
            rings.append([(x, yc + RA * 0.995 * math.copysign(abs(math.cos(t)) ** (2 / 3.0), math.cos(t)), WZ + RA * 0.995 * abs(math.sin(t)) ** (2 / 3.0) - 0.004) for t in a])
        V, F = loft(rings, closed_c=False); out += [(V, F), (V, [tuple(reversed(f)) for f in F])]
    return merge(*out)


# ------------------------------------------------------------------ canopy (fastback glass) with a painted roof spine
CY0, CY1 = -1.55, 0.62
CHt = P([(CY0, 0.03), (-1.2, 0.20), (-0.6, 0.40), (-0.15, 0.48), (0.15, 0.47), (0.40, 0.34), (CY1, 0.03)])
CWt = P([(CY0, 0.50), (-1.0, 0.70), (-0.2, 0.74), (0.3, 0.72), (CY1, 0.62)])


def canopy_section(y, grow=0.0):
    wb = float(CWt(y)) + grow; h = float(CHt(y)) + grow; wt = wb * 0.70; r = min(0.05, h * 0.3, wt * 0.3)
    zb0 = deck_z(wb, y) + 0.003; zc = zb0 + h - r; pts = []
    for t in np.linspace(0, 1, 4, endpoint=False): pts.append((wb + (wt - wb) * t, zb0 + (h - r) * t))
    for a in np.linspace(0, math.pi / 2, 4, endpoint=False): pts.append((wt - r + r * math.cos(a), zc + r * math.sin(a)))
    for x in np.linspace(wt - r, -(wt - r), 6, endpoint=False): pts.append((x, zc + r))
    for a in np.linspace(math.pi / 2, math.pi, 4, endpoint=False): pts.append((-(wt - r) + r * math.cos(a), zc + r * math.sin(a)))
    for t in np.linspace(1, 0, 4, endpoint=False): pts.append((-(wb + (wt - wb) * t), zb0 + (h - r) * t))
    for x in np.linspace(-wb, wb, 5, endpoint=False): pts.append((x, deck_z(x, y) + 0.003))
    return np.array([(x, y, z) for x, z in pts])


def canopy():
    return loft([canopy_section(y) for y in np.linspace(CY0, CY1, n_(24, 12))], cap0=True, cap1=True)


def roof_spine():
    """painted roof panel laid on the canopy top, from the windscreen header to the tail"""
    ys = np.linspace(-1.05, 0.30, n_(14, 8)); us = np.linspace(-1, 1, 5)
    Gd = []
    for y in ys:
        w = float(CWt(y)) * 0.70 - 0.08; z = deck_z(0, y) + float(CHt(y)) + 0.006
        Gd.append([(u * w, y, z - 0.012 * u * u) for u in us])
    Gd = np.array(Gd); nr = np.zeros_like(Gd); nr[..., 2] = 1
    return patch(Gd, 0.006, nr)


def cabin():
    """dark cabin floor under the glass + two bucket seats + dash, so the canopy reads as a cockpit, not an empty deck"""
    ys = np.linspace(CY0 + 0.05, CY1 - 0.05, n_(12, 8)); us = np.linspace(-1, 1, 7); Gd = []
    for y in ys:
        w = float(CWt(y)) - 0.03
        Gd.append([(u * w, y, deck_z(u * w, y) + 0.008) for u in us])
    Gd = np.array(Gd); nr = np.zeros_like(Gd); nr[..., 2] = 1
    parts = [patch(Gd, 0.004, nr)]
    for sx in (-1, 1):
        x = sx * 0.33; zs = deck_z(x, -0.35) + 0.01
        parts.append(K.lbox((x, -0.30, zs + 0.06), (0.40, 0.42, 0.10), 0.03))
        parts.append(K.lbox((x, -0.50, zs + 0.21), (0.38, 0.09, 0.28), 0.03))
    parts.append(K.lbox((0, 0.36, deck_z(0, 0.36) + 0.07), (1.10, 0.18, 0.10), 0.02))
    return merge(*parts)


# ------------------------------------------------------------------ fans on outriggers
FANS = {'fl': (1.04, 1.62), 'fr': (1.04, 1.62), 'rl': (1.04, -1.62), 'rr': (1.04, -1.62)}
FZ, RI, RO, DL = 1.06, 0.255, 0.30, 0.09


def outriggers():
    """twin swept carbon pylons from the fender top up to each duct floor + a foot plate on the fender"""
    arms = []
    for k, (x, y) in FANS.items():
        sx = -1 if k.endswith('l') else 1
        for dy in (-0.13, 0.13):
            yy = y + dy; xe = float(HW(yy)) - 0.16; zf = deck_z(xe, yy) - 0.01
            a = (sx * xe, yy, zf); b = (sx * (x - 0.10), yy, FZ - DL + 0.012)
            arms.append(K.plank(a, b, 0.07, 0.05, up=(0, 1, 0)))
        xe = float(HW(y)) - 0.16
        arms.append(K.lbox((sx * xe, y, deck_z(xe, y) + 0.004), (0.12, 0.40, 0.016), 0.004))
    return merge(*arms)


# ------------------------------------------------------------------ front, rear, lamps
def intakes():
    m = []
    zf = 0.30
    for x0 in (-0.60, 0.0, 0.60):
        w = 0.42 if x0 == 0 else 0.30
        m.append(K.lbox((x0, YN - 0.03, zf + 0.06), (w, 0.04, 0.12), 0.01))
    splitter = K.lbox((0, YN + 0.02, ZB + 0.06), (1.20, 0.18, 0.025), 0.006)
    diffuser = [K.lbox((0, YS - 0.02, ZB + 0.08), (1.30, 0.16, 0.03), 0.006)]
    for x in np.linspace(-0.5, 0.5, 5): diffuser.append(K.lbox((x, YS + 0.02, ZB + 0.04), (0.012, 0.26, 0.12), 0.003))
    sills = [K.lbox((sx * 0.90, 0, ZB + 0.05), (0.07, 1.90, 0.07), 0.01) for sx in (-1, 1)]
    return merge(*m), merge(splitter, *diffuser, *sills)


KIT = {'lamp_head_bezel': 'chrome_bright', 'lamp_head_bucket': 'lamp_bucket_black', 'lamp_head_reflector': 'lamp_reflector',
       'lamp_head_bulb': 'lamp_bulb', 'lamp_head': 'lamp_head_lens'}


def headlamps():
    out = {}
    for sx in (-1, 1):
        y = YN + 0.004; x = sx * 0.34; z = 0.53
        n = np.array([sx * 0.12, 0.99, 0.05]); n /= np.linalg.norm(n)
        Pl = LK.rect_headlamp(0.28, 0.065, r=0.012, cells=2 if Q >= 0.8 else 1, bezel=0.008, stand=0.012, q=min(Q, 0.7))
        for k, vfs in Pl.items():
            for VF in vfs: LK.add_to(out, k, LK.place(VF, (x, y, z), n))
    return out


def tail_bar():
    ys = YS + 0.015; z = float(DECK(YS)) - 0.07; hw = float(HW(YS)) - 0.06
    return K.tube([(-hw, ys, z), (hw, ys, z)], 0.022, n_(8, 6), step=0.12)


def mirrors():
    out = []
    for sx in (-1, 1):
        y = 0.45; x = sx * (float(CWt(y)) + 0.02); z = deck_z(x, y) + 0.12
        out.append(K.cbox((x + sx * 0.12, y, z), (0.16, 0.08, 0.08), 0.02))
        out.append(K.tube([(x, y, z - 0.10), (x + sx * 0.06, y, z - 0.01)], 0.012, 6))
    return merge(*out)


# ------------------------------------------------------------------ assemble
root = bpy.data.objects.new('skyhopper', None); G.COLL.objects.link(root)
NODES = {'root': root}
for k in ('body', 'chassis'):
    e = bpy.data.objects.new(k, None); G.COLL.objects.link(e); e.parent = root; NODES[k] = e
put('body_shell', body(), 'paint_body', sharp=28)
put('arch_liners', liners(), 'mech_vent_black', 'chassis')
put('canopy_glass', canopy(), 'glass', sharp=30); put('roof_spine', roof_spine(), 'paint_body', sharp=40)
put('cabin_interior', cabin(), 'mech_vent_black', sharp=40)
put('outriggers', outriggers(), 'mech_carbon', 'chassis', sharp=40)
im_, cb_ = intakes(); put('intake_mesh', im_, 'mech_vent_black', sharp=40); put('aero_carbon', cb_, 'mech_carbon', sharp=40)
for k, vfs in headlamps().items():
    for VF in vfs: put(k, VF, KIT[k])
put('lamp_tail', tail_bar(), 'light_tail'); put('mirrors', mirrors(), 'paint_body', sharp=40)

fan = K.ducted_fan(RI, RO, DL, Q, blades=7, guard=True)
for k, (x, y) in FANS.items():
    sx = -1 if k.endswith('l') else 1; c = np.array([sx * x, y, FZ])
    put('duct_' + k, (fan['duct'][0] + c, fan['duct'][1]), 'paint_body', sharp=35)
    put('duct_liner_' + k, (fan['liner'][0] + c, fan['liner'][1]), 'mech_duct_liner', sharp=35)
    put('fan_motor_' + k, (fan['struts'][0] + c, fan['struts'][1]), 'mech_gunmetal', 'chassis', sharp=40)
    put('fan_guard_' + k, (fan['guard'][0] + c, fan['guard'][1]), 'mech_guard_wire', 'chassis')
    a = np.linspace(0, 2 * math.pi, n_(40, 24), endpoint=False)
    glow = K.loop_tube(np.c_[c[0] + (RO - 0.004) * np.cos(a), c[1] + (RO - 0.004) * np.sin(a), np.full(len(a), FZ - DL + 0.02)], 0.008, 5)
    put('lamp_fan_rings', glow, 'lamp_fan_glow')

for name, (vfs, m, par, sharp) in PARTS.items():
    V, F = merge(*vfs)
    o = obj(name, V, F, [m], parent=NODES[par], sharp=sharp)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()

for k, (x, y) in FANS.items():
    sx = -1 if k.endswith('l') else 1
    V, F = fan['blades']; V = V * ([sx, 1, 1]); F = F if sx > 0 else [tuple(reversed(f)) for f in F]
    o = obj('rotor_fan_' + k, V, F, ['mech_fan_blade'], parent=root, sharp=40); o.location = (sx * x, y, FZ)
for nm, yy, side in (('wheel_front_l', WY, -1), ('wheel_front_r', WY, 1), ('wheel_rear_l', -WY, -1), ('wheel_rear_r', -WY, 1)):
    V, F, mi = K.wheel(TR, TW, RIM, side, Q, tread='road', spokes=5, dish=0.25)
    o = obj(nm, V, F, ['rubber_tyre', 'rim_black', 'polished_alu', 'caliper_yellow'], mi=mi, parent=root, sharp=40)
    o.location = (side * WX, yy, WZ)

for nm, loc, about in (('mount_gun_front', (0.0, 1.35, deck_z(0, 1.35) + 0.005), 'hood centre: gun accessory'),
                       ('mount_missiles_rear', (0.0, -1.85, deck_z(0, -1.85) + 0.005), 'rear deck behind the canopy: missile accessory'),
                       ('rider_seat', (-0.36, -0.30, 0.45), 'driver hip point under the canopy')):
    e = bpy.data.objects.new(nm, None); G.COLL.objects.link(e); e.parent = root; e.location = loc
    e.empty_display_type = 'ARROWS'; e.empty_display_size = 0.1; e['about'] = about

for o in [o for o in SC.objects if o.type == 'MESH']: G.clean_mesh(o)
if AO:
    G.bake_ao(fixed={'lamp_': 1.0, 'canopy_glass': 0.98, 'roof_spine': 0.96, 'fan_guard': 0.95, 'rotor_fan': 0.8}, samples=32)
SC['birco'] = json.dumps({'vehicle': 'skyhopper', 'blueprint': 'skyhopper_g1', 'base': 'flying sports car',
                          'method': 'analytic body sections + separate parts + baked AO; no textures, no badges'})
tri = {k: int(v) for k, v in G.TRIS.items()}
print('REPORT', json.dumps({'tris_total': int(sum(tri.values())), 'tris': dict(sorted(tri.items(), key=lambda kv: -kv[1]))}))
for o in SC.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_normals=True, export_extras=True,
                          export_materials='EXPORT', export_vertex_color='ACTIVE', export_all_vertex_colors=False)
