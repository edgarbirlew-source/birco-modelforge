"""Runs INSIDE a RunPod GPU pod. Installs Hunyuan3D-2, generates shape (+ texture) for one job, serves results on :8000.

Inputs (env):
  JOB_TOKEN     one-time token; the Action uploads the job (tar.gz of job.json + images) with PUT /job.tgz?t=<token>
  HY_COMMIT     Tencent/Hunyuan3D-2 commit to install
Outputs (served at http://<pod>:8000/): status.json (step, done/failed), log.txt, mesh.glb, textured.glb, meta.json.
The pod never holds credentials: the GitHub Action polls this server, downloads the files and deletes the pod.
"""
import hashlib
import base64, io, json, os, subprocess, sys, tarfile, threading, time, traceback, http.server, functools

OUT = '/out'
os.makedirs(OUT, exist_ok=True)
T0 = time.time()
STATUS = {'step': 'starting', 'state': 'running', 't': 0}


def status(step, state='running', **kw):
    STATUS.update(step=step, state=state, t=round(time.time() - T0, 1), **kw)
    json.dump(STATUS, open(os.path.join(OUT, 'status.json'), 'w'))
    log('STATUS %s %s' % (state, step))


def log(msg):
    with open(os.path.join(OUT, 'log.txt'), 'a') as f:
        f.write('[%7.1f] %s\n' % (time.time() - T0, msg))


JOB_TGZ = '/job.tgz'


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=OUT, **k)

    def do_PUT(self):
        # the job arrives here after the pod starts (RunPod rejects large env values), guarded by a one-time token
        ok = self.path == '/job.tgz?t=' + os.environ.get('JOB_TOKEN', '') and os.environ.get('JOB_TOKEN') and not os.path.exists(JOB_TGZ)
        if not ok:
            self.send_response(403); self.end_headers(); return
        n = int(self.headers.get('Content-Length', '0'))
        data = self.rfile.read(n) if 0 < n < 50_000_000 else b''
        if not data:
            self.send_response(400); self.end_headers(); return
        open(JOB_TGZ + '.part', 'wb').write(data); os.replace(JOB_TGZ + '.part', JOB_TGZ)
        self.send_response(200); self.end_headers(); self.wfile.write(b'ok')


def serve():
    http.server.ThreadingHTTPServer(('0.0.0.0', 8000), Handler).serve_forever()


