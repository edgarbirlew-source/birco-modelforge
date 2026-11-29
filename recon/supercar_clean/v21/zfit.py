# v21 zone fit along any direction: paint in a box (left side, mirrored to the right) is projected along direction D onto one
# symmetric surface h = sum a_ij P_i(s) P_j(t) (Legendre) fitted to it, h = p.D, (s, t) = p on two axes across D. Blended out at
# the box edge, open edges, other classes, normals turning away from D and where the surface is far (features).
# python3 zfit.py in.npz out.npz "dx,dy,dz" "x0,x1,y0,y1,z0,z1" [I J]   (box and D for the left side, x<0)
import numpy as np, sys, os
from scipy.spatial import cKDTree
s=np.load(sys.argv[1]); V,F,c=s['V'].copy(),s['F'],s['cls']
D=np.array([float(t) for t in sys.argv[3].split(',')]); D/=np.linalg.norm(D)
x0,x1,y0,y1,z0,z1=[float(t) for t in sys.argv[4].split(',')]
I=int(sys.argv[5]) if len(sys.argv)>5 else 5; J=int(sys.argv[6]) if len(sys.argv)>6 else 7
RP=float(os.environ.get('RP','0.05')); NM=float(os.environ.get('NM','0.6')); CAP=float(os.environ.get('CAP','0.010'))
def ss(e0,e1,x): t=np.clip((x-e0)/(e1-e0),0,1); return t*t*(3-2*t)
A1=np.cross(D,[0,0,1.0]); A1/=np.linalg.norm(A1); A2=np.cross(D,A1)
box=np.array([[x0,y0,z0],[x1,y1,z1]]); corners=np.array([[box[i,0],box[j,1],box[k,2]] for i in (0,1) for j in (0,1) for k in (0,1)])
S=corners@A1; T=corners@A2; s0,s1,t0,t1=S.min(),S.max(),T.min(),T.max()
def L(X):  # X already mirrored to x<0
    s_=(2*(X@A1)-s0-s1)/(s1-s0); t_=(2*(X@A2)-t0-t1)/(t1-t0)
    return np.stack([np.polynomial.legendre.legval(s_,np.eye(I+1)[i])*np.polynomial.legendre.legval(t_,np.eye(J+1)[j]) for i in range(I+1) for j in range(J+1)],1)
def mir(P): return np.c_[-np.abs(P[:,0]),P[:,1:]]
def inbox(P,m=0): return (P[:,0]>x0-m)&(P[:,0]<x1+m)&(P[:,1]>y0-m)&(P[:,1]<y1+m)&(P[:,2]>z0-m)&(P[:,2]<z1+m)
fc=V[F].mean(1); fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); fn=-fn/(np.linalg.norm(fn,axis=1)[:,None]+1e-12)
fcm=mir(fc); fnm=fn.copy(); fnm[:,0]*=np.where(fc[:,0]>0,-1,1)
r=(c==0)&inbox(fcm)&(fnm@D>NM)
X=fcm[r]; h=X@D; a=np.linalg.lstsq(L(X),h,rcond=None)[0]
for _ in range(3):
    res=L(X)@a-h; k=np.abs(res)<max(0.004,3*np.sqrt(np.mean(res**2))); a=np.linalg.lstsq(L(X[k]),h[k],rcond=None)[0]
res=L(X)@a-h; print('fit rms mm %.2f kept %.2f n %d'%(np.sqrt(np.mean(res[k]**2))*1e3,k.mean(),len(X)))
vn=np.zeros_like(V)
for q in range(3): np.add.at(vn,F[c==0][:,q],fn[c==0])
vn/=np.linalg.norm(vn,axis=1)[:,None]+1e-12
pv=np.zeros(len(V),bool); pv[F[c==0].ravel()]=True; npv=np.zeros(len(V),bool); npv[F[c!=0].ravel()]=True
Vm=mir(V); vnm=vn.copy(); vnm[:,0]*=np.where(V[:,0]>0,-1,1)
ii=np.where(pv&inbox(Vm))[0]; X=Vm[ii]; dh=L(X)@a-X@D
db=np.minimum.reduce([X[:,0]-x0,x1-X[:,0],X[:,1]-y0,y1-X[:,1],X[:,2]-z0,z1-X[:,2]])
w=ss(0,RP,db)*ss(NM,NM+0.15,vnm[ii]@D)*ss(CAP,CAP*0.5,np.abs(dh))
E=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); u,cnt=np.unique(E,axis=0,return_counts=True); ob=np.unique(u[cnt==1].ravel())
if len(ob): d,_=cKDTree(V[ob]).query(V[ii]); w*=ss(0.004,0.03,d)
nb=np.where(npv)[0]; d,_=cKDTree(V[nb]).query(V[ii]); w*=ss(0.006,0.035,d)
mvv=(w*dh)[:,None]*D[None,:]; mvv[:,0]*=np.where(V[ii,0]>0,-1,1); V[ii]+=mvv
mv=np.abs(w*dh); print('verts',len(ii),'moved>0.5mm',int((mv>5e-4).sum()),'p99 mm %.2f max %.2f'%(np.percentile(mv,99)*1e3,mv.max()*1e3))
np.savez(sys.argv[2],V=V,F=F,cls=c)
