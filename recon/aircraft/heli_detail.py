# Gunship Helicopter finish + detail pass, v3 (2026-11-27).
# Edgar: "Make sure it has the same clean details as the other aircrafts", then on v2: "Helicopter needs to be better than that. It needs
# to show the door seams and trim pieces and everything to make it look more realistic".
# The other aircraft got their pass from the game's own builder (car-game assets/vehicles/aircraft/param/build_air.py, blueprint flag
# "detail": 1), which has no helicopter step. This wrapper runs that builder unchanged and adds detail_heli() as the 'heli' entry of its
# DETAILS table, so the car-game file is not edited (port it into build_air.py through a car-game PR when Edgar approves a ship).
#
#   python3 recon/aircraft/heli_detail.py <car-game>/assets/vehicles/aircraft/param/build_air.py recon/aircraft/bp_heli.json out/heli.glb [--lite]
#
# --lite builds the lighter game copy: same parts and seams, no rivet heads, fewer segments on round parts.
# Same airframe, size and colours as the game's heli.glb; with "detail": 1 the builder also gives it the clear coat, the
# see-through canopies and the smoother fuselage and canopy sections the other aircraft have.
import sys

HELI = r'''
LITE = bool(globals().get('HELI_LITE'))
SEAM = mat('seam_black', (0.006, 0.006, 0.007), 0.0, 0.8)
RIVET = mat('paint_rivet', (0.06, 0.07, 0.05), 0.4, 0.4)
MFD = mat('lamp_mfd', (0.05, 0.25, 0.12), 0.0, 0.3, emit=(0.06, 0.35, 0.16))
DARK = mat('cockpit_dark', (0.02, 0.021, 0.022), 0.0, 0.8)
def rivet(bm, p, n, r=0.0085, mi=0):
    """low dome rivet head on a surface point p with normal n (7 tris)"""
    n = Vector(n).normalized(); a = Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0)); u = n.cross(a).normalized(); w = n.cross(u)
    ring = [bm.verts.new(p + (math.cos(2 * math.pi * k / 6) * u + math.sin(2 * math.pi * k / 6) * w) * r - n * 0.002) for k in range(6)]
    top = bm.verts.new(p + n * r * 0.55)
    for k in range(6): bm.faces.new((ring[k], ring[(k + 1) % 6], top)).material_index = mi
def side_pt(sg, yff, z, names):
    l, nrm = hit((sg * 4, Y(yff), z), (-sg, 0, 0), names); return l, nrm
def rrect(y0, y1, z0, z1, rc=0.06, n=4):
    """closed rounded rectangle in (yff, z)"""
    pts = []
    for cy, cz, a0 in ((y1 - rc, z0 + rc, -90), (y1 - rc, z1 - rc, 0), (y0 + rc, z1 - rc, 90), (y0 + rc, z0 + rc, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n); pts.append((cy + rc * math.cos(a), cz + rc * math.sin(a)))
    return pts + [pts[0]]
def door(sg, y0, y1, z0, z1, names=('body',), hinges='front', handle=True, rivets=True, rc=0.06, w=0.016, hb=None):
    """panel or door outline on a flank: shut line, hinges, flush handle, rivet row inside the edge"""
    loop = rrect(y0, y1, z0, z1, rc)
    seam(hb['seam'], names, [(sg * 4, Y(a), b) for a, b in loop], (-sg, 0, 0), w=w, off=0.0035)
    if hinges:
        hy = y0 - 0.012 if hinges == 'front' else y1 + 0.012
        for hz in (lerp(z0, z1, 0.2), lerp(z0, z1, 0.8)):
            l, nrm = side_pt(sg, hy, hz, names)
            if l is not None: add_cyl(hb['hw'], l + nrm * 0.006 - Vector((0, 0, 0.05)), l + nrm * 0.006 + Vector((0, 0, 0.05)), 0.011, 8, 0)
    if handle:
        hy = y1 - 0.12 if hinges == 'front' else y0 + 0.12
        l, nrm = side_pt(sg, hy, lerp(z0, z1, 0.5), names)
        if l is not None:
            c = l + nrm * 0.002; add_box(hb['hw'], *sorted((c.x - sg * 0.004, c.x + sg * 0.008)), c.y - 0.05, c.y + 0.05, c.z - 0.018, c.z + 0.018, 1)
    if rivets and not LITE:
        per = rrect(y0 + 0.03, y1 - 0.03, z0 + 0.03, z1 - 0.03, max(rc - 0.03, 0.02), 3)
        acc = 0.0
        for i in range(len(per) - 1):
            (a0, b0), (a1, b1) = per[i], per[i + 1]; L_ = math.hypot(a1 - a0, b1 - b0); t = 0.0
            while t < L_:
                if acc <= 0:
                    l, nrm = side_pt(sg, a0 + (a1 - a0) * t / L_, b0 + (b1 - b0) * t / L_, names)
                    if l is not None: rivet(hb['rv'], l, nrm)
                    acc = 0.085
                step = min(acc, L_ - t); t += step; acc -= step
                if step <= 0: break
def ring_rivets(bm, yff, names=('body',), sp=0.075):
    """rivet row round the fuselage just behind a panel band"""
    if LITE: return
    R = fsec(yff); full = R + [(-x, z) for x, z in R[-2:0:-1]]
    pts = [Vector((x, Y(yff), z)) for x, z in full]; per = sum((pts[i] - pts[i - 1]).length for i in range(1, len(pts)))
    nn = int(per / sp); cz = sum(p.z for p in pts) / len(pts)
    for k in range(nn):
        a = 2 * math.pi * k / nn; d = Vector((math.cos(a), 0, math.sin(a)))
        l, nrm = hit(Vector((0, Y(yff), cz)) + d * 3, -d, names)
        if l is not None and abs(l.y - Y(yff)) < 0.05: rivet(bm, l, nrm)

def detail_heli():
    K = BP['kit_cfg']; SEG = 10 if LITE else 16
    hb = {'seam': bmesh.new(), 'hw': bmesh.new(), 'rv': bmesh.new()}
    # ---- cockpits: tub, seat, instrument panel with screens, glare shield, stick, side consoles (gunner front, pilot behind) ----
    bm = bmesh.new(); sm = bmesh.new()
    def csec(secs, yf):   # canopy section (half width, bottom z, top z) at yff
        for i in range(len(secs) - 1):
            if secs[i][0] <= yf <= secs[i + 1][0]:
                t = (yf - secs[i][0]) / (secs[i + 1][0] - secs[i][0]); return [lerp(secs[i][k], secs[i + 1][k], t) for k in (1, 2, 3)]
        s_ = secs[0] if yf < secs[0][0] else secs[-1]; return [s_[1], s_[2], s_[3]]
    for secs in K['canopies']:
        y0, y1 = secs[0][0], secs[-1][0]
        sy = lerp(y0, y1, 0.6); hw, zb, zt_ = csec(secs, sy); zs = max(seat_z(0.0, sy, zb) or zb, zb - 0.15)
        H = max(min(0.62, (zt_ - zs) * 0.72), 0.25)
        add_box(bm, -hw * 0.38, hw * 0.38, Y(sy + 0.22), Y(sy - 0.2), zs, zs + 0.1, 0)                                    # cushion
        bk = [bm.verts.new(v) for v in ((-hw * 0.4, Y(sy + 0.24), zs + 0.05), (hw * 0.4, Y(sy + 0.24), zs + 0.05), (hw * 0.34, Y(sy + 0.24 + H * 0.2), zs + H), (-hw * 0.34, Y(sy + 0.24 + H * 0.2), zs + H))]
        bk2 = [bm.verts.new(v.co + Vector((0, -0.07, 0))) for v in bk]; bm.faces.new(bk); bm.faces.new(bk2[::-1])
        for k in range(4): k2 = (k + 1) % 4; bm.faces.new((bk[k], bk2[k], bk2[k2], bk[k2]))
        add_box(bm, -hw * 0.2, hw * 0.2, Y(sy + 0.3 + H * 0.2), Y(sy + 0.24 + H * 0.2), zs + H - 0.14, zs + H - 0.01, 0)   # headrest
        for sx in (-1, 1):
            add_box(bm, *sorted((sx * hw * 0.5, sx * hw * 0.78)), Y(sy + 0.2), Y(sy - 0.45), zs - 0.02, zs + 0.1, 1)      # side console
        py = lerp(y0, y1, 0.3); phw, pzb, pzt = csec(secs, py); zp = max(seat_z(0.0, py, pzb) or pzb, pzb - 0.15)
        top = min(zp + 0.2, lerp(zp, pzt, 0.4))
        add_box(bm, -phw * 0.5, phw * 0.5, Y(py + 0.08), Y(py - 0.04), zp - 0.02, top, 1)                                # panel
        add_box(bm, -phw * 0.55, phw * 0.55, Y(py + 0.04), Y(py - 0.1), top, top + 0.02, 1)                              # glare shield
        for sx in (-0.5, 0.5):
            q = [Vector((sx * phw - 0.07, Y(py + 0.083), zp + 0.02)), Vector((sx * phw + 0.07, Y(py + 0.083), zp + 0.02)), Vector((sx * phw + 0.07, Y(py + 0.083), top - 0.02)), Vector((sx * phw - 0.07, Y(py + 0.083), top - 0.02))]
            f = sm.faces.new([sm.verts.new(v) for v in q]); f.normal_update()
            if f.normal.y > 0: f.normal_flip()
        add_tube(bm, [(0, Y(sy - 0.32), zs + 0.02), (0, Y(sy - 0.36), zs + 0.28)], 0.012, 6, 1); add_box(bm, -0.02, 0.02, Y(sy - 0.34), Y(sy - 0.39), zs + 0.26, zs + 0.33, 1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); o = new_obj('cockpit_interior', bm, [SEAT, DARK]); finish(o, bevel=0.01, segs=1, angle=40)
    o = new_obj('cockpit_screens', sm, [MFD]); finish(o)
    # ---- canopy framing: centre spine, door frames with hinges and handles, sill rails (tubes over the glass) ----
    bm = bmesh.new()
    for ci, secs in enumerate(K['canopies']):
        top = [(0.0, Y(s[0]), s[3] + 0.012) for s in secs]; add_tube(bm, top, 0.02, 6, 0)
        for sg in (1, -1):
            sill = [(sg * s[1] * 1.012, Y(s[0]), s[2] + 0.03) for s in secs]; add_tube(bm, sill, 0.024, 6, 0)
            hy = lerp(secs[1][0], secs[-1][0], 0.5); hz = max(s[3] for s in secs)
            for dy in (-0.35, 0.35): add_cyl(bm, (sg * 0.05, Y(hy + dy) - 0.04, hz + 0.01), (sg * 0.05, Y(hy + dy) + 0.04, hz + 0.01), 0.015, 8, 0)  # hinges
    o = new_obj('canopy_framing', bm, [TRIM, STEEL]); finish(o)
    # ---- fuselage doors, bays and access panels, both flanks, with hinges, handles and rivet rows ----
    for sg in (1, -1):
        door(sg, 0.55, 1.45, 0.98, 1.24, hinges='rear', hb=hb)            # nose avionics bay
        door(sg, 1.6, 2.55, 0.8, 1.2, hinges='front', hb=hb)              # ammunition bay
        door(sg, 2.75, 3.95, 0.78, 1.22, hinges='front', hb=hb)           # forward equipment bay
        door(sg, 4.15, 5.5, 0.8, 1.25, hinges='rear', hb=hb)              # aft avionics bay
        door(sg, 5.7, 6.9, 0.95, 1.38, hinges=None, handle=False, hb=hb)  # tail cone fairing panel
        door(sg, 4.35, 6.3, 1.5, 2.05, hinges=None, handle=False, rc=0.04, hb=hb)   # engine deck side panel
        door(sg, 2.5, 3.0, 1.38, 1.62, hinges=None, handle=True, rc=0.03, hb=hb)    # boarding step box lid
        door(sg, 7.3, 8.3, 1.7, 2.05, ('boom',), hinges=None, handle=False, rc=0.03, w=0.013, hb=hb)   # boom access
        door(sg, 9.3, 10.2, 1.78, 2.03, ('boom',), hinges=None, handle=False, rc=0.03, w=0.013, hb=hb)
        door(sg, 4.85, 6.2, 2.22, 2.5, ('nacelle_R' if sg > 0 else 'nacelle_L',), hinges=None, handle=True, rc=0.04, w=0.013, hb=hb)  # engine cowl door
    for yb in K['panels']: ring_rivets(hb['rv'], yb + 0.035)
    o = new_obj('door_seams', hb['seam'], [SEAM]); finish(o)
    o = new_obj('hinges_handles', hb['hw'], [STEEL, SEAM]); finish(o)
    if not LITE: o = new_obj('rivets', hb['rv'], [RIVET]); finish(o, sharp=80)
    else: hb['rv'].free()
    # control seams: elevator hinge on the tailplane, rudder outline on the fin
    bm = bmesh.new()
    wing_seams(bm, K['stab'], K['stab_z'], ('tail_surfaces',), spans=((0.08, 0.95),), hinge=0.32, lef=False)
    fin_seams(bm, K['fin'], 0.0, K['fin_z'], 0.0, ('tail_surfaces',), hinge=0.32)
    o = new_obj('control_seams', bm, [SEAM]); finish(o)
    # ---- engines: intake lip ring and screens, exhaust liner and turbine face, cooling louvres on top, exhaust deflector hoods ----
    ny0, ny1, nx, nz, nw = K['nacelle']; bm = bmesh.new()
    for sg in (1, -1):
        c = Vector((sg * nx, Y(ny0 + 0.06), nz))
        add_torus(bm, (c.x, c.y + 0.03, c.z), nw * 0.5, 0.025, axis='y', seg=24 if not LITE else 16, rs=6, mi=1)
        add_cyl(bm, c, c + Vector((0, -0.01, 0)), nw * 0.46, 20, 0)
        for k in range(-3, 4):
            dz = k * nw * 0.12; hw_ = (max((nw * 0.46) ** 2 - dz ** 2, 0)) ** 0.5
            add_box(bm, c.x - hw_, c.x + hw_, c.y + 0.004, c.y + 0.016, c.z + dz - 0.008, c.z + dz + 0.008, 1)
        e0 = Vector((sg * nx, Y(ny1 + 0.33), nz)); e1 = Vector((sg * nx, Y(ny1 + 0.05), nz))
        add_cyl(bm, e0, e1, nw * 0.47, 20, 2, cap=False, r1=nw * 0.44)
        add_cyl(bm, e1 + Vector((0, 0.02, 0)), e1, nw * 0.2, 16, 1, r1=0.02)
        for k in range(14):
            a = 2 * math.pi * k / 14; d = Vector((math.cos(a), 0, math.sin(a))); w = Vector((-math.sin(a), 0, math.cos(a)))
            q = [e1 + d * nw * 0.18 - w * 0.02, e1 + d * nw * 0.42 - w * 0.03, e1 + d * nw * 0.42 + w * 0.03, e1 + d * nw * 0.18 + w * 0.02]
            bm.faces.new([bm.verts.new(p + Vector((0, 0.01, 0))) for p in q]).material_index = 1
        for k in range(7):   # louvres on the nacelle top
            yy = lerp(5.3, 6.1, k / 6); zt = (seat_z(sg * nx, yy, nz + nw, ('nacelle_R' if sg > 0 else 'nacelle_L',)) or nz + nw)
            add_box(bm, sg * nx - 0.14, sg * nx + 0.14, Y(yy + 0.025), Y(yy - 0.025), zt - 0.01, zt + 0.025, 3)
        for i in range(8):   # exhaust deflector: a curved hood over the top of the exhaust, turning the gases up
            a0, a1 = math.pi * (0.1 + 0.8 * i / 8), math.pi * (0.1 + 0.8 * (i + 1) / 8)
            vs = []
            for a in (a0, a1):
                for yy in (ny1 + 0.05, ny1 + 0.55):
                    vs.append(Vector((sg * nx + math.cos(a) * nw * 0.6, Y(yy), nz + math.sin(a) * nw * 0.6 + (yy - ny1) * 0.25)))
            f = bm.faces.new((bm.verts.new(vs[0]), bm.verts.new(vs[1]), bm.verts.new(vs[3]), bm.verts.new(vs[2]))); f.material_index = 4
    o = new_obj('engine_details', bm, [SEAM, STEEL, LINER, SATIN, PAINT]); finish(o)
    # ---- mast fairing, rotor head (grips, dampers, pitch links, swashplate, scissors), white blade tips ----
    my, mz = K['mast_y'], K['mast_z']; zt = tab('top', my, F)
    pod('mast_fairing', [(my - 0.55, 0.12, zt - 0.1, zt + 0.05, 2.6), (my - 0.3, 0.3, zt - 0.1, zt + 0.25, 2.6), (my + 0.35, 0.32, zt - 0.1, zt + 0.3, 2.6), (my + 0.75, 0.14, zt - 0.1, zt + 0.08, 2.6)], [PAINT], sharp=35, nseg=10 if LITE else 14)
    R = PARTS['rotor_main']; rb = bmesh.new(); rb.from_mesh(R.data); hub = Vector((0, Y(my), mz + 0.05))
    add_cyl(rb, hub - Vector((0, 0, 0.36)), hub - Vector((0, 0, 0.3)), 0.3, 20, 0)                      # swashplate
    add_cyl(rb, hub - Vector((0, 0, 0.42)), hub - Vector((0, 0, 0.36)), 0.24, 20, 0)
    add_cyl(rb, hub + Vector((0, 0, 0.12)), hub + Vector((0, 0, 0.2)), 0.16, 16, 0, r1=0.07)             # hub cap
    for k in range(4):
        a = math.pi / 2 * k + 0.3; d = Vector((math.cos(a), math.sin(a), 0)); w = Vector((-math.sin(a), math.cos(a), 0))
        g0, g1 = hub + d * 0.2, hub + d * 0.55
        add_cyl(rb, g0, g1, 0.07, 10, 0, r1=0.06)                                                         # blade grip
        add_tube(rb, [hub + d * 0.16 + w * 0.12 - Vector((0, 0, 0.04)), hub + d * 0.42 + w * 0.09], 0.022, 6, 0)   # lead-lag damper
        add_tube(rb, [hub - Vector((0, 0, 0.32)) + d * 0.27 - w * 0.08, hub + d * 0.32 - w * 0.1 - Vector((0, 0, 0.04))], 0.015, 6, 0)  # pitch link
        blade_bar(rb, hub, a, K['rotor_r'] + 0.006, 0.43, 0.06, 2, K['rotor_r'] - 0.28)                   # white tip
    R.data.materials.append(WHITE); rb.to_mesh(R.data); rb.free(); finish(R)
    T = PARTS['spin_x_tail']; tb = bmesh.new(); tb.from_mesh(T.data)
    ty, tz, tx = K['tail_rotor']; th = Vector((tx, Y(ty), tz))
    add_cyl(tb, th + Vector((0.06, 0, 0)), th + Vector((0.16, 0, 0)), 0.06, 12, 0, r1=0.02)              # hub cap
    for k in range(2):
        blade_bar(tb, th + Vector((0.05, 0, 0)), math.pi * k, K['tail_r'] + 0.004, 0.148, 0.036, 2, K['tail_r'] - 0.09, 0.06, axis='x')
        a = math.pi * k; d = Vector((0, math.cos(a), math.sin(a)))
        add_tube(tb, [th + Vector((-0.02, 0, 0)) + d * 0.05, th + Vector((0.05, 0, 0)) + d * 0.16], 0.01, 6, 0)   # pitch links
    T.data.materials.append(WHITE); tb.to_mesh(T.data); tb.free(); finish(T)
    # ---- tail: drive-shaft cover along the boom, gearbox fairing at the tail rotor, tail skid ----
    b0 = K['boom'][0]; fy = K['fin'][0][1]; secs = []
    for yy in np.linspace(b0 + 0.1, fy, 10):
        zt2 = (seat_z(0.0, yy, 2.3, ('boom',)) or 2.1); secs.append((yy, 0.075, zt2 - 0.05, zt2 + 0.07, 2.2))
    pod('driveshaft_cover', secs, [PAINT], sharp=40, nseg=8)
    pod('tail_gearbox', [(ty - 0.28, 0.06, tz - 0.12, tz + 0.08, 2.4), (ty - 0.12, 0.13, tz - 0.16, tz + 0.12, 2.4), (ty + 0.12, 0.13, tz - 0.16, tz + 0.12, 2.4), (ty + 0.25, 0.07, tz - 0.08, tz + 0.06, 2.4)], [PAINT], sharp=35, nseg=10)
    bm = bmesh.new(); zb2 = (seat_z(0.0, fy + 0.4, 1.7, ('boom', 'tail_surfaces')) or 1.85)
    add_tube(bm, [(0, Y(fy + 0.1), zb2 + 0.03), (0, Y(fy + 0.4), zb2 - 0.3), (0, Y(fy + 0.7), zb2 - 0.28)], 0.025, 8, 0)
    o = new_obj('tail_skid', bm, [STEEL]); finish(o)
    # ---- skids: wear shoes, step pads, cross-tube saddles ----
    bm = bmesh.new(); s0, s1, skx = K['skids']
    for sg in (1, -1):
        for yy in np.linspace(s0 + 0.3, s1 - 0.3, 3): add_box(bm, sg * skx - 0.035, sg * skx + 0.035, Y(yy + 0.32), Y(yy - 0.32), 0.0, 0.03, 0)
        for yy in (s0 + 0.4, s1 - 0.5):
            add_box(bm, *sorted((sg * (skx - 0.12), sg * (skx - 0.32))), Y(yy + 0.1), Y(yy - 0.06), 0.27, 0.3, 1)   # step pad
            zz = (seat_z(sg * 0.45, yy, tab('bottom', yy, F)) or tab('bottom', yy, F))
            add_box(bm, *sorted((sg * 0.36, sg * 0.56)), Y(yy + 0.09), Y(yy - 0.05), zz - 0.06, zz + 0.04, 2)      # saddle
    o = new_obj('skid_details', bm, [STEEL, TRIM, PAINT]); finish(o)
    # ---- wire-strike cutters (above the front canopy and under the chin) ----
    bm = bmesh.new(); ct = K['canopies'][0]; cz = ct[1][3]
    fin(bm, [(0, ct[0][0] + 0.35), (0.3, ct[1][0] + 0.15), (0.3, ct[1][0] + 0.3), (0, ct[1][0] + 0.55)], 0.0, cz - 0.02, 0.0, 0.022, 0, seat=('canopy_0',))
    fin(bm, [(0, 0.35), (0.22, 0.48), (0.22, 0.62), (0, 0.85)], 0.0, tab('bottom', 0.6, F) + 0.02, math.pi, 0.022, 0)
    o = new_obj('wire_cutters', bm, [STEEL]); finish(o, bevel=0.005, segs=1, angle=40)
    # ---- rocket pods: tube mouths, pylons with sway braces; chin gun shroud and muzzle; nose sensor turret ----
    sy, sx, sz = K['stub']; bm = bmesh.new()
    for sg in (1, -1):
        px = sg * (sx - 0.2); pz = sz - 0.08 - (sx - 0.7) * math.tan(0.08) - 0.2
        for k in range(7):
            a = 2 * math.pi * k / 7; o_ = Vector((math.cos(a), 0, math.sin(a))) * 0.12 if k else Vector()
            c = Vector((px, Y(sy - 0.75) + 0.006, pz)) + o_; add_cyl(bm, c, c + Vector((0, -0.01, 0)), 0.034, 10, 0)
        for k in range(3): add_torus(bm, (px, Y(sy - 0.55 + k * 0.6), pz), 0.2, 0.01, axis='y', seg=20, rs=4, mi=1)   # pod bands
        add_box(bm, px - 0.05, px + 0.05, Y(sy + 0.35), Y(sy - 0.35), pz + 0.16, pz + 0.32, 2)                          # pylon
        for dy in (-0.25, 0.25):
            for dx in (-1, 1): add_tube(bm, [(px + dx * 0.04, Y(sy + dy), pz + 0.2), (px + dx * 0.14, Y(sy + dy), pz + 0.12)], 0.012, 6, 1)  # sway braces
    gy = K['gun']; zb = tab('bottom', gy, F)
    add_cyl(bm, (0, Y(gy - 0.15), zb - 0.12), (0, Y(gy - 0.75), zb - 0.12), 0.065, 12, 1)
    for k in range(5): add_torus(bm, (0, Y(gy - 0.22 - k * 0.12), zb - 0.12), 0.066, 0.008, axis='y', seg=12, rs=4, mi=0)
    add_cyl(bm, (0, Y(gy - 1.05), zb - 0.12), (0, Y(gy - 1.12), zb - 0.12), 0.055, 12, 0)
    zt0 = tab('bottom', 0.35, F)
    add_cyl(bm, (0, Y(0.32), zt0 + 0.25), (0, Y(0.32), zt0 + 0.02), 0.1, SEG, 1)
    lens(bm, (0, Y(0.32), zt0 - 0.08), 0.17, 1, 0.95); add_cyl(bm, (0, Y(0.16), zt0 - 0.08), (0, Y(0.15), zt0 - 0.08), 0.085, 14, 3)
    o = new_obj('weapons_sensors', bm, [TRIM, STEEL, PAINT, GLASS]); finish(o)
    # ---- antennas, nose pitots, grab handles, fuel cap, static ports, steps ----
    bm = bmesh.new()
    fin(bm, [(0, 8.0), (0.26, 8.25), (0.26, 8.42), (0, 8.5)], 0.0, 2.2, 0.0, 0.03, 0, seat=('driveshaft_cover', 'boom'))
    blade_antenna(bm, 3.2, top=False, h=0.22); blade_antenna(bm, 5.3, top=False, h=0.16)
    o = new_obj('antennas', bm, [SATIN]); finish(o, bevel=0.006, segs=1, angle=40)
    bm = bmesh.new()
    for sg in (1, -1):
        for yy, zz in ((2.35, 1.5), (4.3, 1.62)):   # grab handles by the canopies
            l, nrm = side_pt(sg, yy, zz, ('body',))
            if l is not None: add_tube(bm, [l - nrm * 0.01, l + nrm * 0.05, l + nrm * 0.05 + Vector((0, -0.2, 0)), l - nrm * 0.01 + Vector((0, -0.2, 0))], 0.011, 6, 0)
        for yy, zz in ((1.2, 1.36), (3.0, 1.38)):   # static ports
            l, nrm = side_pt(sg, yy, zz, ('body',))
            if l is not None: add_cyl(bm, l - nrm * 0.004, l + nrm * 0.004, 0.025, 10, 1)
        for yy, zz in ((1.85, 1.0), (3.45, 1.05)):  # kick-in steps
            l, nrm = side_pt(sg, yy, zz, ('body',))
            if l is not None: add_box(bm, *sorted((l.x - sg * 0.004, l.x + sg * 0.012)), l.y - 0.07, l.y + 0.07, l.z - 0.025, l.z + 0.025, 1)
    add_tube(bm, [(0, Y(0.15), 1.36), (0, Y(-0.3), 1.36)], 0.012, 6, 0); add_cyl(bm, (0, Y(-0.3), 1.36), (0, Y(-0.36), 1.36), 0.006, 6, 0)   # nose pitot
    l, nrm = side_pt(1, 5.0, 1.45, ('body',))
    if l is not None: add_cyl(bm, l - nrm * 0.004, l + nrm * 0.01, 0.05, 14, 0)   # fuel cap
    o = new_obj('fittings', bm, [STEEL, SEAM]); finish(o)
    # ---- lights: red anti-collision beacons (mast fairing, belly), green formation strips (boom, nacelles), white tail light ----
    bm = bmesh.new()
    lens(bm, (0, Y(my + 0.8), zt + 0.24), 0.07, 0); lens(bm, (0, Y(3.6), (seat_z(0.0, 3.6, tab('bottom', 3.6, F)) or tab('bottom', 3.6, F)) - 0.02), 0.07, 0)
    o = new_obj('beacons', bm, [RED]); finish(o)
    bm = bmesh.new()
    for sg in (1, -1):
        for y0, names, zz in ((7.4, ('boom',), 1.9), (10.2, ('boom',), 1.95), (ny0 + 0.6, ('nacelle_R' if sg > 0 else 'nacelle_L',), nz)):
            pts = []
            for yy in np.linspace(y0, y0 + 0.8, 5):
                l, n = side_pt(sg, yy, zz, names)
                if l is not None: pts.append(l + n * 0.006)
            for i in range(len(pts) - 1):
                a, b = pts[i], pts[i + 1]; up = Vector((0, 0, 0.018))
                f = bm.faces.new([bm.verts.new(v) for v in (a - up, b - up, b + up, a + up)]); f.normal_update()
                if f.normal.x * sg < 0: f.normal_flip()
    o = new_obj('formation_lights', bm, [FORM]); finish(o)
'''


def main():
    lite = '--lite' in sys.argv
    args = [a for a in sys.argv[1:] if a != '--lite']
    src_path, bp, out = args
    src = open(src_path).read()
    anchor = "DETAILS = {'jet': detail_jet"
    assert anchor in src, 'build_air.py changed: DETAILS table not found'
    src = src.replace(anchor, HELI + "\n" + anchor, 1)
    src = src.replace("'saucer': detail_saucer}", "'saucer': detail_saucer, 'heli': detail_heli}", 1)
    sys.argv = [src_path, bp, out]
    exec(compile(src, src_path, 'exec'), {'__name__': '__main__', '__file__': src_path, 'HELI_LITE': lite})


if __name__ == '__main__':
    main()
