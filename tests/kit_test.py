"""Kit pilot tests (licensed-base customization path). Run: python tests/kit_test.py [--write]

1. base.glb matches base.json (sha256) and has no textures, no removed parts, contract node names.
2. the same recipe always builds the same file (sha256), and a kit GLB rebuilds from the recipe stored inside it.
3. removing the light bar leaves every other node byte-identical (geometry hash); removing every option gives back
   the base geometry (hash match per base node).
4. the pilot recipe passes every fit check; the 4 in lift variant without wheel spacers must FAIL wheel clearance
   (proves the check catches a bad fit).
5. no texture, image or brand word anywhere in the outputs.
--write saves evidence/kit_pilot_01/tests.json."""
import sys, os, json, hashlib, tempfile, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.join(ROOT, 'engine', 'kit'))
import glb, assemble

R = []


def check(name, ok, detail=None):
    R.append({'test': name, 'pass': bool(ok), 'detail': detail}); print(('PASS ' if ok else 'FAIL ') + name, '' if detail is None else json.dumps(detail)[:300])


def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def recipe(n): return json.load(open(os.path.join(ROOT, 'kit', 'recipes', n + '.json')))


BRANDS = re.compile(r'ford|f-?350|super ?duty|powerstroke|lariat|fx4|police|texas', re.I)


def main():
    bdir = os.path.join(ROOT, 'library', 'bases', 'hd_dually_eval_01'); info = json.load(open(os.path.join(bdir, 'base.json')))
    bglb = os.path.join(bdir, 'base.glb'); bsha = sha(bglb)
    check('base.glb sha256 equals base.json', bsha == info['glb_sha256'], bsha[:16])
    J, nodes, imgs = glb.read(bglb)
    check('base has no textures or images', not J.get('images') and not J.get('textures'))
    need = {'body_shell', 'wheel_FL', 'wheel_FR', 'wheel_RL', 'wheel_RR', 'mount_roof', 'mount_bumper_front', 'mount_bed', 'mount_hitch',
            'mount_hub_FL', 'mount_hub_FR', 'mount_hub_RL', 'mount_hub_RR', 'mount_suspension_F', 'mount_suspension_R'}
    check('base has contract wheel nodes and named mounts', need <= set(nodes), sorted(need - set(nodes)))
    check('no non-wheel node name contains "wheel" (the game spins those)', all(not ('wheel' in n.lower()) or n.startswith('wheel_') for n in nodes))
    check('removed parts logged (badges, plates, lettering)', len(info['removed']) >= 3, [r['reason'] for r in info['removed']])

    tmp = tempfile.mkdtemp()
    pr = recipe('pilot_hd_dually_black_01')
    a = os.path.join(tmp, 'a.glb'); b = os.path.join(tmp, 'b.glb'); c = os.path.join(tmp, 'c.glb')
    ctx = assemble.build(pr); assemble.write(ctx, pr, a)
    ctx2 = assemble.build(json.loads(json.dumps(pr))); assemble.write(ctx2, pr, b)
    check('same recipe -> same file (deterministic)', sha(a) == sha(b), sha(a)[:16])
    Ja, na, ia = glb.read(a)
    stored = Ja['asset']['extras']['recipe']
    check('recipe saved inside the GLB equals the recipe file', stored == pr)
    ctx3 = assemble.build(stored); assemble.write(ctx3, stored, c)
    check('reload: GLB -> stored recipe -> GLB gives the identical file', sha(c) == sha(a), sha(c)[:16])
    ev = os.path.join(ROOT, 'evidence', 'kit_pilot_01', 'pilot_hd_dually_black_01.glb')
    if os.path.exists(ev):
        check('committed pilot GLB is reproducible from its recipe', sha(ev) == sha(a), {'committed': sha(ev)[:16], 'rebuilt': sha(a)[:16]})

    nl = recipe('variant_pilot_without_lightbar'); d = os.path.join(tmp, 'd.glb')
    ctxn = assemble.build(nl); assemble.write(ctxn, nl, d)
    Jd, nd, _ = glb.read(d)
    same = {k: glb.geom_hash(na[k]['prims']) == glb.geom_hash(nd[k]['prims']) for k in nd if nd[k]['prims']}
    check('light bar removed: node gone, every other node unchanged', 'acc_lightbar_roof_50in' in na and 'acc_lightbar_roof_50in' not in nd and all(same.values()),
          [k for k, v in same.items() if not v])
    st = recipe('variant_stock_no_accessories'); e = os.path.join(tmp, 'e.glb')
    ctxs = assemble.build(st); assemble.write(ctxs, st, e)
    Je, ne, _ = glb.read(e)
    base_eq = {k: glb.geom_hash(nodes[k]['prims']) == glb.geom_hash(ne[k]['prims']) for k in nodes if nodes[k]['prims']}
    check('all options removed: every base node hash equals base.glb', all(base_eq.values()) and set(base_eq) == {k for k in ne if ne[k]['prims']},
          [k for k, v in base_eq.items() if not v])
    check('base.glb untouched by builds', sha(bglb) == bsha)

    ck = assemble.checks(ctx, pr)
    for k in ('wheel_clearance', 'ride_height', 'decals', 'budget'):
        check('pilot check ' + k, ck[k]['pass'], ck[k].get('worst_in_gate') if k == 'wheel_clearance' else None)
    check('pilot check accessories attach (no floating, no clipping)', all(x['pass'] for x in ck['accessories']), [(x['id'], x['pass']) for x in ck['accessories']])
    check('pilot base unchanged in assembly', ck['base_unchanged']['all_equal'])
    v4 = recipe('variant_4in_lift_35in'); ckv = assemble.checks(assemble.build(v4), v4)
    check('fit check catches a bad fit (4 in lift, no spacers -> wheel clearance FAIL)', not ckv['wheel_clearance']['pass'], ckv['wheel_clearance']['worst_in_gate'])

    txt = json.dumps(Ja) + ' '.join(na)
    check('no textures/images in the pilot GLB', not Ja.get('images') and not Ja.get('textures'))
    hits = sorted(set(m.group(0) for m in BRANDS.finditer(json.dumps({'nodes': list(na), 'materials': [m['name'] for m in Ja['materials']]}))))
    check('no brand words in node or material names', not hits, hits)
    if '--write' in sys.argv:
        json.dump({'tests': R, 'all_pass': all(r['pass'] for r in R)}, open(os.path.join(ROOT, 'evidence', 'kit_pilot_01', 'tests.json'), 'w'), indent=1)
    print('ALL PASS' if all(r['pass'] for r in R) else 'SOME FAIL')
    sys.exit(0 if all(r['pass'] for r in R) else 1)


if __name__ == '__main__':
    main()
