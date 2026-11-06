"""GT40 missing-angle workflow tests.

    python tests/gt40_photoset_test.py [RUN_DIR INPUT_DIR]

Part A (always): slot validation and missing-angle logic on file lists; no models needed.
Part B (with a run of recon/photoset/run_gt40.py): acceptance criteria checked on the real outputs.
Colour is used here ONLY to evaluate the detector (is an accepted wheel actually a dark tyre, is a candidate an orange
body panel); the detector and its gates never look at colour.
"""
import json, os, sys, glob, hashlib
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, os.path.join(ROOT, 'recon'))
from photoset import slots

results = []
def ok(name, cond, detail=''):
    results.append({'name': name, 'pass': bool(cond), 'detail': str(detail)[:300]}); print('PASS' if cond else 'FAIL', name, detail)

NAMES = ['21_gt40_user_01_front.png', '21_gt40_user_01b_front_far.png', '21_gt40_user_02_front_left.png', '21_gt40_user_03_left.png',
         '21_gt40_user_03b_left.png', '21_gt40_user_04_rear_left.png', '21_gt40_user_04b_rear_left.png', '21_gt40_user_05_rear.png',
         '21_gt40_user_06_rear_right.png', '21_gt40_user_08_front_right.png', '21_gt40_user_08b_front_right.png']
RETAKE = 'Please photograph the vehicle directly from the right side, showing the entire car and both right-side wheels.'

# ---- A. missing-angle logic
r = slots.validate(NAMES, hash_files=False)
ok('A1 seven positions present', r['positions_present'] == ['01', '02', '03', '04', '05', '06', '08'], r['positions_present'])
ok('A2 photo 07 reported missing', r['positions_missing'] == ['07'] and r['missing'][0]['name'] == 'right', r['positions_missing'])
ok('A3 exact right-side retake request', r['retake_requests'] == [RETAKE], r['retake_requests'])
ok('A4 not reported complete', r['complete'] is False and r['status'] == 'PARTIAL_MISSING_POSITIONS', r['status'])
ok('A5 nothing substituted into 07', r['slots']['07'] == [] and 'none' in r['substitution'], r['slots']['07'])
ok('A6 all 11 available files processed', len(r['files_processed']) == 11, len(r['files_processed']))
ok('A7 right side only obliquely observed', slots.sides_covered(r)['right']['state'] == 'oblique_only', slots.sides_covered(r)['right'])
r2 = slots.validate(NAMES + ['21_gt40_user_07_right.png'], exclude={'21_gt40_user_07_right.png': 'owner: treat 07 as missing'}, hash_files=False)
ok('A8 withheld 07 stays missing and is listed as withheld', r2['positions_missing'] == ['07'] and r2['files_withheld'][0]['file'] == '21_gt40_user_07_right.png', r2['files_withheld'])
r3 = slots.validate(NAMES + ['21_gt40_user_07_right.png'], hash_files=False)
ok('A9 full set reports complete', r3['complete'] and r3['positions_missing'] == [], r3['status'])
r4 = slots.validate([], hash_files=False)
ok('A10 empty set: no crash, all eight missing, eight retake requests', len(r4['positions_missing']) == 8 and len(r4['retake_requests']) == 8 and not r4['complete'], r4['status'])
r5 = slots.validate(['IMG_0001.jpg', '21_gt40_user_03_left.png'], hash_files=False)
ok('A11 unnamed file is unassigned, not guessed into a position', r5['files_unassigned'][0]['file'] == 'IMG_0001.jpg' and r5['positions_present'] == ['03'], r5['files_unassigned'])
r6 = slots.validate(['21_gt40_user_07_left.png'], hash_files=False)
ok('A12 position/label conflict is recorded, file stays at its numbered position', r6['label_conflicts'] and r6['positions_present'] == ['07'], r6['label_conflicts'])
V2 = '21_gt40_user_07_right_v2.png'
r7 = slots.validate(NAMES + ['21_gt40_user_07_right.png', V2], hash_files=False)
ok('A13 retake v2 supersedes the old 07 and completes the set', r7['complete'] and r7['slots']['07'][0]['file'] == V2 and len(r7['slots']['07']) == 1
   and [f['file'] for f in r7['files_superseded']] == ['21_gt40_user_07_right.png'] and len(r7['files_processed']) == 12, (r7['files_superseded'], r7['status']))
