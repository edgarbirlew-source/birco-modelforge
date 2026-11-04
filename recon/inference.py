"""Automated image-to-3D inference: submit reference images, wait, download the mesh, continue the pipeline.

No owner step: ModelForge itself uploads the photos, polls the job and downloads the result, then hands the mesh to
the next stage (scale to the published wheelbase, correct against the photos, split into components).

Providers (recon/inference_providers.json says which models, endpoints and list prices):
  replicate     hosted GPU, paid per run           REPLICATE_API_TOKEN
  fal           hosted GPU, paid per run           FAL_KEY
  hf-space      a public Hugging Face Space (Gradio API), $0 within the Space's free GPU quota   HF_TOKEN optional
  worker        ModelForge's own GPU worker (same protocol, our hardware)                      MODELFORGE_WORKER_URL

Spending guard (enforced here, not by convention):
  - every paid job needs a configured price and MODELFORGE_SPEND_CAP_USD > 0; the cap defaults to 0, so nothing is
    charged until the owner sets one
  - the estimate is checked against the ledger (recon/.spend_ledger.json, or MODELFORGE_LEDGER) BEFORE any request;
    a provider whose price is unknown is refused, never guessed
  - $0 providers (hf-space, worker) run with the cap at 0
Network: requests go only to the provider's own host through the environment's proxy. A blocked host is reported by
name ("allow api.replicate.com"); nothing tries another route.

    python recon/inference.py providers                    # what is configured, reachable and allowed
    python recon/inference.py run <provider> <model> out_dir img1 [img2 ...] [--continue config.json]
"""
import base64, json, mimetypes, os, socket, subprocess, sys, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CATALOG = json.load(open(os.path.join(HERE, 'inference_providers.json')))


class SpendRefused(RuntimeError): pass
class ProviderUnavailable(RuntimeError): pass
class JobFailed(RuntimeError): pass


# ------------------------------------------------------------------ spending ledger
class Ledger:
    def __init__(self, path=None, cap=None):
        self.path = path or os.environ.get('MODELFORGE_LEDGER', os.path.join(HERE, '.spend_ledger.json'))
        self.cap = float(os.environ.get('MODELFORGE_SPEND_CAP_USD', '0') if cap is None else cap)
        self.rows = json.load(open(self.path)) if os.path.exists(self.path) else []

    @property
    def spent(self): return round(sum(r.get('actual_usd', r['estimate_usd']) for r in self.rows), 4)

    def authorise(self, provider, model, estimate):
        if estimate is None:
            raise SpendRefused(f'{provider}/{model}: no list price configured; a job with an unknown price is not submitted')
        if estimate > 0 and self.cap <= 0:
            raise SpendRefused(f'{provider}/{model}: paid run (~${estimate:.3f}) but no spending cap is approved (MODELFORGE_SPEND_CAP_USD=0)')
        if self.spent + estimate > self.cap + 1e-9 and estimate > 0:
            raise SpendRefused(f'{provider}/{model}: ~${estimate:.3f} would exceed the cap (${self.spent:.3f} of ${self.cap:.2f} used)')

    def record(self, **row):
        self.rows.append(dict(row, time=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())))
        json.dump(self.rows, open(self.path, 'w'), indent=1)


# ------------------------------------------------------------------ HTTP (stdlib only; honours HTTPS_PROXY)
def http(method, url, body=None, headers=None, timeout=60, raw=False):
    data = None; h = dict(headers or {})
    if body is not None and not isinstance(body, (bytes, bytearray)):
        data = json.dumps(body).encode(); h.setdefault('Content-Type', 'application/json')
    elif body is not None:
        data = bytes(body)
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            b = r.read(); return b if raw else (json.loads(b) if b else {})
    except urllib.error.HTTPError as e:
        msg = e.read()[:400].decode('utf8', 'replace')
        if e.code == 407 or (e.code in (401, 403) and 'agentproxy' in msg.lower()):
            raise ProviderUnavailable(f'{urllib.parse.urlparse(url).hostname} is blocked by the network policy; allow it in the environment settings')
        raise JobFailed(f'{method} {url} -> HTTP {e.code}: {msg}')
    except (urllib.error.URLError, socket.timeout, ConnectionError) as e:
        raise ProviderUnavailable(f'{urllib.parse.urlparse(url).hostname} unreachable ({e}); if the network policy blocks it, allow that host')


