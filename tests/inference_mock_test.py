"""Automated inference, tested end to end against a local mock of each provider's API (no network, no charges).

The mock speaks the same protocols as Replicate (predictions), fal (queue), a Hugging Face Space (Gradio API) and the
ModelForge worker, and serves a real TRELLIS mesh from an earlier F-350 run as the job output, so the downstream
pipeline (scale, correct, split into components) runs on genuine AI output.
usage: python tests/inference_mock_test.py recon/configs/f350_2013_crewcab_drw.json out_dir
"""
import json, os, sys, threading, time, hashlib, tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'recon'))
os.environ['NO_PROXY'] = os.environ['no_proxy'] = '127.0.0.1,localhost'
import inference as inf

cfg_path, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
cfg = json.load(open(cfg_path)); GLB = open(cfg['mesh'], 'rb').read(); IMGS = [cfg['refs'][k] for k in ('front', 'left', 'rear', 'right')]
SEEN = []; JOBS = {}


class Mock(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, obj, code=200, ctype='application/json'):
        b = obj if isinstance(obj, bytes) else (obj.encode() if isinstance(obj, str) else json.dumps(obj).encode())
        self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def body(self):
        n = int(self.headers.get('Content-Length', 0)); return self.rfile.read(n) if n else b''
    def base(self): return f'http://127.0.0.1:{self.server.server_port}'
    def do_POST(self):
        b = self.body(); SEEN.append(('POST', self.path, self.headers.get('Authorization')))
        if self.path == '/v1/predictions':
            d = json.loads(b); jid = f'rep{len(JOBS)}'; JOBS[jid] = {'polls': 0, 'fail': d['version'] == 'fail', 'n_images': len(d['input'].get('images', [1]))}
            return self.send({'id': jid, 'status': 'starting'})
        if self.path == '/fal-ai/trellis':
            jid = f'fal{len(JOBS)}'; JOBS[jid] = {'polls': 0}
            return self.send({'request_id': jid, 'status_url': f'{self.base()}/fal-ai/trellis/requests/{jid}/status', 'response_url': f'{self.base()}/fal-ai/trellis/requests/{jid}'})
        if self.path == '/gradio_api/upload': return self.send(['/tmp/gradio/abc/input.png'])
        if self.path == '/gradio_api/call/image_to_3d': return self.send({'event_id': 'ev1'})
        if self.path == '/jobs': JOBS['w1'] = {'polls': 0}; return self.send({'id': 'w1'})
        self.send({'detail': 'not found'}, 404)
    def do_GET(self):
        SEEN.append(('GET', self.path, self.headers.get('Authorization')))
        if self.path.startswith('/v1/models/'): return self.send({'latest_version': {'id': 'v-latest'}})
        if self.path.startswith('/v1/predictions/'):
            j = JOBS[self.path.rsplit('/', 1)[1]]; j['polls'] += 1
            if j['fail']: return self.send({'id': 'x', 'status': 'failed', 'error': 'CUDA out of memory', 'output': None})
            st = 'starting' if j['polls'] == 1 else 'processing' if j['polls'] == 2 else 'succeeded'
            return self.send({'status': st, 'output': {'model_file': f'{self.base()}/files/output.glb', 'no_background_image': f'{self.base()}/files/nobg.png'} if st == 'succeeded' else None, 'metrics': {'predict_time': 41.2} if st == 'succeeded' else {}})
        if self.path.endswith('/status'):
            j = JOBS[self.path.split('/')[-2]]; j['polls'] += 1
            return self.send({'status': 'IN_QUEUE' if j['polls'] < 2 else 'COMPLETED'})
        if self.path.startswith('/fal-ai/trellis/requests/'): return self.send({'model_mesh': {'url': f'{self.base()}/files/output.glb', 'content_type': 'model/gltf-binary'}})
        if self.path == '/gradio_api/call/image_to_3d/ev1':
            return self.send('event: generating\ndata: null\n\nevent: complete\ndata: [{"path": "/tmp/gradio/out/model.glb", "url": null}]\n\n', ctype='text/event-stream')
        if self.path.startswith('/gradio_api/file=') or self.path == '/files/output.glb': return self.send(GLB, ctype='model/gltf-binary')
        if self.path == '/jobs/w1':
            j = JOBS['w1']; j['polls'] += 1
            return self.send({'state': 'running'} if j['polls'] < 2 else {'state': 'done', 'output': {'mesh_url': f'{self.base()}/files/output.glb'}, 'gpu_seconds': 38})
        self.send({'detail': 'not found'}, 404)


srv = ThreadingHTTPServer(('127.0.0.1', 0), Mock); threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_port}'
results = []
def ok(name, cond, detail=''):
    results.append({'name': name, 'pass': bool(cond), 'detail': str(detail)[:300]}); print('PASS' if cond else 'FAIL', name, detail)
def raises(fn, exc):
    try: fn(); return None
    except exc as e: return str(e)
    except Exception as e: return f'WRONG {type(e).__name__}: {e}'

