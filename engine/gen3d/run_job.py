"""ModelForge image-to-3D job runner (prototype).

Runs a real open-source image-to-3D model on every job folder under jobs/ that has no out/ yet.
A job folder holds job.json and its input image(s). Outputs go to jobs/<id>/out/:
  mesh.glb          generated mesh (vertex colours), model's own frame, Y up after the fix below
  input_seen.png    the image exactly as the model saw it (after background removal and centring)
  turntable_XX.png  views rendered by the model itself (its neural field, not the mesh)
  meta.json         model, weights, licence, timings, mesh statistics

Models:
  hunyuan3d_2    tencent/Hunyuan3D-2 shape DiT (flow matching, 3D VAE latents). Single image.
  hunyuan3d_2mv  tencent/Hunyuan3D-2mv: the same family conditioned on up to 4 views
                 (front, left, back, right). Tencent Hunyuan 3D 2.0 Community License: not
                 licensed in the EU, UK or South Korea; separate licence above 1M MAU.
  triposr  VAST-AI-Research/TripoSR + stabilityai/TripoSR weights (MIT). Single image, feed-forward
           (transformer -> triplane NeRF -> marching cubes). Runs on CPU.

usage: MODELS=triposr python engine/gen3d/run_job.py JOBS_DIR [--force]
MODELS limits which job models this run handles (each workflow installs one model family).
"""
import json, os, sys, time, traceback, hashlib
import numpy as np
from PIL import Image

JOBS = sys.argv[1] if len(sys.argv) > 1 else 'jobs'
FORCE = '--force' in sys.argv
TSR_DIR = os.environ.get('TSR_DIR', 'third_party/TripoSR')
sys.path.insert(0, TSR_DIR)


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


_model = {}


def triposr():
    if 'tsr' in _model:
        return _model['tsr']
    import torch
    from tsr.system import TSR
    t = time.time()
    m = TSR.from_pretrained('stabilityai/TripoSR', config_name='config.yaml', weight_name='model.ckpt')
    m.renderer.set_chunk_size(8192)
    m.to('cpu')
    _model['tsr'] = (m, time.time() - t)
    return _model['tsr']


def prep(path, ratio):
    import rembg
    from tsr.utils import remove_background, resize_foreground
    sess = _model.setdefault('rembg', rembg.new_session())
    im = remove_background(Image.open(path).convert('RGBA') if path.endswith('.png') else Image.open(path), sess)
    im = resize_foreground(im, ratio)
    a = np.array(im).astype(np.float32) / 255.0
    a = a[:, :, :3] * a[:, :, 3:4] + (1 - a[:, :, 3:4]) * 0.5
    return Image.fromarray((a * 255.0).astype(np.uint8))


def run_triposr(job, d, out):
    import torch, trimesh
    m, load_s = triposr()
    meta = {'model': 'TripoSR', 'code': 'github.com/VAST-AI-Research/TripoSR@' + os.environ.get('TSR_COMMIT', '?'),
            'weights': 'huggingface.co/stabilityai/TripoSR model.ckpt', 'licence': 'MIT (code and weights)',
            'device': 'cpu', 'model_load_s': round(load_s, 1)}
    img_path = os.path.join(d, job['images'][0])
    t = time.time()
    im = prep(img_path, job.get('foreground_ratio', 0.85))
    im.save(os.path.join(out, 'input_seen.png'))
    meta['preprocess_s'] = round(time.time() - t, 1)
    t = time.time()
    with torch.no_grad():
        codes = m([im], device='cpu')
    meta['inference_s'] = round(time.time() - t, 1)
    t = time.time()
    res = job.get('mc_resolution', 256)
    try:
        meshes = m.extract_mesh(codes, True, resolution=res)
    except TypeError:
        meshes = m.extract_mesh(codes, resolution=res)
    mesh = meshes[0]
    meta['mesh_s'] = round(time.time() - t, 1)
    # TripoSR output is Z up; turn it to Y up (glTF convention) so viewers show it upright
    R = trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0])
    mesh.apply_transform(R)
    mesh.export(os.path.join(out, 'mesh.glb'))
    meta['mesh'] = {'vertices': int(len(mesh.vertices)), 'faces': int(len(mesh.faces)),
                    'watertight': bool(mesh.is_watertight), 'bbox_extent': [round(float(x), 4) for x in mesh.extents],
                    'components': int(len(mesh.split(only_watertight=False)))}
    t = time.time()
    try:
        views = m.render(codes, n_views=8, return_type='pil')[0]
        for i, v in enumerate(views):
            v.save(os.path.join(out, 'turntable_%02d.png' % i))
        meta['render_s'] = round(time.time() - t, 1)
    except Exception as e:
        meta['render_error'] = repr(e)[:300]
    return meta


