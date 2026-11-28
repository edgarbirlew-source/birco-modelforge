# Supercar v18 tail: flatten the front onto the clean nose surface, cut the fascia openings and headlamp openings
# along drawn outlines, and build clean parts for them (intake pockets with lips, lamp units with bezel, lens, light strip).
import numpy as np, sys
from scipy.ndimage import map_coordinates, gaussian_filter1d
from scipy.spatial import Delaunay
SHELL,FLD,OUT,PARTS=sys.argv[1:5]
f=np.load(FLD); Rs,Rraw,ph,ps,C,SGN=f['Rs'],f['R'],f['ph'],f['ps'],f['C'],float(f['SGN'])
s=np.load(SHELL); V,F,cls=s['V'].copy(),s['F'].copy(),s['cls'].copy()
dp=ph[1]-ph[0]; dq=ps[1]-ps[0]
def angles(X):
    d=X-C; r=np.linalg.norm(d,axis=1); u=d/r[:,None]
    return np.arctan2(u[:,0],SGN*u[:,2]), np.arcsin(np.clip(u[:,1],-1,1)), r
def Rat(p,q,A=Rs): return map_coordinates(A,[(p-ph[0])/dp,(q-ps[0])/dq],order=3,mode='nearest')
def surf(p,q):
    r=Rat(p,q); return C+np.c_[np.sin(p)*np.cos(q),np.sin(q),SGN*np.cos(p)*np.cos(q)]*r[:,None]
def ss(e0,e1,x): t=np.clip((x-e0)/(e1-e0),0,1); return t*t*(3-2*t)
# ---- outlines
def rounded(P,sig,N=400,closed=True):
    P=np.asarray(P,float); Q=np.r_[P,P[:1]]; seg=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]
    s_=np.linspace(0,seg[-1],N,endpoint=False); U=np.c_[np.interp(s_,seg,Q[:,0]),np.interp(s_,seg,Q[:,1])]
    return np.c_[gaussian_filter1d(U[:,0],sig/(seg[-1]/N),mode='wrap'),gaussian_filter1d(U[:,1],sig/(seg[-1]/N),mode='wrap')]
def inside(Q,poly):
    ins=np.zeros(len(Q),bool); n=len(poly)
    for k in range(n):
        a,b=poly[k],poly[(k+1)%n]; c1=(a[1]>Q[:,1])!=(b[1]>Q[:,1]); xx=a[0]+(Q[:,1]-a[1])*(b[0]-a[0])/(b[1]-a[1]+1e-12); ins^=c1&(Q[:,0]<xx)
    return ins
def closest(Q,poly):
    best=np.full(len(Q),np.inf); P=np.zeros_like(Q); n=len(poly)
    for k in range(n):
        a,b=poly[k],poly[(k+1)%n]; ab=b-a; t_=np.clip(((Q-a)@ab)/(ab@ab),0,1); X=a+t_[:,None]*ab
        dd=np.linalg.norm(Q-X,axis=1); m=dd<best; best[m]=dd[m]; P[m]=X[m]
    return P
