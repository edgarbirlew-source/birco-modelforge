"""Runs in the GitHub Action. For each pending GPU job: start a RunPod GPU pod, poll it, download results, delete the pod.

usage: python engine/gen3d/gpu/runpod_run.py JOBS_DIR
A job is a GPU job when job.json has "device": "gpu". Results go to jobs/<id>/out_gpu/.
The API key comes only from the RUNPOD_API_KEY secret and is never printed. The pod is deleted in every case.
Cost is recorded from the pod's own hourly price and its lifetime.
"""
import base64, hashlib, io, json, os, secrets, sys, tarfile, time, urllib.request, urllib.error

API = 'https://rest.runpod.io/v1'
KEY = os.environ.get('RUNPOD_API_KEY', '').strip()   # a pasted secret can carry a newline or spaces
IMAGE = 'runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04'
GPUS = ['NVIDIA GeForce RTX 3090', 'NVIDIA RTX A5000', 'NVIDIA RTX 4000 Ada Generation', 'NVIDIA RTX A4500', 'NVIDIA L4',
        'NVIDIA GeForce RTX 4090', 'NVIDIA RTX A6000', 'NVIDIA A40', 'NVIDIA L40S',
        'NVIDIA RTX 6000 Ada Generation', 'NVIDIA L40']   # cheapest first; all >= 20 GB (shape + texture needs ~16 GB); the last two added 2026-12-14 (no GPU free after 6 tries)
# TRELLIS.2 needs at least 24 GB and runs its 1536 cascade comfortably in 48 GB; 48 GB cards first, then 80 GB
GPUS_LARGE = ['NVIDIA A40', 'NVIDIA RTX A6000', 'NVIDIA L40S', 'NVIDIA RTX 6000 Ada Generation', 'NVIDIA L40',
              'NVIDIA A100 80GB PCIe']   # all priced under the per-job guard ($2 over 90 min)
# measured photogrammetry (model "colmap_mvs"): full-resolution PatchMatch is fastest on a 4090; all >= 24 GB
GPUS_MVS = ['NVIDIA GeForce RTX 4090', 'NVIDIA GeForce RTX 3090', 'NVIDIA RTX A5000', 'NVIDIA L40S', 'NVIDIA RTX A6000',
            'NVIDIA A40', 'NVIDIA L4', 'NVIDIA RTX 4000 Ada Generation', 'NVIDIA RTX A4500', 'NVIDIA RTX 6000 Ada Generation',
            'NVIDIA L40']   # any 20 GB+ card works; no RTX 5090: the image's torch 2.4 / CUDA 12.4 cannot drive it
HY_COMMIT = 'f8db63096c8282cb27354314d896feba5ba6ff8a'   # same Hunyuan3D-2 source as the CPU runs
MAX_POD_S = 5400                                           # hard lifetime: 90 min, then the pod removes itself
UA = 'birco-modelforge-gen3d/1.0'   # Cloudflare in front of RunPod rejects the default Python-urllib agent (error 1010)
KEY_CHECK = ''
BALANCE = None   # the RunPod account's credit in USD, read once per run (2026-12-14: at -$0.01 every pod create failed as 'no instances')
SPEND_GUARD_USD = float(os.environ.get('SPEND_GUARD_USD', '2.0'))   # never start a job priced above this


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json', 'User-Agent': UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            t = r.read().decode()
            return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        raise RuntimeError('%s %s -> HTTP %d: %s' % (method, path, e.code, e.read().decode()[:500]))


USE_GQL = False   # set when the REST host cannot be reached (2026-11-28: rest.runpod.io stopped resolving on the runner)


def gql(query, variables=None):
    req = urllib.request.Request('https://api.runpod.io/graphql', method='POST',
                                 data=json.dumps({'query': query, 'variables': variables or {}}).encode(),
                                 headers={'Authorization': 'Bearer ' + KEY, 'Content-Type': 'application/json', 'User-Agent': UA})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            out = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raise RuntimeError('graphql HTTP %d: %s' % (e.code, e.read().decode()[:400].replace(KEY, '***')))
    if out.get('errors'):
        raise RuntimeError('graphql: ' + '; '.join(str(x.get('message')) for x in out['errors'])[:400])
    return out['data']


