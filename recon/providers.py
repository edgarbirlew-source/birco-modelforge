"""Provider-independent reconstruction backends.

ModelForge asks for one thing: "reference images in, guide mesh out". Which engine answers is configuration, so a
hosted API can be swapped for a self-hosted model (or a new open model) without touching scaling, segmentation,
panel rebuild, render-and-compare, materials or versioning. Every provider states its licence, where it runs and its
cost, and reports why it is unavailable instead of failing silently.

    python recon/providers.py            # list providers and whether each can run here, with the reason
"""
import os, shutil, socket, json


class Provider:
    name = ''; licence = ''; runs_on = ''; cost = ''; multi_view = True
    def available(self):            # -> (bool, reason)
        raise NotImplementedError
    def generate(self, images, out_dir, seed=0):   # images: {view: path}; returns path to a GLB guide mesh
        raise NotImplementedError


def _reach(host, port=443, timeout=3):
    try:
        socket.create_connection((host, port), timeout=timeout).close(); return True
    except OSError:
        return False


class SilhouetteHull(Provider):
    """Built in. Shape from the reference outlines (recon/hull_recon.py). No AI, no network, no cost."""
    name = 'silhouette-hull'; licence = 'ModelForge code'; runs_on = 'CPU, here'; cost = '$0'
    def available(self): return True, 'built in'
    def generate(self, images, out_dir, seed=0, cfg=None):
        from hull_recon import run
        run(cfg, out_dir); return os.path.join(out_dir, 'f350_hull_parts.glb')


class ExistingFile(Provider):
    """A mesh produced earlier by any engine (e.g. the TRELLIS run on Replicate, or a GLB the owner exports from a free
    Hugging Face demo). Provenance must be recorded with it."""
    name = 'file'; licence = 'per the engine that made it'; runs_on = 'n/a'; cost = '$0'
    def __init__(self, path=None): self.path = path
    def available(self):
        return (bool(self.path and os.path.exists(self.path)), self.path or 'no file configured')
    def generate(self, images, out_dir, seed=0): return self.path


class Replicate(Provider):
    """Hosted inference. TRELLIS (MIT) multi-image ~US$0.035/run, TRELLIS.2 ~US$0.88/run (list prices, 2026-11-02).
    Spending needs the owner's approval and a cap enforced in code."""
    name = 'replicate'; licence = 'model-specific (TRELLIS/TRELLIS.2: MIT)'; runs_on = 'Replicate GPUs'; cost = 'per run, capped'
    cap_usd = float(os.environ.get('MODELFORGE_SPEND_CAP_USD', '0'))
    def available(self):
        if not os.environ.get('REPLICATE_API_TOKEN'): return False, 'no REPLICATE_API_TOKEN secret'
        if not _reach('api.replicate.com'): return False, 'api.replicate.com blocked by the network policy'
        if self.cap_usd <= 0: return False, 'no approved spending cap (MODELFORGE_SPEND_CAP_USD=0)'
        return True, f'cap ${self.cap_usd:.2f}'
    def generate(self, images, out_dir, seed=0):
        raise RuntimeError('not enabled: paid API use is not authorised')


class SelfHostedTrellis2(Provider):
    """TRELLIS.2 (MIT) on our own NVIDIA GPU (>= 24 GB). Weights from Hugging Face."""
    name = 'trellis2-local'; licence = 'MIT (check nvdiffrast/nvdiffrec terms before redistribution)'; runs_on = 'own GPU >= 24 GB'; cost = 'hardware only'
    def available(self):
        if not shutil.which('nvidia-smi'): return False, 'no NVIDIA GPU on this machine'
        if not _reach('huggingface.co'): return False, 'huggingface.co blocked (weights download)'
        return True, 'GPU present'
    def generate(self, images, out_dir, seed=0):
        raise RuntimeError('install TRELLIS.2 on the GPU host first (docs/RECONSTRUCTION_EVAL.md)')


class SF3DCpu(Provider):
    """Stable Fast 3D on CPU: coarse single-image fallback. Stability Community Licence (free under US$1M revenue)."""
    name = 'sf3d-cpu'; licence = 'Stability AI Community'; runs_on = 'CPU (slow)'; cost = '$0'; multi_view = False
    def available(self):
        if not _reach('huggingface.co'): return False, 'huggingface.co blocked (weights download)'
        return False, 'weights not installed yet'
    def generate(self, images, out_dir, seed=0):
        raise RuntimeError('not installed')


PROVIDERS = [SilhouetteHull(), ExistingFile(), Replicate(), SelfHostedTrellis2(), SF3DCpu()]


def choose(preferred=('trellis2-local', 'replicate', 'silhouette-hull')):
    """First available provider in order of preference; the built-in hull is always the last resort."""
    for n in preferred:
        p = next(x for x in PROVIDERS if x.name == n); ok, why = p.available()
        if ok: return p
    return PROVIDERS[0]


if __name__ == '__main__':
    rows = []
    for p in PROVIDERS:
        ok, why = p.available(); rows.append({'provider': p.name, 'available': ok, 'reason': why, 'licence': p.licence, 'runs_on': p.runs_on, 'cost': p.cost, 'multi_view': p.multi_view})
    print(json.dumps({'providers': rows, 'chosen': choose().name}, indent=1))