def data_uri(path):
    mt = mimetypes.guess_type(path)[0] or 'image/png'
    return f'data:{mt};base64,' + base64.b64encode(open(path, 'rb').read()).decode()


def find_mesh_url(obj):
    """First URL in a provider's output that points at a mesh (.glb / .gltf / .obj / .ply), searched recursively."""
    if isinstance(obj, str):
        return obj if obj.split('?')[0].lower().endswith(('.glb', '.gltf', '.obj', '.ply')) else None
    if isinstance(obj, dict):
        for k in ('model_file', 'model_mesh', 'mesh', 'glb', 'output', 'url', 'path'):
            if k in obj and (u := find_mesh_url(obj[k])): return u
        for v in obj.values():
            if (u := find_mesh_url(v)): return u
    if isinstance(obj, (list, tuple)):
        for v in obj:
            if (u := find_mesh_url(v)): return u
    return None


# ------------------------------------------------------------------ provider adapters (submit / poll / result)
class Adapter:
    name = ''; secret = None; paid = True
    def __init__(self, model, spec, base=None):
        self.model, self.spec = model, spec; self.base = (base or spec.get('base') or CATALOG['providers'][self.name]['base']).rstrip('/')
    def headers(self): return {}
    def configured(self):
        if self.secret and not os.environ.get(self.secret): return False, f'no {self.secret} secret in the environment'
        return True, 'configured'
    def estimate(self, images): return self.spec.get('price_usd_per_run')


class Replicate(Adapter):
    name, secret = 'replicate', 'REPLICATE_API_TOKEN'
    def headers(self): return {'Authorization': f"Bearer {os.environ.get(self.secret, '')}"}
    def submit(self, images, params):
        inp = dict(self.spec.get('defaults', {}), **params)
        key = self.spec['image_input']
        inp[key] = [data_uri(p) for p in images] if self.spec.get('multi_image') else data_uri(images[0])
        ver = self.spec.get('version') or http('GET', f"{self.base}/v1/models/{self.spec['model_path']}", headers=self.headers())['latest_version']['id']
        r = http('POST', f'{self.base}/v1/predictions', {'version': ver, 'input': inp}, self.headers())
        self.version = ver; return r['id']
    def poll(self, job):
        r = http('GET', f'{self.base}/v1/predictions/{job}', headers=self.headers())
        st = {'starting': 'queued', 'processing': 'running', 'succeeded': 'done', 'failed': 'failed', 'canceled': 'failed'}[r['status']]
        secs = (r.get('metrics') or {}).get('predict_time')
        return st, r.get('output'), r.get('error'), secs


class Fal(Adapter):
    name, secret = 'fal', 'FAL_KEY'
    def headers(self): return {'Authorization': f"Key {os.environ.get(self.secret, '')}"}
    def submit(self, images, params):
        inp = dict(self.spec.get('defaults', {}), **params); key = self.spec['image_input']
        inp[key] = [data_uri(p) for p in images] if self.spec.get('multi_image') else data_uri(images[0])
        r = http('POST', f"{self.base}/{self.spec['model_path']}", inp, self.headers())
        self._urls = (r['status_url'], r['response_url']); return r['request_id']
    def poll(self, job):
        s = http('GET', self._urls[0], headers=self.headers())
        st = {'IN_QUEUE': 'queued', 'IN_PROGRESS': 'running', 'COMPLETED': 'done'}.get(s['status'], 'failed')
        if st != 'done': return st, None, s.get('error'), None
        return 'done', http('GET', self._urls[1], headers=self.headers()), None, None


