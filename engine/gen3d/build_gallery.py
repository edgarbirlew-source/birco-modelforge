"""Collect generated jobs (+ their alignment/parts/compare outputs) into the Generator page's publish folder.
usage: python engine/gen3d/build_gallery.py JOBS_DIR ALIGN_ROOT PUBLISH_DIR
ALIGN_ROOT/<job>/ holds aligned.glb, parts.glb, compare.json, parts.json from align_segment.py (optional per job).
"""
import json, os, sys, base64, shutil
from PIL import Image

jobs, aroot, pub = sys.argv[1:4]
for d in ('m', 'img', 'data'):
    os.makedirs(os.path.join(pub, d), exist_ok=True)
REAL = {'REAL'}


def b64(src, dst):
    open(dst, 'w').write(base64.b64encode(open(src, 'rb').read()).decode())


def small(src, dst, w=640):
    im = Image.open(src).convert('RGB'); im.thumbnail((w, w)); im.save(dst, quality=85)


LABEL = {'triposr': 'TripoSR (MIT)', 'hunyuan3d_2': 'Hunyuan3D-2 (Tencent community licence)',
         'hunyuan3d_2mv': 'Hunyuan3D-2mv, multi-view (Tencent community licence)'}


def rows(c, label_gen):
    p, e, r = c['proportions_scale_free'], c['extent_after_fit_m'], c['roof_width_m']
    pp = c['per_reference_part_distance_cm']
    def part(*names):
        v = [pp[n]['median_cm'] for n in names if n in pp]
        return round(sum(v) / len(v), 1) if v else None
    R = [
        ['Width / length (scale-free)', p['generated']['W_over_L'], p['reference']['W_over_L'], 'raw generator output, before any fitting'],
        ['Height / length (scale-free)', p['generated']['H_over_L'], p['reference']['H_over_L'], 'raw generator output, before any fitting'],
        ['Length after fit (m)', e['generated_LxWxH'][0], e['reference_LxWxH'][0], 'one uniform scale fitted to G3'],
        ['Roof width (m)', round(r['generated'], 2) if r['generated'] else '—', round(r['reference'], 2) if r['reference'] else '—', 'top 15 cm of the cab zone'],
        ['Surface distance, median / p90 (cm)', f"{c['surface_distance_cm']['generated_to_reference']['median']} / {c['surface_distance_cm']['generated_to_reference']['p90']}", '—', 'generated surface to nearest G3 surface'],
        ['Cab (median cm to G3)', part('cab'), '—', ''],
        ['Hood and fenders (cm)', part('hood', 'fender_L', 'fender_R'), '—', 'continuity judged visually in Parts view'],
        ['Grille and headlights (cm)', part('grille', 'headlight_L', 'headlight_R'), '—', ''],
        ['Front bumper / bull-bar (cm)', part('front_bumper'), '—', ''],
        ['Wheels (cm)', part('wheel_FL', 'wheel_FR', 'wheel_RL', 'wheel_RR'), '—', ''],
        ['Doors (cm)', part('door_front_L', 'door_front_R', 'door_rear_L', 'door_rear_R'), '—', ''],
        ['Bed (cm)', part('bed'), '—', ''],
        ['Camper shell (cm)', part('camper_shell') if 'camper_shell' in pp else 'n/a (2026)', '—', ''],
    ]
    return {'rows': R, 'note': c['note']}


