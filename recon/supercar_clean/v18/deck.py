# Clean engine-cover side channels: shell heights sampled in a frame that follows the channel, features straightened by a
# piecewise warp (cover bead, channel wall, outer rise, crest -> fixed columns), median+gauss ALONG the channel, warped back.
# Every shell vert in the zone goes to the closest point of that clean surface (blended out at the zone edge).
# python3 deck.py shell.npz dsamp.npz out.npz
import numpy as np, sys, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.ndimage import median_filter, gaussian_filter1d, map_coordinates
SH,DS,OUT=sys.argv[1:4]
d=np.load(DS); H,ss,zs=d['H'],d['ss'],d['zs']; Hm=0.5*(H[0]+H[1]); st=ss[1]-ss[0]
def xw(z): return 0.39-0.275*(z-1.1)
def tr(z):
    zc=np.clip(z,0.78,1.65)
    return -0.117+0.1275*(zc-0.8), 0.033+0.219*(zc-0.8), 0.063+0.206*(zc-0.8)
UK=np.array([-0.16,-0.06,0.0,0.10,0.14,0.30])
def s2u(s,z):
    sr,so,sc=tr(z); K=np.array([-0.16,sr,0.0,so,sc,0.30]); return np.interp(s,K,UK)
def u2s(u,z):
    sr,so,sc=tr(z); K=np.array([-0.16,sr,0.0,so,sc,0.30]); return np.interp(u,UK,K)
us=ss.copy()
Hu=np.zeros_like(Hm)
for i,z in enumerate(zs): Hu[i]=np.interp(u2s(us,z),ss,Hm[i])
MZ=int(float(sys.argv[4])/st) if len(sys.argv)>4 else 52; GZ=float(sys.argv[5])/st if len(sys.argv)>5 else 10
Hc=median_filter(Hu,size=(MZ,1),mode='nearest'); Hc=gaussian_filter1d(Hc,GZ,axis=0,mode='nearest'); Hc=gaussian_filter1d(Hc,1.0,axis=1,mode='nearest')
Hn=np.zeros_like(Hm)
for i,z in enumerate(zs): Hn[i]=np.interp(s2u(ss,z),us,Hc[i])
np.save(OUT.replace('.npz','_Hn.npy'),Hn)
print('field dy mm p50 %.1f p95 %.1f max %.1f'%tuple(np.percentile(np.abs(Hn-Hm)*1000,[50,95,100])))
# clean surface mesh, both sides (glTF frame)
S,Zg=np.meshgrid(ss,zs); nz,ns=S.shape; idx=np.arange(nz*ns).reshape(nz,ns)
q=np.c_[idx[:-1,:-1].ravel(),idx[1:,:-1].ravel(),idx[1:,1:].ravel(),idx[:-1,1:].ravel()]
Vs=[];Fs=[]
for k,sg in enumerate((1,-1)):
    X=sg*(xw(Zg)+S); P=np.c_[X.ravel(),Hn.ravel(),Zg.ravel()]
    Vs.append(P); Fs.append(q+k*nz*ns)
VS=np.vstack(Vs); FQ=np.vstack(Fs)
T=BVHTree.FromPolygons([tuple(v) for v in VS],[tuple(f) for f in FQ])
s=np.load(SH); V,F,cls=s['V'].copy(),s['F'].copy(),s['cls'].copy()
ax=np.abs(V[:,0]); sv=ax-xw(V[:,2])
def ramp(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
Z0,Z1=0.70,1.84
zone=(sv>-0.16)&(sv<0.30)&(V[:,2]>Z0)&(V[:,2]<Z1)&(V[:,1]>0.85)
Hz=map_coordinates(Hn,[(V[zone,2]-zs[0])/st,(sv[zone]-ss[0])/st],order=1,mode='nearest')
zone[np.where(zone)[0][V[zone,1]<Hz-0.10]]=False
ii=np.where(zone)[0]
w=ramp(-0.16,-0.125,sv[ii])*ramp(0.30,0.265,sv[ii])*ramp(Z0,Z0+0.05,V[ii,2])*ramp(Z1,Z1-0.06,V[ii,2])
mv=0; NP=np.zeros((len(ii),3))
for n,i in enumerate(ii):
    loc,nrm,fi,dist=T.find_nearest(Vector(V[i]),0.2)
    NP[n]=loc if loc is not None else V[i]
D=np.linalg.norm(NP-V[ii],axis=1)
V[ii]+= w[:,None]*(NP-V[ii])
print('zone verts %d  move mm p50 %.1f p95 %.1f max %.1f'%(len(ii),*np.percentile(D*1000,[50,95,100])))
# classes: dark cover + channel floor up to the foot of the outer rise, body colour beyond (vents stay with cut15)
inz=np.zeros(len(V),bool); inz[ii[w>0.5]]=True
fz=inz[F].all(1); C=V[F].mean(1); sc_=np.abs(C[:,0])-xw(C[:,2]); _,so,_=tr(C[:,2])
fade=C[:,2]<1.62
newc=np.where((sc_<so-0.012)|(~fade&(sc_<0.0)),2,0)
ch=fz&(cls!=newc)&np.isin(cls,(0,1,2))
cls[ch]=newc[ch]; print('faces reclassed',ch.sum())
np.savez(OUT,V=V,F=F,cls=cls)
