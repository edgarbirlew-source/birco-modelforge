# Gunship Helicopter finish + detail pass (2026-11-27).
# Edgar: "Make sure it has the same clean details as the other aircrafts". The other aircraft got their pass from the game's own
# builder (car-game assets/vehicles/aircraft/param/build_air.py, blueprint flag "detail": 1), which has no helicopter detail step.
# This wrapper runs that builder unchanged and adds detail_heli() as the 'heli' entry of its DETAILS table, so the car-game file
# is not edited (port it into build_air.py through a car-game PR when Edgar approves a ship).
#
#   python3 recon/aircraft/heli_detail.py <car-game>/assets/vehicles/aircraft/param/build_air.py recon/aircraft/bp_heli.json out/heli.glb
#
# Same airframe, size and colours as the game's heli.glb; with "detail": 1 the builder also gives it the clear coat, the
# see-through canopies and the smoother canopy sections the other aircraft have.
import sys

HELI = r'''
def detail_heli():
    K = BP['kit_cfg']
    # crew stations under the see-through canopies: gunner in front, pilot behind and higher (tandem), sill rails round both
    for secs in K['canopies']: canopy_inside(secs)
    eh = PARTS.pop('eject_handle', None)   # helicopters have no ejection seats
    if eh: bpy.data.objects.remove(eh)
    # control seams: elevator hinge on the tailplane, rudder outline on the fin
    bm = bmesh.new()
    wing_seams(bm, K['stab'], K['stab_z'], ('tail_surfaces',), spans=((0.08, 0.95),), hinge=0.32, lef=False)
    fin_seams(bm, K['fin'], 0.0, K['fin_z'], 0.0, ('tail_surfaces',), hinge=0.32)
    o = new_obj('control_seams', bm, [SATIN]); finish(o)
    # engines: dark intake screens with a bar grid in the nacelle mouths, liner + turbine face deep in the exhaust cones
    ny0, ny1, nx, nz, nw = K['nacelle']; bm = bmesh.new()
    for sg in (1, -1):
        c = Vector((sg * nx, Y(ny0 + 0.06), nz))
        add_cyl(bm, c, c + Vector((0, -0.01, 0)), nw * 0.46, 20, 0)
        for k in range(-3, 4):
            dz = k * nw * 0.12; hw = (max((nw * 0.46) ** 2 - dz ** 2, 0)) ** 0.5
            add_box(bm, c.x - hw, c.x + hw, c.y + 0.004, c.y + 0.016, c.z + dz - 0.008, c.z + dz + 0.008, 1)
        e0 = Vector((sg * nx, Y(ny1 + 0.33), nz)); e1 = Vector((sg * nx, Y(ny1 + 0.05), nz))
        add_cyl(bm, e0, e1, nw * 0.47, 20, 2, cap=False, r1=nw * 0.44)
        add_cyl(bm, e1 + Vector((0, 0.02, 0)), e1, nw * 0.2, 16, 1, r1=0.02)
        for k in range(14):
            a = 2 * math.pi * k / 14; d = Vector((math.cos(a), 0, math.sin(a))); w = Vector((-math.sin(a), 0, math.cos(a)))
            q = [e1 + d * nw * 0.18 - w * 0.02, e1 + d * nw * 0.42 - w * 0.03, e1 + d * nw * 0.42 + w * 0.03, e1 + d * nw * 0.18 + w * 0.02]
            bm.faces.new([bm.verts.new(p + Vector((0, 0.01, 0))) for p in q]).material_index = 1
    o = new_obj('engine_faces', bm, [SATIN, STEEL, LINER]); finish(o)
    # nacelle access panels: two shut lines round each nacelle
    bm = bmesh.new()
    for sg in (1, -1):
        for yy in (ny0 + 0.75, ny1 - 0.6):
            add_torus(bm, (sg * nx, Y(yy), nz), nw * 1.005, 0.008, axis='y', seg=28, rs=4, mi=0)
    o = new_obj('nacelle_seams', bm, [SATIN]); finish(o)
    # main rotor head: swashplate, pitch links, hub cap, white blade tips (joined into rotor_main so they turn with it)
    R = PARTS['rotor_main']; rb = bmesh.new(); rb.from_mesh(R.data)
    my, mz = K['mast_y'], K['mast_z']; hub = Vector((0, Y(my), mz + 0.05))
    add_cyl(rb, hub - Vector((0, 0, 0.34)), hub - Vector((0, 0, 0.28)), 0.3, 20, 0)           # swashplate
    add_cyl(rb, hub + Vector((0, 0, 0.12)), hub + Vector((0, 0, 0.24)), 0.2, 16, 0, r1=0.06)   # hub cap
    for k in range(4):
        a = math.pi / 2 * k + 0.3; d = Vector((math.cos(a), math.sin(a), 0)); w = Vector((-math.sin(a), math.cos(a), 0))
        add_tube(rb, [hub - Vector((0, 0, 0.3)) + d * 0.26 + w * 0.1, hub + d * 0.3 + w * 0.12], 0.02, 6, 0)   # pitch link
        add_box(rb, *(sorted(((hub + d * 0.18).x, (hub + d * 0.34).x))), *(sorted(((hub + d * 0.18).y, (hub + d * 0.34).y))), hub.z - 0.08, hub.z + 0.08, 0)
        blade_bar(rb, hub, a, K['rotor_r'] + 0.006, 0.43, 0.062, 2, K['rotor_r'] - 0.38)       # white tip, same twist as the blade
    R.data.materials.append(WHITE); rb.to_mesh(R.data); rb.free(); finish(R)
    T = PARTS['spin_x_tail']; tb = bmesh.new(); tb.from_mesh(T.data)
    ty, tz, tx = K['tail_rotor']; th = Vector((tx, Y(ty), tz))
    for k in range(2): blade_bar(tb, th + Vector((0.05, 0, 0)), math.pi * k, K['tail_r'] + 0.005, 0.15, 0.04, 2, K['tail_r'] - 0.16, 0.06, axis='x')
    T.data.materials.append(WHITE); tb.to_mesh(T.data); tb.free(); finish(T)
    # rocket pods: dark tube mouths in a ring on the front faces
    sy, sx, sz = K['stub']; bm = bmesh.new()
    for sg in (1, -1):
        px = sg * (sx - 0.2); pz = sz - 0.08 - (sx - 0.7) * math.tan(0.08) - 0.2
        for k in range(7):
            a = 2 * math.pi * k / 7; o_ = Vector((math.cos(a), 0, math.sin(a))) * 0.12 if k else Vector()
            c = Vector((px, Y(sy - 0.75) + 0.006, pz)) + o_
            add_cyl(bm, c, c + Vector((0, -0.01, 0)), 0.034, 10, 0)
    o = new_obj('rocket_tubes', bm, [TRIM]); finish(o)
    # sensor turret on the nose above the chin gun, muzzle ring on the gun
    gy = K['gun']; zb = tab('bottom', gy, F); bm = bmesh.new()
    zt = tab('bottom', 0.35, F)
    lens(bm, (0, Y(0.32), zt + 0.05), 0.17, 0, 0.95); add_cyl(bm, (0, Y(0.2), zt + 0.05), (0, Y(0.18), zt + 0.05), 0.08, 14, 1)
    add_cyl(bm, (0, Y(gy - 1.05), zb - 0.12), (0, Y(gy - 1.12), zb - 0.12), 0.06, 12, 2)
    o = new_obj('sensor_turret', bm, [STEEL, GLASS, TRIM]); finish(o)
    # antennas on the boom (top) and belly, pitot tubes on the nose
    bm = bmesh.new()
    fin(bm, [(0, 8.0), (0.28, 8.25), (0.28, 8.45), (0, 8.5)], 0.0, 1.9 + 0.22 - 0.02, 0.0, 0.03, 0, seat=('boom',))
    blade_antenna(bm, 3.2, top=False, h=0.22)
    o = new_obj('antennas', bm, [SATIN]); finish(o, bevel=0.006, segs=1, angle=40)
    bm = bmesh.new()
    for sg in (1, -1):
        y0 = 0.7; z0 = tab('chine_z', y0, F) - 0.1; x0 = (seat_x(y0, z0) or 0.3) * sg
        add_tube(bm, [(x0 * 0.9, Y(y0), z0), (x0 * 1.15, Y(y0 - 0.25), z0), (x0 * 1.15, Y(y0 - 0.65), z0)], 0.012, 6, 0)
    o = new_obj('pitot_tubes', bm, [STEEL]); finish(o)
    # lights: red anti-collision beacons (spine behind the mast, belly), white tail light, green formation strips on the boom
    bm = bmesh.new(); yb = my + 0.9
    lens(bm, (0, Y(yb), (seat_z(0.0, yb, tab('top', yb, F)) or tab('top', yb, F)) + 0.02), 0.07, 0)
    lens(bm, (0, Y(3.6), (seat_z(0.0, 3.6, tab('bottom', 3.6, F), ('body',)) or tab('bottom', 3.6, F)) - 0.02), 0.07, 0)
    o = new_obj('beacons', bm, [RED]); finish(o)
    bm = bmesh.new()
    for sg in (1, -1):
        for y0 in (7.4, 10.2):
            ys = np.linspace(y0, y0 + 0.9, 5); pts = []
            for yy in ys:
                l, n = hit((sg * 2, Y(yy), 1.9), (-sg, 0, 0), ('boom',))
                if l is not None: pts.append(l + n * 0.006)
            for i in range(len(pts) - 1):
                a, b = pts[i], pts[i + 1]; up = Vector((0, 0, 0.02))
                f = bm.faces.new([bm.verts.new(v) for v in (a - up, b - up, b + up, a + up)]); f.normal_update()
                if f.normal.x * sg < 0: f.normal_flip()
    o = new_obj('formation_lights', bm, [FORM]); finish(o)
    # crew steps and door hinge lines on the fuselage flanks
    bm = bmesh.new()
    for sg in (1, -1):
        for yy, zz in ((1.5, 1.05), (3.3, 1.25)):
            x = seat_x(yy, zz) or 0.6
            add_box(bm, *sorted((sg * (x - 0.02), sg * (x + 0.1))), Y(yy + 0.15), Y(yy - 0.15), zz - 0.02, zz + 0.02, 0)
    o = new_obj('crew_steps', bm, [STEEL]); finish(o)
'''


def main():
    src_path, bp, out = sys.argv[1], sys.argv[2], sys.argv[3]
    src = open(src_path).read()
    anchor = "DETAILS = {'jet': detail_jet"
    assert anchor in src, 'build_air.py changed: DETAILS table not found'
    src = src.replace(anchor, HELI + "\n" + anchor, 1)
    src = src.replace("'saucer': detail_saucer}", "'saucer': detail_saucer, 'heli': detail_heli}", 1)
    sys.argv = [src_path, bp, out]
    exec(compile(src, src_path, 'exec'), {'__name__': '__main__', '__file__': src_path})


if __name__ == '__main__':
    main()
