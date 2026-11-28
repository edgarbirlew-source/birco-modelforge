# rear deck lip under the wing: one smooth surface (median removes the scan blocks), verts projected to it, blended at edges
import numpy as np, sys, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import median_filter, gaussian_filter
SH,HF,OUT=sys.argv[1:4]
d=np.load(HF); H,xs,zs=d['H'],d['xs'],d['zs']; st=xs[1]-xs[0]
H=0.5*(H+H[:,::-1]); H=np.nan_to_num(H,nan=0.9)
Hn=gaussian_filter(median_filter(H,size=25,mode='nearest'),3)
j=(np.abs(xs)<0.6); i=(zs>1.6)&(zs<2.15); X,Z=np.meshgrid(xs[j],zs[i]); Hs=Hn[np.ix_(i,j)]
nz,nx=X.shape; idx=np.arange(nz*nx).reshape(nz,nx)
q=np.c_[idx[:-1,:-1].ravel(),idx[1:,:-1].ravel(),idx[1:,1:].ravel(),idx[:-1,1:].ravel()]
T=BVHTree.FromPolygons([tuple(v) for v in np.c_[X.ravel(),Hs.ravel(),Z.ravel()]],[tuple(f) for f in q])
s=np.load(SH); V,F,cls=s['V'].copy(),s['F'].copy(),s['cls'].copy()
def ramp(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
X0,Z0,Z1=0.47,1.76,2.035
ii=np.where((np.abs(V[:,0])<X0)&(V[:,2]>Z0)&(V[:,2]<Z1)&(V[:,1]>0.86))[0]
w=ramp(X0,X0-0.04,np.abs(V[ii,0]))*ramp(Z0,Z0+0.04,V[ii,2])*ramp(Z1,Z1-0.03,V[ii,2])
NP=np.array([T.find_nearest(Vector(V[k]),0.3)[0] or Vector(V[k]) for k in ii])
D=np.linalg.norm(NP-V[ii],axis=1); V[ii]+=w[:,None]*(NP-V[ii])
print('lip verts %d move mm p50 %.1f p95 %.1f max %.1f'%(len(ii),*np.percentile(D*1000,[50,95,100])))
# blocks were grey patches: lip top is body colour except the cover
inz=np.zeros(len(V),bool); inz[ii[w>0.5]]=True; fz=inz[F].all(1)
ch=fz&(cls==1); cls[ch]=0; print('lip satin->paint',ch.sum())
np.savez(OUT,V=V,F=F,cls=cls)