class HFSpace(Adapter):
    """Gradio API of a public Space: upload the images, call the endpoint, read the event stream. $0 within the
    Space's free GPU quota (a HF token raises the quota)."""
    name, secret, paid = 'hf-space', None, False
    def headers(self):
        t = os.environ.get('HF_TOKEN'); return {'Authorization': f'Bearer {t}'} if t else {}
    def estimate(self, images): return 0.0
    def submit(self, images, params):
        sp = f"{self.base}/{self.spec['space_path']}".rstrip('/')
        files = []
        for p in images:
            bnd = 'mfboundary'; body = (f'--{bnd}\r\nContent-Disposition: form-data; name="files"; filename="{os.path.basename(p)}"\r\n'
                                        f'Content-Type: {mimetypes.guess_type(p)[0] or "image/png"}\r\n\r\n').encode() + open(p, 'rb').read() + f'\r\n--{bnd}--\r\n'.encode()
            files += http('POST', f'{sp}/gradio_api/upload', body, dict(self.headers(), **{'Content-Type': f'multipart/form-data; boundary={bnd}'}))
        fd = [{'path': f, 'meta': {'_type': 'gradio.FileData'}} for f in files]
        data = [fd if self.spec.get('multi_image') else fd[0]] + list(self.spec.get('extra_args', []))
        r = http('POST', f"{sp}/gradio_api/call/{self.spec['api_name']}", {'data': data}, self.headers())
        self._sp = sp; return r['event_id']
    def poll(self, job):
        txt = http('GET', f"{self._sp}/gradio_api/call/{self.spec['api_name']}/{job}", headers=self.headers(), raw=True, timeout=900).decode()
        ev = None
        for line in txt.splitlines():
            if line.startswith('event:'): ev = line.split(':', 1)[1].strip()
            elif line.startswith('data:') and ev == 'complete':
                out = json.loads(line[5:]); u = find_mesh_url(out)
                return 'done', ([self._sp + '/gradio_api/file=' + u] if u and not u.startswith('http') else out), None, None
            elif line.startswith('data:') and ev == 'error': return 'failed', None, line[5:].strip(), None
        return 'running', None, None, None


class Worker(Adapter):
    """ModelForge's own GPU worker: POST /jobs, GET /jobs/<id>, output.mesh_url. Our hardware: no per-run charge."""
    name, secret, paid = 'worker', None, False
    def __init__(self, model, spec, base=None):
        super().__init__(model, spec, base or os.environ.get('MODELFORGE_WORKER_URL', spec.get('base', 'http://localhost:8800')))
    def estimate(self, images): return 0.0
    def submit(self, images, params):
        return http('POST', f'{self.base}/jobs', {'model': self.model, 'images': [data_uri(p) for p in images], 'params': params})['id']
    def poll(self, job):
        r = http('GET', f'{self.base}/jobs/{job}'); return r['state'], r.get('output'), r.get('error'), r.get('gpu_seconds')


ADAPTERS = {a.name: a for a in (Replicate, Fal, HFSpace, Worker)}


def get(provider, model, base=None):
    spec = CATALOG['providers'][provider]['models'][model]
    return ADAPTERS[provider](model, spec, base)


