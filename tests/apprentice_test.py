"""Apprentice rules: one planted defect per rule (detected, and repaired where the rule repairs), plus F-350 origin
cases when the candidate files are given. Synthetic scenes are boxes in metres, y up.
usage: python tests/apprentice_test.py [out.json] [--f350 C5.glb C6.glb]"""
import sys, os, json, time
import numpy as np, trimesh
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from engine.apprentice import rules as R, geom
from engine.apprentice.geom import Part
from engine.apprentice.pipeline import run

results = []
def ok(name, cond, detail=''):
    results.append(dict(name=name, status='PASS' if cond else 'FAIL', detail=str(detail)[:300])); print('PASS' if cond else 'FAIL', name, detail)

def box(ext, at, name, sub=0):
    m = trimesh.creation.box(ext)
    for _ in range(sub): m = m.subdivide()
    return Part(name, m.apply_translation(at))

def cats(issues, rule): return [i for i in issues if i['rule'] == rule and i['severity'] == 'defect']

# MF-R006 open boundary: a box with one face pair removed, filled
p = box([0.05, 0.05, 0.05], [0, 0, 0], 'panel'); m = p.mesh.copy(); m.update_faces(np.arange(len(m.faces)) > 1); p.set_mesh(m)
parts = {'panel': p}; iss = R.r006_open(parts)
ok('R006 detects a 0.2 m perimeter hole', len(iss) == 1 and iss[0]['repairable'], iss and iss[0]['measure'])
R.fix_r006(parts, iss); ok('R006 fills it', not R.r006_open(parts))

# MF-R007 degenerate faces removed without opening the surface
p = box([0.2, 0.2, 0.2], [0, 0, 0], 'panel'); m = p.mesh; m = trimesh.Trimesh(m.vertices, np.vstack([m.faces, [[0, 0, 1]]]), process=False); p.set_mesh(m)
parts = {'panel': p}; iss = R.r007_degenerate(parts)
ok('R007 detects a collapsed face', any(i['category'] == 'degenerate_faces' for i in iss))
R.fix_r007(parts, iss); ok('R007 removes it, still closed', not any(i['category'] == 'degenerate_faces' for i in R.r007_degenerate(parts)) and parts['panel'].welded.is_watertight)

# MF-R008 floating fragment: a 2 cm triangle 10 cm away from its part; and a touching piece that must stay
big = trimesh.creation.box([0.5, 0.5, 0.5]); tri_far = trimesh.Trimesh([[0.35, 0, 0], [0.37, 0, 0], [0.35, 0.02, 0]], [[0, 1, 2]])
tri_touch = trimesh.Trimesh([[0.25, 0, 0], [0.27, 0, 0], [0.25, 0.02, 0]], [[0, 1, 2]])
parts = {'trim': Part('trim', trimesh.util.concatenate([big, tri_far, tri_touch]))}
iss = R.r008_floating(parts)
ok('R008 flags only the free-floating piece', len(iss) == 1 and abs(iss[0]['where'][0] - 0.357) < 0.01, [i['where'] for i in iss])
R.fix_r008(parts, iss); ok('R008 removes it, keeps the touching piece', len(parts['trim'].welded.split(only_watertight=False, repair=False)) == 2)

# MF-R009 overlap, both directions; the hidden part gives way
cover = box([0.6, 0.04, 0.6], [0, 0.30, 0], 'cover', 2)        # visible panel on top
housing = box([0.3, 0.4, 0.3], [0, 0.105, 0], 'housing', 2)   # hidden housing, top at 0.305: 25 mm into the cover (bottom 0.28)
parts = {'cover': cover, 'housing': housing}
iss = R.r009_overlap(parts)
ok('R009 finds a 25 mm overlap', len(iss) == 1 and 20 < iss[0]['measure']['depth_mm'] < 30, iss and iss[0]['measure'])
ok('R009 picks the less visible part to move', iss and iss[0]['mover'] == 'housing', iss and iss[0]['mover'])
log = R.fix_r009(parts, iss)
ok('R009 clears it, cover untouched', not R.r009_overlap(parts) and parts['cover'].ghash() == cover.ghash() and parts['housing'].welded.is_watertight, log)
iss = R.r009_overlap({'cover': cover, 'housing': box([0.3, 0.4, 0.3], [0, 0.105, 0], 'housing', 2)}, locked=['housing'])
ok('R009 never moves a locked part', iss and iss[0]['mover'] == 'cover')

