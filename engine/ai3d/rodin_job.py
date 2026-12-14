"""ModelForge AI 3D pipeline, step 1: reference images -> textured 3D model with hyper3d/rodin on Replicate.

usage:
  REPLICATE_API_TOKEN=... python rodin_job.py OUT_DIR IMG [IMG ...] [--prompt TEXT] [--tapose]
         [--quality high|medium|low] [--mesh-mode Quad|Raw] [--est 0.80] [--cap 10] [--ledger spend.json]

IMG is a local file (uploaded to Replicate's file store) or an https URL. Up to 5 images; the first is the main view.
Writes OUT_DIR/rodin.glb (+ any other files the model returns) and OUT_DIR/job.json (prediction id, inputs, outputs).

Spend guard: every run is logged in the ledger (default spend.json beside OUT_DIR) with an estimated cost.
A run that would take the logged total over --cap is refused before anything is sent. Replicate has no
per-prediction price API, so keep --est conservative and check the Replicate billing page for real totals.
Characters: pass --tapose (arms out) so the rig step works. Vehicles: --mesh-mode Raw keeps texture detail.
"""
import argparse, json, mimetypes, os, sys, time, urllib.request

API = 'https://api.replicate.com/v1'

def call(method, url, token, body=None, headers=None, raw=None):
    # httpx honours HTTPS_PROXY, including the https:// credential proxy that urllib cannot tunnel through
    import httpx
    h = {'Authorization': 'Bearer ' + token, **(headers or {})}
    kw = {'content': raw} if raw is not None else {'json': body} if body is not None else {}
    r = httpx.request(method, url, headers=h, timeout=120, follow_redirects=True, **kw)
    r.raise_for_status()
    return r.json() if r.content else {}

def upload(path, token):  # Replicate file store (files expire after a day)
    b = 'mfboundary' + str(int(time.time() * 1000)); name = os.path.basename(path); ct = mimetypes.guess_type(path)[0] or 'application/octet-stream'
    body = (f'--{b}\r\nContent-Disposition: form-data; name="content"; filename="{name}"\r\nContent-Type: {ct}\r\n\r\n').encode() + open(path, 'rb').read() + f'\r\n--{b}--\r\n'.encode()
    return call('POST', API + '/files', token, raw=body, headers={'Content-Type': 'multipart/form-data; boundary=' + b})['urls']['get']

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('images', nargs='+')
    ap.add_argument('--prompt', default=''); ap.add_argument('--tapose', action='store_true'); ap.add_argument('--quality', default='high')
    ap.add_argument('--mesh-mode', default='Quad'); ap.add_argument('--material', default='PBR'); ap.add_argument('--seed', type=int)
    ap.add_argument('--est', type=float, default=0.80); ap.add_argument('--cap', type=float, default=10.0); ap.add_argument('--ledger')
    a = ap.parse_args(); token = os.environ.get('REPLICATE_API_TOKEN') or sys.exit('set REPLICATE_API_TOKEN')
    if len(a.images) > 5: sys.exit('Rodin takes at most 5 images')
    os.makedirs(a.out, exist_ok=True); ledger = a.ledger or os.path.join(os.path.dirname(os.path.abspath(a.out)), 'spend.json')
    L = json.load(open(ledger)) if os.path.exists(ledger) else {'cap': a.cap, 'runs': []}; spent = sum(r['est'] for r in L['runs'])
    if spent + a.est > a.cap: sys.exit(f'REFUSED: logged spend ${spent:.2f} + this run ${a.est:.2f} would pass the ${a.cap:.2f} cap')
    imgs = [i if i.startswith('https://') else upload(i, token) for i in a.images]
    inp = {'images': imgs, 'tier': 'Gen-2', 'quality': a.quality, 'material': a.material, 'mesh_mode': a.mesh_mode, 'geometry_file_format': 'glb', 'tapose': a.tapose}
    if a.prompt: inp['prompt'] = a.prompt
    if a.seed is not None: inp['seed'] = a.seed
    p = call('POST', API + '/models/hyper3d/rodin/predictions', token, {'input': inp})
    L['runs'].append({'id': p['id'], 'model': 'hyper3d/rodin', 'est': a.est, 'out': a.out, 'at': time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime())}); json.dump(L, open(ledger, 'w'), indent=1)
    print('prediction', p['id'], f'(logged spend now ${spent + a.est:.2f} of ${a.cap:.2f})')
    while p['status'] not in ('succeeded', 'failed', 'canceled'): time.sleep(5); p = call('GET', p['urls']['get'], token)
    json.dump({'id': p['id'], 'status': p['status'], 'input': inp, 'output': p.get('output'), 'error': p.get('error'), 'metrics': p.get('metrics')}, open(os.path.join(a.out, 'job.json'), 'w'), indent=1)
    if p['status'] != 'succeeded': sys.exit(f"{p['status']}: {p.get('error')}")
    outs = p['output'] if isinstance(p['output'], list) else [p['output']] if isinstance(p['output'], str) else list((p['output'] or {}).values())
    for u in [u for u in outs if isinstance(u, str) and u.startswith('http')]:
        name = 'rodin.glb' if u.split('?')[0].endswith('.glb') else os.path.basename(u.split('?')[0])
        urllib.request.urlretrieve(u, os.path.join(a.out, name)); print('saved', os.path.join(a.out, name))

if __name__ == '__main__': main()
