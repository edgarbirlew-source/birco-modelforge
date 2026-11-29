# v20 rear face: the painted rear face seen from behind as a height field z(x, y) (outermost paint hit), made left/right
# symmetric (mean of each side and its mirror: one corner bulged +8 mm where the other sank -8 mm), median + gaussian; zone
# verts move along z onto it, blended out at the zone edge, open edges, other classes and where the face turns sideways.
# python3 rearsym.py in.npz out.npz
import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import median_filter, gaussian_filter, distance_transform_edt, map_coordinates
from scipy.spatial import cKDTree
s=np.load(sys.argv[1]); V,F,c=s['V'].copy(),s['F'],s['cls']
def ss(e0,e1,x): t=np.clip((x-e0)/(e1-e0),0,1); return t*t*(3-2*t)
T=BVHTree.FromPolygons([tuple(v) for v in V],[tuple(f) for f in F]); ST=0.004
xs=np.arange(-1.0,1.0+1e-9,ST); ys=np.arange(0.14,0.96+1e-9,ST); H=np.full((len(ys),len(xs)),np.nan)
for i,y in enumerate(ys):
    for j,x in enumerate(xs):
        loc,nrm,idx,d=T.ray_cast(Vector((x,y,3.0)),Vector((0,0,-1)))
        if loc is not None and c[idx]==0 and abs(nrm[2])>0.3: H[i,j]=loc[2]
Hm=np.where(np.isnan(H),H[:,::-1],H); Hm2=np.where(np.isnan(H[:,::-1]),H,H[:,::-1]); S=0.5*(Hm+Hm2)
nan=np.isnan(S); _,ind=distance_transform_edt(nan,return_indices=True); Sf=S[tuple(ind)]
Ss=gaussian_filter(median_filter(Sf,size=9),3)
pv=np.zeros(len(V),bool); pv[F[c==0].ravel()]=True
fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); fn/=np.linalg.norm(fn,axis=1)[:,None]+1e-12
vn=np.zeros_like(V)
for k in range(3): np.add.at(vn,F[c==0][:,k],fn[c==0])
vn/=np.linalg.norm(vn,axis=1)[:,None]+1e-12
ii=np.where(pv&(np.abs(V[:,0])<0.97)&(V[:,1]>0.18)&(V[:,1]<0.92)&(V[:,2]>1.75))[0]; X=V[ii]
zt=map_coordinates(Ss,[(X[:,1]-ys[0])/ST,(X[:,0]-xs[0])/ST],order=1,mode='nearest'); dz=zt-X[:,2]
# only verts on the outer face (the hit surface): within 15 mm of the raw field
zr=map_coordinates(Sf,[(X[:,1]-ys[0])/ST,(X[:,0]-xs[0])/ST],order=1,mode='nearest')
_nb=cKDTree(X).query_ball_point(X,0.035); nz=np.array([np.abs(vn[ii[n],2]).mean() for n in _nb])
w=ss(0.97,0.92,np.abs(X[:,0]))*ss(0.18,0.23,X[:,1])*ss(0.92,0.87,X[:,1])*ss(0.40,0.70,nz)*ss(0.025,0.015,np.abs(dz))*ss(0.03,0.015,np.abs(X[:,2]-zr))
E_=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); u,cnt=np.unique(E_,axis=0,return_counts=True); ob=np.unique(u[cnt==1].ravel())
if len(ob): d,_=cKDTree(V[ob]).query(X); w*=ss(0.003,0.02,d)
fc=V[F].mean(1); o=(c!=0)&(fc[:,2]>1.7)
if o.any():
    oc=fc[o]; zo=map_coordinates(Sf,[(oc[:,1]-ys[0])/ST,(oc[:,0]-xs[0])/ST],order=1,mode='nearest'); on=np.abs(oc[:,2]-zo)<0.01
    if on.any(): d,_=cKDTree(oc[on]).query(X); w*=ss(0.004,0.02,d)
V[ii,2]+=w*dz
print('rear verts',len(ii),'moved >0.5mm',int((np.abs(w*dz)>5e-4).sum()),'max mm %.1f'%(np.abs(w*dz).max()*1000))
np.savez(sys.argv[2],V=V,F=F,cls=c)