r8 = slots.validate(NAMES + ['21_gt40_user_07_right.png', V2], exclude={V2: 'withheld'}, hash_files=False)
ok('A14 withholding the retake falls back to the older shot, never to nothing silently', r8['slots']['07'][0]['file'] == '21_gt40_user_07_right.png' and r8['files_withheld'][0]['file'] == V2, r8['slots']['07'])

# ---- B. acceptance on a real run
if len(sys.argv) >= 3:
    import numpy as np, cv2
    run, inp = sys.argv[1], sys.argv[2]; rep = json.load(open(os.path.join(run, 'report.json')))
    man = json.load(open(os.path.join(ROOT, 'fixtures', 'gt40', 'inputs_manifest.json')))['files']
    full = '07' not in rep['run']['treat_missing'].split(',')     # full 8-angle run vs the 07-withheld run
    if full:
        ok('B1 all eight positions processed from 12 photos (old 07 superseded)', rep['slots']['positions_present'] == sorted(slots.BY_ID) and len(rep['slots']['files_processed']) == 12 and len(rep['cameras']) == 12
           and any(c['pos'] == '07' for c in rep['cameras']) and [f['file'] for f in rep['slots']['files_superseded']] == ['21_gt40_user_07_right.png'], len(rep['cameras']))
        ok('B2 nothing missing, no retake requested', rep['slots']['positions_missing'] == [] and rep['slots']['retake_requests'] == [] and not any(f['state'] == 'MISSING' for f in rep['photo_flags']))
        ok('B3 completion claimed only with every position solved, and nothing mirrored', rep['status'] == 'COMPLETE' and rep['completion_claimed'] is True and rep['mirrored'] is False, rep['status'])
    else:
        ok('B1 seven positions processed from 11 photos', rep['slots']['positions_present'] == ['01', '02', '03', '04', '05', '06', '08'] and len(rep['slots']['files_processed']) == 11 and len(rep['cameras']) == 11, len(rep['cameras']))
        ok('B2 missing photo 07 explicitly reported with retake request', rep['slots']['positions_missing'] == ['07'] and RETAKE in rep['slots']['retake_requests'] and any(f['state'] == 'MISSING' for f in rep['photo_flags']))
        ok('B3 run does not claim completion', rep['status'] == 'PARTIAL' and rep['completion_claimed'] is False, rep['status'])
    au = rep['feature_correspondences']['background_audit']
    ok('B4 background contributes zero camera correspondences', au['background_correspondences_total'] == 0 and all(v['outside_vehicle_mask'] == 0 for v in au['per_image'].values()), au['background_correspondences_total'])
    ok('B5 background objects found and excluded in every photo', all(len(s['excluded_instances']) >= 1 for s in rep['segmentation']), [len(s['excluded_instances']) for s in rep['segmentation']])
    # B6/B7 detector evaluation (colour used only here)
    orange_acc, orange_cands, dark_fail = 0, 0, []
    for w in rep['wheels']:
        img = cv2.imread(os.path.join(inp, w['file'])); hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        def frac(box, test):
            x1, y1, x2, y2 = [int(v) for v in box]; c = hsv[max(0, y1):y2, max(0, x1):x2].reshape(-1, 3); return float(test(c).mean()) if len(c) else 0
        is_orange = lambda c: (c[:, 0] >= 5) & (c[:, 0] <= 22) & (c[:, 1] > 120) & (c[:, 2] > 120)
        is_dark = lambda c: c[:, 2] < 70
        for a in w['accepted']:
            if frac(a['tire_box'], is_orange) > 0.5: orange_acc += 1
            if frac(a['tire_box'], is_dark) < 0.15: dark_fail.append((w['file'], a['tire_box']))
        for c in w['rejected'] + w['ambiguous_not_accepted']:
            if frac(c.get('box', c.get('tire_box')), is_orange) > 0.5: orange_cands += 1
    ok('B6 orange nose/body panels produce zero accepted wheel detections', orange_acc == 0, f'accepted orange-dominated boxes: {orange_acc}; orange-dominated candidates seen and not accepted: {orange_cands}')
    ok('B7 every accepted wheel box contains tyre (dark) pixels', not dark_fail, dark_fail)
    ok('B8 every camera has reprojection error and confidence', all(c['reproj_mean_px'] is not None and c['confidence'] in ('high', 'medium', 'low') and c['iou_after'] > 0 for c in rep['cameras']), [(c['file'][13:-4], round(c['reproj_mean_px'] or -1), c['confidence']) for c in rep['cameras']])
    ok('B9 look-alike correspondences rejected by the pose check', any(c['pair_verdict'].startswith('rejected') for c in rep['feature_correspondences']['pose_consistency_check']))
    pf = rep['final_model']['provenance_faces']
    if full:
        ok('B10 full model: GLB written, no face labelled as inferred from the mirror', rep['final_model']['file'] == 'gt40_reconstruction.glb' and os.path.getsize(os.path.join(run, rep['final_model']['file'])) > 100000
           and pf['right_flank_oblique_plus_mirror'] + pf['right_flank_mirror_only'] == 0 and pf['observed'] > 0, pf)
    else:
        ok('B10 usable partial model: GLB written, right flank marked unverified', os.path.getsize(os.path.join(run, rep['final_model']['file'])) > 100000 and pf['right_flank_oblique_plus_mirror'] + pf['right_flank_mirror_only'] > 0, pf)
    import trimesh
    m = trimesh.load(os.path.join(run, rep['final_model']['file']), force='mesh'); e = m.extents / 0.0254
    ok('B11 final model sized to accepted spec (L 164.5, W 70.0, H 40.5 in, +-0.5 in)', sorted(np.round(e, 1)) and all(min(abs(x - v) for x in e) < 0.5 for v in (164.5, 70.0, 40.5)), np.round(e, 1).tolist())
    ok('B12 measured vs spec reported for length, width, height, wheelbase', all(k in rep['measured_vs_spec'] for k in ('length', 'width', 'height', 'wheelbase')), rep['measured_vs_spec'])
    ok('B13 input photos unchanged (sha256 = manifest)', all(hashlib.sha256(open(os.path.join(inp, f), 'rb').read()).hexdigest() == man[f]['sha256'] for f in man if os.path.exists(os.path.join(inp, f))))
    # B15 adversarial: hand-placed nose/tail panel boxes, scored as if the detector had called them 'Tire' at 0.95
    from photoset import segment, wheels as W
    cases = {'21_gt40_user_01_front.png': ('01', lambda x1, y1, x2, y2: [x1 + .38 * (x2 - x1), y1 + .70 * (y2 - y1), x1 + .62 * (x2 - x1), y1 + .95 * (y2 - y1)]),
             '21_gt40_user_03_left.png': ('03', lambda x1, y1, x2, y2: [x1, y1 + .55 * (y2 - y1), x1 + .10 * (x2 - x1), y1 + .90 * (y2 - y1)]),
             '21_gt40_user_02_front_left.png': ('02', lambda x1, y1, x2, y2: [x1, y1 + .55 * (y2 - y1), x1 + .12 * (x2 - x1), y1 + .95 * (y2 - y1)]),
             '21_gt40_user_08_front_right.png': ('08', lambda x1, y1, x2, y2: [x2 - .12 * (x2 - x1), y1 + .60 * (y2 - y1), x2, y1 + .95 * (y2 - y1)]),
             '21_gt40_user_05_rear.png': ('05', lambda x1, y1, x2, y2: [x1 + .40 * (x2 - x1), y1 + .70 * (y2 - y1), x1 + .60 * (x2 - x1), y1 + .95 * (y2 - y1)])}
    acc = []
    for f, (pos, mk) in cases.items():
        sg = segment.segment(os.path.join(inp, f)); box = mk(*sg['subject']['bbox'])
        why = W.gate('Tire', 0.95, box, sg, pos, sg['size']); acc.append((f[13:-4], why[:1]))
        if not why: acc.append(('ACCEPTED', f))
    ok('B15 synthetic nose/tail-panel candidates at 0.95 confidence are rejected by the gates', not any(a[0] == 'ACCEPTED' for a in acc), acc)
    ok('B14 renders sheets exist (8 orbit angles; 8 photos beside same-camera renders)', all(os.path.exists(os.path.join(run, f)) for f in ('renders_8_angles.jpg', 'renders_vs_photos.jpg')))

n = sum(r['pass'] for r in results); print(f'{n}/{len(results)} passed')
if len(sys.argv) >= 4: json.dump(results, open(sys.argv[3], 'w'), indent=1)
sys.exit(0 if n == len(results) else 1)
