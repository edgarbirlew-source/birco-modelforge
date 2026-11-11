"""Candidate C9: C8 (corrected C6 windshield routine, C7 closures, glass clearance) plus the hood and the mirror mounts
rebuilt as real geometry seated on their host surfaces (owner rejection of C7, 2026-11-05, items D and E).
C5, C6, C7 and C8 are not changed.

usage: python f350_c9.py C8.glb C9.glb REPORT.json

Hood (F350-D012). The owner's photos A (2024-11, front 3/4) and B (2026-05, driver side) show an aftermarket cowl hood:
- a raised centre section running from the windshield to the front, narrow at the front and widening toward the
  windshield, its flanks carrying the vents. Flank line: through the two louvre tip marks (M, photo-solved points
  louvre_front_tip and louvre_rear_tip). Height 4.5 cm: I (estimated from the flank in photo B, not measurable).
- a scoop at the front of the raised section, open at the front with a mesh behind the opening, its top running back
  down onto the raised section. Front at z -0.60 and half width 0.27 from the C-line scoop (placed on the photo-A scoop
  corner marks); opening height 5.4 cm: I.
- four raised vents on each flank, open toward the rear with mesh inside, at the C-line louvre positions (G3 marks).
The C7 slab scoop, flat louvre strips and the loose mesh strip in front of the scoop are removed. The raised section is
the hood panel's own top skin moved up (features.raise_panel, fold-safe); scoop and vents are hooded shells whose wall
feet are sampled from that raised surface (features.tunnel), so they share its surface and cannot float or gap.

Mirror mounts (F350-D005). Photo B shows each mirror on a sail-shaped pad at the front lower corner of the door
window, with an upper and a lower arm running out to the head. The C7 foot was a box standing up to 15 cm off the
door (the pockets). The pad is now built from the door/window surface itself (features.foot: its contact face is the
sampled surface, its outer face that surface offset by 4.5 cm), and the inner ends of both arms run into the pad.
Head and arm outer ends are not moved (head: photo marks, M). Arm depth across the door: I (photo B is side-on).
"""
import sys, os, json
import numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..'))
from engine.apprentice import geom
from features import raise_panel, tunnel, foot
from f350_c import paint

REC = json.load(open(os.path.join(HERE, '..', '..', 'evidence/whole_truck_g3/f350_object_g3.json')))
RP = lambda k: np.array(REC['points'][k]['xyz_m'], float)

BULGE_H = 0.045           # I
FLANK_W = 0.10            # I: flank width across x
SCOOP = dict(front_z=-0.60, half_width=0.27, length=0.32, lip=0.054)   # z, width: C-line scoop on photo-A marks; lip: I
VENT = dict(half_width=0.085, length=0.065, lip=0.024)                  # I: vent size from photo B (4 per flank, M positions)


def flank_x(z):
    """centre of the raised section's flank at z: the line through the two louvre tip marks (M)"""
    a, b = RP('louvre_front_tip'), RP('louvre_rear_tip')
    return a[0] + (b[0] - a[0]) * (z - a[2]) / (b[2] - a[2])


def smooth(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)


def bulge(V):
    x, z = np.abs(V[:, 0]), V[:, 2]
    edge = np.clip(flank_x(z), SCOOP['half_width'] + 0.06, 0.86)       # never narrower than the scoop on top of it
    across = smooth((edge + FLANK_W / 2 - x) / FLANK_W)                  # 1 on the top, 0 beyond the flank
    along = smooth((z - (SCOOP['front_z'] - 0.03)) / 0.05)               # starts behind the hood's front lip (clear of the shroud)
    return BULGE_H * across * along


