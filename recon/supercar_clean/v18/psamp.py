# local polar field R(z,theta) around (0,YC): outermost hit of rays cast inward, both sides averaged
import numpy as np, sys, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
d=np.load(sys.argv[1]); V,F=d['V'],d['F']; z0,z1,t0,t1=map(float,sys.argv[3].split(',')); YC=0.55
T=BVHTree.FromPolygons([tuple(v) for v in V],[tuple(f) for f in F])
zs=np.arange(z0,z1+1e-9,0.005); th=np.radians(np.arange(t0,t1+1e-9,0.5)); R=np.full((2,len(zs),len(th)),np.nan); C=np.full(R.shape,-1); cls=d["cls"]
for k,sg in enumerate((1,-1)):
    for i,z in enumerate(zs):
        for j,t in enumerate(th):
            u=Vector((sg*np.cos(t),np.sin(t),0)); o=Vector((0,YC,z))+u*2.0
            loc,n,idx,dist=T.ray_cast(o,-u)
            if loc is not None: R[k,i,j]=2.0-dist; C[k,i,j]=cls[idx]
np.savez(sys.argv[2],R=R,C=C,zs=zs,th=th,YC=YC); print('nan',np.isnan(R).mean())
