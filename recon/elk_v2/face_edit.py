"""Elk face pass on the rebuilt signed distance (sdf_base.npy from vox_sdf.py): close the bugling mouth, eye sockets with
almond eyeballs and a brow, tear-gland slits, comma nostrils, lip line, knobbly antler burrs. All sizes in raw build
units (1 raw = 1.204 m real). Writes mc_v.npy / mc_f.npy and face_marks.npz (feature positions for the paint step)."""
import sys; sys.path.insert(0,'tools')
import numpy as np, scipy.ndimage as nd
from skimage.measure import marching_cubes
sdf=np.load('sdf_base.npy'); a=np.load('sdf_lo.npy'); lo=a[:3]; h=float(a[3]); shape=sdf.shape
X=lo[0]+np.arange(shape[0])*h; Y=lo[1]+np.arange(shape[1])*h; Z=lo[2]+np.arange(shape[2])*h
ix0=int((0.50-lo[0])/h); iy0=int((0.08-lo[1])/h); iy1=int((0.50-lo[1])/h)
S=sdf[ix0:,iy0:iy1,:].astype(np.float32)            # head box view (copy, written back at the end)
gx,gy,gz=np.meshgrid(X[ix0:],Y[iy0:iy1],Z,indexing='ij')
Q=np.stack([gx,gy,gz],-1)
def soft_box(x0,x1,y0,y1,s=0.02):
    fx=np.clip(np.minimum(gx-x0,x1-gx)/s,0,1); fy=np.clip(np.minimum(gy-y0,y1-gy)/s,0,1); return fx*fy
# 1. close the open mouth (photo was a bugling bull): local closing of the muzzle, then smooth it
occ=S<0; R=9
dil=nd.distance_transform_edt(~occ)<=R; clo=nd.distance_transform_edt(dil)>R
occ2=occ|clo; sc=(nd.distance_transform_edt(~occ2)-nd.distance_transform_edt(occ2))*h
W=soft_box(0.84,1.10,0.10,0.285)
S=(1-W)*S+W*np.minimum(S,sc)
# extend to a full signed distance (the base is only exact in a narrow band), then smooth the muzzle hard so the
# closed mouth and the photo's ragged lip edges become one clean surface; detail is carved back in below
oc=S<0; ed=(nd.distance_transform_edt(~oc)-nd.distance_transform_edt(oc))*h
ed=nd.gaussian_filter(ed,1.0); wb=np.clip((np.abs(S)-1.5*h)/(1.5*h),0,1)
S=((1-wb)*S+wb*ed).astype(np.float32)
Wm=soft_box(0.85,1.10,0.10,0.36,0.03); Ws=nd.gaussian_filter(Wm,2)
S=(1-Ws)*S+Ws*nd.gaussian_filter(S,3.4)
def samp(p):
    c=(np.asarray(p)-np.array([X[ix0],Y[iy0],Z[0]]))/h
    return nd.map_coordinates(S,c.reshape(-1,3).T,order=1,mode='nearest').reshape(np.shape(p)[:-1])
def hit(p,d):
    d=np.asarray(d,float); d/=np.linalg.norm(d); t=np.arange(0,0.35,0.0005); P=np.asarray(p)+t[:,None]*d; v=samp(P)
    k=np.argmax(v>0); return P[k]
def normal(p):
    e=h; g=np.array([samp(p+np.eye(3)[i]*e)-samp(p-np.eye(3)[i]*e) for i in range(3)]); return g/np.linalg.norm(g)
def seg_dist(a,b):
    ab=b-a; t=np.clip(((Q-a)@ab)/(ab@ab),0,1); return np.linalg.norm(Q-a-t[...,None]*ab,axis=-1),t
def groove(pts,depth,width,taper=0.0):
    """push the surface in along a polyline of surface points (Gaussian profile)"""
    global S
    best=np.full(S.shape,9.0,np.float32); tt=np.zeros(S.shape,np.float32); n=len(pts)-1
    for i in range(n):
        d,t=seg_dist(pts[i],pts[i+1]); m=d<best; best=np.where(m,d,best); tt=np.where(m,(i+t)/n,tt)
    S=S+depth*(1-taper*tt)*np.exp(-0.5*(best/width)**2)
def bump(c,sig,amp):
    global S
    r=(Q-c)/np.asarray(sig); S=S-amp*np.exp(-0.5*(r*r).sum(-1))
def smin(a,b,k):
    hh=np.clip(0.5+0.5*(b-a)/k,0,1); return b*(1-hh)+a*hh-k*hh*(1-hh)
