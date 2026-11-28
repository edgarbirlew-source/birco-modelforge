# Clean sharp opening + modelled pocket in the smooth side surface (supercar side intake).
# 1) every skin vert in the side region (any class) goes exactly onto the smooth side field (no clamp, so the old
#    scanned pocket is flattened away); 2) a smooth outline (Fourier-fitted to the original intake) is cut: faces inside
#    are removed and the edge verts snapped onto the curve; 3) a pocket part + rim lip are built along the same curve.
import numpy as np, sys
from scipy.ndimage import map_coordinates, gaussian_filter, distance_transform_edt
from skimage import measure
W='/tmp/claude-0/sc/v19/'
d=np.load(W+'rth.npz'); R0,zs,th,YC=d['R'],d['zs'],d['th'],float(d['YC'])
FLD,SHELL,OUT,PARTS=sys.argv[1:5]
_f=np.load(FLD); Rs=np.where(_f['ok'],np.nan_to_num(_f['Rs']),np.nan_to_num(R0)); fs=np.load(W+'fsd.npz'); reg,hole=fs['reg'],fs['hole']
C=np.load(W+'cmap.npy'); tot=np.maximum(C.sum(0),1)
s=np.load(SHELL); V,F,cls=s['V'].copy(),s['F'].copy(),s['cls'].copy()
dz=zs[1]-zs[0]; dt=th[1]-th[0]
def Rat(z,t,order=3): return map_coordinates(Rs,[(z-zs[0])/dz,(t-th[0])/dt],order=order,mode='nearest')
def P3(z,t,sg=1.0):
    r=Rat(z,t); return np.c_[sg*r*np.cos(t),YC+r*np.sin(t),z]
# ---- outline: original intake contour, Fourier smoothed in (z, arc) metric
S=gaussian_filter((C[1]/tot)*reg,1.0)
cs=[c for c in measure.find_contours(S,0.5) if np.interp(c[:,0].mean(),np.arange(len(zs)),zs)>0.3]
c=max(cs,key=len); cz=np.interp(c[:,0],np.arange(len(zs)),zs); ct=np.interp(c[:,1],np.arange(len(th)),th)
RA=0.95; u=np.c_[cz,ct*RA]; cen=u.mean(0)
# designed outline (z, theta deg) traced from the original intake: straight slanted edges, rounded corners
DES=np.array([(0.392,-8.0),(0.450,-8.6),(0.800,11.2),(0.788,14.6),(0.535,14.6),(0.384,-5.5)])
u=np.c_[DES[:,0],np.radians(DES[:,1])*RA]; u=np.r_[u,u[:1]]
seg=np.r_[0,np.cumsum(np.linalg.norm(np.diff(u,axis=0),axis=1))]; N=512; L=seg[-1]
ss=np.linspace(0,L,N,endpoint=False); us=np.c_[np.interp(ss,seg,u[:,0]),np.interp(ss,seg,u[:,1])]
from scipy.ndimage import gaussian_filter1d
SIGC=float(sys.argv[5]) if len(sys.argv)>5 else 0.012
oz=gaussian_filter1d(us[:,0],SIGC/(L/N),mode='wrap'); ot=gaussian_filter1d(us[:,1],SIGC/(L/N),mode='wrap')
OUTL=np.c_[oz,ot]                      # (z, arc)
print('outline z %.3f..%.3f th %.1f..%.1f deg'%(oz.min(),oz.max(),np.degrees(ot.min()/RA),np.degrees(ot.max()/RA)))
def inside(Q,poly):
    ins=np.zeros(len(Q),bool); n=len(poly)
    for k in range(n):
        a,b=poly[k],poly[(k+1)%n]; c1=(a[1]>Q[:,1])!=(b[1]>Q[:,1])
        xx=a[0]+(Q[:,1]-a[1])*(b[0]-a[0])/(b[1]-a[1]+1e-12); ins^=c1&(Q[:,0]<xx)
    return ins
def closest(Q,poly):
    best=np.full(len(Q),np.inf); P=np.zeros_like(Q); n=len(poly)
    for k in range(n):
        a,b=poly[k],poly[(k+1)%n]; ab=b-a; t_=np.clip(((Q-a)@ab)/(ab@ab),0,1); X=a+t_[:,None]*ab
        dd=np.linalg.norm(Q-X,axis=1); m=dd<best; best[m]=dd[m]; P[m]=X[m]
    return P,best
