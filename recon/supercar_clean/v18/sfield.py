# side field: first hit of rays from outside toward the car centre, x = X(y,z) for the |x|>0 side, both sides averaged
# python3 sfield.py shell.npz out.npz y0,y1,z0,z1 [step]
import numpy as np, sys, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
d=np.load(sys.argv[1]); V,F=d['V'],d['F']
y0,y1,z0,z1=map(float,sys.argv[3].split(',')); st=float(sys.argv[4]) if len(sys.argv)>4 else 0.004
T=BVHTree.FromPolygons([tuple(v) for v in V],[tuple(f) for f in F])
ys=np.arange(y0,y1+1e-9,st); zs=np.arange(z0,z1+1e-9,st); X=np.full((2,len(ys),len(zs)),np.nan)
for k,sg in enumerate((1,-1)):
    for i,y in enumerate(ys):
        for j,z in enumerate(zs):
            loc,n,idx,_=T.ray_cast(Vector((sg*1.5,y,z)),Vector((-sg,0,0)))
            if loc is not None: X[k,i,j]=abs(loc[0])
np.savez(sys.argv[2],X=X,ys=ys,zs=zs); print('nan',np.isnan(X).mean())
