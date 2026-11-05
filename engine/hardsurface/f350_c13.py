"""Candidate C13 (owner spec 2026-11-05 13:48Z) on C12: hood, front fender tops and rear wheel wells, under the new
process rule: every replaced part and every fragment of it is deleted in the same step and logged by name
(engine/fuse/replace.py), and the candidate is blocked unless the whole-truck overlap and orphan tests pass
(engine/fuse/integrity.py).

  1. hood: old hood, scoop, louvres and any old body pieces under the new hood deleted; new hood from curves (power
     dome, flat main panel, shoulder creases, nose on the grille top line), scoop and louvres set into cut-outs
  2. fender tops: old fender_top parts and the body faces above the new body cut line (y 0.80) deleted; new fender
     tops whose inner edge runs 4.5 mm off the hood edge; the headlamps pressed under the new panels (4.5 mm)
  3. rear wheel wells: old flares, inner flare pieces, well liners and every old piece inside the arches deleted;
     new swept flare and black liner (tunnel + inner wall) per side

usage: python f350_c13.py C12.glb C13.glb REPORT.json
"""
import sys, os, json
import numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..'))
from engine.apprentice import geom
from engine.fuse import replace as RP
import curves as K
import f350_c12 as C12
import f350_c13_front as FR
import f350_c13_rear as RA
import f350_c12_hood as H


