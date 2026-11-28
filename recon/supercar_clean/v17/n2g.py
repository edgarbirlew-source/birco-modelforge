import sys, numpy as np, trimesh
d=np.load(sys.argv[1]); m=trimesh.Trimesh(d['V'],d['F'],process=False)
if m.volume<0: m.faces=m.faces[:,::-1]
m.export(sys.argv[2])
