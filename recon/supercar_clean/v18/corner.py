# rear corners behind the rear wheels: clean side field X(y,z) (bottom strip rebuilt by extending the face above it)
# + a flat underside at YB, so the corner has one crisp bottom edge; every zone vert goes to the closest of the two.
import numpy as np, sys, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import gaussian_filter, map_coordinates
SH,SF,OUT=sys.argv[1:4]; YB=float(sys.argv[4]) if len(sys.argv)>4 else 0.165
d=np.load(SF); X2,ys,zs=d['X'],d['ys'],d['zs']; st=ys[1]-ys[0]
A,Bc=X2[0],X2[1]; X=np.where(np.isnan(A),Bc,np.where(np.isnan(Bc),A,0.5*(A+Bc)))
Y,Z=np.meshgrid(ys,zs,indexing='ij')
import os
E=lambda k,d: float(os.environ.get(k,d))
CZ,CY,RA=E('CZ',1.437),E('CY',0.39),E('RA',0.445)
EY0,EY1=E('EY0',0.21),E('EY1',0.32); WRAP=E('WRAP',1.98); YT=E('YT',0.70); ZLO=E('ZLO',1.78); XO=E('XO',0.70)
arc=np.hypot(Z-CZ,Y-CY)
ok=~np.isnan(X)&(X>XO)&(arc>RA+0.012)
# bottom strip: extend each column's face from y 0.21..0.32 down (linear)
for j in range(len(zs)):
    m=ok[:,j]&(ys>=EY0)&(ys<=EY1)
    if m.sum()<8: continue
    p=np.polyfit(ys[m],X[m,j],1); p[0]=np.clip(p[0],-0.2,1.5)
    lo=(ys<EY0)&(arc[:,j]>RA+0.012); X[lo,j]=np.polyval(p,ys[lo]); ok[lo,j]=True
okf=ok*1.; Xs=gaussian_filter(np.where(ok,X,0),5)/np.maximum(gaussian_filter(okf,5),1e-6)
from scipy.ndimage import gaussian_filter1d as _g1
Xv_=Xs.copy()   # rear wrap: each column one gentle curve (quadratic in y), like the rear face hanging straight down
for j in range(len(zs)):
    m=ok[:,j]&(ys>=0.17)&(ys<=YT)
    if m.sum()>20: Xv_[:,j]=np.polyval(np.polyfit(ys[m],Xs[m,j],2),ys)
Xv_=_g1(Xv_,4,axis=1)
_t=np.clip((Z-WRAP)/0.07,0,1); Xs=Xs*(1-_t)+Xv_*_t
Xs=np.where(ok,Xs,np.nan)
# composite clean surface (both sides)
Vs=[];Fs=[];n0=0
def grid(P,valid):
    global n0
    ny,nz=valid.shape; idx=np.arange(ny*nz).reshape(ny,nz)
    q=np.c_[idx[:-1,:-1].ravel(),idx[1:,:-1].ravel(),idx[1:,1:].ravel(),idx[:-1,1:].ravel()]
    qv=valid[:-1,:-1].ravel()&valid[1:,:-1].ravel()&valid[1:,1:].ravel()&valid[:-1,1:].ravel()
    Vs.append(P.reshape(-1,3)); Fs.append(q[qv]+n0); n0+=ny*nz
iyb=np.searchsorted(ys,YB); XB=Xs[iyb]
xs_b=np.linspace(0.70,1.0,76)
for sg in (1,-1):
    vs=ok&(Y>=YB-1e-9); Pv=np.dstack([sg*np.nan_to_num(Xs,nan=0.9),Y,Z]); grid(Pv,vs)
    XX,ZZ=np.meshgrid(xs_b,zs,indexing='ij'); vb=(XX<=np.nan_to_num(XB,nan=0)[None,:]+0.004)&~np.isnan(XB)[None,:]
    grid(np.dstack([sg*XX,np.full(XX.shape,YB),ZZ]),vb)
VS=np.vstack(Vs); FQ=np.vstack(Fs)
T=BVHTree.FromPolygons([tuple(v) for v in VS],[tuple(f) for f in FQ])
s=np.load(SH); V,F,cls=s['V'].copy(),s['F'].copy(),s['cls'].copy()
def ramp(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
ax=np.abs(V[:,0]); da=np.hypot(V[:,2]-CZ,V[:,1]-CY)
Xv=map_coordinates(np.nan_to_num(Xs,nan=-1),[(V[:,1]-ys[0])/st,(V[:,2]-zs[0])/st],order=1,mode='nearest')
Z1=float(sys.argv[5]) if len(sys.argv)>5 else 2.12
zone=(ax>0.78)&(V[:,1]<YT)&(V[:,1]>0.05)&(V[:,2]>ZLO)&(V[:,2]<Z1+0.04)&(da>RA+0.008)&(Xv>0)&((ax>Xv-0.05)|(V[:,1]<YB+0.05))
ii=np.where(zone)[0]
w=ramp(RA+0.008,RA+0.03,da[ii])*ramp(Z1+0.04,Z1,V[ii,2])*ramp(YT,YT-0.06,V[ii,1])*ramp(0.78,0.82,ax[ii])
NP=np.array([T.find_nearest(Vector(V[k]),0.15)[0] or Vector(V[k]) for k in ii])
D=np.linalg.norm(NP-V[ii],axis=1); V[ii]+=w[:,None]*(NP-V[ii])
print('corner verts %d move mm p50 %.1f p95 %.1f max %.1f'%(len(ii),*np.percentile(D*1000,[50,95,100])))
np.savez(OUT,V=V,F=F,cls=cls)
