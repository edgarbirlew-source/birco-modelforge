"""MF-KATHY2b acceptance: supercar fixtures + fixed ortho cameras (owner order 0650, pilot 02_supercar).

Always checks the committed fixtures (the renderings themselves are not in git).
If MF_SUPERCAR_DIR points at a folder holding the six renderings, it also re-solves the cameras from the
images and checks they match fixtures/supercar/cameras.json.
usage: python tests/kathy_supercar_test.py
"""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
FX = os.path.join(ROOT, 'fixtures', 'supercar')
SLOTS = ['01_front', '02_rear', '03_left', '04_right', '05_top', '06_underside']
fails = []


def check(ok, msg):
    print(('PASS ' if ok else 'FAIL ') + msg)
    if not ok:
        fails.append(msg)


man = json.load(open(os.path.join(FX, 'inputs_manifest.json')))
slots = {f['slot']: f for f in man['files']}
check(all(s in slots for s in SLOTS), 'manifest has the 6 view slots')
check('INTACT_SHEET' in slots and 'DAMAGE_SHEET' in slots, 'manifest has the intact and damage sheets')
check(all(re.fullmatch(r'[0-9a-f]{64}', f['sha256']) for f in man['files']), 'every input has a sha256')

dims = json.load(open(os.path.join(FX, 'accepted_dimensions.json')))
wb = dims.get('assumed', {}).get('wheelbase', {})
check(wb.get('value_in', 0) > 0 and wb.get('basis', '').startswith('assumed'), 'wheelbase present and labelled assumed')
check(not dims.get('accepted'), 'nothing claims owner acceptance')

cam = json.load(open(os.path.join(FX, 'cameras.json')))
V = cam['views']
check(sorted(V) == sorted(SLOTS), 'cameras.json has exactly the 6 slots')
for s in SLOTS:
    c = V[s]['camera']
    check(c['type'] == 'orthographic' and c['ortho_width_m'] > 0 and c['ortho_height_m'] > 0, f'{s}: ortho camera with a size')
    d, u, r = c['look_dir'], c['image_up'], c['image_right']
    cross = [d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0]]
    check(cross == r and sum(a * b for a, b in zip(d, u)) == 0, f'{s}: camera axes orthogonal and right-handed')
    check(V[s]['sha256'] == slots[s]['sha256'], f'{s}: camera solved from the hashed input')
for s, nose in (('03_left', 'image left'), ('04_right', 'image right')):
    w = V[s].get('wheels_px', [])
    check(len(w) == 2, f'{s}: two wheel centres found')
    if len(w) == 2:
        f, r = V[s]['wheel_front_px'], V[s]['wheel_rear_px']
        check((f['x'] < r['x']) == (nose == 'image left'), f'{s}: front wheel on the nose side')
        check(abs(f['y'] - r['y']) <= 6, f'{s}: wheel centres level (dy {abs(f["y"] - r["y"]):.1f} px)')
ratio = V['03_left']['px_per_m'] / V['04_right']['px_per_m']
check(abs(ratio - 1) <= 0.05, f'left/right scale within 5 % (ratio {ratio:.4f})')
check(cam['side_scale_ok_within_5pct'] is True, 'solver flags the side scales as agreeing')
dm = cam['derived_m']
check(3.5 < dm['length'] < 5.5 and 0.25 < dm['wheel_centre_height'] < 0.5, f'derived sizes plausible for a supercar {dm}')

src = os.environ.get('MF_SUPERCAR_DIR')
if src:
    from recon.kathy.ortho_cameras import solve
    again = solve('supercar', src)
    for s in SLOTS:
        check(again['views'][s]['px_per_m'] == V[s]['px_per_m'], f'{s}: re-solve from the renderings matches cameras.json')
else:
    print('SKIP re-solve from images (set MF_SUPERCAR_DIR to the folder holding the six renderings)')

print(f'{len(fails)} failed' if fails else 'ALL PASS')
sys.exit(1 if fails else 0)
