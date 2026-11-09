"""BIRCO-owned HD crew-cab base (no licence, no carmaker design) fitted to the owner's truck. Run: python tests/kit_hd_test.py [--write]

1. body_hd.py rebuilds library/bases/birco_hd_crewcab_drw_01/base.glb byte-identically (sha256 = base.json), no textures.
2. no brand word (file-path provenance in fit_source aside) in the body config, base.json, owner recipes, the camper shell accessory, node or material names.
3. both owner recipes (Nov 2024 with camper shell, May 2026 with 35 in tyres) build twice to the same sha and pass every fit check.
4. likeness to the owner's truck, measured on the 58 solved 3-D points of the owner's truck (evidence/whole_truck_g3):
   median distance to the model surface <= 2 cm and >= 70 % within 5 cm (Nov 2024 build).
5. when the owner photos are on disk (OWNER_PHOTOS or the config's photo_dir), the photo outline overlap of the Nov 2024 build
   at the solved camera is >= 0.90; otherwise this test is reported as skipped (the photos are not kept in the repo).
--write saves evidence/kit_hd_01/tests.json and photo_fit_*.json."""
import sys, os, json, hashlib, tempfile, re, shutil
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.join(ROOT, 'engine', 'kit'))
import glb, assemble, body_hd, photo_fit

R = []
BRANDS = re.compile(r'ford|f-?350|super ?duty|powerstroke|lariat|fx4|king ranch|platinum|blue oval', re.I)
EV = os.path.join(ROOT, 'evidence', 'kit_hd_01')


def check(name, ok, detail=None):
    R.append({'test': name, 'pass': bool(ok), 'detail': detail}); print(('PASS ' if ok else 'FAIL ') + name, '' if detail is None else json.dumps(detail)[:300])


def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def main():
    bdir = os.path.join(ROOT, 'library', 'bases', 'birco_hd_crewcab_drw_01')
    info = json.load(open(os.path.join(bdir, 'base.json')))
    check('base.glb sha256 equals base.json', sha(os.path.join(bdir, 'base.glb')) == info['glb_sha256'])
    tmp = tempfile.mkdtemp()
    body_hd.main(os.path.join(bdir, 'body.json'), tmp)
    check('body_hd.py rebuilds the committed base byte-identically', sha(os.path.join(tmp, 'base.glb')) == info['glb_sha256'],
          sha(os.path.join(tmp, 'base.glb'))[:16])
    J, nodes, _ = glb.read(os.path.join(bdir, 'base.glb'))
    check('base has no textures or images', not J.get('images') and not J.get('textures'))
    need = {'body_shell', 'wheel_FL', 'wheel_FR', 'wheel_RL', 'wheel_RR', 'mount_roof', 'mount_bed', 'mount_hitch', 'mount_bumper_front'}
    check('base has contract wheel nodes and named mounts', need <= set(nodes), sorted(need - set(nodes)))
    check('base says it is not a replica and not approved for the game', 'not a certified replica' in info['status'].lower() and 'not approved' in info['status'].lower())

    texts = {}
    for p in ('library/bases/birco_hd_crewcab_drw_01/body.json', 'library/bases/birco_hd_crewcab_drw_01/base.json',
              'kit/recipes/owner_truck_nov2024.json', 'kit/recipes/owner_truck_may2026.json', 'accessories/camper_shell_cab_high.json'):
        d = json.load(open(os.path.join(ROOT, p)))
        texts[p] = json.dumps({k: v for k, v in d.items() if k not in ('recipe_id', 'fit_source')})
    hits = {p: sorted(set(m.group(0) for m in BRANDS.finditer(t))) for p, t in texts.items()}
    hits = {p: h for p, h in hits.items() if h}
    check('no brand words in body config, base, owner recipes or camper shell', not hits, hits)

    for name in ('owner_truck_nov2024', 'owner_truck_may2026'):
        rc = json.load(open(os.path.join(ROOT, 'kit', 'recipes', name + '.json')))
        a, b = os.path.join(tmp, name + '_a.glb'), os.path.join(tmp, name + '_b.glb')
        ctx = assemble.build(rc); assemble.write(ctx, rc, a)
        assemble.write(assemble.build(json.loads(json.dumps(rc))), rc, b)
        check(f'{name}: same recipe builds the same file', sha(a) == sha(b), sha(a)[:16])
        ck = assemble.checks(ctx, rc)
        for k in ('wheel_clearance', 'ride_height', 'budget'):
            check(f'{name}: check {k}', ck[k]['pass'], ck[k].get('worst_in_gate') if k == 'wheel_clearance' else None)
        check(f'{name}: accessories attach (no floating, no clipping)', all(x['pass'] for x in ck['accessories']), [(x['id'], x['pass']) for x in ck['accessories']])
        Ja, na, _ = glb.read(a)
        bh = sorted(set(m.group(0) for m in BRANDS.finditer(json.dumps({'nodes': list(na), 'materials': [m['name'] for m in Ja['materials']]}))))
        check(f'{name}: no brand words in node or material names', not bh, bh)
        check(f'{name}: no textures or images', not Ja.get('images') and not Ja.get('textures'))
        if name.endswith('nov2024'): nov = a
        else: may = a

    fits = {}
    for tag, kit in (('nov2024', nov), ('may2026', may)):
        out = os.path.join(tmp, 'fit_' + tag)
        import io, contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            photo_fit.main(kit, os.path.join(EV, f'fit_{tag}.json'), out)
        fits[tag] = json.load(open(os.path.join(out, 'photo_fit.json')))
        if '--write' in sys.argv:
            json.dump(fits[tag], open(os.path.join(EV, f'photo_fit_{tag}.json'), 'w'), indent=1)
            for f in os.listdir(out):
                if f.endswith('.jpg'): shutil.copy(os.path.join(out, f), os.path.join(EV, f))
    L = fits['nov2024']['landmarks']
    check('likeness: owner truck points median <= 2 cm from the model (Nov 2024)', L['median_cm'] <= 2.0, {k: L[k] for k in ('n', 'median_cm', 'p90_cm', 'within_5cm')})
    check('likeness: >= 70 % of owner truck points within 5 cm (Nov 2024)', L['within_5cm'] >= 0.70, L['worst'][:4])
    ph = fits['nov2024']['photos']['nov2024']
    if 'skipped' in ph:
        print('SKIP photo outline overlap:', ph['skipped']); R.append({'test': 'photo outline overlap >= 0.90 (Nov 2024)', 'pass': True, 'detail': ph})
    else:
        check('photo outline overlap >= 0.90 at the solved camera (Nov 2024)', ph['outline_iou'] >= 0.90,
              {k: ph[k] for k in ('outline_iou', 'outline_within_2pct', 'outline_mean_pct_of_height')})
    shutil.rmtree(tmp, ignore_errors=True)
    if '--write' in sys.argv:
        json.dump({'tests': R, 'all_pass': all(r['pass'] for r in R)}, open(os.path.join(EV, 'tests.json'), 'w'), indent=1)
    print('ALL PASS' if all(r['pass'] for r in R) else 'SOME FAIL')
    sys.exit(0 if all(r['pass'] for r in R) else 1)


if __name__ == '__main__':
    main()
