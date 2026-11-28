# top-down height field of a mesh: python3 hf.py mesh(.npz|.glb) out.npz [step]
import sys, numpy as np, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
src,out=sys.argv[1],sys.argv[2]; st=float(sys.argv[3]) if len(sys.argv)>3 else 0.004
if src.endswith('.npz'):
    d=np.load(src); V,F=d['V'],d['F']; cls=d['cls']
else:
    import trimesh; sc=trimesh.load(src); g=sc.dump(concatenate=True) if hasattr(sc,'dump') else sc
    V,F=np.asarray(g.vertices),np.asarray(g.faces); cls=np.zeros(len(F),int)
T=BVHTree.FromPolygons([tuple(v) for v in V],[tuple(f) for f in F])
xs=np.arange(-1.10,1.10+1e-9,st); zs=np.arange(-0.3,2.30+1e-9,st)
H=np.full((len(zs),len(xs)),np.nan); C=np.full(H.shape,-1); NY=np.zeros(H.shape)
dn=Vector((0,-1,0))
for i,z in enumerate(zs):
    for j,x in enumerate(xs):
        loc,nrm,idx,dist=T.ray_cast(Vector((x,3.0,z)),dn)
        if loc is not None: H[i,j]=loc[1]; C[i,j]=cls[idx]; NY[i,j]=abs(nrm[1])
np.savez(out,H=H,C=C,NY=NY,xs=xs,zs=zs); print('ok',np.nanmin(H),np.nanmax(H))
