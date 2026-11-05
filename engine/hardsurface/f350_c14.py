"""Candidate C14 (owner spec 2026-11-05 16:19Z) on C13: hood, front fender tops and headlamp corners rebuilt from one
constant cross-section extruded straight (engine/hardsurface/f350_c14_front.py), under the process rule: every replaced
part and every fragment of it deleted in the same step, each removal logged by name (engine/fuse/replace.py).

  deleted: the C13 hood, scoop, louvres, hinges and fender tops; every headlamp part, lamp surround, lamp and fender
           closing plate (both sides); the body faces above the new fender bottom line and inside the new lamp housings;
           the fragments those cuts leave
  added:   hood_0 (+ scoop, 4 louvres per side, their mesh inserts), fender_top_L/R, hood_hinge_L/R, light_head_L/R_*,
           lamp_mount_L/R (hidden pins: lamp to body and lamp to grille, so neither floats behind the spec gaps)
  changed: grille_shroud_0 (rolled outer ends lifted to the level top line 0.834)

usage: python f350_c14.py C13.glb C14.glb REPORT.json
"""
import sys, os, json
import numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..'))
from engine.apprentice import geom
from engine.fuse import replace as RP
import curves as K
import f350_c14_front as FR

LAMP_OLD = ('light_head_', 'lamp_surround_', 'body_lamp_close_', 'body_fender_close_')


def drop_slivers(parts, n, log, min_area=1e-8):
    """faces under 0.01 mm2 left where a cut plane runs through existing vertices (zero-area slivers): deleted, one row"""
    old = parts[n].mesh; w = parts[n].welded; k = w.area_faces < min_area
    if not k.any(): return 0
    RP._row(log, part=n, what='zero-area slivers from the cut', faces=int(k.sum()), area_cm2=round(float(w.area_faces[k].sum()) * 1e4, 4),
            reason='zero-area faces (no surface): slivers where a C14 cut runs along existing vertices, or already zero-area in C13')
    parts[n].set_mesh(RP._rebuild(old, np.asarray(old.vertices), np.asarray(old.faces)[~k], np.asarray(old.vertex_normals),
                                  getattr(old.visual, 'uv', None)))
    return int(k.sum())


