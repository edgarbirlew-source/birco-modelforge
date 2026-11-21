"""usage: python3 -m recon.pony.assemble <car> body.npz out.glb
Loads the sculpted body regions and adds the car's parts (recon/pony/parts_<car>.py), then exports the game GLB."""
import sys, importlib, numpy as np
from . import blib

car, npz, out = sys.argv[1], sys.argv[2], sys.argv[3]
B = importlib.import_module(f'recon.pony.body_{car}'); P = importlib.import_module(f'recon.pony.parts_{car}')
blib.setup(); P.materials()
d = np.load(npz, allow_pickle=True); L = B.SPEC['L']
for k, nm in enumerate(d['names']):
    blib.from_arrays('body' if nm == 'paint_gloss' else f'body_{nm}', d[f'v_{k}'], d[f'f_{k}'], str(nm), L, n=d[f'n_{k}'] if f'n_{k}' in d else None)
P.build(B)
blib.export(out); print('wrote', out)