def front(parts, log):
    S = FR.Shape(parts['hood_0'].welded)
    gline = FR.grille_line(parts['grille_shroud_0'].welded)
    Fd = FR.Fender(S, parts)
    mats = dict(paint=parts['hood_0'].mesh.visual.material, mesh=parts['hood_scoop_mesh'].mesh.visual.material,
                fender=parts['fender_top_L_0'].mesh.visual.material)
    rows = log.setdefault('front', {})
    rows['shape'] = dict(edge_fit_residual_mm=S.fit_res_mm, side_outline_fit_residual_mm=Fd.outline_res_mm,
                         crease_in_mm=1000 * FR.CREASE_IN, dome_height_mm=1000 * FR.DOME_H, panel_crown_mm=1000 * FR.PANEL_RISE)

    # delete what is replaced, in the same step
    RP.remove(parts, [n for n in parts if n.startswith(('hood_0', 'hood_scoop', 'hood_vent_'))], log, 'replaced by the C13 hood and its inserts (item 1)')
    RP.remove(parts, ['fender_top_L_0', 'fender_top_R_0'], log, 'replaced by fender_top_L / fender_top_R (item 2)')
    def xi_abs(z): return np.array([Fd.inner(float(zz))[0] for zz in np.atleast_1d(z)])
    def above_cut(C):
        a = np.abs(C[:, 0]); z = C[:, 2]; inz = (z > -0.72) & (z < FR.Z_BODY_CUT)
        out = np.zeros(len(C), bool); out[inz] = (a[inz] > xi_abs(z[inz]) - 0.02) & (C[inz, 1] > FR.Y_CUT) & (a[inz] < 1.1)
        return out
    def under_hood(C):
        a = np.abs(C[:, 0]); z = C[:, 2]; inz = (z > FR.Z_FRONT - 0.02) & (z < FR.Z_REAR)
        out = np.zeros(len(C), bool); out[inz] = (a[inz] <= xi_abs(z[inz]) - 0.02) & (C[inz, 1] > 0.86)
        return out
    for n in [n for n in parts if n.startswith('body_')]:
        before = RP.small_pieces(parts, n)
        RP.purge(parts, n, above_cut, log, 'old fender top body faces above the new body cut line y 0.80 (item 2)',
                 cuts=(lambda V: V[:, 1] - FR.Y_CUT, lambda V: V[:, 2] - FR.Z_BODY_CUT))
        RP.purge(parts, n, under_hood, log, 'old pieces under the new hood (item 1)')
        RP.drop_fragments(parts, n, log, 'fragment left by the item 1/2 purge', before=before)

    # build
    hood = FR.build_hood(S, gline, rows)
    FR.add(parts, 'hood_0', hood, mats['paint'])
    sb, sm, vents = FR.inserts(S)
    FR.add(parts, 'hood_scoop', sb, mats['paint']); FR.add(parts, 'hood_scoop_mesh', sm, mats['mesh'])
    for i, b, m in vents:
        FR.add(parts, f'hood_vent_L{i}', b, mats['paint']); FR.add(parts, f'hood_vent_L{i}_mesh', m, mats['mesh'])
        FR.add(parts, f'hood_vent_R{i}', K.mirror_x(b), mats['paint']); FR.add(parts, f'hood_vent_R{i}_mesh', K.mirror_x(m), mats['mesh'])
    fl = FR.build_fender_left(Fd)
    FR.add(parts, 'fender_top_L', fl, mats['fender']); FR.add(parts, 'fender_top_R', K.mirror_x(fl), mats['fender'])
    hg = FR.hinge_left(parts['hood_0'].welded, parts['fender_top_L'].welded, S)
    FR.add(parts, 'hood_hinge_L', hg, mats['mesh']); FR.add(parts, 'hood_hinge_R', K.mirror_x(hg), mats['mesh'])
    rows['faces'] = dict(hood=int(len(hood.faces)), fender_top_L=int(len(fl.faces)), hood_hinge_L=int(len(hg.faces)))
    # the grille shroud's rolled ends stand up into the new nose: squeezed down 4.5 mm under it (as in C12)
    sh = parts['grille_shroud_0']; sh_m, sh_log = H.press_shroud(sh.mesh, parts['hood_0'].welded, gap=FR.GAP)
    sh_m.metadata.update(sh.mesh.metadata); parts['grille_shroud_0'].set_mesh(sh_m)
    log.setdefault('modified', []).append(dict(part='grille_shroud_0', what='top 15 mm squeezed under the new hood nose', **sh_log))

    # headlamps (and their closing plates) pressed 4.5 mm under the new hood / fender; right = left mirrored
    rows['lamp_press'] = {}
    panels = [parts['hood_0'].welded, parts['fender_top_L'].welded]
    def edge_band(x, z):          # just outboard of the fender's lower edge nothing of the lamp may stand above the edge line
        return np.where(np.abs(x) < np.interp(z, Fd.zo, Fd.xo) + 0.02, FR.Y_CUT, 9.0)
    for n in [n for n in parts if n.startswith(C12.LAMP_PARTS) and ('_L_' in n or n.endswith('_L'))]:
        m, k = C12.press_under(parts[n].mesh, panels, -1, rows['lamp_press'], n, gap=FR.GAP, fit=edge_band)
        if k: parts[n].set_mesh(m)
    # the press is vertical; where the fender rolls down steeply at its outer edge a pressed vertex can still sit closer
    # than the gap measured square to the panel: those are moved further down until they are GAP clear
    PM = trimesh.util.concatenate(panels)
    for n in [n for n in parts if n.startswith(C12.LAMP_PARTS) and ('_L_' in n or n.endswith('_L'))]:
        m = parts[n].mesh; V = np.asarray(m.vertices).copy(); k = np.where(C12.in_lamp_box(V, -1))[0]; moved = 0
        if not len(k): continue
        Fm = np.asarray(m.faces); fk = Fm[np.isin(Fm, k).all(1)]
        for _ in range(10):
            _, d, _ = trimesh.proximity.closest_point(PM, V[k]); bad = d < FR.GAP + 0.0012
            # a long sloping face can come closer than its corners: face centres and edge mid-points measured too
            Q = np.vstack([V[fk].mean(1), (V[fk[:, 0]] + V[fk[:, 1]]) / 2, (V[fk[:, 1]] + V[fk[:, 2]]) / 2, (V[fk[:, 2]] + V[fk[:, 0]]) / 2])
            _, dq, _ = trimesh.proximity.closest_point(PM, Q); bq = dq < 0.0035
            fb = np.tile(np.arange(len(fk)), 4)[bq]
            if not bad.any() and not len(fb): break
            V[k[bad], 1] -= 1.5 * (FR.GAP + 0.0012 - d[bad]) + 0.0002; moved += int(bad.sum())
            if len(fb):
                vb = np.unique(fk[fb]); V[vb, 1] -= 0.002; moved += len(vb)
        if moved:
            out = m.copy(); out.vertices = V; parts[n].set_mesh(out)
            rows['lamp_press'].setdefault(n + ' (square clearance)', dict(vertex_moves=moved))
    RP.remove(parts, [n for n in parts if n.startswith(C12.LAMP_PARTS) and ('_R_' in n or n.endswith('_R'))], log,
              'right lamp parts replaced by the pressed left parts mirrored (item 2)')
    for n in [n for n in parts if n.startswith(C12.LAMP_PARTS) and ('_L_' in n or n.endswith('_L'))]:
        nr = n.replace('_L_', '_R_') if '_L_' in n else n[:-2] + '_R'
        mm = parts[n].mesh; mr = trimesh.Trimesh(np.asarray(mm.vertices) * [-1, 1, 1], np.asarray(mm.faces)[:, ::-1], process=False)
        mr.visual = trimesh.visual.TextureVisuals(material=mm.visual.material); mr.metadata['source'] = mm.metadata.get('source', 'hand')
        parts[nr] = geom.Part(nr, mr)
    return S, Fd


