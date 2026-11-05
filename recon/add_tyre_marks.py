"""MF-T32: add tyre top/bottom and rim-lip marks to the G3 object record points and map the tyre/rim parameters to them.
Positions are the solved hub plus the already-reported radius/offset (y up), so no dimension value changes (MF-R002).
Idempotent. usage: python recon/add_tyre_marks.py"""
import json, os
r = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
OP = os.path.join(r, 'evidence/whole_truck_g3/f350_object_g3.json'); MP = os.path.join(r, 'recon/landmark_map.json')
O = json.load(open(OP)); L = json.load(open(MP)); P = O['points']
PH = {'2024': 'A', '2026': 'B'}
for y, ph in PH.items():
    A = json.load(open(os.path.join(r, f'evidence/whole_truck_g3/f350_g3_assembly_{y}.json')))['parameters']
    for wh in ('front', 'rear'):
        hub = P[f'{wh}_wheel_hub_{y}']['xyz_m']; rad = A[f'tyre_radius_{wh}_{y}']['value']; dy = A[f'tyre_centre_dy_{wh}_{y}']['value']
        spec = [(f'tyre_top_{wh}_{y}', hub[1] + dy + rad, f'top of the {wh} tyre tread above the hub, photo {ph}', f'tyre_top_{ph}'),
                (f'tyre_bottom_{wh}_{y}', hub[1] + dy - rad, f'lowest point of the {wh} tyre outline below the hub, photo {ph}', f'tyre_bottom_{ph}')]
        if wh == 'front': spec.append((f'rim_top_front_{y}', hub[1] + A[f'rim_radius_front_{y}']['value'], f'top of the front rim lip above the hub, photo {ph}', f'rim_top_{ph}'))
        for name, yy, what, mk in spec:
            P[name] = {'xyz_m': [hub[0], round(yy, 4), hub[2]], 'cov_m2': None, 'evidence': 'one_view_assumption', 'what': what, 'configuration': y,
                       'derived_from': 'fixtures/f350/global_marks_g3.json wheels.' + mk, 'observations': {ph: {'pixel_mark': mk}},
                       'assumptions': [{'why': 'marked in one photo; position is the solved hub plus the reported radius/offset (vertical only), depth and scale come from the joint solve and published wheelbase', 'sensitivity_cm': None}], 'centreline': False}
        for nm, lm in ((f'tyre_radius_{wh}_{y}', [f'{wh}_wheel_hub_{y}', f'tyre_top_{wh}_{y}', f'tyre_bottom_{wh}_{y}']),
                       (f'tyre_centre_dy_{wh}_{y}', [f'{wh}_wheel_hub_{y}', f'tyre_top_{wh}_{y}', f'tyre_bottom_{wh}_{y}'])):
            L['mapped_by_year'][nm] = {'landmarks': lm, 'confidence': 'clear', 'why': 'MF-T32: hub and tyre top/bottom marks are now points'}
    L['mapped_by_year'][f'rim_radius_front_{y}'] = {'landmarks': [f'front_wheel_hub_{y}', f'rim_top_front_{y}'], 'confidence': 'clear', 'why': 'MF-T32: hub and rim-lip mark are now points'}
for k in ('tyre_radius_front_*', 'tyre_radius_rear_*', 'tyre_centre_dy_front_*', 'tyre_centre_dy_rear_*', 'rim_radius_front_*'): L['unmapped'].pop(k, None)
json.dump(O, open(OP, 'w'), indent=1); json.dump(L, open(MP, 'w'), indent=1)
