"""Markdown table of the unseen-vehicle A/B results (evidence/apprentice_transfer/*_ab.json)."""
import json, glob, os, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'evidence', 'apprentice_transfer')
rows = ['| Vehicle | Rules | Open edges A → B | Knife-edge edges A → B | Needles A → B | Defect issues A → B | Repairs | Parts worse on any measure | Silhouette IoU vs input (A / B) | Time A / B (s) |', '|' + '---|' * 10]
for f in sorted(glob.glob(os.path.join(R, '*_ab.json'))) + sorted(glob.glob(os.path.join(R, 'rules_v1_*', '*_ab.json'))):
    r = json.load(open(f)); m = r['mesh_metrics']; v = 'v1 (7231c89)' if 'rules_v1' in f else 'v2'
    rep = [x for x in r['B']['repairs'] if x.get('moved', True) is not None and x.get('loops_filled', 1) != 0]
    iou = lambda d: '/'.join(f'{d[k]:.3f}' for k in ('front', 'side', 'top'))
    rows.append(f"| {r['vehicle']}{' (dev)' if r['vehicle'] == 'chevy' and v == 'v2' else ''} | {v} | {m['open_edges']['A']} → {m['open_edges']['B']} | {m['knife_edges']['A']} → {m['knife_edges']['B']} | "
                f"{m['needles']['A']} → {m['needles']['B']} | {r['A']['defects']} → {r['B']['defects']} | {len(rep)} parts | {len(r['parts_worse_by_metric'])} | "
                f"{iou(r['silhouette_iou_vs_input']['A'])} / {iou(r['silhouette_iou_vs_input']['B'])} | {r['A']['seconds']} / {r['B']['seconds']} |")
print('\n'.join(rows))
