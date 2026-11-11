"""TRELLIS.2 (Microsoft, MIT licence) image-to-3D inside a RunPod pod. Called by pod_job.py when job["model"] == "trellis2".

TRELLIS.2 builds shape on a sparse voxel grid (O-Voxel) instead of a soft signed-distance blob, so it keeps sharp
panel edges and creases. One pod run can process several input images (job["images"]); each gives t2_<n>.glb
(textured, PBR base colour / metal / roughness baked to a texture) plus its preprocessed input.

Job keys:  images [..]          input images (RGBA keeps its own cut-out; RGB gets BiRefNet background removal)
           t2_pipeline_type     '1536_cascade' (default), '1024_cascade', '1024' or '512'
           t2_decimation        target face count of the exported mesh (default 400000)
           t2_texture_size      default 2048
           seed                 default 1234
The upstream config names two gated Hugging Face models (DINOv3 and RMBG-2.0). This pod has no Hugging Face token,
so it checks which of a short list of public copies it can read and patches the local pipeline.json to use it.
That check runs before the long CUDA builds, so a missing model fails the job in a minute instead of half an hour.
"""
import json, os, time

T2_COMMIT = '75fbf0183001ed9876c8dbb35de6b68552ee08bd'
EXT = {'CuMesh': ('https://github.com/JeffreyXiang/CuMesh', '12289e1062f0603f2f0d0771b02e1395d247f26f'),
       'FlexGEMM': ('https://github.com/JeffreyXiang/FlexGEMM', '6dd94a859c26ee8246888502eada3dd8ad85532e'),
       'nvdiffrec': ('https://github.com/JeffreyXiang/nvdiffrec', 'b296927cc7fd01c2ac1087c8065c4d7248f72da4'),
       'nvdiffrast': ('https://github.com/NVlabs/nvdiffrast', 'v0.4.0')}
FLASH_WHL = ('https://github.com/Dao-AILab/flash-attention/releases/download/v2.7.3/'
             'flash_attn-2.7.3+cu12torch2.6cxx11abiFALSE-cp311-cp311-linux_x86_64.whl')
DINO = ['facebook/dinov3-vitl16-pretrain-lvd1689m', 'camenduru/dinov3-vitl16-pretrain-lvd1689m',
        'PIA-SPACE-LAB/dinov3-vitl-pretrain-lvd1689m']
REMBG = ['briaai/RMBG-2.0', 'ZhengPeng7/BiRefNet']
WD = '/t2w'


def readable(repo, files=('config.json',)):
    from huggingface_hub import hf_hub_download
    try:
        for f in files:
            hf_hub_download(repo, f)
        return True
    except Exception:
        return False


def check():
    """Downloads the weights and picks readable copies of the gated models. Runs in its own Python process: the
    later installs upgrade huggingface_hub, and a copy already imported here would then break transformers."""
    from huggingface_hub import snapshot_download
    snapshot_download('microsoft/TRELLIS.2-4B', local_dir=WD)
    cfg = json.load(open(WD + '/pipeline.json'))
    a = cfg['args']
    want_d = a['image_cond_model']['args'].get('model_name')
    want_r = a['rembg_model']['args'].get('model_name')
    dino = next((m for m in [want_d] + [m for m in DINO if m != want_d] if readable(m, ('config.json', 'model.safetensors'))), None)
    rembg = next((m for m in [want_r] + [m for m in REMBG if m != want_r] if m and readable(m)), None)
    if dino:
        a['image_cond_model']['args']['model_name'] = dino
    if rembg:
        a['rembg_model']['args']['model_name'] = rembg
    json.dump(cfg, open(WD + '/pipeline.json', 'w'), indent=1)
    json.dump(dict(image_encoder=dino, background_remover=rembg, image_encoder_upstream=want_d, background_remover_upstream=want_r),
              open(WD + '/check.json', 'w'))


