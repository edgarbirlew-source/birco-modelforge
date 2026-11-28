# sample the shell top surface in the sheared groove frame (s across, z along), both sides
import numpy as np, bpy, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
d=np.load(sys.argv[1]); V,F,cls=d['V'],d['F'],d['cls']
T=BVHTree.FromPolygons([tuple(v) for v in V],[tuple(f) for f in F])
st=0.0025; ss=np.arange(-0.16,0.30+1e-9,st); zs=np.arange(0.66,1.96+1e-9,st)
def xw(z): return 0.39-0.275*(z-1.1)
H=np.full((2,len(zs),len(ss)),np.nan); C=np.full(H.shape,-1)
dn=Vector((0,-1,0))
for k,sg in enumerate((1,-1)):
    for i,z in enumerate(zs):
        for j,s in enumerate(ss):
            loc,n,idx,_=T.ray_cast(Vector((sg*(xw(z)+s),3.0,z)),dn)
            if loc is not None: H[k,i,j]=loc[1]; C[k,i,j]=cls[idx]
np.savez(sys.argv[2],H=H,C=C,ss=ss,zs=zs); print('done',np.isnan(H).sum())