# 1a. elk muzzles taper and the nasal line falls gently to the nose: lengthen the face in front of the eyes by 6 %,
# take the muzzle depth down toward the nose (15 % at the tip) and drop the nose 1.2 cm (inverse warp, exact per x)
x0w,yc=0.78,0.245; L=1.06
xs=x0w+(gx-x0w)/L; xs=np.where(gx>x0w,xs,gx); t=np.clip((xs-x0w)/0.19,0,1)
ys=yc+(gy+0.010*t-yc)/(1-0.15*t*t)
c=np.stack([(xs-X[ix0])/h,(ys-Y[iy0])/h,(gz-Z[0])/h])
S=nd.map_coordinates(S,c.reshape(3,-1),order=1,mode='nearest').reshape(S.shape).astype(np.float32); del c
# 1b. the open jaw left the chin jutting past the nose: tuck the lower lip and chin back under the upper lip
S=S+0.022*np.clip((gx-0.925)/0.06,0,1)**1.3*np.clip((0.236-gy)/0.035,0,1)
marks={}
for side in (1,-1):
    sd=str(side)
    # 2. eye: lateral, upper third of the head, just in front of and below the antler base (elk eye ~3.5 cm across)
    E=hit((0.772,0.274,0),(0.05,0.03,side)); n=0.35*normal(E)+0.65*np.array([0.22,0.04,side]); n/=np.linalg.norm(n); marks['eye'+sd]=E; marks['eyen'+sd]=n
    groove([E-np.array([0.013,0.002,0]),E+np.array([0.013,0.001,0])],0.008,0.013)       # socket
    bump(E+np.array([-0.002,0.022,0])+n*0.002,(0.024,0.007,0.012),0.0055)                  # brow ridge over the eye
    bump(E+np.array([0.004,-0.024,0]),(0.02,0.008,0.012),0.0025)                          # cheek under the eye
    C=E-n*0.0045; ax=np.array([1.0,0.12,0]); ax/=np.linalg.norm(ax); up=np.cross(n,ax); up/=np.linalg.norm(up); ax=np.cross(up,n)
    d=Q-C; u=np.stack([d@ax,d@up,d@n],-1)/np.array([0.0195,0.0128,0.011])
    ell=(np.linalg.norm(u,axis=-1)-1)*0.011
    S=smin(S,ell,0.0022); marks['eyec'+sd]=C; marks['eyeax'+sd]=np.stack([ax,up,n])
    # 3. tear (preorbital) gland: slit from the front corner of the eye, forward and down
    g0=hit(E+np.array([0.022,-0.004,-side*0.03]),(0,0,side)); g1=hit(E+np.array([0.048,-0.020,-side*0.03]),(0,0,side))
    groove([g0,g1],0.006,0.005,taper=0.5); marks['gland'+sd]=np.stack([g0,g1])
    # 4. nostrils: comma slits, open at the front of the muzzle and curling back along the side
    A=hit((0.86,0.262,side*0.019),(1,0,side*0.1)); B=hit(A+np.array([-0.03,-0.012,side*0.012]),(1,0,side*0.5)); Cn=hit(A+np.array([-0.04,-0.025,side*0.02]),(0.6,0,side))
    groove([A,B,Cn],0.018,0.0052,taper=0.6); marks['nostril'+sd]=np.stack([A,B,Cn])
    # 5. lip line: mouth corner -> front, a thin crease where upper lip meets the chin
    L=[hit((0.85,0.212,0),(0.15,0,side)),hit((0.90,0.214,0),(0.3,0,side)),hit((0.93,0.216,0),(0.7,0,side)),hit((0.85,0.218,0),(1,0,side*0.15))]
    groove(L,0.004,0.0045); marks['lip'+sd]=np.stack(L)
    # 6. antler burr (coronet): a knobbly ring where the antler leaves the pedicle
    cb=np.array([0.655,0.356,side*0.095]); r=np.hypot(gx-cb[0],gz-cb[2]); ang=np.arctan2(gz-cb[2],gx-cb[0])
    pearl=0.55+0.45*np.abs(np.sin(ang*9+1.3*side))*(0.7+0.3*np.sin(ang*4))
    ring=np.exp(-0.5*((gy-cb[1])/0.0045)**2)*(r<0.075)
    S=S-0.0065*pearl*ring; marks['burr'+sd]=cb
S=nd.gaussian_filter(S,0.7)
np.save('face_marks.npy',marks,allow_pickle=True)
full=sdf.copy(); full[ix0:,iy0:iy1,:]=S
v,f,_,_=marching_cubes(full.astype(np.float32),0.0,spacing=(h,h,h)); v+=lo
print('mc',v.shape,f.shape); np.save('mc_v.npy',v); np.save('mc_f.npy',f)