# MF-R010 inverted closed part
p = box([0.2, 0.2, 0.2], [0, 0, 0], 'panel'); m = p.mesh.copy(); m.invert(); p.set_mesh(m); parts = {'panel': p}
iss = R.r010_inverted(parts); R.fix_r010(parts, iss)
ok('R010 detects and flips', len(iss) == 1 and parts['panel'].welded.volume > 0)

# MF-R011 see-through slot between two panels, seen from the front (-z)
L = box([0.6, 0.6, 0.4], [-0.33, 0.6, 0], 'panel_L'); Rr = box([0.6, 0.6, 0.4], [0.33, 0.6, 0], 'panel_R')
back = box([1.3, 0.6, 0.05], [0, 0.6, 1.0], 'back')       # something behind, so the slot reads as a deep pocket
iss = [i for i in R.r011_gaps({'panel_L': L, 'panel_R': Rr, 'back': back}, views=('front',)) if i['severity'] == 'defect']
ok('R011 finds the 6 cm slot between panels', any(set(i['parts']) >= {'panel_L', 'panel_R'} for i in iss), [(i['category'], i['parts']) for i in iss])
closed = box([1.26, 0.6, 0.4], [0, 0.6, 0], 'panel')
ok('R011 quiet on a closed front', not [i for i in R.r011_gaps({'panel': closed, 'back': back}, views=('front',)) if i['severity'] == 'defect'])

# MF-R012 knife edge: a thin flap folded back on itself
v = np.array([[0, 0, 0], [0.1, 0, 0], [0, 0.1, 0], [0.1, 0.1, 0], [0, 0.1, 0.005], [0.1, 0.1, 0.005]], float)
flap = trimesh.Trimesh(v, [[0, 1, 2], [1, 3, 2], [2, 3, 4], [3, 5, 4]], process=False)
v2 = v.copy(); v2[4:, 2] = 0; v2[4:, 1] = 0.0                     # fold the second strip back down over the first
iss = R.r012_knife({'trim': Part('trim', trimesh.Trimesh(v2 + [0, 0, 0.0], [[0, 1, 2], [1, 3, 2], [2, 3, 4], [3, 5, 4]], process=False))})
ok('R012 flags a sheet folded back on itself', len(iss) >= 1, [i['measure'] for i in iss])
ok('R012 quiet on a flat sheet', not R.r012_knife({'trim': Part('trim', trimesh.creation.box([0.3, 0.3, 0.3]))}))

# MF-R013 unwanted change restored; change inside the change set kept
base = {'hood': box([1, 0.05, 1], [0, 1, 0], 'hood'), 'grille': box([1, 0.4, 0.05], [0, 0.7, -0.5], 'grille')}
new = {'hood': box([1, 0.05, 1], [0, 1.02, 0], 'hood'), 'grille': box([1, 0.45, 0.05], [0, 0.7, -0.5], 'grille')}
iss = R.r013_unchanged(new, baseline=base, change_set=['hood*'])
ok('R013 flags the grille changed outside the change set', [i['parts'] for i in iss] == [['grille']])
R.fix_r013(new, iss, baseline=base)
ok('R013 restores it; the hood change stays', new['grille'].ghash() == base['grille'].ghash() and new['hood'].ghash() != base['hood'].ghash())

# MF-R014 mirrored pair
a = box([0.1, 0.1, 0.1], [-0.5, 1, 0], 'mirror_L'); b = box([0.1, 0.1, 0.1], [0.5, 1, 0], 'mirror_R'); c = box([0.1, 0.16, 0.1], [0.5, 1, 0], 'mirror_R')
ok('R014 quiet on a true mirror pair', not R.r014_symmetry({'mirror_L': a, 'mirror_R': b}))
ok('R014 flags a 3 cm asymmetry', len(R.r014_symmetry({'mirror_L': a, 'mirror_R': c})) == 1)