def run_hunyuan(job, d, out):
    import torch, trimesh
    from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline
    from hy3dgen.rembg import BackgroundRemover
    mv = job['model'] == 'hunyuan3d_2mv'
    repo, sub = ('tencent/Hunyuan3D-2mv', 'hunyuan3d-dit-v2-mv') if mv else ('tencent/Hunyuan3D-2', 'hunyuan3d-dit-v2-0')
    sub = job.get('subfolder', sub)
    dt = {'float32': torch.float32, 'bfloat16': torch.bfloat16}[job.get('dtype', 'float32')]
    torch.set_num_threads(os.cpu_count() or 2)
    key = repo + sub
    t = time.time()
    if key not in _model:
        _model[key] = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(repo, subfolder=sub, device='cpu', dtype=dt)
    pipe = _model[key]
    meta = {'model': repo + '/' + sub, 'code': 'github.com/Tencent/Hunyuan3D-2@' + os.environ.get('HY_COMMIT', '?'),
            'licence': 'Tencent Hunyuan 3D 2.0 Community License (not EU/UK/KR; >1M MAU needs a Tencent licence)',
            'device': 'cpu (%s)' % job.get('dtype', 'float32'), 'model_load_s': round(time.time() - t, 1)}
    rm = _model.setdefault('hyrembg', BackgroundRemover())
    t = time.time()
    def load(f):
        im = Image.open(os.path.join(d, f))
        if job.get('mirror', {}).get(f):
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        im = rm(im.convert('RGB')) if im.mode != 'RGBA' else im
        return im
    if mv:
        imgs = {v: load(f) for v, f in job['views'].items()}
        for v, im in imgs.items():
            im.save(os.path.join(out, 'input_seen_%s.png' % v))
        cond = imgs
    else:
        cond = load(job['images'][0]); cond.save(os.path.join(out, 'input_seen.png'))
    meta['preprocess_s'] = round(time.time() - t, 1)
    t = time.time()
    mesh = pipe(image=cond, num_inference_steps=job.get('steps', 30), octree_resolution=job.get('octree_resolution', 256),
                num_chunks=job.get('num_chunks', 20000), generator=torch.manual_seed(job.get('seed', 1234)),
                output_type='trimesh')[0]
    meta['inference_s'] = round(time.time() - t, 1)
    meta['steps'] = job.get('steps', 30); meta['octree_resolution'] = job.get('octree_resolution', 256)
    mesh.export(os.path.join(out, 'mesh.glb'))
    meta['mesh'] = {'vertices': int(len(mesh.vertices)), 'faces': int(len(mesh.faces)),
                    'watertight': bool(mesh.is_watertight), 'bbox_extent': [round(float(x), 4) for x in mesh.extents],
                    'components': int(len(mesh.split(only_watertight=False)))}
    return meta


def main():
    allowed = os.environ.get('MODELS', 'triposr').split(',')
    for jid in sorted(os.listdir(JOBS)):
        d = os.path.join(JOBS, jid)
        jp = os.path.join(d, 'job.json')
        out = os.path.join(d, 'out')
        if not os.path.isfile(jp):
            continue
        mp = os.path.join(out, 'meta.json')
        if os.path.isfile(mp) and not FORCE and json.load(open(mp)).get('status') == 'done':
            continue
        job = json.load(open(jp))
        if job.get('model', 'triposr') not in allowed or job.get('hold') or job.get('device') == 'gpu':
            continue
        os.makedirs(out, exist_ok=True)
        t0 = time.time()
        try:
            meta = {'triposr': run_triposr, 'hunyuan3d_2': run_hunyuan,
                    'hunyuan3d_2mv': run_hunyuan}[job.get('model', 'triposr')](job, d, out)
            meta['status'] = 'done'
        except Exception:
            meta = {'status': 'failed', 'error': traceback.format_exc()[-3000:]}
        meta.update({'job': job, 'inputs_sha256': {f: sha(os.path.join(d, f)) for f in (job.get('images') or list(job['views'].values()))},
                     'total_s': round(time.time() - t0, 1), 'runner': os.environ.get('RUNNER_NAME', 'local'),
                     'finished_utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())})
        json.dump(meta, open(os.path.join(out, 'meta.json'), 'w'), indent=1)
        print(jid, meta['status'], meta.get('total_s'), meta.get('mesh'), flush=True)


if __name__ == '__main__':
    main()
