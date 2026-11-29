# side panel below the window: strong smoothing along the car (z), light across (theta), intake hole filled from around it
import numpy as np, sys
from scipy.ndimage import gaussian_filter, binary_dilation, distance_transform_edt
d=np.load('rth.npz'); R0,zs,th,YC=d['R'],d['zs'],d['th'],float(d['YC'])
f=np.load(sys.argv[1]); Rs,ok=f['Rs'].copy(),f['ok'].copy()
SZ=float(sys.argv[3]); ST=float(sys.argv[4])
C=np.load('cmap.npy'); tot=np.maximum(C.sum(0),1)
Z,T=np.meshgrid(zs,np.degrees(th),indexing='ij')
reg=(Z>-0.80)&(Z<0.98)&(T>-28)&(T<19.5)&ok
from scipy.ndimage import label
sat=(C[1]/tot>0.3)&reg; lab,nl=label(sat); keep=[i for i in range(1,nl+1) if Z[lab==i].mean()>0.3 and (lab==i).sum()>50]
hole=binary_dilation(np.isin(lab,keep),iterations=4); print('hole comps',keep,hole.sum())
dat=reg&~hole
w=gaussian_filter(dat*1.,(SZ,ST)); a=gaussian_filter(np.where(dat,Rs,0),(SZ,ST))
Rn=np.where(w>1e-3,a/np.maximum(w,1e-9),Rs)
# second pass fills the hole from a wider footprint where the first was thin
w2=gaussian_filter(dat*1.,(SZ*2,ST*2)); a2=gaussian_filter(np.where(dat,Rs,0),(SZ*2,ST*2))
Rn=np.where(w<0.3,(w*Rn+ (0.3-w)*a2/np.maximum(w2,1e-9))/0.3,Rn)
b=np.clip(distance_transform_edt(reg)/6.0,0,1); b=b*b*(3-2*b)
out=Rs+b*(Rn-Rs)
dd=(out-Rs)[reg]*1000; print('side change mm p50 %.1f p95 %.1f max %.1f'%tuple(np.percentile(np.abs(dd),[50,95,100])))
np.savez(sys.argv[2],Rs=out,ok=ok,hole=hole,reg=reg)
