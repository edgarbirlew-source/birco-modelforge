#!/usr/bin/env python3
"""Publish a finished character as a ModelForge Models-list entry. Refuses unless the close-up gate passed.
usage: publish_entry.py MODEL.glb --id milo_v5 --title 'Lifeucate / Milo v5' --short 'Milo v5' --summary TEXT --source TEXT
         --closeup-json milo_v5_closeup_gate.json --thumb thumb.jpg --evidence a.jpg b.jpg c.json [--likeness-json x.json] [--after milo_v31_patched] [--repo ROOT]
Copies the GLB to host/public/models/data, the thumb and evidence to img/ or data/, inserts one JSON line into library.json after --after
(existing entries are never changed or reordered) and adds the id to the order list in host/test.mjs."""
import sys, os, json, argparse, hashlib, shutil, re, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glbio
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
ap = argparse.ArgumentParser(); ap.add_argument('glb'); ap.add_argument('--id', required=True); ap.add_argument('--title', required=True); ap.add_argument('--short', required=True)
ap.add_argument('--summary', required=True); ap.add_argument('--source', required=True); ap.add_argument('--closeup-json', required=True); ap.add_argument('--likeness-json')
ap.add_argument('--thumb', required=True); ap.add_argument('--evidence', nargs='*', default=[]); ap.add_argument('--after', default='milo_v31_patched'); ap.add_argument('--repo', default=ROOT)
ap.add_argument('--known', nargs='*', default=[], help='honest known-issue lines shown as unchecked items')
a = ap.parse_args(); R = a.repo; M = os.path.join(R, 'host', 'public', 'models')
cu = json.load(open(a.closeup_json))
if not cu.get('pass'): sys.exit('REFUSED: close-up gate did not pass for ' + a.glb)
if a.likeness_json and not json.load(open(a.likeness_json)).get('pass_'): sys.exit('REFUSED: likeness gate did not pass')
J, bn = glbio.read(a.glb); nodes = J['nodes']
bones = [n['name'] for n in nodes if not n.get('name', '').startswith('sock_') and 'mesh' not in n and n.get('name')]
layers = []
for n in nodes:
    l = (n.get('extras') or {}).get('mf_layer')
    if l and l not in layers: layers.append(l)
clips = [x.get('name') for x in J.get('animations', [])]
tris = cu.get('tris'); sha = hashlib.sha256(open(a.glb, 'rb').read()).hexdigest()
def put(src, sub): d = os.path.join(M, sub); os.makedirs(d, exist_ok=True); dst = os.path.join(d, os.path.basename(src)); shutil.copyfile(src, dst); return sub + '/' + os.path.basename(src)
glb = put(a.glb, 'data'); thumb = put(a.thumb, 'img'); refs = []; photos = [thumb]
for e in a.evidence:
    if e.lower().endswith('.json') or e.lower().endswith('.txt'): refs.append({'title': os.path.basename(e), 'url': put(e, 'data')})
    else: u = put(e, 'img'); photos.append(u); refs.append({'title': os.path.splitext(os.path.basename(e))[0].replace('_', ' '), 'url': u})
refs.append({'title': 'Close-up gate numbers (JSON)', 'url': put(a.closeup_json, 'data')})
checks = [[f'Close-up gate (tools/charkit/closeup_gate.py): holes, neck, ears, hands, shoes, texture stretch and seams all pass, {len(cu["results"])} checks', True]]
if a.likeness_json: checks.append(['Likeness gate against v3 and the approved sheet passes', True])
checks += [[k, None] for k in a.known]
entry = {'id': a.id, 'title': a.title, 'short': a.short, 'date': datetime.date.today().isoformat(), 'glb': glb, 'sha256': sha, 'thumb': thumb, 'photos': photos, 'references': refs,
         'summary': a.summary, 'source': a.source, 'kind': 'character', 'category': 'people',
         'rig': {'armature': 'root', 'bones': bones, 'clips': clips}, 'layers': layers, 'checks': checks}
lp = os.path.join(M, 'library.json'); lines = open(lp).read().split('\n'); out = []; done = False
for ln in lines:
    out.append(ln)
    if not done and ln.strip().startswith('{"id": "' + a.after + '"'):
        if not ln.rstrip().endswith(','): sys.exit('unexpected library layout after ' + a.after)
        out.append('  ' + json.dumps(entry, ensure_ascii=False) + ','); done = True
if not done: sys.exit('--after id not found in library.json')
json.loads('\n'.join(out)); open(lp, 'w').write('\n'.join(out))
tp = os.path.join(R, 'host', 'test.mjs'); t = open(tp).read(); t2 = t.replace(a.after + ',', a.after + ',' + a.id + ',', 1)
if t2 == t: print('note: id order in host/test.mjs not updated (anchor not found)')
else: open(tp, 'w').write(t2)
print('published entry', a.id, 'layers', layers, 'tris', tris)
