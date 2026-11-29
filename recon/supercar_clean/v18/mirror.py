# door top below the mirror: polar field R(z,theta) smoothed along the body (z) and lightly across, verts in the patch go
# exactly onto it (radial), blended out at the patch edge.  python3 mirror.py shell.npz pm.npz out.npz
import numpy as np, sys
from scipy.ndimage import gaussian_filter1d, map_coordinates
SH,PM,OUT=sys.argv[1:4]
d=np.load(PM); R=0.5*(d['R'][0]+d['R'][1]); zs,th=d['zs'],d['th']; YC=float(d['YC']); dz=zs[1]-zs[0]; dt=th[1]-th[0]
SZ=float(sys.argv[4]) if len(sys.argv)>4 else 0.04
from scipy.ndimage import gaussian_filter
PA=(np.minimum(d['C'][0],d['C'][1])!=2)*1.0   # paint samples only
ST=float(sys.argv[5]) if len(sys.argv)>5 else 2.0
Rs=gaussian_filter(R*PA,(SZ/dz,ST/0.5),mode='nearest')/np.maximum(gaussian_filter(PA,(SZ/dz,ST/0.5),mode='nearest'),1e-6)
import os
Z0,Z1,T0,T1=[float(v) for v in os.environ.get('PATCH','-0.86,-0.40,8.5,19.5').split(',')]; T0,T1=np.radians(T0),np.radians(T1)
s=np.load(SH); V,F,cls=s['V'].copy(),s['F'].copy(),s['cls'].copy()
x=np.abs(V[:,0]); y=V[:,1]-YC; r=np.hypot(x,y); t=np.arctan2(y,x); z=V[:,2]
def ramp(a,b,v): u=np.clip((v-a)/(b-a),0,1); return u*u*(3-2*u)
# glass and its neighbours stay put
gl=np.zeros(len(V),bool); gl[F[cls==2].ravel()]=True
zone=(z>Z0)&(z<Z1)&(t>T0)&(t<T1)&(V[:,0]!=0)&~gl
ii=np.where(zone)[0]
Rn=map_coordinates(Rs,[(z[ii]-zs[0])/dz,(t[ii]-th[0])/dt],order=3,mode='nearest')
R0=map_coordinates(R,[(z[ii]-zs[0])/dz,(t[ii]-th[0])/dt],order=1,mode='nearest')
outer=np.abs(r[ii]-R0)<0.02                           # only the outer skin
ii,Rn=ii[outer],Rn[outer]
w=ramp(Z0,Z0+0.05,z[ii])*ramp(Z1,Z1-0.05,z[ii])*ramp(T0,T0+np.radians(1.5),t[ii])*ramp(T1,T1-np.radians(1.5),t[ii])
rn=r[ii]+w*(Rn-r[ii]); sc=rn/r[ii]
V[ii,0]*=sc; V[ii,1]=YC+y[ii]*sc
print('mirror patch verts %d, dr mm p50 %.2f p95 %.2f max %.2f'%(len(ii),*np.percentile(np.abs(Rn-r[ii])*1000,[50,95,100])))
np.savez(OUT,V=V,F=F,cls=cls)