import json as _json
def ringtube(ring,nrm,rad,name,proud=0.3,nseg=8):
    M=len(ring); T=np.roll(ring,-1,0)-np.roll(ring,1,0); T/=np.linalg.norm(T,axis=1)[:,None]; B=np.cross(T,nrm); B/=np.linalg.norm(B,axis=1)[:,None]
    Vl=np.array([ring[i]+nrm[i]*rad*proud+rad*(np.cos(a)*nrm[i]+np.sin(a)*B[i]) for i in range(M) for a in 2*np.pi*np.arange(nseg)/nseg])
    Fl=[]
    for i in range(M):
        for j in range(nseg):
            a,b=i*nseg+j,i*nseg+(j+1)%nseg; c_,d_=((i+1)%M)*nseg+j,((i+1)%M)*nseg+(j+1)%nseg; Fl+=[(a,c_,d_),(a,d_,b)]
    Fl=np.array(Fl); fnn=np.cross(Vl[Fl[:,1]]-Vl[Fl[:,0]],Vl[Fl[:,2]]-Vl[Fl[:,0]]); cc=Vl[Fl].mean(1)-ring[np.arange(len(Fl))//(2*nseg)]
    if (np.einsum('ij,ij->i',fnn,cc)).mean()<0: Fl=Fl[:,::-1]
    parts[name]=(Vl,Fl)
def surfnormal(X):
    p_,q_,_=angles(X); e=1e-3
    n_=np.cross(surf(p_+e,q_)-surf(p_-e,q_),surf(p_,q_+e)-surf(p_,q_-e)); n_/=np.linalg.norm(n_,axis=1)[:,None]
    return n_*np.sign(((n_*(X-C)).sum(1))).reshape(-1,1)
def pocket_flat(ring,dep,name):
    # straight-back walls with a little draft, and a flat floor (Delaunay, clipped to the outline)
    M=len(ring); cen=ring.mean(0); rings=[ring]
    for a,sh in ((0.3,0.99),(0.7,0.975),(1.0,0.96)):
        R_=cen+(ring-cen)*[sh,sh,1.0]; R_[:,2]=ring[:,2]-SGN*dep*a; rings.append(R_)
    last=rings[-1]; A_=np.c_[last[:,0],last[:,1],np.ones(M)]; pl=np.linalg.lstsq(A_,last[:,2],rcond=None)[0]
    g=np.mgrid[last[:,0].min():last[:,0].max():0.02,last[:,1].min():last[:,1].max():0.02].reshape(2,-1).T
    g=g[inside(g,last[:,:2])]; g=g[np.linalg.norm(g[:,None,:]-last[None,:,:2],axis=2).min(1)>0.012] if len(g) else g
    fl2=np.r_[last[:,:2],g]; tri=Delaunay(fl2).simplices; tri=tri[inside(fl2[tri].mean(1),last[:,:2])]
    flz=np.r_[last[:,2],np.c_[g,np.ones(len(g))]@pl] if len(g) else last[:,2]
    Vp=np.concatenate(rings[:-1]+[np.c_[fl2,flz]]); Fp=[]
    for k in range(len(rings)-1):
        for i in range(M):
            a,b=k*M+i,k*M+(i+1)%M; Fp+=[(a,b,b+M),(a,b+M,a+M)]
    base=(len(rings)-1)*M; Fp=np.r_[np.array(Fp),tri+base]
    cc=Vp[Fp].mean(1); fnn=np.cross(Vp[Fp[:,1]]-Vp[Fp[:,0]],Vp[Fp[:,2]]-Vp[Fp[:,0]])
    # every face should look toward the opening's mouth (front, -z) or inwards to the pocket axis
    axis=np.c_[cen[0]-cc[:,0],cen[1]-cc[:,1],SGN*np.ones(len(cc))*0.5]
    flip=(fnn*axis).sum(1)<0; Fp[flip]=Fp[flip][:,::-1]
    parts[name]=(Vp,Fp)

parts={}
# ---- rear-view helpers: point on the tail surface with rear-view coords (x, y)
def on_rear(xy):
    out=on_field(xy); x,y=xy[:,0],xy[:,1]
    lo=(y<0.80)&(np.abs(x)<0.80)
    if lo.any():
        zt=on_field(np.c_[x[lo],np.full(lo.sum(),0.80)])[:,2]            # the clean face hangs straight down from the lamp line
        b=ss(0.70,0.80,np.abs(x[lo]))*1.0; b=np.maximum(b,ss(0.80,0.74,y[lo])*0)   # blend to the paint corners at the panel sides
        out[lo,2]=(1-b)*zt+b*out[lo,2]
    return out
def on_field(xy):
    z=np.full(len(xy),2.15)
    for _ in range(25):
        X=np.c_[xy,z]; p_,q_,_r=angles(X); S=surf(p_,q_); z=0.5*z+0.5*S[:,2]
    return np.c_[xy,z]
# ---- 1) flatten the rear face + tail lip onto the clean tail surface (paint, lamps and the dark panel; glass and deck top untouched)
p,q,r=angles(V); env=Rat(p,q,Rraw)
w=(1-((V[:,2]>1.85)&(V[:,1]<0.80)&(np.abs(V[:,0])<0.80)))*ss(1.62,1.82,V[:,2])*ss(np.radians(82),np.radians(70),np.abs(p))*(r>env-0.06)*ss(0.95,0.90,V[:,1])*ss(0.17,0.21,V[:,1])
gl=np.zeros(len(V),bool); gl[F[cls==2].ravel()]=True; w[gl]=0
rn=r+w*(Rat(p,q)-r); V=C+(V-C)/r[:,None]*rn[:,None]
pz=(V[:,2]>1.85)&(V[:,1]>0.17)&(V[:,1]<0.80)&(np.abs(V[:,0])<0.80)&(~gl)
wq=ss(0.17,0.21,V[pz,1])
tz=on_rear(V[pz,:2])[:,2]; V[pz,2]=V[pz,2]+wq*(tz-V[pz,2])
print('panel-zone verts on the face',pz.sum())
print('tail verts moved',int((w>0.01).sum()),'max mm %.1f'%(np.abs(rn-r).max()*1000))
# ---- outlines (rear view |x|, y): tail lamps traced off the original, dark centre panel
TAIL=rounded([(0.48,0.775),(0.52,0.80),(0.60,0.82),(0.80,0.845),(0.90,0.86),(0.95,0.85),(0.965,0.80),(0.955,0.72),(0.92,0.705),(0.80,0.71),(0.66,0.725),(0.52,0.75)],0.006)
PANEL=rounded([(-0.73,0.215),(-0.73,0.745),(-0.50,0.745),(0.50,0.745),(0.73,0.745),(0.73,0.215)],0.03)
OPEN=[('rearpanel',PANEL,0.05,'pocket'),('taillamp_r',TAIL,0.025,'lamp'),('taillamp_l',TAIL*[-1,1],0.025,'lamp')]
# ---- 2) cut (faces inside each outline, in front of its floor)
Fc=V[F].mean(1); cut=np.zeros(len(F),bool); owner=-np.ones(len(F),int)
for k,(nm,poly,dep,kind) in enumerate(OPEN):
    cand=(Fc[:,2]>1.7)&inside(Fc[:,:2],poly); zs_=np.full(len(Fc),-9.0); zs_[cand]=on_rear(Fc[cand,:2])[:,2]
    m=cand&(Fc[:,2]>zs_-dep-0.02)&(Fc[:,2]<zs_+0.08); cut|=m; owner[m]=k
keep=~cut
bv=np.zeros(len(V),bool); bv[F[cut].ravel()]=True; kv=np.zeros(len(V),bool); kv[F[keep].ravel()]=True; edge=np.where(bv&kv)[0]
vown=-np.ones(len(V),int)
for fi in np.where(cut)[0]: vown[F[fi]]=owner[fi]
P2=np.array([closest(V[i:i+1,:2],OPEN[vown[i]][1])[0] for i in edge]) if len(edge) else np.zeros((0,2))
if len(edge): V[edge]=on_rear(P2)
print('faces cut',cut.sum(),'edge verts',len(edge))
# lamp-red and satin leftovers on the painted tail outside the openings -> paint (the build re-draws classes from outlines)
F2=F[keep]; c2=cls[keep]; used=np.unique(F2); remap=-np.ones(len(V),int); remap[used]=np.arange(len(used))
np.savez(OUT,V=V[used],F=remap[F2],cls=c2)
# ---- 3) parts
for nm,poly,dep,kind in OPEN:
    ring=on_rear(poly); nrm=surfnormal(ring)
    if kind=='pocket':
        pocket_flat(ring,dep,'pocket_'+nm); ringtube(ring,nrm,0.004,'lip_'+nm)
    else:
        pocket_flat(ring,dep,'lamphousing_'+nm); ringtube(ring,nrm,0.0045,'bezel_'+nm,proud=0.1)
        # red lens: smooth surface inside the outline, set 5 mm in
        g=np.mgrid[poly[:,0].min():poly[:,0].max():0.006,poly[:,1].min():poly[:,1].max():0.006].reshape(2,-1).T
        g=g[inside(g,poly)]; xy=np.r_[poly,g]; L=on_rear(xy); Ln=surfnormal(L); L=L-Ln*0.005
        tri=Delaunay(xy).simplices; tri=tri[inside(xy[tri].mean(1),poly)]
        fnn=np.cross(L[tri[:,1]]-L[tri[:,0]],L[tri[:,2]]-L[tri[:,0]])
        if (fnn@Ln.mean(0)).mean()<0: tri=tri[:,::-1]
        parts['taillens_'+nm.split('_')[1]]=(L,tri)
old=dict(np.load(sys.argv[5])) if len(sys.argv)>5 else {}
for k,v in parts.items(): old[k+'_V']=v[0]; old[k+'_F']=v[1]
np.savez(PARTS,**old); print('parts',sorted(parts))