led = lambda cap: inf.Ledger(path=os.path.join(out, f'ledger_{cap}_{time.time_ns()}.json'), cap=cap)
os.environ['REPLICATE_API_TOKEN'] = 'test-token'; os.environ['FAL_KEY'] = 'test-key'
q = lambda **k: dict(base=BASE, poll_s=0.05, timeout_s=20, log=lambda *a: None, **k)

n0 = len(SEEN); e = raises(lambda: inf.run_job('replicate', 'trellis-mv', IMGS, out, ledger=led(0), **q()), inf.SpendRefused)
ok('spend: a paid run is refused while no cap is approved, before any request', e and not e.startswith('WRONG') and len(SEEN) == n0, e)
n0 = len(SEEN); e = raises(lambda: inf.run_job('fal', 'trellis', IMGS[:1], out, ledger=led(5), **q()), inf.SpendRefused)
ok('spend: a model with no configured price is refused even with a cap', e and not e.startswith('WRONG') and len(SEEN) == n0, e)

L = led(0.10); t0 = time.time()
path, rec = inf.run_job('replicate', 'trellis-mv', IMGS, out, ledger=L, **q())
ok('replicate: submit -> poll -> download completes without manual steps', os.path.exists(path) and hashlib.sha256(open(path, 'rb').read()).digest() == hashlib.sha256(GLB).digest(), rec)
ok('replicate: all four reference views are sent in one multi-image job', JOBS['rep0']['n_images'] == 4, JOBS['rep0'])
ok('replicate: the API token is sent as a bearer header', any(a == 'Bearer test-token' for m, p, a in SEEN if p == '/v1/predictions'))
ok('ledger: the run is recorded with its estimate', L.rows and L.rows[-1]['estimate_usd'] == 0.07 and L.spent == 0.07, L.rows[-1])
n0 = len(SEEN); e = raises(lambda: inf.run_job('replicate', 'trellis-mv', IMGS, out, ledger=L, **q()), inf.SpendRefused)
ok('spend: a run that would exceed the cap is refused', e and not e.startswith('WRONG') and len(SEEN) == n0, e)

p2, r2 = inf.run_job('hf-space', 'trellis', IMGS[:1], out, ledger=led(0), **q())
ok('hf-space: free Space runs at cap 0 (upload, call, event stream, file download)', os.path.getsize(p2) == len(GLB), r2)
p3, r3 = inf.run_job('worker', 'trellis2', IMGS, out, ledger=led(0), **q())
ok('worker: own GPU worker protocol runs at cap 0', os.path.getsize(p3) == len(GLB), r3)

inf.CATALOG['providers']['replicate']['models']['broken'] = dict(inf.CATALOG['providers']['replicate']['models']['trellis-mv'], version='fail')
Lf = led(1); e = raises(lambda: inf.run_job('replicate', 'broken', IMGS, out, ledger=Lf, **q()), inf.JobFailed)
ok('failure: a failed job raises with the provider error and is logged', e and 'CUDA out of memory' in e and Lf.rows[-1]['state'] == 'failed', e)
del os.environ['REPLICATE_API_TOKEN']; n0 = len(SEEN)
e = raises(lambda: inf.run_job('replicate', 'trellis-mv', IMGS, out, ledger=led(1), **q()), inf.ProviderUnavailable)
ok('secrets: a missing token stops the job before any request', e and 'REPLICATE_API_TOKEN' in e and len(SEEN) == n0, e)
os.environ['REPLICATE_API_TOKEN'] = 'test-token'
e = raises(lambda: inf.run_job('replicate', 'trellis-mv', IMGS, out, ledger=led(1), base='http://127.0.0.1:9', poll_s=0, log=lambda *a: None), inf.ProviderUnavailable)
ok('network: an unreachable host is reported by name, nothing else is tried', e and '127.0.0.1' in e, e)

# the mesh flows straight into the reconstruction pipeline (scale to the wheelbase, correct, split into parts)
t1 = time.time(); rep = inf.continue_pipeline(path, cfg_path, os.path.join(out, 'pipeline'), f"replicate/trellis-mv job {rec['job']} (mock)")
R = json.load(open(rep)); parts = [f for f in os.listdir(os.path.join(out, 'pipeline')) if f.endswith('.glb')]
ok('pipeline: the downloaded mesh is scaled, corrected and split into components automatically', 'f350_parts.glb' in parts and R['ingest']['backend'].endswith('(mock)'),
   {'glbs': sorted(parts)[:6], 'seconds': round(time.time() - t1, 1), 'iou_final': R.get('iou_final')})
srv.shutdown()
failed = sum(not r['pass'] for r in results)
json.dump({'test': 'automated inference (mock providers)', 'passed': len(results) - failed, 'total': len(results), 'results': results}, open(os.path.join(out, 'inference_test_results.json'), 'w'), indent=1)
print(f'\n{len(results) - failed}/{len(results)} passed'); sys.exit(1 if failed else 0)