def rebuild_hood(parts, log):
    h = parts['hood_0']; mat = h.mesh.visual.material if hasattr(h.mesh.visual, 'material') else None
    w = h.welded.copy()
    # the 2 cm hood grid stair-steps along the diagonal flank: refine the top skin first (positions unchanged)
    # only along the flank band (conforming bisection, no cracks), so the panel stays light
    def band(c):
        e = np.clip(flank_x(c[:, 2]), SCOOP['half_width'] + 0.06, 0.86)
        return (np.abs(np.abs(c[:, 0]) - e) < FLANK_W) | ((c[:, 2] < SCOOP['front_z'] + 0.02) & (np.abs(c[:, 0]) < e + FLANK_W))
    w = geom.refine(w, band, 0.016)
    new, lg = raise_panel(w, bulge)
    if mat is not None: new.visual = trimesh.visual.TextureVisuals(material=mat)
    h.set_mesh(new); log['raised_section'] = lg
    old = {n: parts[n].welded.bounds.tolist() for n in parts if n.startswith('hood_') and n != 'hood_0'}
    louvres = [(n, np.asarray(b)) for n, b in old.items() if abs(b[1][1] - b[0][1]) < 0.03 and abs(b[1][0] - b[0][0]) < 0.3]
    for n in old: del parts[n]
    log['removed'] = sorted(old)
    host = new
    # scoop: opening at the front, top runs back down onto the raised section
    sc = SCOOP
    shell, plate = tunnel(host, (0.0, sc['front_z']), (0.0, 1.0), sc['length'], sc['half_width'],
                          lambda s: 0.004 + sc['lip'] * (1 - s) ** 1.3, wall=0.008, plate_at=0.25)
    parts['hood_scoop'] = geom.Part('hood_scoop', paint(shell, 'paint')); parts['hood_scoop_mesh'] = geom.Part('hood_scoop_mesh', paint(plate, 'mesh'))
    # vents: one per C-line louvre position, open toward the rear, long axis along the louvre (swept 0.45 rad)
    vents = []
    for n, b in sorted(louvres, key=lambda t: (np.sign(t[1].mean(0)[0]), t[1].mean(0)[2])):
        c = b.mean(0); sd = 1 if c[0] > 0 else -1; th = sd * 0.45
        back = np.array([np.sin(th), np.cos(th)])                         # unit (x, z) across the louvre, toward the rear
        o = (c[0] + back[0] * VENT['length'] / 2, c[2] + back[1] * VENT['length'] / 2)
        v = VENT
        sh, pl = tunnel(host, o, (-back[0], -back[1]), v['length'], v['half_width'], lambda s: 0.003 + v['lip'] * (1 - s), wall=0.004,
                        n_len=8, n_sec=16, plate_at=0.35, plate_t=0.002)
        k = len([q for q in vents if q[0] == sd]) + 1; nm = f'hood_vent_{"R" if sd > 0 else "L"}{k}'
        parts[nm] = geom.Part(nm, paint(sh, 'paint')); parts[nm + '_mesh'] = geom.Part(nm + '_mesh', paint(pl, 'mesh'))
        vents.append((sd, nm, [round(float(c[0]), 3), round(float(c[2]), 3)]))
    log['vents'] = [dict(side=s, part=n, at_xz=c) for s, n, c in vents]
    log['scoop'] = dict(front_z=sc['front_z'], half_width=sc['half_width'], length=sc['length'], opening_height_m=sc['lip'])


def rebuild_mirror_mounts(parts, log):
    host = trimesh.util.concatenate([parts[n].welded for n in parts if n.startswith(('body_3', 'window_frames', 'cab_glass', 'door_trim'))])
    for sd, s in (('L', -1), ('R', 1)):
        old = parts[f'mirror_{sd}_7'].welded
        lo, hi = old.bounds
        ctr = np.array([s * 0.95, 0.97, 0.745])
        pad, lg = foot(host, ctr, [s, 0, 0], [0, 1, 0], half_w=0.065, half_h=0.13, thick=0.045, n=12, crown=0.25, taper=0.3)
        mat = parts[f'mirror_{sd}_7'].mesh.visual.material if hasattr(parts[f'mirror_{sd}_7'].mesh.visual, 'material') else None
        if mat is not None: pad.visual = trimesh.visual.TextureVisuals(material=mat)
        parts[f'mirror_{sd}_7'].set_mesh(pad)
        pr = trimesh.ray.ray_triangle.RayMeshIntersector(pad)
        arms = {}
        for k in (5, 6):          # upper and lower arm: stretched along x about their head end until the door end is 8 mm into the pad
            a = parts[f'mirror_{sd}_{k}']; m = a.welded.copy(); V = np.asarray(m.vertices, float).copy()
            ax = np.abs(V[:, 0]); x_in, x_out = ax.min(), ax.max()
            c = V[ax < x_in + 0.01].mean(0)
            loc, _, _ = pr.intersects_location([[s * 2.0, c[1], c[2]]], [[-s, 0, 0]], multiple_hits=False)
            target = abs(loc[0][0]) - 0.008 if len(loc) else x_in
            kx = (x_out - target) / (x_out - x_in)
            V[:, 0] = s * (x_out - (x_out - ax) * kx); m.vertices = V
            am = a.mesh.visual.material if hasattr(a.mesh.visual, 'material') else None
            if am is not None: m.visual = trimesh.visual.TextureVisuals(material=am)
            a.set_mesh(m); arms[f'mirror_{sd}_{k}'] = dict(door_end_x_before=round(float(x_in), 3), door_end_x_after=round(float(target), 3), stretch=round(float(kx), 3), pad_hit=bool(len(loc)))
        log[sd] = dict(pad=lg, old_foot_bounds=np.round([lo, hi], 3).tolist(), arms=arms)


def main(src, dst, rep):
    parts, scene = geom.load(src)
    log = dict(hood={}, mirrors={})
    rebuild_hood(parts, log['hood'])
    rebuild_mirror_mounts(parts, log['mirrors'])
    geom.save(parts, scene, dst)
    json.dump(dict(base=src, steps=['hood: raised section, scoop, vents (features.py)', 'mirror pads from the door surface, arms seated'],
                   addresses=['F350-D005', 'F350-D012'], log=log), open(rep, 'w'), indent=1, default=float)
    print(json.dumps(log, default=float)[:1500])


if __name__ == '__main__':
    main(*sys.argv[1:4])
