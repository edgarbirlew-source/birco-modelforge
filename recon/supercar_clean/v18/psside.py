# side panel below the window as one penalised tensor B-spline (P-spline) r(z,theta); hole and arches excluded
import numpy as np, sys
from scipy.interpolate import BSpline
from scipy.ndimage import distance_transform_edt
import scipy.sparse as sp, scipy.sparse.linalg as spl
d=np.load('rth.npz'); zs,th=d['zs'],d['th']
g=np.load(sys.argv[1]); Rs,ok=g['Rs'],g['ok']; f=np.load('fsd.npz'); reg,hole=f['reg'],f['hole']
KZ=float(sys.argv[3]); KT=np.radians(float(sys.argv[4])); LAM=float(sys.argv[5])
Z,T=np.meshgrid(zs,th,indexing='ij')
z0,z1,t0,t1=-0.98,1.12,np.radians(-36),np.radians(25)
fit=(Z>z0)&(Z<z1)&(T>t0)&(T<t1)&ok&~hole
def basis(x,a,b,h):
    n=int(np.ceil((b-a)/h)); kn=np.r_[[a]*3,np.linspace(a,b,n+1),[b]*3]
    return BSpline.design_matrix(np.clip(x,a,b-1e-9),kn,3).tocsr(), n+3
Bz,nz=basis(Z[fit],z0,z1,KZ); Bt,nt=basis(T[fit],t0,t1,KT)
# row-wise tensor product
rows=[]; 
Bz=Bz.toarray(); Bt=Bt.toarray()
A=sp.csr_matrix(np.einsum('ni,nj->nij',Bz,Bt).reshape(len(Bz),-1))
def D2(n): return sp.diags([1,-2,1],[0,1,2],shape=(n-2,n))
P=LAM*(sp.kron(D2(nz).T@D2(nz),sp.eye(nt))+ (KZ/(KT*0.95))**2*sp.kron(sp.eye(nz),D2(nt).T@D2(nt)))
c=spl.spsolve((A.T@A+P).tocsc(),A.T@Rs[fit])
sel=(Z>z0)&(Z<z1)&(T>t0)&(T<t1)
Ba,_=basis(Z[sel],z0,z1,KZ); Bb,_=basis(T[sel],t0,t1,KT)
val=np.einsum('ni,nj,ij->n',Ba.toarray(),Bb.toarray(),c.reshape(nz,nt))
B=Rs.copy(); B[sel]=val
res=(B-Rs)[fit&reg]*1000; print('resid mm p50 %.1f p95 %.1f max %.1f'%tuple(np.percentile(np.abs(res),[50,95,100])))
b=np.clip(distance_transform_edt(reg)/6.0,0,1); b=b*b*(3-2*b)
np.savez(sys.argv[2],Rs=np.where(reg,Rs+b*(B-Rs),Rs),ok=ok)
