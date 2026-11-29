"""Build plant kits.  python recon/plants/build.py [kit ...] [--only=variant,...] [--out=dir]
Writes host/public/models/data/<kit>_v1.glb (or --out) and prints triangle counts per variant and LOD."""
import os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from plantlib import Kit
import shrubs, species_shrubs, flowers, species_flowers

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
REG = {}          # kit -> (variant ids, title, builder(vid, lod, seed), spacing)
for k, (ids, title) in species_shrubs.KITS.items():
    REG[k] = (ids, title, lambda vid, lod, seed: shrubs.shrub(species_shrubs.SHRUBS[vid], lod, seed), 2.6)
for k, (ids, title) in species_flowers.KITS.items():
    REG[k] = (ids, title, lambda vid, lod, seed: flowers.plant(species_flowers.FLOWERS[vid], lod, seed), 1.0)
try:
    import extra_kits
    REG.update(extra_kits.REG)
except ImportError as e:
    if 'extra_kits' not in str(e): raise


def build(kit, only=None, out=None):
    ids, title, fn, sp = REG[kit]
    K = Kit(kit); t0 = time.time()
    for i, vid in enumerate(ids):
        if only and vid not in only: continue
        lods = [fn(vid, lod, 1000 + i) for lod in range(3)]
        K.variant(vid, (i * sp - (len(ids) - 1) * sp / 2, 0, 0), lods, extras=dict(title=vid), lod_dz=-sp * .9)
    path = os.path.join(out or os.path.join(ROOT, 'host', 'public', 'models', 'data'), f'{kit}_v1.glb')
    n = K.write(path, extras=dict(title=title))
    st = K.stats(); tot = sum(sum(v) for v in st.values())
    for v, s in st.items(): print(f'  {v:22s} LOD0 {s[0]:6d}  LOD1 {s[1]:6d}  LOD2 {s[2]:5d}')
    print(f'{kit}: {tot} tris, {n / 1e6:.1f} MB, {time.time() - t0:.0f}s -> {path}')
    return path, st


if __name__ == '__main__':
    a = sys.argv[1:]
    only = [x for o in a if o.startswith('--only=') for x in o[7:].split(',')]
    out = ([o[6:] for o in a if o.startswith('--out=')] or [None])[0]
    kits = [x for x in a if not x.startswith('--')] or list(REG)
    for k in kits: build(k, only, out)
