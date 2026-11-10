"""Run input manifest: every build/gate run records exactly which model, cameras and cut-outs it scored, by hash, so a
later run can tell which input moved (engine.trust.attribution). Written next to gates.json as manifest.json.

    python -m engine.trust.manifest RUN_DIR [--photos DIR] [--masks DIR]
"""
import os, sys, json, glob, hashlib, time


def sha(path, n=12):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()[:n]


def build(run_dir, photo_dir=None, mask_dir=None):
    from .camera import load_cameras
    glbs = sorted(glob.glob(os.path.join(run_dir, '*_lod0.glb'))) or sorted(glob.glob(os.path.join(run_dir, '*.glb')))
    cams, roles = load_cameras(os.path.join(run_dir, 'cameras.json')) if os.path.exists(os.path.join(run_dir, 'cameras.json')) else ({}, {})
    def files(d):
        if not d or not os.path.isdir(d): return None
        out = {}
        for p in sorted(glob.glob(os.path.join(d, '*'))):
            stem = os.path.splitext(os.path.basename(p))[0]
            out[stem] = sha(p)
        return out
    return dict(written=time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime()),
                model={os.path.basename(g): sha(g) for g in glbs},
                cameras={n: hashlib.sha256(json.dumps([round(float(x), 5) for x in c]).encode()).hexdigest()[:12] for n, c in cams.items()},
                roles=roles, photos=files(photo_dir), masks=files(mask_dir))


if __name__ == '__main__':
    a = sys.argv[1:]; d = a[0]
    ph = a[a.index('--photos') + 1] if '--photos' in a else None; mk = a[a.index('--masks') + 1] if '--masks' in a else None
    m = build(d, ph, mk); json.dump(m, open(os.path.join(d, 'manifest.json'), 'w'), indent=1); print(json.dumps(m, indent=1)[:2000])