results = []
for jid in sorted(os.listdir(jobs)):
    d = os.path.join(jobs, jid); mp = os.path.join(d, 'out', 'meta.json')
    if not os.path.isfile(mp): continue
    meta = json.load(open(mp))
    if meta.get('status') != 'done': continue
    job = meta['job']; o = os.path.join(d, 'out')
    b64(os.path.join(o, 'mesh.glb'), os.path.join(pub, 'm', jid + '.glb.txt'))
    r = {'id': jid, 'model_label': LABEL.get(job['model'], job['model']),
         'input_kind': 'real' if job['source'].startswith('REAL') else 'ai', 'glb': 'm/%s.glb.txt' % jid,
         'config': '2026' if 'May 2026' in job['source'] and 'A (' not in job['source'] else '2024', 'photos': []}
    imgs = job.get('images') or list(job['views'].values())
    for i, f in enumerate(imgs):
        dst = 'img/%s_in%d.jpg' % (jid, i); small(os.path.join(d, f), os.path.join(pub, dst))
        r['photos'].append({'src': dst, 'caption': ('REAL photo' if r['input_kind'] == 'real' else 'AI-GENERATED image') + ' given to the model' + ((' as ' + [k for k, v in job['views'].items() if v == f][0]) if job.get('views') else '')})
    for f in sorted(os.listdir(o)):
        if f.startswith('input_seen'):
            dst = 'img/%s_%s.jpg' % (jid, f[:-4]); small(os.path.join(o, f), os.path.join(pub, dst))
            r['photos'].append({'src': dst, 'caption': 'what the model saw (background removed)'})
    tt = [f for f in sorted(os.listdir(o)) if f.startswith('turntable_')]
    if tt:
        ims = [Image.open(os.path.join(o, f)).convert('RGB') for f in tt]; w, h = ims[0].size
        sheet = Image.new('RGB', (w * len(ims), h), 'white')
        for i, im in enumerate(ims): sheet.paste(im, (i * w, 0))
        sheet.thumbnail((1600, 400)); dst = 'img/%s_turntable.jpg' % jid; sheet.save(os.path.join(pub, dst), quality=85)
        r['photos'].append({'src': dst, 'caption': "the model's own renders around the object (hidden sides predicted)"})
    r['thumb'] = r['photos'][0]['src']
    a = os.path.join(aroot, jid)
    if os.path.isdir(a):
        b64(os.path.join(a, 'aligned.glb'), os.path.join(pub, 'm', jid + '_aligned.glb.txt')); r['aligned'] = 'm/%s_aligned.glb.txt' % jid
        b64(os.path.join(a, 'parts.glb'), os.path.join(pub, 'm', jid + '_parts.glb.txt')); r['parts'] = 'm/%s_parts.glb.txt' % jid
        r['compare'] = rows(json.load(open(os.path.join(a, 'compare.json'))), r['model_label'])
        pj = json.load(open(os.path.join(a, 'parts.json'))); r['parts_info'] = {'count': len(pj['parts']), 'edit_test': pj['edit_test']}
    src = job['source']
    r['title'] = {'f350_A_single': 'F-350 from photo A', 'f350_B_single': 'F-350 from photo B'}.get(jid, jid.replace('_', ' '))
    if 'SHEET4L' in jid: r['title'] = 'F-350 from AI reference sheet, side views length-corrected'
    elif 'SHEET4' in jid: r['title'] = 'F-350 from AI reference sheet (4 views)'
    elif 'hy2mv' in jid: r['title'] = 'F-350 multi-view' + (' (AI sheets)' if r['input_kind'] == 'ai' else ' (photos A + B)')
    elif 'hy2' in jid: r['title'] = 'F-350 from photo A (Hunyuan3D-2)'
    r['meta'] = {'source': src, 'model': meta.get('model'), 'licence': meta.get('licence'), 'code': meta.get('code'),
                 'device': meta.get('device'), 'model load (s)': meta.get('model_load_s'), 'inference (s)': meta.get('inference_s'),
                 'mesh extraction (s)': meta.get('mesh_s'), 'total (s)': meta.get('total_s'), 'mesh': meta.get('mesh'),
                 'finished': meta.get('finished_utc'), 'inputs sha256': meta.get('inputs_sha256')}
    results.append(r)
order = ['f350_AB_hy2mv', 'f350_SHEET4L_hy2mv', 'f350_SHEET4_hy2mv', 'f350_A_hy2', 'f350_A_single', 'f350_B_single', 'f350_AIREF_hy2mv']
results.sort(key=lambda r: order.index(r['id']) if r['id'] in order else 99)
json.dump({'results': results}, open(os.path.join(pub, 'data', 'results_partial.json'), 'w'), indent=1)
print(len(results), 'results')
