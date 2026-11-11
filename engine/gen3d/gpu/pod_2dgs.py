"""Runs INSIDE a RunPod GPU pod: 2D Gaussian Splatting surface fit (hbb1/2d-gaussian-splatting) on given cameras.

One smooth surface is fitted to every photo at once (photometric + depth-distortion + normal-consistency losses), then
a mesh is extracted by TSDF fusion of the fitted surface's depth inside the cut-outs. Run twice on one pod:
  build - without the job's holdout photos (for the honest test);  all - every photo (the delivered model).
Job layout: img/*.png (RGBA, alpha = cut-out, undistorted), sparse/{cameras,images,points3D}.txt (PINHOLE), job.json.
Served on :8000: status.json, log.txt, meta.json, gs_build.ply, gs_all.ply.
"""
import io, json, os, subprocess, sys, tarfile, threading, time, traceback, http.server, itertools, struct, urllib.parse

LOCAL = os.environ.get('POD_LOCAL_TEST') == '1'   # CPU dry run on a laptop: SIFT stands in for SuperPoint, no PatchMatch
ROOT = os.environ.get('POD_ROOT', '')
OUT = ROOT + '/out'
os.makedirs(OUT, exist_ok=True)
T0 = time.time()
STATUS = {'step': 'starting', 'state': 'running', 't': 0}
JD = ROOT + '/job'
PARTS = ROOT + '/parts'
os.makedirs(PARTS, exist_ok=True)


def log(msg):
    with open(os.path.join(OUT, 'log.txt'), 'a') as f:
        f.write('[%7.1f] %s\n' % (time.time() - T0, msg))


def status(step, state='running', **kw):
    STATUS.update(step=step, state=state, t=round(time.time() - T0, 1), **kw)
    json.dump(STATUS, open(os.path.join(OUT, 'status.json'), 'w'))
    log('STATUS %s %s' % (state, step))


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=OUT, **k)

    def log_message(self, *a):
        pass

    def do_PUT(self):
        u = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query))
        tok = os.environ.get('JOB_TOKEN', '')
        if u.path != '/job.part' or not tok or q.get('t') != tok or os.path.exists(JD + '.ready'):
            self.send_response(403); self.end_headers(); return
        n = int(self.headers.get('Content-Length', '0'))
        data = self.rfile.read(n) if 0 < n < 99_000_000 else b''
        if not data:
            self.send_response(400); self.end_headers(); return
        i, tot = int(q['i']), int(q['n'])
        p = os.path.join(PARTS, '%03d' % i)
        open(p + '.tmp', 'wb').write(data); os.replace(p + '.tmp', p)
        if len(os.listdir(PARTS)) == tot and all(os.path.exists(os.path.join(PARTS, '%03d' % k)) for k in range(tot)):
            with open(ROOT + '/job.tgz', 'wb') as f:
                for k in range(tot):
                    f.write(open(os.path.join(PARTS, '%03d' % k), 'rb').read())
            open(JD + '.ready', 'w').write('ok')
        self.send_response(200); self.end_headers(); self.wfile.write(b'ok')


def serve():
    http.server.ThreadingHTTPServer(('0.0.0.0', 8000), Handler).serve_forever()