def create_pod(body):
    """REST POST /pods, or the same pod through the GraphQL API (one GPU type per try, cheapest first)."""
    if not USE_GQL:
        return call('POST', '/pods', body)
    q = ('mutation($input: PodFindAndDeployOnDemandInput) { podFindAndDeployOnDemand(input: $input) '
         '{ id costPerHr machine { gpuDisplayName } } }')
    cmd = body['dockerStartCmd']
    args = cmd[0] + ' ' + cmd[1] + " '" + cmd[2].replace("'", "'\\''") + "'"
    errs = []
    for g in body['gpuTypeIds']:
        inp = {'cloudType': body['cloudType'], 'gpuCount': 1, 'gpuTypeId': g, 'name': body['name'], 'imageName': body['imageName'],
               'containerDiskInGb': body['containerDiskInGb'], 'volumeInGb': 0, 'ports': ','.join(body['ports']), 'dockerArgs': args,
               'env': [{'key': k, 'value': v} for k, v in body['env'].items()]}
        if body.get('allowedCudaVersions'):
            inp['minCudaVersion'] = body['allowedCudaVersions'][0]
        try:
            pod = gql(q, {'input': inp})['podFindAndDeployOnDemand']
            if pod and pod.get('id'):
                return {'id': pod['id'], 'costPerHr': pod.get('costPerHr'), 'gpuTypeId': g}
            errs.append(g + ': empty answer')
        except RuntimeError as e:
            if 'balance is too low' in str(e).lower():   # 2026-12-14: this was hidden inside 'no instances available'
                raise RuntimeError('the RunPod account balance is too low to rent a GPU. Add credit on runpod.io (Billing), then tap Try again')
            errs.append(g + ': ' + str(e)[:120])
    raise RuntimeError('graphql create: no instances available (%s)' % ' | '.join(errs)[:900])


def delete_pod(pid):
    if not USE_GQL:
        return call('DELETE', '/pods/' + pid)
    return gql('mutation($input: PodTerminateInput!) { podTerminate(input: $input) }', {'input': {'podId': pid}})


def fetch(url, timeout=60):
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=timeout) as r:
        return r.read()


def pack_raw(d):
    # colmap_mvs: photos and masks travel untouched (full resolution, original JPEG bytes and EXIF)
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode='w:gz', compresslevel=1) as tf:
        for sub in ('img', 'img_flip', 'mask', 'sparse'):   # sparse/ (optional): cameras from a checked solve, COLMAP text model; img_flip/: an object turned over
            if not os.path.isdir(os.path.join(d, sub)):
                continue
            for f in sorted(os.listdir(os.path.join(d, sub))):
                tf.add(os.path.join(d, sub, f), arcname=sub + '/' + f)
        tf.add(os.path.join(d, 'job.json'), arcname='job.json')
        if json.load(open(os.path.join(d, 'job.json'))).get('capture_mode'):   # Capture page fine build: the surface step
            for f in ('capture_mesh.py', 'capture_flip.py'):
                tf.add(os.path.join(os.path.dirname(os.path.abspath(__file__)), f), arcname=f)
    return b.getvalue()


