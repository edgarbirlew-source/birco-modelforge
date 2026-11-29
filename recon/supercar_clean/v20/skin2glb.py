import numpy as np, trimesh, sys
s=np.load(sys.argv[1]); V,F,c=s['V'],s['F'],s['cls']
cols={0:[30,70,200,255],1:[40,40,40,255],2:[10,10,20,255],3:[200,20,20,255],4:[220,220,220,255]}
m=trimesh.Trimesh(V,F,process=False); m.visual.face_colors=np.array([cols.get(int(k),[90,90,90,255]) for k in c])
m.export(sys.argv[2])
