# v20 hood: the hood top had 2-5 mm lumps 20-30 cm across (left/right different), which read as "modelling clay" in the
# Workbench Materials light. One symmetric surface y = sum a_ij x^2i t^j (i<=5, j<=6, t=(z+1.6)/0.5) fitted to the hood paint
# (rms 1.4 mm) ; every hood paint vert moves vertically onto it, blended out at the zone edge, at open edges, at other
# classes lying on the surface, and where the surface turns steep.   python3 hood.py in.npz out.npz
import numpy as np, sys
from scipy.spatial import cKDTree
s=np.load(sys.argv[1]); V,F,c=s['V'].copy(),s['F'],s['cls']
def ss(e0,e1,x): t=np.clip((x-e0)/(e1-e0),0,1); return t*t*(3-2*t)
def A(X,I=5,J=6): return np.stack([X[:,0]**(2*i)*((X[:,2]+1.6)/0.5)**j for i in range(I+1) for j in range(J+1)],1)
fc=V[F].mean(1); fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); fn/=np.linalg.norm(fn,axis=1)[:,None]+1e-12
reg=(np.abs(fc[:,0])<0.9)&(fc[:,2]>-2.1)&(fc[:,2]<-1.15)&(fc[:,1]>0.55)
r=(c==0)&reg&(np.abs(fn[:,1])>0.5); a=np.linalg.lstsq(A(fc[r]),fc[r,1],rcond=None)[0]
# vertex normals (area weighted) from paint faces
vn=np.zeros_like(V); 
for k in range(3): np.add.at(vn,F[c==0][:,k],fn[c==0]*1.0)
vn/=np.linalg.norm(vn,axis=1)[:,None]+1e-12
pv=np.zeros(len(V),bool); pv[F[c==0].ravel()]=True
ii=np.where(pv&(np.abs(V[:,0])<0.9)&(V[:,2]>-2.12)&(V[:,2]<-1.12)&(V[:,1]>0.5))[0]
X=V[ii]; yt=A(X)@a; dy=yt-X[:,1]
w=ss(0.90,0.80,np.abs(X[:,0]))*ss(-2.12,-2.02,X[:,2])*ss(-1.12,-1.22,X[:,2])*ss(0.50,0.68,np.abs(vn[ii,1]))*ss(0.012,0.006,np.abs(dy))
# open edges of the skin
E=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); u,cnt=np.unique(E,axis=0,return_counts=True); ob=np.unique(u[cnt==1].ravel())
if len(ob): d,_=cKDTree(V[ob]).query(X); w*=ss(0.004,0.025,d)
# other classes lying on the hood surface (vent beds, glass edge, trim channels)
o=(c!=0)&reg; oc=fc[o]; on=np.abs(oc[:,1]-A(oc)@a)<0.008
if on.any(): d,_=cKDTree(oc[on]).query(X); w*=ss(0.006,0.03,d)
V[ii,1]+=w*dy
print('hood verts',len(ii),'moved >0.5mm',int((np.abs(w*dy)>5e-4).sum()),'max mm %.1f'%(np.abs(w*dy).max()*1000))
np.savez(sys.argv[2],V=V,F=F,cls=c)