def run(job, jd, OUT, status, log, sh0, meta):
    def sh(cmd, tries=4):
        # community-cloud hosts sometimes lose DNS or drop downloads for a minute: retry network steps
        for k in range(tries):
            try:
                return sh0(cmd)
            except RuntimeError as e:
                if k == tries - 1:
                    raise
                log('retrying in %d s after: %s' % (30 * (k + 1), str(e)[:200])); time.sleep(30 * (k + 1))
    status('checking TRELLIS.2 weights')
    sh('pip install -q "huggingface_hub>=0.34,<1.0" safetensors')
    sh('python %s check' % os.path.abspath(__file__))
    c = json.load(open(WD + '/check.json'))
    log('model choice: %s' % c)
    if not c['image_encoder']:
        raise RuntimeError('no readable copy of the DINOv3 image encoder (%s)' % ', '.join(DINO))
    meta.update(c)

    status('installing TRELLIS.2')
    sh('rm -rf /t2 && git clone https://github.com/microsoft/TRELLIS.2 /t2 && git -C /t2 checkout %s' % T2_COMMIT)
    # o-voxel's Eigen submodule lives on gitlab.com, whose clones sometimes die midway: retry, then fall back to the
    # Eigen 3.4.0 release archive (header-only, same major version)
    for k in range(3):
        try:
            sh('git -C /t2 submodule update --init --recursive', tries=1); break
        except RuntimeError as e:
            log('submodule fetch failed (try %d): %s' % (k + 1, str(e)[:200])); time.sleep(20)
    else:
        e3 = '/t2/o-voxel/third_party/eigen'
        sh('rm -rf %s && mkdir -p %s && curl -fsSL --retry 5 https://gitlab.com/libeigen/eigen/-/archive/3.4.0/eigen-3.4.0.tar.gz'
           ' | tar xz --strip-components=1 -C %s' % (e3, e3, e3))
        meta['eigen'] = '3.4.0 release archive (submodule clone failed)'
    sh('pip install -q torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu124')
    sh('pip install -q imageio imageio-ffmpeg tqdm easydict opencv-python-headless ninja trimesh "transformers>=4.56,<5" '
       'pandas lpips zstandard kornia timm "numpy<2.3" "huggingface_hub>=0.34,<1.0" ' + FLASH_WHL)
    sh('pip install -q git+https://github.com/EasternJournalist/utils3d.git@9a4eb15e4021b67b12c460c7057d642626897ec8')
    import subprocess
    cap = subprocess.run('python -c "import torch;print(\'%d.%d\' % torch.cuda.get_device_capability(0))"', shell=True,
                         stdout=subprocess.PIPE, text=True).stdout.strip()
    os.environ['TORCH_CUDA_ARCH_LIST'] = cap or '8.6'   # build the CUDA extensions for this GPU only: much faster
    os.environ.setdefault('MAX_JOBS', str(max(4, (os.cpu_count() or 8) // 2)))
    meta['cuda_arch'] = os.environ['TORCH_CUDA_ARCH_LIST']
    for name, (url, ref) in EXT.items():
        status('building %s (CUDA)' % name)
        d = '/ext/' + name
        sh('rm -rf %s && git clone %s %s && git -C %s checkout %s && git -C %s submodule update --init --recursive' % (d, url, d, d, ref, d))
        sh('pip install -q --no-build-isolation %s' % d)
    status('building o-voxel (CUDA)')
    sh('pip install -q --no-build-isolation /t2/o-voxel')

    os.environ['PYTORCH_CUDA_ALLOC_CONF'] = 'expandable_segments:True'
    os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
    import sys
    sys.path.insert(0, '/t2')
    import torch
    from PIL import Image
    from trellis2.pipelines import Trellis2ImageTo3DPipeline
    import o_voxel
    meta.update(device=torch.cuda.get_device_name(0), code='github.com/microsoft/TRELLIS.2@' + T2_COMMIT,
                model='microsoft/TRELLIS.2-4B', licence='MIT (TRELLIS.2 code and weights); DINOv3 encoder under the DINOv3 licence')
    status('loading TRELLIS.2')
    t = time.time()
    pipe = Trellis2ImageTo3DPipeline.from_pretrained(WD)
    pipe.cuda()
    meta['model_load_s'] = round(time.time() - t, 1)
    ptype = job.get('t2_pipeline_type', '1536_cascade')
    results = []
    for i, f in enumerate(job['images']):
        status('generating %d/%d (%s)' % (i + 1, len(job['images']), f))
        r = {'input': f}
        im = Image.open(os.path.join(jd, f))
        t = time.time()
        for pt in [ptype] + [p for p in ('1024_cascade', '512') if p != ptype]:
            try:
                torch.cuda.empty_cache()
                mesh = pipe.run(im, seed=job.get('seed', 1234), pipeline_type=pt)[0]
                r['pipeline_type'] = pt
                break
            except torch.cuda.OutOfMemoryError as e:
                log('out of GPU memory at %s, trying a lower resolution: %s' % (pt, str(e)[:200]))
        else:
            r['error'] = 'out of GPU memory at every resolution'
            results.append(r)
            continue
        r['generate_s'] = round(time.time() - t, 1)
        try:
            pipe.preprocess_image(Image.open(os.path.join(jd, f))).save(os.path.join(OUT, 't2_%d_input_seen.png' % i))
        except Exception as e:
            log('could not save the preprocessed input: %s' % e)
        r['raw_faces'] = int(mesh.faces.shape[0])
        mesh.simplify(16777216)   # nvdiffrast limit, as in the upstream example
        status('exporting %d/%d' % (i + 1, len(job['images'])))
        t = time.time()
        glb = o_voxel.postprocess.to_glb(vertices=mesh.vertices, faces=mesh.faces, attr_volume=mesh.attrs, coords=mesh.coords,
                                         attr_layout=mesh.layout, voxel_size=mesh.voxel_size,
                                         aabb=[[-0.5, -0.5, -0.5], [0.5, 0.5, 0.5]],
                                         decimation_target=int(job.get('t2_decimation', 400000)),
                                         texture_size=int(job.get('t2_texture_size', 2048)),
                                         remesh=True, remesh_band=1, remesh_project=0, verbose=True)
        glb.export(os.path.join(OUT, 't2_%d.glb' % i), extension_webp=False)
        r['export_s'] = round(time.time() - t, 1)
        r['faces'] = int(len(glb.faces)) if hasattr(glb, 'faces') else None
        results.append(r)
        del mesh
        torch.cuda.empty_cache()
        json.dump(results, open(os.path.join(OUT, 't2_results.json'), 'w'), indent=1)
    meta['trellis2'] = results
    if not any('error' not in r for r in results):
        raise RuntimeError('TRELLIS.2 produced no mesh')


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['check']:
        check()
