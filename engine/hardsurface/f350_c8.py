"""Candidate C8: the F-350 rebuilt from C5 through corrected generation routines (C5, C6 and C7 are not changed).

usage: python f350_c8.py C5.glb C8.glb REPORT.json

Why from C5 and not from C7: the defect register (apprentice/defects/f350_2013_crewcab_drw.json) shows that the folds
at the A-pillars, roof edge and front door glass (F350-D003/D004/D007) were introduced by the C6 windshield routine,
not by anything after it. Patching C7 would lay a fix over a defect; the routine itself is corrected instead and the
chain is rerun:

1. f350_c6.py with the fold-safe move (C6_FOLD_SAFE=1, engine/hardsurface/deform.py): same rake, same plan
   curvature, same photo marks; the move is relaxed only where it would fold faces, and never at the four windshield
   corners (they keep the full move, so the glass stays on the two-view marks).
2. f350_c7.py unchanged (hood-front slit and lamp corner closures).
2b. Body skin behind the glass (F350-D007, interface.give_way): where the body skin and the door glass, windshield
   glass or windshield seal lie within 3 mm of each other facing the same way (detector MF-R017), the skin moves 4 mm
   behind them through the fold-safe move. 6 mm was tried first: the gate blocked it (a new 9 cm2 slot at the A-pillar
   base, seen from the front). The glass is not moved and nothing is added.
3. Mirror mounts (F350-D005), OFF: conforming each mirror foot's door side to the door skin (interface.conform_contact)
   was tried first. The regression gate blocked that build: the foot became an 18 cm deep wedge into the door glass
   corner, mirror pockets went from 162 to 252 cm2 and four new pockets appeared. It stays off (C8_MIRRORS=1 turns it
   on for the record) until the mount is rebuilt from the photos.
"""
import sys, os, json, subprocess, tempfile
import numpy as np, trimesh
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..'))
from interface import conform_contact, give_way, give_behind
from engine.apprentice import geom

C6_ENV = dict(C6_FOLD_SAFE='1', C6_FOLD_RINGS='4', C6_PIN_R='0.08')


def mirror_feet(parts, log):
    host = trimesh.util.concatenate([trimesh.Trimesh(p.mesh.vertices, p.mesh.faces, process=False)
                                     for n, p in parts.items() if n.startswith(('body', 'door_trim', 'window_frames'))])
    for sd, s in (('L', -1), ('R', 1)):
        foots = [n for n in parts if n.startswith(f'mirror_{sd}_')]
        # the foot is the mirror part closest to the body side (smallest |x| extent)
        n = min(foots, key=lambda k: abs(parts[k].mesh.bounds[0][0] if s > 0 else parts[k].mesh.bounds[1][0]))
        m = parts[n].mesh
        mat = m.visual.material if hasattr(m.visual, 'material') else None
        V, F = trimesh.remesh.subdivide_to_size(m.vertices, m.faces, max_edge=0.012)
        sub = trimesh.Trimesh(V, F, process=False); sub.merge_vertices(digits_vertex=6)
        new, lg = conform_contact(sub, host, direction=[-s, 0, 0])
        if mat is not None: new.visual = trimesh.visual.TextureVisuals(material=mat)
        parts[n].set_mesh(new); log[n] = dict(lg, faces_before=int(len(m.faces)), faces_after=int(len(new.faces)))


def glass_clear(parts, log):
    """F350-D007: the door skin lies on top of the door glass (V-shaped patch of paint showing through the glass in
    the front door window). The skin gives way 4 mm behind the glass where the two coincide (interface.give_way).
    The same applies under the windshield glass and its seal: paint never shares a surface with glass or seal."""
    glass = trimesh.util.concatenate([trimesh.Trimesh(p.mesh.vertices, p.mesh.faces, process=False) for n, p in parts.items() if n.startswith('cab_glass')])
    for n in [k for k in parts if k.startswith('body_3')]:
        p = parts[n]; m = p.mesh; mat = m.visual.material if hasattr(m.visual, 'material') else None
        w = trimesh.Trimesh(m.vertices, m.faces, process=False); w.merge_vertices(digits_vertex=6)
        new, lg = give_way(w, glass)
        if os.environ.get('C8_WS', '1') == '1':
            ws = trimesh.util.concatenate([trimesh.Trimesh(q.mesh.vertices, q.mesh.faces, process=False) for k, q in parts.items() if k.startswith(('windshield_glass', 'windshield_seal'))])
            new, lg2 = give_behind(new, ws, pin=os.environ.get('C8_WS_PIN', '0') == '1', rings=int(os.environ.get('C8_WS_RINGS', '4')), near=float(os.environ.get('C8_WS_NEAR', '0.005'))); lg = dict(door_glass=lg, windshield=lg2)
        if mat is not None: new.visual = trimesh.visual.TextureVisuals(material=mat)
        p.set_mesh(new); log[n] = lg


def main(c5, dst, rep):
    tmp = tempfile.mkdtemp(prefix='c8_')
    c6r, c7r = os.path.join(tmp, 'C6R.glb'), os.path.join(tmp, 'C7R.glb')
    env = dict(os.environ, **C6_ENV)
    subprocess.check_call([sys.executable, os.path.join(HERE, 'f350_c6.py'), c5, c6r, os.path.join(tmp, 'c6r.json')], env=env)
    subprocess.check_call([sys.executable, os.path.join(HERE, 'f350_c7.py'), c6r, c7r, os.path.join(tmp, 'c7r.json')])
    parts, scene = geom.load(c7r)
    log = {}
    if os.environ.get('C8_MIRRORS') == '1': mirror_feet(parts, log)
    glog = {}
    if os.environ.get('C8_GLASS', '1') == '1': glass_clear(parts, glog)
    geom.save(parts, scene, dst)
    R = dict(steps=['f350_c6.py fold-safe ' + json.dumps(C6_ENV), 'f350_c7.py'] + (['mirror feet conform to the door skin'] if log else []),
             c6_routine=json.load(open(os.path.join(tmp, 'c6r.json'))).get('fold_safe'),
             c7_routine=json.load(open(os.path.join(tmp, 'c7r.json'))), mirror_feet=log, glass_clearance=glog,
             addresses=['F350-D003', 'F350-D004', 'F350-D007'] + (['F350-D005'] if log else []))
    json.dump(R, open(rep, 'w'), indent=1, default=float)
    print(json.dumps(log))


if __name__ == '__main__':
    main(*sys.argv[1:4])