def sh(cmd):
    log('$ ' + cmd)
    p = subprocess.run(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    log(p.stdout[-3000:])
    if p.returncode:
        raise RuntimeError('command failed (%d): %s' % (p.returncode, cmd))


def watchdog(limit_s):
    time.sleep(limit_s)
    log('watchdog: lifetime limit reached, removing this pod')
    subprocess.run('runpodctl remove pod "$RUNPOD_POD_ID"', shell=True)



REPO = 'https://github.com/hbb1/2d-gaussian-splatting'

DUMP = """
import sys, numpy as np, torch
sys.path.insert(0, '/gs')
from argparse import ArgumentParser
from arguments import ModelParams, PipelineParams, get_combined_args
from gaussian_renderer import GaussianModel, render
from scene import Scene
ap = ArgumentParser(); mp = ModelParams(ap, sentinel=True); pp = PipelineParams(ap)
ap.add_argument('--iteration', default=-1, type=int); ap.add_argument('--out', required=True)
args = get_combined_args(ap); ds = mp.extract(args); pipe = pp.extract(args)
g = GaussianModel(ds.sh_degree); sc = Scene(ds, g, load_iteration=args.iteration, shuffle=False)
bg = torch.zeros(3, device='cuda'); res = {}
with torch.no_grad():
    for cam in sc.getTrainCameras():
        pk = render(cam, g, pipe, bg)
        d = pk['surf_depth'][0].cpu().numpy(); a = pk['rend_alpha'][0].cpu().numpy(); c = pk['render'].clamp(0, 1).cpu().numpy()
        n = torch.nn.functional.normalize(pk['rend_normal'], dim=0).cpu().numpy()
        ys, xs = np.nonzero(a > 0.05); H, W = a.shape
        x0, y0, x1, y1 = max(0, xs.min() - 8), max(0, ys.min() - 8), min(W, xs.max() + 9), min(H, ys.max() + 9)
        k = cam.image_name
        res[k] = d[y0:y1, x0:x1].astype(np.float16); res[k + '|a'] = (a[y0:y1, x0:x1] * 255).astype(np.uint8)
        res[k + '|box'] = np.array([x0, y0, x1, y1, W, H])
names = sorted(k for k in res if '|' not in k)
for i in range(0, len(names), 8):      # parts stay well under GitHub's 100 MB file limit
    np.savez_compressed(args.out + '_%d.npz' % (i // 8), **{k + s: res[k + s] for k in names[i:i + 8] for s in ('', '|a', '|box')})
print('dumped', len(names), 'views')
"""


def subset(name, keep):
    d = ROOT + '/data/' + name; os.makedirs(d + '/images', exist_ok=True); os.makedirs(d + '/sparse/0', exist_ok=True)
    for f in ('cameras.txt', 'points3D.txt'):
        sh('cp %s/sparse/%s %s/sparse/0/' % (JD, f, d))
    lines = [l for l in open(JD + '/sparse/images.txt').read().split('\n') if l.strip() and not l.startswith('#')]
    with open(d + '/sparse/0/images.txt', 'w') as f:
        for l in lines:
            n = l.split()[-1]
            if n in keep:
                f.write(l + '\n\n'); os.symlink(JD + '/img/' + n, d + '/images/' + n)
    return d


def main():
    threading.Thread(target=serve, daemon=True).start()
    threading.Thread(target=watchdog, args=(int(os.environ.get('MAX_POD_S', '5400')),), daemon=True).start()
    meta = {}
    try:
        status('waiting for job upload')
        while not os.path.exists(JD + '.ready'):
            time.sleep(2)
        os.makedirs(JD, exist_ok=True); sh('tar xzf %s/job.tgz -C %s' % (ROOT, JD))
        job = json.load(open(JD + '/job.json')); hold = set(h + '.png' for h in job.get('holdout', []))
        names = sorted(os.listdir(JD + '/img'))
        status('checking the GPU')
        sh('nvidia-smi --query-gpu=name,driver_version --format=csv && python -c "import torch; assert torch.cuda.is_available(); print(torch.ones(2, device=\'cuda\').sum().item())"')
        status('installing 2DGS')
        sh('apt-get update -qq && apt-get install -y -qq libgl1 libegl1 libusb-1.0-0 libudev1 libx11-6 libxcb1 libbsd0 libcap2 libglib2.0-0 libgomp1 git >/dev/null')
        sh('cd %s && git clone --recursive %s gs' % (ROOT or '/', REPO))
        G = (ROOT or '') + '/gs'
        sh('python -c "import torch,numpy;print(torch.__version__,numpy.__version__)" > /tmp/v.txt; cat /tmp/v.txt')
        open('/tmp/pin.py', 'w').write("import torch\nopen('/tmp/c.txt','w').write('torch=='+torch.__version__.split('+')[0]+'\\nnumpy<2\\n')\n")
        sh('python /tmp/pin.py && cat /tmp/c.txt')
        sh('pip install -q --ignore-installed blinker')   # the image ships a distutils blinker that pip cannot replace
        sh('pip install -q -c /tmp/c.txt plyfile tqdm open3d trimesh opencv-python-headless mediapy matplotlib scikit-image')
        sh('python -c "import open3d"')   # open3d needs several system libraries: check before the long CUDA build
        os.environ['TORCH_CUDA_ARCH_LIST'] = '8.0;8.6;8.9;9.0'
        sh('cd %s && pip install -q --no-build-isolation submodules/diff-surfel-rasterization submodules/simple-knn' % G)
        # fail in the first minutes, not after an hour of fitting: everything render.py imports must load now
        sh('cd %s && python -c "import open3d, plyfile, mediapy, trimesh, diff_surfel_rasterization, simple_knn; from utils.mesh_utils import GaussianExtractor"' % G)
        p = job.get('params', {})
        it = int(p.get('iterations', 30000))
        for tag, keep in (('build', [n for n in names if n not in hold]), ('all', names)):
            d = subset(tag, set(keep)); m = ROOT + '/work/' + tag
            status('fitting surface (%s, %d photos, %d steps)' % (tag, len(keep), it))
            sh('cd %s && python train.py -s %s -m %s -i images -r %s --depth_ratio %s --lambda_dist %s --lambda_normal %s --iterations %d '
               '--test_iterations -1 --save_iterations %d --quiet' % (G, d, m, p.get('resolution', 1), p.get('depth_ratio', 1.0), p.get('lambda_dist', 1000),
                                                                      p.get('lambda_normal', 0.05), it, it))
            status('saving fitted depth maps (%s)' % tag)
            open(G + '/dump_maps.py', 'w').write(DUMP)
            sh('cd %s && python dump_maps.py -m %s --out %s/gs_maps_%s' % (G, m, OUT, tag))   # meshed off the pod, with our own cameras
            status('extracting mesh (%s)' % tag)
            try:      # 2DGS's own TSDF mesh is a bonus; it came out empty once, so it must not stop the run
                sh('cd %s && python render.py -s %s -m %s -i images --skip_test --skip_train --depth_ratio %s --num_cluster %d '
                   '--voxel_size %s --sdf_trunc %s --depth_trunc %s' % (G, d, m, p.get('depth_ratio', 1.0), p.get('num_cluster', 1),
                                                                        p.get('voxel_size', 0.008), p.get('sdf_trunc', 0.04), p.get('depth_trunc', 20)))
                sh('f=%s/train/ours_%d/fuse.ply; [ $(stat -c%%s $f) -lt 90000000 ] && cp $f %s/gs_%s.ply' % (m, it, OUT, tag))
            except Exception as e:
                log('own mesh failed: %s' % e)
            meta[tag] = dict(photos=len(keep), seconds=round(time.time() - T0))
        json.dump(meta, open(OUT + '/meta.json', 'w'), indent=1)
        status('finished', 'done')
    except Exception:
        log(traceback.format_exc()); json.dump(meta, open(OUT + '/meta.json', 'w'), indent=1)
        status('error', 'failed', error=traceback.format_exc()[-2000:])
    time.sleep(1800)


if __name__ == '__main__':
    main()