def front(parts, log):
    rows = log.setdefault('front', {})
    mats = dict(paint=parts['hood_0'].mesh.visual.material, mesh=parts['hood_scoop_mesh'].mesh.visual.material,
                fender=parts['fender_top_L'].mesh.visual.material,
                housing=parts['light_head_L_1'].mesh.visual.material, lens=parts['light_head_L_0'].mesh.visual.material,
                chrome=parts['light_head_L_3'].mesh.visual.material, drl=parts['light_head_L_2'].mesh.visual.material,
                proj=parts['light_head_L_4'].mesh.visual.material, amber=parts['light_head_L_22'].mesh.visual.material)
    rows['section'] = dict(front_top_y=FR.Y0_F, front_edge_line_y=FR.Y_NOSE, slope_per_m=FR.SLOPE, shoulder_radius_mm=round(1000 * FR.R, 1),
                           shoulder_line_abs_x=round(FR.A_F, 4), side_abs_x=FR.A_S, centre_panel_width_m=FR.W_C,
                           centre_panel_height_mm=1000 * FR.H_C)
    Fd = FR.Fender(parts)                                               # body line measured before anything is cut

    # ---- delete what is replaced, in the same step --------------------------------------------------------------
    RP.remove(parts, [n for n in parts if n.startswith(('hood_0', 'hood_scoop', 'hood_vent_'))], log,
              'C13 lofted hood and its inserts, replaced by the C14 extruded hood (item 1)')
    RP.remove(parts, [n for n in parts if n.startswith('hood_hinge_')], log, 'C13 hinges, rebuilt for the C14 hood (item 1)')
    RP.remove(parts, [n for n in parts if n.startswith('fender_top_')], log, 'C13 fender tops, replaced by C14 fender tops (item 2)')
    RP.remove(parts, sorted(n for n in parts if n.startswith(LAMP_OLD)), log,
              'old headlamp, surround and closing plates (corner wedges and flaps), replaced by the C14 headlamps (item 3)')

    def above_bottom(C):
        a = np.abs(C[:, 0]); z = C[:, 2]
        return (a > 0.88) & (a < 1.06) & (z > -0.45) & (z < FR.Z_BODY_CUT) & (C[:, 1] > FR.y_bottom(z))
    import shapely
    from shapely.geometry import Polygon
    lamp_poly = Polygon(FR.lamp_section(FR.Z_LR)).buffer(0.0015)      # the housing section (its top is highest at the rear)
    Z_LAMP_CUT = FR.Z_LR + 0.003                                        # 1.5 mm ahead of the body side's front edge
    def in_lamp(C):
        a = np.abs(C[:, 0]); z = C[:, 2]
        return (z > FR.Z_F - 0.006) & (z < Z_LAMP_CUT) & shapely.contains_xy(lamp_poly, a, C[:, 1])
    def under_hood(C):
        a = np.abs(C[:, 0]); z = C[:, 2]
        return (a < FR.A_S + 0.006) & (z > FR.Z_F - 0.006) & (z < FR.Z_REAR + 0.006) & (C[:, 1] > FR.y_shut(z) - 0.012) & (C[:, 1] < 1.08)
    for n in [n for n in parts if n.startswith('body_')]:
        before = RP.small_pieces(parts, n)
        RP.purge(parts, n, above_bottom, log, 'body side above the new fender bottom line (item 2)',
                 cuts=(lambda V: V[:, 1] - FR.y_bottom(V[:, 2]), lambda V: np.where(V[:, 1] > 0.72, V[:, 2] - FR.Z_BODY_CUT, 1.0)))
        near = lambda V: (np.abs(V[:, 0]) > FR.X_LI - 0.03) & (np.abs(V[:, 0]) < FR.X_LB + 0.03) & (V[:, 2] < 0.0)
        RP.purge(parts, n, in_lamp, log, 'old body pieces inside the new headlamp housing (item 3)',
                 cuts=(lambda V: np.where(near(V), V[:, 2] - Z_LAMP_CUT, 1.0), lambda V: np.where(near(V), V[:, 1] - (FR.Y_LB - 0.0015), 1.0)))
        RP.purge(parts, n, under_hood, log, 'old body pieces under the new hood (item 1)', spans=True)
        drop_slivers(parts, n, log)
        RP.drop_fragments(parts, n, log, 'fragment left by the C14 purge', before=before)

    # ---- build ------------------------------------------------------------------------------------------------
    hood = FR.build_hood(rows)
    FR.add(parts, 'hood_0', hood, mats['paint'])
    sb, sm = FR.scoop()
    FR.add(parts, 'hood_scoop', sb, mats['paint']); FR.add(parts, 'hood_scoop_mesh', sm, mats['mesh'])
    for i, b, m in FR.louvres():
        FR.add(parts, f'hood_vent_L{i}', b, mats['paint']); FR.add(parts, f'hood_vent_L{i}_mesh', m, mats['mesh'])
        FR.add(parts, f'hood_vent_R{i}', K.mirror_x(b), mats['paint']); FR.add(parts, f'hood_vent_R{i}_mesh', K.mirror_x(m), mats['mesh'])
    fl = FR.build_fender_left(Fd, rows)
    FR.add(parts, 'fender_top_L', fl, mats['fender']); FR.add(parts, 'fender_top_R', K.mirror_x(fl), mats['fender'])
    rows['fender_bottom_line'] = dict(x_b_range=[round(float(Fd.xb.min()), 4), round(float(Fd.xb.max()), 4)])
    hg, hlog = FR.hinge_left(parts['hood_0'].welded, parts['fender_top_L'].welded); rows['hinge'] = hlog
    FR.add(parts, 'hood_hinge_L', hg, mats['mesh']); FR.add(parts, 'hood_hinge_R', K.mirror_x(hg), mats['mesh'])

    lamp = {'0': (FR.lamp_housing(), mats['housing'])}
    det = FR.lamp_details()
    names = [('lens', 'lens'), ('proj_ring0', 'chrome'), ('proj_lens0', 'proj'), ('proj_ring1', 'chrome'), ('proj_lens1', 'proj'),
             ('drl_inner', 'drl'), ('drl_top', 'drl'), ('drl_bottom', 'drl'), ('amber', 'amber')]
    for i, (k, mat) in enumerate(names, 1): lamp[str(i)] = (det[k], mats[mat])
    for i, (m, mat) in lamp.items():
        FR.add(parts, f'light_head_L_{i}', m, mat); FR.add(parts, f'light_head_R_{i}', K.mirror_x(m), mat)
    rows['lamp_mounts'] = {}
    for side in 'LR':
        pm, plog = FR.lamp_mounts(parts, side); rows['lamp_mounts'].update(plog)
        FR.add(parts, f'lamp_mount_{side}', pm, mats['mesh'])
    rows['lamp_parts'] = {f'light_head_L_{i}': k for i, (k, _) in zip(range(1, 10), names)} | {'light_head_L_0': 'housing'}

    sh = parts['grille_shroud_0']; sh_m, sh_log = FR.lift_shroud(sh.mesh)
    sh_m.metadata.update(sh.mesh.metadata); parts['grille_shroud_0'].set_mesh(sh_m)
    log.setdefault('modified', []).append(dict(part='grille_shroud_0', what='rolled outer ends (|x| > 0.555) lifted to the level top line y 0.834', **sh_log))
    rows['faces'] = dict(hood=int(len(hood.faces)), fender_top_L=int(len(fl.faces)), hood_hinge_L=int(len(hg.faces)),
                         light_head_L_0=int(len(lamp['0'][0].faces)))


def main(src, dst, rep):
    parts, scene = geom.load(src)
    log = {}
    front(parts, log)
    log['added'] = sorted(n for n, p in parts.items() if p.mesh.metadata.get('source') == 'curve' and n.startswith(
        ('hood_', 'fender_top_', 'light_head_', 'lamp_mount_')))
    geom.save(parts, scene, dst)
    srcs = {n: p.mesh.metadata.get('source', 'hand') for n, p in parts.items()}
    json.dump(dict(base=src, log=log, sources=srcs), open(rep, 'w'), indent=1, default=float)
    print(json.dumps({k: v for k, v in log.items() if k != 'removed'}, default=float)[:3000])
    for r in log.get('removed', []): print('REMOVED', r)


if __name__ == '__main__':
    main(*sys.argv[1:4])