# ---- 1) flatten region onto the smooth field
ax=np.abs(V[:,0]); t=np.arctan2(V[:,1]-YC,ax); r=np.hypot(ax,V[:,1]-YC)
iz=(V[:,2]-zs[0])/dz; it=(t-th[0])/dt
env=map_coordinates(np.nan_to_num(R0),[iz,it],order=1,mode='nearest')
inreg=map_coordinates(reg*1.,[iz,it],order=1,mode='constant')>0.5
inhole=map_coordinates(hole*1.,[iz,it],order=1,mode='constant')>0.01
Q=np.c_[V[:,2],t*RA]
near=inside(Q,OUTL)|(closest(Q,OUTL)[1]<0.06)
skin=(r>env-0.08)&(ax>0.5)                  # outer skin incl. the old pocket floor (up to 8 cm deep)
mbox=(V[:,2]>-0.95)&(V[:,2]<-0.50)&(t>np.radians(12))&(t<np.radians(28))
mv=inreg&skin
tgt=Rat(V[:,2],t)
r2=np.where(mv,tgt,r); V[:,0]=np.sign(V[:,0])*r2*np.cos(t); V[:,1]=YC+r2*np.sin(t)
print('flattened verts',mv.sum())
# ---- 2) cut: drop faces inside the outline, snap the edge verts onto the curve, satin leftovers -> paint
Fc=V[F].mean(1); fax=np.abs(Fc[:,0]); ft=np.arctan2(Fc[:,1]-YC,fax)
fin=inside(np.c_[Fc[:,2],ft*RA],OUTL)&(fax>0.5)&map_coordinates(reg*1.,[(Fc[:,2]-zs[0])/dz,(ft-th[0])/dt],order=1,mode='constant').__gt__(0.5)
keep=~fin
bv=np.zeros(len(V),bool); bv[np.unique(F[fin])]=True; kv=np.zeros(len(V),bool); kv[np.unique(F[keep])]=True
edge=bv&kv
Pq,_=closest(Q[edge],OUTL); ze=Pq[:,0]; te=Pq[:,1]/RA
V[edge]=P3(ze,te,np.sign(V[edge,0]))
# satin faces in the flattened zone that are outside the opening become paint
fmv=(mv&near)[F].all(1)&keep&(cls==1); cls[fmv]=0
F2=F[keep]; cls2=cls[keep]
used=np.unique(F2); remap=-np.ones(len(V),int); remap[used]=np.arange(len(used))
np.savez(OUT,V=V[used],F=remap[F2],cls=cls2)
print('faces removed',fin.sum(),'edge verts snapped',edge.sum(),'satin->paint',fmv.sum())
# ---- 3) pocket + lip along the outline (both sides)
M=192; tt=np.linspace(0,1,M,endpoint=False)
oz2=np.interp(tt,np.linspace(0,1,N,endpoint=False),oz,period=1); ot2=np.interp(tt,np.linspace(0,1,N,endpoint=False),ot,period=1)
parts={}
for sg,nm in ((1,'R'),(-1,'L')):
    ring0=P3(oz2,ot2/RA,sg)
    # outward surface normal from the field gradient
    e=1e-3; Pz=P3(oz2+e,ot2/RA,sg)-P3(oz2-e,ot2/RA,sg); Pt=P3(oz2,ot2/RA+e,sg)-P3(oz2,ot2/RA-e,sg)
    n=np.cross(Pz,Pt); n/=np.linalg.norm(n,axis=1)[:,None]
    if (n[:,0]*sg).mean()<0: n=-n
    cen3=ring0.mean(0)
    # rear (larger z) of the intake is deep, the front lead-in is shallow, like the original scoop
    zz=(oz2-oz2.min())/(oz2.max()-oz2.min()); depth=0.018+0.05*zz**1.5
    rings=[ring0+n*0.0015]
    for k,(a,sh) in enumerate(((0.12,0.97),(0.35,0.93),(0.7,0.88),(1.0,0.84))):
        rings.append(cen3+(ring0-cen3)*sh-n*depth[:,None]*a)
    Vp=np.concatenate(rings+[ (cen3-n.mean(0)*depth.mean()*1.0)[None] ])
    Fp=[]
    for k in range(len(rings)-1):
        for i in range(M):
            a,b=k*M+i,k*M+(i+1)%M; c_,d_=a+M,b+M; Fp+= [(a,b,d_),(a,d_,c_)]
    ci=len(Vp)-1; base=(len(rings)-1)*M
    for i in range(M): Fp.append((base+i,base+(i+1)%M,ci))
    Fp=np.array(Fp)
    # make faces point out of the pocket (toward the viewer side)
    fn=np.cross(Vp[Fp[:,1]]-Vp[Fp[:,0]],Vp[Fp[:,2]]-Vp[Fp[:,0]]); 
    if (fn@(n.mean(0))).mean()<0: Fp=Fp[:,::-1]
    parts['intake_pocket_'+nm]=(Vp,Fp)
    # lip: small round tube riding the outline, half proud of the surface
    rad=0.0045; Vl=[];Fl=[]
    T_=np.roll(ring0,-1,0)-np.roll(ring0,1,0); T_/=np.linalg.norm(T_,axis=1)[:,None]; B_=np.cross(T_,n)
    for i in range(M):
        for j in range(8):
            a_=2*np.pi*j/8; Vl.append(ring0[i]+n[i]*rad*0.2+rad*(np.cos(a_)*n[i]+np.sin(a_)*B_[i]))
    for i in range(M):
        for j in range(8):
            a,b=i*8+j,i*8+(j+1)%8; c_,d_=((i+1)%M)*8+j,((i+1)%M)*8+(j+1)%8; Fl+=[(a,c_,d_),(a,d_,b)]
    Vl=np.array(Vl);Fl=np.array(Fl)
    fn=np.cross(Vl[Fl[:,1]]-Vl[Fl[:,0]],Vl[Fl[:,2]]-Vl[Fl[:,0]]); cc=Vl[Fl].mean(1)-ring0[np.arange(len(Fl))//16]
    if (np.einsum('ij,ij->i',fn,cc)).mean()<0: Fl=Fl[:,::-1]
    parts['intake_lip_'+nm]=(Vl,Fl)
np.savez(PARTS,**{k+'_V':v[0] for k,v in parts.items()},**{k+'_F':v[1] for k,v in parts.items()})