# MF-R016 a mirror head 2 cm off its door is not attached; touching it is
door = box([0.05, 1, 1], [1, 1, 0], 'door'); head_off = box([0.1, 0.2, 0.2], [1.095, 1.2, 0], 'mirror_R'); head_on = box([0.1, 0.2, 0.2], [1.075, 1.2, 0], 'mirror_R')
body = box([1.95, 1, 1], [0, 1, 0], 'body')     # the door sits on the body
ok('R016 flags a detached mirror', [i['parts'] for i in R.r016_detached({'body': body, 'door': door, 'mirror_R': head_off})] == [['mirror_R']])
ok('R016 quiet when mounted', not R.r016_detached({'body': body, 'door': door, 'mirror_R': head_on}))

# whole pipeline on a synthetic scene: overlap + hole + baseline restore, report shape
d = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out', 'apprentice_test'); os.makedirs(d, exist_ok=True)
sc = trimesh.Scene(); sc.add_geometry(box([0.6, 0.04, 0.6], [0, 0.30, 0], 'cover', 2).mesh, node_name='cover', geom_name='cover')
hm = box([0.3, 0.4, 0.3], [0, 0.105, 0], 'housing', 2).mesh; sc.add_geometry(hm, node_name='housing', geom_name='housing'); sc.export(os.path.join(d, 'in.glb'))
rep = run(os.path.join(d, 'in.glb'), os.path.join(d, 'out.glb'), os.path.join(d, 'rep.json'))
ok('pipeline: overlap gone after, report lists it before', rep['counts']['defects_after'] < rep['counts']['defects_before'] and
   any(s['rule'] == 'MF-R009' for s in rep['before']) and not any(s['rule'] == 'MF-R009' for s in rep['after']), rep['counts'])
ok('pipeline: no blended score in the report', not any('score' in k for k in rep))

# F-350 origin cases (the defects the rules were derived from)
if '--f350' in sys.argv:
    c5, c6 = sys.argv[sys.argv.index('--f350') + 1:sys.argv.index('--f350') + 3]
    P5, _ = geom.load(c5); P6, _ = geom.load(c6)
    o5 = R.r009_overlap(P5); deep = sorted(round(i['measure']['depth_mm']) for i in o5)
    ok('F350 origin: R009 finds C5 lamp 19/20 mm, brake frame 25 mm, exhaust 55 mm', deep == [19, 20, 25, 55], deep)
    o6 = R.r009_overlap(P6); ok('F350: only the exhaust overlap is left on C6', [sorted(i['parts']) for i in o6] == [['exhaust_484f0c', 'underside']])
    log = R.fix_r009(P5, [i for i in o5 if i['repairable']])
    lamp = [l for l in log if l.get('moved', '') and l['moved'].startswith('light_head')]
    ok('F350: R009 lowers both lamp housings under the fender (C6 fixed this by hand)', len(lamp) == 2 and all(l['quality']['open_loops'] == 0 for l in lamp), lamp)
    g = R.r011_gaps(P5, views=('front',)); g6 = R.r011_gaps(P6, views=('front',))
    near = lambda gg: [i for i in gg if i['severity'] == 'defect' and 0.55 < abs(i['where'][0]) < 1.0 and 0.35 < i['where'][1] < 0.6]
    ok('F350 origin: R011 finds C5 lamp slot/pocket area, fewer on C6', len(near(g)) > len(near(g6)), (len(near(g)), len(near(g6))))
    ok('F350 origin: R008 does not flag C6 window frame pieces (weld lesson)', not [i for i in R.r008_floating(P6) if i['parts'] == ['window_frames']])

print(sum(r['status'] == 'PASS' for r in results), '/', len(results), 'pass')
if len(sys.argv) > 1 and sys.argv[1].endswith('.json'): json.dump(results, open(sys.argv[1], 'w'), indent=1)
sys.exit(0 if all(r['status'] == 'PASS' for r in results) else 1)
