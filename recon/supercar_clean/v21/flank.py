# v21 flanks: door / sill-top / haunch-side paint (both sides, mirrored) projected sideways onto one symmetric surface
# |x| = sum a_ij s^i t^j fitted to the flank paint, blended out at the zone edge, open edges, other classes, steep normals
# and where the surface is far (features).   python3 flank.py in.npz out.npz [I J]   zone from env Z (y0,y1,z0,z1)
import numpy as np, sys, os
from scipy.spatial import cKDTree
s=np.load(sys.argv[1]); V,F,c=s['V'].copy(),s['F'],s['cls']
I=int(sys.argv[3]) if len(sys.argv)>3 else 6; J=int(sys.argv[4]) if len(sys.argv)>4 else 8
y0,y1,z0,z1=[float(t) for t in os.environ.get('Z','0.18,0.80,-0.95,1.02').split(',')]; RP=float(os.environ.get('RP','0.06'))
NM=float(os.environ.get('NM','0.55')); CAP=float(os.environ.get('CAP','0.010'))
def ss(e0,e1,x): t=np.clip((x-e0)/(e1-e0),0,1); return t*t*(3-2*t)
ym,yh=(y0+y1)/2,(y1-y0)/2; zm,zh=(z0+z1)/2,(z1-z0)/2
def A(X): s_=(X[:,1]-ym)/yh; t_=(X[:,2]-zm)/zh; return np.stack([np.polynomial.legendre.legval(s_,np.eye(I+1)[i])*np.polynomial.legendre.legval(t_,np.eye(J+1)[j]) for i in range(I+1) for j in range(J+1)],1)
fc=V[F].mean(1); fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); fn/=np.linalg.norm(fn,axis=1)[:,None]+1e-12
reg=(fc[:,1]>y0)&(fc[:,1]<y1)&(fc[:,2]>z0)&(fc[:,2]<z1)&(np.abs(fc[:,0])>0.5)
r=(c==0)&reg&(np.abs(fn[:,0])>NM)
X=np.c_[np.abs(fc[r,0]),fc[r,1:]]; a=np.linalg.lstsq(A(X),X[:,0],rcond=None)[0]
for _ in range(3):  # robust refit: drop features (>4 mm off)
    res=A(X)@a-X[:,0]; k=np.abs(res)<max(0.004,3*np.sqrt(np.mean(res**2))); a=np.linalg.lstsq(A(X[k]),X[k,0],rcond=None)[0]
res=A(X)@a-X[:,0]; print('fit rms mm %.2f kept %.2f'%(np.sqrt(np.mean(res[k]**2))*1e3, k.mean()))
vn=np.zeros_like(V)
for q in range(3): np.add.at(vn,F[c==0][:,q],fn[c==0])
vn/=np.linalg.norm(vn,axis=1)[:,None]+1e-12
pv=np.zeros(len(V),bool); pv[F[c==0].ravel()]=True; npv=np.zeros(len(V),bool); npv[F[c!=0].ravel()]=True
ii=np.where(pv&(V[:,1]>y0)&(V[:,1]<y1)&(V[:,2]>z0)&(V[:,2]<z1)&(np.abs(V[:,0])>0.5))[0]
X=np.c_[np.abs(V[ii,0]),V[ii,1:]]; dx=A(X)@a-X[:,0]
w=ss(y0,y0+RP,X[:,1])*ss(y1,y1-RP,X[:,1])*ss(z0,z0+RP,X[:,2])*ss(z1,z1-RP,X[:,2])*ss(NM,NM+0.2,np.abs(vn[ii,0]))*ss(CAP,CAP*0.5,np.abs(dx))
E=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); u,cnt=np.unique(E,axis=0,return_counts=True); ob=np.unique(u[cnt==1].ravel())
if len(ob): d,_=cKDTree(V[ob]).query(V[ii]); w*=ss(0.004,0.03,d)
nb=np.where(npv)[0]; d,_=cKDTree(V[nb]).query(V[ii]); w*=ss(0.006,0.035,d)
V[ii,0]+=np.sign(V[ii,0])*w*dx
mv=np.abs(w*dx); print('verts',len(ii),'moved>0.5mm',int((mv>5e-4).sum()),'p99 mm %.2f max %.2f'%(np.percentile(mv,99)*1e3,mv.max()*1e3))
np.savez(sys.argv[2],V=V,F=F,cls=c)