def sh(cmd, cwd=None):
    log('$ ' + cmd)
    p = subprocess.run(cmd, shell=True, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    log(p.stdout[-4000:])
    if p.returncode:
        raise RuntimeError('command failed (%d): %s' % (p.returncode, cmd))


def check_hunyuan_gpu():
    # Use a child process so the probe does not import Torch before dependencies are pinned.
    probe = 'import torch; torch.cuda.init(); torch.ones(1, device="cuda").add_(1); torch.cuda.synchronize()'
    p = subprocess.run([sys.executable, '-c', probe], stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, timeout=45)
    if p.returncode == 0:
        return
    log(p.stdout[-4000:])
    # The orchestrator already retries a flagged community machine once. Don't
    # classify arbitrary import, installation, or compiler failures as hardware.
    if 'CUDA unknown error' in p.stdout and 'torch._C._cuda_init()' in p.stdout:
        raise RuntimeError('BAD_GPU_MACHINE: CUDA initialization failed in Hunyuan preflight')
    raise RuntimeError('Hunyuan CUDA preflight failed; see worker log')


def watchdog(limit_s):
    # Second line of defence against cost: the Action deletes the pod, but if it never does, the pod removes itself.
    time.sleep(limit_s)
    log('watchdog: lifetime limit reached, removing this pod')
    subprocess.run('runpodctl remove pod "$RUNPOD_POD_ID"', shell=True)


def main():
    threading.Thread(target=serve, daemon=True).start()
    threading.Thread(target=watchdog, args=(int(os.environ.get('MAX_POD_S', '5400')),), daemon=True).start()
    status('unpacking job')
    jd = '/job'
    os.makedirs(jd, exist_ok=True)
    status('waiting for job upload')
    t = time.time()
    while not os.path.exists(JOB_TGZ):
        if time.time() - t > 1200:
            raise RuntimeError('no job was uploaded within 20 minutes')
        time.sleep(2)
    status('unpacking job')
    tarfile.open(JOB_TGZ, mode='r:gz').extractall(jd)
    job = json.load(open(os.path.join(jd, 'job.json')))
    if job.get('model') == 'material_sdxl':
        # PDF 17 material masters: one seamless base colour (pod_material.py travels in the job archive)
        sys.path.insert(0, jd)
        import pod_material
        meta = {}
        try:
            pod_material.run(job, jd, OUT, status, log, sh, meta)
        finally:
            meta['pod_total_s'] = round(time.time() - T0, 1)
            json.dump(meta, open(os.path.join(OUT, 'meta.json'), 'w'), indent=1)
        status('finished', 'done')
        return
    if job.get('model') == 'trellis2':
        # TRELLIS.2 path: its code travels in the job archive (pod_trellis2.py), not in the pod's environment
        sys.path.insert(0, jd)
        import pod_trellis2
        meta = {}
        try:
            pod_trellis2.run(job, jd, OUT, status, log, sh, meta)
        finally:
            meta['pod_total_s'] = round(time.time() - T0, 1)
            json.dump(meta, open(os.path.join(OUT, 'meta.json'), 'w'), indent=1)
        status('finished', 'done')
        return
    character_input_sha256 = None
    character_view_sha256 = None
    plan = job.get('character_plan')
    if isinstance(plan, dict) and plan.get('version') == 2:
        sys.path.insert(0, jd)
        from character_views import approved_views
        _, character_view_sha256, character_input_sha256 = approved_views(job, jd)
    elif plan is not None:
        if (plan.get('version') != 1 or plan.get('recipe') != 'single_character' or
                plan.get('reviewers') != ['Claude', 'Gemini', 'OpenAI'] or job.get('views') or
                job.get('model') != 'hunyuan3d_2' or job.get('images') != ['photo_0.jpg']):
            raise RuntimeError('Invalid single-character worker plan')
        with open(os.path.join(jd, 'photo_0.jpg'), 'rb') as source:
            character_input_sha256 = hashlib.sha256(source.read()).hexdigest()
        if character_input_sha256 != plan.get('sha256'):
            raise RuntimeError('Character reference differs from the approved worker input')
    commit = os.environ.get('HY_COMMIT', 'main')

    status('checking Hunyuan GPU')
    check_hunyuan_gpu()
    status('installing Hunyuan3D-2')
    sh('git clone https://github.com/Tencent/Hunyuan3D-2 /hy && git -C /hy checkout %s' % commit)
    # same library versions as the CPU runs; newer diffusers needs a newer torch than the pod image has
    open('/constraints.txt', 'w').write('diffusers==0.31.0\ntransformers==4.48.3\naccelerate==1.2.1\n'
                                        'huggingface-hub==0.27.1\nnumpy<2\npymeshlab<2025\ntorch==2.4.1\ntorchvision==0.19.1\n')
    sh('pip install -q -r requirements.txt -c /constraints.txt', cwd='/hy')
    sh('pip install -q -e .', cwd='/hy')
    texture = job.get('texture', True)
    if texture:
        status('building texture renderer (CUDA)')
        sh('pip install -q --no-build-isolation .', cwd='/hy/hy3dgen/texgen/custom_rasterizer')
        dr = '/hy/hy3dgen/texgen/differentiable_renderer'
        # older Hunyuan3D-2 commits ship compile_mesh_painter.sh; the pinned one builds with setup.py (as its README says)
        sh('bash compile_mesh_painter.sh' if os.path.exists(dr + '/compile_mesh_painter.sh') else 'python setup.py build_ext --inplace', cwd=dr)   # mesh_render imports .mesh_processor from the package folder

    sys.path.insert(0, '/hy')   # the legacy editable install is not always on the path
    import torch
    from PIL import Image
    from hy3dgen.rembg import BackgroundRemover
    from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline, FloaterRemover, DegenerateFaceRemover
    meta = {'device': torch.cuda.get_device_name(0), 'code': 'github.com/Tencent/Hunyuan3D-2@' + commit,
            'licence': 'Tencent Hunyuan 3D 2.0 Community License (not EU/UK/KR; >1M MAU needs a Tencent licence)'}
    mv = job['model'] == 'hunyuan3d_2mv'
    repo, sub = ('tencent/Hunyuan3D-2mv', 'hunyuan3d-dit-v2-mv') if mv else ('tencent/Hunyuan3D-2', 'hunyuan3d-dit-v2-0')
    sub = job.get('gpu_subfolder', sub)
    meta['model'] = repo + '/' + sub

    status('loading shape model')
    t = time.time()
    pipe = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(repo, subfolder=sub, device='cuda', dtype=torch.float16)
    meta['model_load_s'] = round(time.time() - t, 1)
    rm = BackgroundRemover()

    def load(f):
        from PIL import ImageOps
        im = ImageOps.exif_transpose(Image.open(os.path.join(jd, f)))   # upright, whatever the camera's turn note says
        return rm(im.convert('RGB')) if im.mode != 'RGBA' else im
    if mv:
        cond = {v: load(f) for v, f in job['views'].items()}
        for v, im in cond.items():
            im.save(os.path.join(OUT, 'input_seen_%s.png' % v))
        front = cond.get('front') or next(iter(cond.values()))
        if character_view_sha256:
            meta['character_view_sha256'] = character_view_sha256
            meta['character_input_sha256'] = character_input_sha256
            meta['character_seen_views_sha256'] = {}
            for view in cond:
                with open(os.path.join(OUT, 'input_seen_%s.png' % view), 'rb') as image:
                    meta['character_seen_views_sha256'][view] = hashlib.sha256(image.read()).hexdigest()
            front.save(os.path.join(OUT, 'input_seen.png'))
            with open(os.path.join(OUT, 'input_seen.png'), 'rb') as image:
                meta['character_seen_sha256'] = hashlib.sha256(image.read()).hexdigest()
    else:
        cond = front = load(job['images'][0])
        seen = os.path.join(OUT, 'input_seen.png')
        cond.save(seen)
        if character_input_sha256:
            meta['character_input_sha256'] = character_input_sha256
            with open(seen, 'rb') as image:
                meta['character_seen_sha256'] = hashlib.sha256(image.read()).hexdigest()

    status('generating shape')
    t = time.time()
    steps = job.get('gpu_steps', 50)
    octree = job.get('gpu_octree_resolution', 384)
    mesh = pipe(image=cond, num_inference_steps=steps, octree_resolution=octree, num_chunks=200000,
                generator=torch.manual_seed(job.get('seed', 1234)), output_type='trimesh')[0]
    mesh.export(os.path.join(OUT, 'mesh_raw.glb'))   # keep the raw result whatever happens next
    try:
        mesh = DegenerateFaceRemover()(FloaterRemover()(mesh))
        meta['cleanup'] = 'pymeshlab floater + degenerate-face removal'
    except Exception as e:
        # fallback: keep the large connected parts with trimesh only
        parts = mesh.split(only_watertight=False)
        big = max(len(p.faces) for p in parts)
        import trimesh
        mesh = trimesh.util.concatenate([p for p in parts if len(p.faces) >= 0.01 * big])
        meta['cleanup'] = 'trimesh fallback (pymeshlab failed: %s)' % str(e)[:120]
    meta.update(shape_s=round(time.time() - t, 1), steps=steps, octree_resolution=octree)
    mesh.export(os.path.join(OUT, 'mesh.glb'))
    meta['mesh'] = {'vertices': int(len(mesh.vertices)), 'faces': int(len(mesh.faces)),
                    'watertight': bool(mesh.is_watertight), 'components': int(len(mesh.split(only_watertight=False)))}
    nf = job.get('gpu_max_faces')
    if nf and len(mesh.faces) > nf:
        # lighter mesh for painting and for the game: Hunyuan's own reducer (pymeshlab quadric edge collapse)
        from hy3dgen.shapegen import FaceReducer
        mesh = FaceReducer()(mesh, max_facenum=int(nf))
        mesh.export(os.path.join(OUT, 'mesh_reduced.glb'))
        meta['reduced_faces'] = int(len(mesh.faces))
    del pipe
    torch.cuda.empty_cache()

    if texture:
        status('painting texture')
        from hy3dgen.texgen import Hunyuan3DPaintPipeline
        t = time.time()
        paint = Hunyuan3DPaintPipeline.from_pretrained('tencent/Hunyuan3D-2')
        tm = paint(mesh, image=front)
        tm.export(os.path.join(OUT, 'textured.glb'))
        meta['texture_s'] = round(time.time() - t, 1)
        meta['texture_from'] = 'front view' if mv else 'the photo'

    meta['pod_total_s'] = round(time.time() - T0, 1)
    json.dump(meta, open(os.path.join(OUT, 'meta.json'), 'w'), indent=1)
    status('finished', 'done')


if __name__ == '__main__':
    try:
        main()
    except Exception:
        log(traceback.format_exc())
        status('error', 'failed', error=traceback.format_exc()[-2000:])
    while True:          # keep serving until the Action downloads the files and deletes the pod
        time.sleep(30)