def rear(parts, log):
    rows = log.setdefault('rear', {})
    mats = dict(paint=parts['fender_RL_dbbb7a'].mesh.visual.material, liner=parts['grille_shroud_0'].mesh.visual.material)
    body = parts['body_3cd43a'].welded
    fl, info = RA.flare_left(body); rows['flare'] = info
    ln, info2 = RA.liner_left(); rows['liner'] = info2
    RP.remove(parts, ['fender_RL_dbbb7a', 'fender_RL_de5720', 'fender_RR_bb1218', 'fender_RR_c7d997'], log, 'old rear flare and inner flare pieces, replaced by flare_RL / flare_RR (item 3)')
    RP.remove(parts, ['well_liner_L_0', 'well_liner_R_0'], log, 'old wheel-well strips, replaced by arch_liner_L / arch_liner_R (item 3)')
    def in_arch(C):
        r = np.hypot(C[:, 2] - RA.ZC, C[:, 1] - RA.LIP[0]); a = np.abs(C[:, 0])
        return (a > 0.58) & (a < 1.25) & (C[:, 1] > 0.2) & (r < RA.CUT_R) & (C[:, 2] > 3.6) & (C[:, 2] < 5.15)
    for n in [n for n in parts if not n.startswith(('wheel_', 'flare_R', 'arch_liner'))]:
        b = parts[n].welded.bounds
        if b[1][1] < 0.2 or b[0][2] > 5.15 or b[1][2] < 3.6 or max(abs(b[0][0]), abs(b[1][0])) < 0.58: continue
        before = RP.small_pieces(parts, n)
        near = lambda V: (V[:, 2] > 3.4) & (V[:, 2] < 5.35)                                 # the x = +-0.58 planes only near the arches
        cuts = (lambda V: np.hypot(V[:, 2] - RA.ZC, V[:, 1] - RA.LIP[0]) - RA.CUT_R,
                lambda V: np.where(near(V), V[:, 0] - 0.58, 1.0), lambda V: np.where(near(V), V[:, 0] + 0.58, 1.0))
        if RP.purge(parts, n, in_arch, log, 'old strip / arch piece inside the rear arch (item 3)', cuts=cuts):
            RP.drop_fragments(parts, n, log, 'fragment left by the item 3 purge', before=before)
    FR.add(parts, 'flare_RL', fl, mats['paint']); FR.add(parts, 'flare_RR', K.mirror_x(fl), mats['paint'])
    FR.add(parts, 'arch_liner_L', ln, mats['liner']); FR.add(parts, 'arch_liner_R', K.mirror_x(ln), mats['liner'])
    rows['faces'] = dict(flare=int(len(fl.faces)), liner=int(len(ln.faces)))


def main(src, dst, rep):
    parts, scene = geom.load(src)
    log = {}
    front(parts, log)
    rear(parts, log)
    log['added'] = sorted(n for n, p in parts.items() if p.mesh.metadata.get('source') == 'curve' and n.startswith(
        ('hood_', 'fender_top_', 'flare_R', 'arch_liner')))
    geom.save(parts, scene, dst)
    srcs = {n: p.mesh.metadata.get('source', 'hand') for n, p in parts.items()}
    json.dump(dict(base=src, log=log, sources=srcs), open(rep, 'w'), indent=1, default=float)
    print(json.dumps({k: v for k, v in log.items() if k != 'removed'}, default=float)[:3000])
    for r in log.get('removed', []): print('REMOVED', r)


if __name__ == '__main__':
    main(*sys.argv[1:4])
