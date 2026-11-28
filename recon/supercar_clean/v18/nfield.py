# nose paint as a penalised B-spline r(phi,psi) on the spherical grid; dark fascia / lamp cells are holes (filled)
import numpy as np, sys
from scipy.interpolate import BSpline
from scipy.ndimage import binary_dilation
import scipy.sparse as sp, scipy.sparse.linalg as spl
d=np.load(sys.argv[1]); R,FI,ph,ps=d['R'],d['FI'],d['ph'],d['ps']
cls=np.load(sys.argv[2])['cls'][FI]
KP=np.radians(float(sys.argv[4])); LAM=float(sys.argv[5])
P,S=np.meshgrid(ph,ps,indexing='ij')
paint=(cls==0)&~binary_dilation(cls!=0,iterations=3)
fit=paint&(S>np.radians(-20))
def basis(x,a,b,h):
    n=int(np.ceil((b-a)/h)); kn=np.r_[[a]*3,np.linspace(a,b,n+1),[b]*3]
    return BSpline.design_matrix(np.clip(x,a,b-1e-9),kn,3).tocsr(), n+3
a0,a1,b0,b1=ph[0],ph[-1]+1e-6,ps[0],ps[-1]+1e-6
Bp,npp=basis(P[fit],a0,a1,KP); Bs,nss=basis(S[fit],b0,b1,KP)
Bp=Bp.toarray(); Bs=Bs.toarray()
A=sp.csr_matrix(np.einsum('ni,nj->nij',Bp,Bs).reshape(len(Bp),-1))
def D2(n): return sp.diags([1.,-2.,1.],[0,1,2],shape=(n-2,n))
Pen=LAM*(sp.kron(D2(npp).T@D2(npp),sp.eye(nss))+sp.kron(sp.eye(npp),D2(nss).T@D2(nss)))+1e-8*sp.eye(npp*nss)
c=spl.spsolve((A.T@A+Pen).tocsc(),A.T@R[fit]).reshape(npp,nss)
Ba,_=basis(P.ravel(),a0,a1,KP); Bb,_=basis(S.ravel(),b0,b1,KP)
Bf=np.asarray((Ba.multiply(0)).todense()) if False else None
val=np.array([ (Ba[i:i+20000]@c).__mul__(Bb[i:i+20000].toarray()).sum(1) for i in range(0,P.size,20000)],dtype=object)
val=np.concatenate([np.asarray(v).ravel() for v in val]).reshape(P.shape)
res=(val-R)[fit]*1000; print('resid mm p50 %.1f p95 %.1f max %.1f'%tuple(np.percentile(np.abs(res),[50,95,100])))
np.savez(sys.argv[3],Rs=val,R=R,paint=paint,cls=cls,ph=ph,ps=ps,C=d['C'],SGN=d['SGN'])
