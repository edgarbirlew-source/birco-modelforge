# line field + along-line smoothing + across-line crease sharpening of r(theta,z)
import numpy as np, sys
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt
d=np.load('rth.npz'); R0,zs,th,YC=d['R'],d['zs'],d['th'],float(d['YC'])
SIG=float(sys.argv[1]); SH=float(sys.argv[2]); OUT=sys.argv[3]
k=np.nan_to_num(np.load("k.npy"),nan=0.0,posinf=0.0,neginf=0.0); nz,nt=R0.shape
# region mask: valid, not arches (circles in side view), not nose/tail ends
Z,T=np.meshgrid(zs,th,indexing='ij'); X=R0*np.cos(T); Y=YC+R0*np.sin(T)
ok=~np.isnan(R0)
for cz,cy,ra in ((-1.269,0.395,0.435),(1.437,0.39,0.445)):
    ok&=~(np.hypot(Z-cz,Y-cy)<ra+0.025)
ZA=float(sys.argv[4]) if len(sys.argv)>4 else 2.0; ZB_=float(sys.argv[5]) if len(sys.argv)>5 else 1.95
ok&=(Z>-ZA)&(Z<ZB_)&(T>np.radians(-30))
Rf=np.where(ok,R0,0.)
def gs(A,s):
    a=gaussian_filter(np.where(ok,A,0),s); w=gaussian_filter(ok*1.,s); return a/np.maximum(w,1e-6)
kk=np.where(ok,np.clip(k,-80,80),0)
gz,gt=np.gradient(gaussian_filter(kk,1.5))
Jzz,Jtt,Jzt=gs(gz*gz,6),gs(gt*gt,6),gs(gz*gt,6)
tr=Jzz+Jtt; dif=np.sqrt((Jzz-Jtt)**2+4*Jzt**2); coh=dif/np.maximum(tr,1e-12)
ang=0.5*np.arctan2(2*Jzt,Jzz-Jtt)      # gradient angle from z axis
lz,lt=-np.sin(ang),np.cos(ang)
# line direction = perpendicular to gradient: (gz,gt)=(cos,sin) -> line (-sin,cos); make it mostly along +z
c=np.clip((coh-0.3)/0.4,0,1)*np.clip(tr/np.percentile(tr[ok],60),0,1)
lz,lt=np.where(lz<0,-lz,lz),np.where(lz<0,-lt,lt)
lz=c*lz+(1-c); lt=c*lt; n=np.hypot(lz,lt); lz/=n; lt/=n
I,J=np.nonzero(ok); okf=ok*1.; Rr=int(3*SIG)
v0=Rf[I,J]; M=[np.ones(len(I))]+[np.zeros(len(I)) for _ in range(4)]; Bv=[v0.copy(),np.zeros(len(I)),np.zeros(len(I))]
for sg in (1,-1):
    pi,pj=I.astype(float),J.astype(float); alive=np.ones(len(I),bool); d0z=lz[I,J]*sg; d0t=lt[I,J]*sg
    for s in range(1,Rr+1):
        dz=map_coordinates(lz,[pi,pj],order=1); dt=map_coordinates(lt,[pi,pj],order=1)
        f=(dz*d0z+dt*d0t)<0; dz[f]*=-1; dt[f]*=-1
        pi+=dz; pj+=dt; d0z,d0t=dz,dt
        alive&=(pi>=0)&(pi<=nz-1)&(pj>=0)&(pj<=nt-1)
        alive&=map_coordinates(okf,[np.clip(pi,0,nz-1),np.clip(pj,0,nt-1)],order=1)>0.99
        w=np.exp(-0.5*(s/SIG)**2)*alive
        v=map_coordinates(Rf,[np.clip(pi,0,nz-1),np.clip(pj,0,nt-1)],order=1); x=sg*s/SIG
        for p in range(1,5): M[p]+=w*x**p
        M[0]+=w; Bv[0]+=w*v; Bv[1]+=w*v*x; Bv[2]+=w*v*x*x
A=np.stack([np.stack([M[0],M[1],M[2]],-1),np.stack([M[1],M[2],M[3]],-1),np.stack([M[2],M[3],M[4]],-1)],-2)+np.eye(3)*1e-6
sol=np.linalg.solve(A,np.stack(Bv,-1)[...,None])[...,0]
Rs=R0.copy(); Rs[I,J]=sol[:,0]
# crease sharpening across lines: unsharp mask along the across direction, only where lines are strong
if SH>0:
    nzd,ntd=-lt,lz   # across direction
    def samp(A,o):
        return map_coordinates(np.where(ok,A,0),[np.clip(I+nzd[I,J]*o,0,nz-1),np.clip(J+ntd[I,J]*o,0,nt-1)],order=1)
    blur=(samp(Rs,-2)+samp(Rs,-1)*2+Rs[I,J]*2+samp(Rs,1)*2+samp(Rs,2))/8
    kmag=np.clip((np.abs(gaussian_filter(kk,1))[I,J]-15)/25,0,1)
    Rs[I,J]=Rs[I,J]+SH*kmag*(Rs[I,J]-blur)
dd=(Rs-R0)[ok]*1000; print('dr mm p50 %.2f p95 %.2f max %.2f'%tuple(np.percentile(np.abs(dd),[50,95,100])))
np.savez(OUT,Rs=Rs,ok=ok)