def pack(d):
    # Images are re-encoded as WebP (alpha kept) at most 768 px on the long side; the models condition on ~518 px.
    # This keeps the job small enough to travel in the pod's environment. job.json is rewritten to the new names.
    with open(os.path.join(d, 'job.json'), 'rb') as source:
        manifest = source.read()
    job = json.loads(manifest)
    plan = job.get('character_plan')
    if isinstance(plan, dict) and plan.get('version') == 2:
        from character_views import approved_views
        files, _, _ = approved_views(job, d)
        files['job.json'] = manifest
        with open(os.path.join(os.path.dirname(__file__), 'character_views.py'), 'rb') as helper:
            files['character_views.py'] = helper.read()
        b = io.BytesIO()
        with tarfile.open(fileobj=b, mode='w:gz') as tf:
            for name, data in files.items():
                entry = tarfile.TarInfo(name)
                entry.size = len(data)
                tf.addfile(entry, io.BytesIO(data))
        return base64.b64encode(b.getvalue()).decode()
    if plan is not None:
        # The three reviewers approved the exact JPEG bytes, not a visually similar WebP.
        if (not isinstance(plan, dict) or plan.get('version') != 1 or
                plan.get('recipe') != 'single_character' or
                plan.get('reviewers') != ['Claude', 'Gemini', 'OpenAI'] or job.get('views') or
                job.get('model') != 'hunyuan3d_2' or job.get('images') != ['photo_0.jpg']):
            raise RuntimeError('Invalid single-character worker plan')
        with open(os.path.join(d, 'photo_0.jpg'), 'rb') as source:
            approved = source.read()
        if hashlib.sha256(approved).hexdigest() != plan.get('sha256'):
            raise RuntimeError('Character reference differs from the approved worker input')
        b = io.BytesIO()
        with tarfile.open(fileobj=b, mode='w:gz') as tf:
            for name, data in (('photo_0.jpg', approved), ('job.json', manifest)):
                entry = tarfile.TarInfo(name)
                entry.size = len(data)
                tf.addfile(entry, io.BytesIO(data))
        return base64.b64encode(b.getvalue()).decode()
    from PIL import Image, ImageOps
    ren = {}
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode='w:gz') as tf:
        def add(name, data):
            ti = tarfile.TarInfo(name); ti.size = len(data); tf.addfile(ti, io.BytesIO(data))
        for f in sorted(os.listdir(d)):
            p = os.path.join(d, f)
            if f.startswith('out') or f == 'job.json' or not os.path.isfile(p):
                continue
            if f.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
                side = 1536 if job.get('model') == 'trellis2' else 768   # TRELLIS.2 conditions on 1024 px crops
                im = ImageOps.exif_transpose(Image.open(p)); im.thumbnail((side, side))   # phone photos: obey the camera's turn note (else a person lies on their side)
                bb = io.BytesIO(); im.save(bb, format='WEBP', quality=90)
                nf = os.path.splitext(f)[0] + '.webp'; ren[f] = nf; add(nf, bb.getvalue())
        if 'images' in job:
            job['images'] = [ren.get(f, f) for f in job['images']]
        if 'views' in job:
            job['views'] = {k: ren.get(f, f) for k, f in job['views'].items()}
        if job.get('model') == 'material_sdxl':   # PDF 17 material masters (seamless base colour)
            add('pod_material.py', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pod_material.py'), 'rb').read())
        if job.get('model') == 'trellis2':
            add('pod_trellis2.py', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pod_trellis2.py'), 'rb').read())
        add('job.json', json.dumps(job).encode())
    return base64.b64encode(b.getvalue()).decode()


def run(jid, d, cloud=None):
    out = os.path.join(d, 'out_gpu')
    import shutil; shutil.rmtree(out, ignore_errors=True)   # a previous attempt's files must not mix into this one
    os.makedirs(out, exist_ok=True)
    job = json.load(open(os.path.join(d, 'job.json')))
    pod = None; t0 = time.time(); meta = {'job': job, 'key_check': KEY_CHECK}
    try:
        mvs = job.get('model') in ('colmap_mvs', 'gs2d')   # big jobs: raw photos in chunks, long pod life
        max_s = min(int(job.get('max_pod_s', MAX_POD_S)), 10800) if mvs else min(int(job.get('max_pod_s', MAX_POD_S)), MAX_POD_S)   # a material job asks for a shorter life (30 min)
        guard = min(float(job.get('spend_guard_usd', SPEND_GUARD_USD)), 3.0) if mvs else SPEND_GUARD_USD
        code = base64.b64encode(open(os.path.join(os.path.dirname(__file__), {'colmap_mvs': 'pod_colmap.py', 'gs2d': 'pod_2dgs.py'}.get(job.get('model'), 'pod_job.py')), 'rb').read()).decode()
        # RunPod's create call fails on large env values, so the job is uploaded to the pod once it is up
        blob = pack_raw(d) if mvs else base64.b64decode(pack(d)); token = secrets.token_urlsafe(24)
        env = {'JOB_TOKEN': token, 'HY_COMMIT': HY_COMMIT, 'MAX_POD_S': str(max_s), 'POD_PY_B64': code}
        t2 = job.get('model') == 'trellis2'
        body = {'name': 'modelforge-' + jid[:40], 'imageName': IMAGE, 'gpuTypeIds': GPUS_MVS if mvs else GPUS_LARGE if t2 else GPUS, 'gpuCount': 1,
                'cloudType': cloud or os.environ.get('RUNPOD_CLOUD', 'COMMUNITY'), 'containerDiskInGb': 100 if t2 else 60, 'allowedCudaVersions': ['12.4', '12.5', '12.6', '12.7', '12.8', '12.9', '13.0'], 'volumeInGb': 0,
                'ports': ['8000/http'],
                'env': env,
                'dockerStartCmd': ['bash', '-c', 'echo "$POD_PY_B64" | base64 -d > /pod_job.py && python /pod_job.py']}
        if BALANCE is not None and BALANCE < 0.25:   # RunPod starts no pod on an empty account; say so instead of 'no GPU available'
            raise RuntimeError('the RunPod account has $%.2f of credit, so RunPod will not start a GPU. Add credit on runpod.io (Billing), then tap Try again' % BALANCE)
        # GPUs come and go: try secure then community cloud, three rounds a minute apart
        clouds = [body['cloudType']] + [c for c in ('COMMUNITY', 'SECURE') if c != body['cloudType']]
        tries = []
        # 2026-12-14: 3 rounds (about 3 minutes) gave up on Edgar's build; now about 15 minutes, waiting longer each round
        for rnd in range(12 if job.get('model') == 'gs2d' else 8):
            for c in clouds:
                body['cloudType'] = c
                try:
                    pod = create_pod(body); break
                except RuntimeError as e:
                    tries.append('%s: %s' % (c, str(e)[:160]))
                    if 'no instances' not in str(e).lower():
                        raise
            if pod:
                break
            # later rounds drop the CUDA filter and use a smaller disk: either can rule out every free machine
            if job.get('model') != 'gs2d':   # gs2d compiles CUDA code: a machine with an old driver fails ('CUDA unknown error')
                body.pop('allowedCudaVersions', None)
            body['containerDiskInGb'] = min(body['containerDiskInGb'], 40)
            time.sleep(60 if job.get('model') == 'gs2d' else min(150, 60 + 30 * rnd))
        meta['create_tries'] = tries
        if not pod:
            raise RuntimeError('no GPU available after %d tries' % len(tries))
        meta['cloud'] = body['cloudType']
        pid = pod['id']; price = float(pod.get('costPerHr') or 0)
        meta.update(pod_id=pid, gpu=pod.get('machine', {}).get('gpuTypeId') or pod.get('gpuTypeId'), usd_per_hour=price)
        print(jid, 'pod', pid, 'price/h', price, flush=True)
        if price and price * max_s / 3600 > guard:
            raise RuntimeError('pod price %.2f/h could exceed the per-job guard of $%.2f' % (price, guard))
        base = 'https://%s-8000.proxy.runpod.net/' % pid
        st = {}; sent = False
        CH = 40_000_000   # the RunPod proxy refuses request bodies over 100 MB, so a big job goes in chunks
        chunks = [blob[i:i + CH] for i in range(0, len(blob), CH)] if mvs else [blob]
        done_chunks = set()
        while time.time() - t0 < max_s and not sent:
            time.sleep(15)
            try:
                for ci, ch in enumerate(chunks):
                    if ci in done_chunks:
                        continue
                    url = base + ('job.part?i=%d&n=%d&t=%s' % (ci, len(chunks), token) if mvs else 'job.tgz?t=' + token)
                    r = urllib.request.Request(url, method='PUT', data=ch, headers={'User-Agent': UA, 'Content-Type': 'application/gzip'})
                    with urllib.request.urlopen(r, timeout=300) as x:
                        if x.status == 200:
                            done_chunks.add(ci)
                sent = len(done_chunks) == len(chunks)
                print(jid, round(time.time() - t0), 'job uploaded', len(blob), 'bytes in', len(chunks), 'part(s)', flush=True)
            except Exception as e:
                print(jid, round(time.time() - t0), 'waiting for pod:', str(e)[:120], flush=True)
        meta['job_uploaded_s'] = round(time.time() - t0, 1) if sent else None
        while time.time() - t0 < max_s:
            time.sleep(30)
            try:
                st = json.loads(fetch(base + 'status.json', 20))
            except Exception:
                continue
            print(jid, round(time.time() - t0), st.get('state'), st.get('step'), flush=True)
            if st.get('state') in ('done', 'failed'):
                break
        for f in ['status.json', 'log.txt', 'meta.json', 'albedo.png', 'mesh.glb', 'mesh_raw.glb', 'mesh_reduced.glb', 'textured.glb', 'input_seen.png',
                  'input_seen_front.png', 'input_seen_left.png', 'input_seen_back.png', 'input_seen_right.png', 't2_results.json'] + \
                 ['gs_build.ply', 'gs_all.ply'] + ['gs_maps_%s_%d.npz' % (t, i) for t in ('build', 'all') for i in range(8)] + [ 'sparse.tgz', 'dense_sparse.tgz', 'raw_matches.json', 'fused_build.npz', 'fused_all.npz'] + ['depth_part%d.npz' % i for i in range(12)] + \
                 ['t2_%d%s' % (i, s) for i in range(len(job.get('images', []))) for s in ('.glb', '_input_seen.png')]:
            try:
                data = fetch(base + f, 300)
                if data:                      # the proxy can answer an absent file with an empty 200
                    open(os.path.join(out, f), 'wb').write(data)
            except Exception:
                pass
        pm = os.path.join(out, 'meta.json')
        if os.path.isfile(pm):
            try:
                meta.update(json.load(open(pm)))
            except ValueError:
                pass
        meta['status'] = 'done' if st.get('state') == 'done' else 'failed'
        if meta['status'] == 'failed':
            meta['error'] = st.get('error') or 'pod did not finish within %d s' % max_s
    except Exception as e:
        meta['status'] = 'failed'; meta['error'] = str(e)[:2000]
    finally:
        if pod and pod.get('id'):
            for _ in range(5):
                try:
                    delete_pod(pod['id']); meta['pod_deleted'] = True; break
                except Exception as e:
                    meta['pod_delete_error'] = str(e)[:300]; time.sleep(10)
        secs = time.time() - t0
        meta['pod_lifetime_s'] = round(secs, 1)
        if meta.get('usd_per_hour'):
            meta['cost_usd_estimate'] = round(meta['usd_per_hour'] * secs / 3600, 4)
        meta['finished_utc'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
        json.dump(meta, open(os.path.join(out, 'meta.json'), 'w'), indent=1)
        # running ledger of every paid attempt, kept outside out_gpu so the monthly spend can be totalled
        rec = {k: meta.get(k) for k in ('pod_id', 'gpu', 'cloud', 'usd_per_hour', 'pod_lifetime_s', 'cost_usd_estimate', 'status', 'finished_utc')}
        rec.update(attempt=job.get('gpu_attempt', 1), error=(meta.get('error') or '')[:200])
        with open(os.path.join(d, 'gpu_attempts.jsonl'), 'a') as f:
            f.write(json.dumps(rec) + '\n')
        print(jid, meta['status'], meta.get('cost_usd_estimate'), meta.get('error', '')[:300], flush=True)


def main():
    if not KEY:
        print('RUNPOD_API_KEY secret is not set; nothing started.'); return
    # Describe the key's shape only (never its value) so a rejected key can be diagnosed.
    global KEY_CHECK
    KEY_CHECK = 'key: %d chars, starts with rpa_: %s; ' % (len(KEY), KEY.startswith('rpa_'))
    try:
        call('GET', '/pods'); KEY_CHECK += 'GET /pods accepted'
    except Exception as e:
        KEY_CHECK += 'GET /pods failed: ' + str(e)[:300]
        global USE_GQL
        if not isinstance(e, RuntimeError):   # the REST host is unreachable (not an HTTP answer): use the GraphQL API
            USE_GQL = True; KEY_CHECK += '; using the GraphQL API for pods'
        # second opinion from RunPod's GraphQL API, to tell a bad key from a REST-only problem
        for label, url, hdr in [('graphql bearer', 'https://api.runpod.io/graphql', {'Authorization': 'Bearer ' + KEY}),
                                ('graphql api_key', 'https://api.runpod.io/graphql?api_key=' + KEY, {})]:
            try:
                h = {'Content-Type': 'application/json', 'User-Agent': UA}; h.update(hdr)
                r = urllib.request.Request(url, method='POST', headers=h,
                                           data=json.dumps({'query': 'query { myself { id clientBalance } }'}).encode())
                with urllib.request.urlopen(r, timeout=60) as x:
                    t = x.read().decode()
                KEY_CHECK += '; %s: %s' % (label, t[:200].replace(KEY, '***'))
            except urllib.error.HTTPError as e2:
                KEY_CHECK += '; %s: HTTP %d %s' % (label, e2.code, e2.read().decode()[:200].replace(KEY, '***'))
            except Exception as e2:
                KEY_CHECK += '; %s: %s' % (label, str(e2)[:200].replace(KEY, '***'))
    # balance is recorded so a 'no instances' answer can be told apart from an empty account
    try:
        r = urllib.request.Request('https://api.runpod.io/graphql', method='POST',
                                   headers={'Content-Type': 'application/json', 'User-Agent': UA, 'Authorization': 'Bearer ' + KEY},
                                   data=json.dumps({'query': 'query { myself { clientBalance spendLimit currentSpendPerHr } }'}).encode())
        with urllib.request.urlopen(r, timeout=60) as x:
            t = x.read().decode(); KEY_CHECK += '; account: ' + t[:200].replace(KEY, '***')
        global BALANCE
        try: BALANCE = float(json.loads(t)['data']['myself']['clientBalance'])
        except Exception: BALANCE = None
    except Exception as e:
        KEY_CHECK += '; account check failed: ' + str(e)[:150].replace(KEY, '***')
    print(KEY_CHECK)
    root = sys.argv[1]; todo = []
    for jid in sorted(os.listdir(root)):
        d = os.path.join(root, jid); jp = os.path.join(d, 'job.json')
        if not os.path.isfile(jp):
            continue
        job = json.load(open(jp))
        if job.get('device') != 'gpu' or job.get('hold'):
            continue
        mp = os.path.join(d, 'out_gpu', 'meta.json')
        if os.path.isfile(mp):
            # one paid attempt per job: a failed job is retried only when job.json raises "gpu_attempt"
            prev = json.load(open(mp))
            if prev.get('status') == 'done' or prev.get('job', {}).get('gpu_attempt', 1) >= job.get('gpu_attempt', 1):
                continue
        todo.append((jid, d))
    # Each job has its own pod, so they run side by side: same cost, the run ends when the slowest job does
    # (Edgar 2026-11-29: "Can we not do multiples at one time?"). GPU_PARALLEL=1 goes back to one after another.
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=max(1, int(os.environ.get('GPU_PARALLEL', '6')))) as ex:
        for f in [ex.submit(run_once_more_on_bad_gpu, jid, d) for jid, d in todo]:
            f.result()


BAD_GPU = ('BAD_GPU_MACHINE', 'CUDA unknown error')


def run_once_more_on_bad_gpu(jid, d):
    """A job whose pod's GPU would not start is tried once more on the secure cloud (2026-11-30: a community RTX 3090
    failed with 'CUDA unknown error' on a material job; 2026-12-08: two community RTX 4090s did the same to Edgar's truck
    Fine build). The failed try costs cents and stays in gpu_attempts.jsonl, so the monthly cap still counts it. Only a
    machine fault is retried; any other failure keeps one paid attempt per job."""
    run(jid, d)
    try:
        job = json.load(open(os.path.join(d, 'job.json')))
        meta = json.load(open(os.path.join(d, 'out_gpu', 'meta.json')))
    except (OSError, ValueError):
        return
    if meta.get('cloud') != 'SECURE' and meta.get('status') == 'failed' and any(k in (meta.get('error') or '') for k in BAD_GPU):
        print(jid, 'GPU did not start on that machine; trying once more on the secure cloud', flush=True)
        run(jid, d, cloud='SECURE')


if __name__ == '__main__':
    main()
