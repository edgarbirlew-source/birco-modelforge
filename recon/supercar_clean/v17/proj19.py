# put the outer skin of the shell exactly onto the clean section surface Rs(theta,z) (bicubic), blended at region edges
import numpy as np, sys
from scipy.ndimage import map_coordinates, distance_transform_edt
FN,OUT=sys.argv[1],sys.argv[2]; CL=float(sys.argv[3]) if len(sys.argv)>3 else 0.02
d=np.load('rth.npz'); R0,zs,th,YC=d['R'],d['zs'],d['th'],float(d['YC'])
f=np.load(FN); Rs,ok=f['Rs'],f['ok']
R0f=np.where(np.isnan(R0),0,R0); Rsf=np.where(ok,Rs,R0f)
# top centre line: zero slope across x=0 (mirror seam) -> quadratic in theta near 90 deg
deg=np.degrees(th); sel=deg>=70; X2=(deg[sel]-90)**2
for i in range(Rsf.shape[0]):
    y=Rsf[i,sel]; good=ok[i,sel]
    if good.sum()<8: continue
    A=np.c_[np.ones(good.sum()),X2[good],X2[good]**2]; c=np.linalg.lstsq(A,y[good],rcond=None)[0]
    q=c[0]+c[1]*X2+c[2]*X2**2; b=np.clip((deg[sel]-76)/10,0,1); b=b*b*(3-2*b)
    Rsf[i,sel]=np.where(good,b*q+(1-b)*y,y)
ramp=np.clip(distance_transform_edt(ok)/5.0,0,1); ramp=ramp*ramp*(3-2*ramp)
s=np.load('../v16/s16h_cls.npz'); V,F,cls=s['V'].copy(),s['F'],s['cls']
ax=np.abs(V[:,0]); t=np.arctan2(V[:,1]-YC,ax); r=np.hypot(ax,V[:,1]-YC)
iz=(V[:,2]-zs[0])/(zs[1]-zs[0]); it=(t-th[0])/(th[1]-th[0])
env=map_coordinates(R0f,[iz,it],order=1,mode='nearest')
tgt=map_coordinates(Rsf,[iz,it],order=3,mode='nearest')
w=map_coordinates(ramp,[iz,it],order=1,mode='constant')
on=np.clip(1-(np.abs(r-env)-0.005)/0.008,0,1)
w=w*on*(np.abs(tgt-r)<CL)
# only painted panels and glass are re-skinned; vents, lamps and trim keep their own shape, blended over a few rings
import scipy.sparse as sp
good=np.isin(cls,[0,2]); vg=np.zeros(len(V)); vc=np.zeros(len(V))
for k in range(3): np.add.at(vg,F[:,k],good*1.); np.add.at(vc,F[:,k],1.)
g=vg/np.maximum(vc,1); g=(g>0.999)*1.
E=np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]; A=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(len(V),len(V))).tocsr()
dg=np.asarray(A.sum(1)).ravel()
for _ in range(6): g=np.minimum(g,(A@g)/dg)          # erode
for _ in range(10): g=(A@g)/dg                        # soften
w=w*g
for cz,cy,ra in ((-1.269,0.395,0.435),(1.437,0.39,0.445)):    # arch lips keep their snapped circle: fade out near them
    da=np.hypot(V[:,2]-cz,V[:,1]-cy)-ra; q=np.clip((da-0.03)/0.06,0,1); q=q*q*(3-2*q)
    w=w*np.where(np.abs(V[:,0])>0.45,q,1.0)
nr=r+w*(tgt-r)
V[:,0]=np.sign(V[:,0])*nr*np.cos(t); V[:,1]=YC+nr*np.sin(t)
print('moved',int((w>0.01).sum()),'full',int((w>0.99).sum()),'max mm',np.abs(nr-r).max()*1000)
np.savez(OUT,V=V,F=F,cls=cls)