# ------------------------------------------------------------------ one automated job
def run_job(provider, model, images, out_dir, params=None, base=None, ledger=None, poll_s=None, timeout_s=None, log=print):
    """Submit -> poll -> download. Returns (mesh_path, record). Raises SpendRefused / ProviderUnavailable / JobFailed."""
    a = get(provider, model, base); ok, why = a.configured()
    if not ok: raise ProviderUnavailable(f'{provider}: {why}')
    ledger = ledger or Ledger(); est = a.estimate(images)
    ledger.authorise(provider, model, est)                     # before any network request
    poll_s = poll_s if poll_s is not None else CATALOG['poll_seconds']; timeout_s = timeout_s or CATALOG['timeout_seconds']
    t0 = time.time(); job = a.submit(images, params or {}); log(f'{provider}/{model}: submitted job {job} (estimate ${est:.3f})')
    rec = {'provider': provider, 'model': model, 'job': job, 'images': [os.path.basename(p) for p in images], 'estimate_usd': est}
    while True:
        st, output, err, secs = a.poll(job)
        if st == 'done': break
        if st == 'failed':
            ledger.record(**rec, state='failed', error=str(err)[:300]); raise JobFailed(f'{provider} job {job} failed: {err}')
        if time.time() - t0 > timeout_s:
            ledger.record(**rec, state='timeout'); raise JobFailed(f'{provider} job {job} timed out after {timeout_s}s')
        time.sleep(poll_s)
    url = find_mesh_url(output)
    if not url: ledger.record(**rec, state='no-mesh'); raise JobFailed(f'{provider} job {job} returned no mesh: {str(output)[:200]}')
    os.makedirs(out_dir, exist_ok=True); ext = os.path.splitext(url.split('?')[0])[1] or '.glb'
    path = os.path.join(out_dir, f'{provider}_{model}_{job}{ext}'.replace('/', '_'))
    open(path, 'wb').write(http('GET', url, headers=a.headers() if urllib.parse.urlparse(url).hostname == urllib.parse.urlparse(a.base).hostname else {}, raw=True, timeout=300))
    actual = round(secs * a.spec['price_usd_per_second'], 4) if secs and a.spec.get('price_usd_per_second') else None
    rec.update(state='done', seconds=round(time.time() - t0, 1), mesh=os.path.basename(path), bytes=os.path.getsize(path))
    if actual is not None: rec['actual_usd'] = actual
    ledger.record(**rec); log(f'{provider}/{model}: mesh saved {path} ({rec["bytes"]} bytes, {rec["seconds"]} s)')
    return path, rec


def continue_pipeline(mesh_path, cfg_path, out_dir, provenance):
    """Hand the generated mesh to the vehicle pipeline (scale to the published wheelbase, correct against the photos,
    split into components) with its provenance recorded."""
    cfg = json.load(open(cfg_path)); cfg['mesh'] = mesh_path; cfg['backend'] = provenance
    os.makedirs(out_dir, exist_ok=True); p = os.path.join(out_dir, 'config_generated.json'); json.dump(cfg, open(p, 'w'), indent=1)
    r = subprocess.run([sys.executable, os.path.join(HERE, 'vehicle_recon.py'), p, out_dir], capture_output=True, text=True)
    if r.returncode: raise JobFailed('pipeline after inference failed: ' + r.stderr[-600:])
    return os.path.join(out_dir, 'report.json')


def status():
    rows = []
    for prov, P in CATALOG['providers'].items():
        host = urllib.parse.urlparse(P['base']).hostname
        for model, spec in P['models'].items():
            a = get(prov, model); ok, why = a.configured()
            try: socket.create_connection((host, 443), timeout=3).close(); reach = True
            except OSError: reach = False
            est = a.estimate([])
            try: Ledger().authorise(prov, model, est); allowed = 'yes'
            except SpendRefused as e: allowed = str(e)
            rows.append({'provider': prov, 'model': model, 'host': host, 'secret': ok, 'secret_note': why, 'host_reachable': reach, 'spend': allowed,
                         'price': est, 'licence': spec.get('licence'), 'ready': ok and reach and allowed == 'yes'})
    return rows


if __name__ == '__main__':
    if sys.argv[1] == 'providers': print(json.dumps(status(), indent=1))
    elif sys.argv[1] == 'run':
        prov, model, out = sys.argv[2:5]; rest = sys.argv[5:]; cfg = None
        if '--continue' in rest: i = rest.index('--continue'); cfg = rest[i + 1]; rest = rest[:i] + rest[i + 2:]
        path, rec = run_job(prov, model, rest, out)
        if cfg: print('pipeline report:', continue_pipeline(path, cfg, os.path.join(out, 'pipeline'), f'{prov}/{model} job {rec["job"]}'))
