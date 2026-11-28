# Supercar v18 nose: flatten the front onto the clean nose surface, cut the fascia openings and headlamp openings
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
_sp=_json.load(open('/tmp/claude-0/sc/v16/w/splitter.json')); _sx=np.array(_sp['x']); _sz=np.array(_sp['z'])
def ytop(x):
    ax=np.abs(x); return np.interp(ax,[0,0.37,0.63,0.985,1.2],[0.335,0.335,0.44,0.445,0.445])+0.035
def zface(xy):
    # the bumper face under the fascia top line: straight from the clean nose surface at the top line down to
    # just behind the splitter's front edge, so the openings sit in one clean plane-like face
    x,y=xy[:,0],xy[:,1]; yt=ytop(x); zt=on_field(np.c_[x,yt])[:,2]
    zb=np.interp(np.abs(x),_sx,_sz)+0.035; zb=np.maximum(zb,zt-0.03)  # never bulge ahead of the top
    t=np.clip((y-0.136)/(yt-0.136),0,1); return zb+(zt-zb)*t
def on_front(xy):
    out=on_field(xy); lo=xy[:,1]<ytop(xy[:,0])
    if lo.any(): out[lo,2]=zface(xy[lo])
    return out
def on_field(xy):                        # point on the nose surface with front-view coords (x, y)
    z=np.full(len(xy),-2.2)
    for _ in range(25):
        X=np.c_[xy,z]; p_,q_,_r=angles(X); S=surf(p_,q_); z=0.5*z+0.5*S[:,2]
    return np.c_[xy,z]
GRILLE=rounded([(-0.627,0.136),(-0.37,0.333),(0.37,0.333),(0.627,0.136)],0.010)
SIDE=rounded([(0.428,0.356),(0.63,0.437),(0.925,0.442),(0.925,0.136),(0.693,0.136)],0.010)
OPEN_F=[('grille',GRILLE,0.045),('intake_r',SIDE,0.07),('intake_l',SIDE*[-1,1],0.07)]
mu,uu,vv,nn=np.load('/tmp/claude-0/sc/v16/w/lampframe.npy')
LS=1.18; LPX=np.array([(182,306),(300,298),(372,328),(438,374),(478,436),(506,512),(486,520),(446,480),(408,420),(380,398),(320,362),(236,350),(184,330)],float)
LPX=(LPX-(410,395))*LS+(410,395); LAMP=rounded(np.c_[-(LPX[:,0]-400)/1000,(400-LPX[:,1])/1000],0.006)
DPX=np.array([(190,318),(300,312),(372,340),(428,382),(462,440),(492,508)],float); DPX=(DPX-(410,395))*LS+(410,395)
DRL=np.c_[-(DPX[:,0]-400)/1000,(400-DPX[:,1])/1000]
# ---- 1) flatten the front zone onto the clean nose surface (glass untouched)
p,q,r=angles(V); env=Rat(p,q,Rraw)
w=ss(0.14,0.18,V[:,1])*ss(-1.45,-1.65,V[:,2])*ss(np.radians(82),np.radians(70),np.abs(p))*(r>env-0.06)
gl=np.zeros(len(V),bool); gl[F[cls==2].ravel()]=True; w[gl]=0
fz0=(V[:,2]<-1.85)&(V[:,1]<ytop(V[:,0]))&(np.abs(V[:,0])<0.97); w[fz0]=0
fz=(V[:,2]<-1.85)&(V[:,1]>0.10)&(V[:,1]<ytop(V[:,0])+0.0)&(np.abs(V[:,0])<0.97)&(~gl)
wf=ss(0.10,0.125,V[fz,1])*ss(0.97,0.93,np.abs(V[fz,0]))
V[fz,2]=V[fz,2]+wf*(zface(V[fz,:2])-V[fz,2])
print('fascia verts on the face',fz.sum())

rn=r+w*(Rat(p,q)-r); V=C+(V-C)/r[:,None]*rn[:,None]
print('nose verts moved',int((w>0.01).sum()),'max mm %.1f'%(np.abs(rn-r).max()*1000))
# ---- hood centre dimple (scan): local height-field smoothing, round blend
def smooth_top(cx,cz,rad,sig):
    global V
    m=(np.hypot(V[:,0]-cx,V[:,2]-cz)<rad*1.6)&(V[:,1]>0.55)
    gx=np.arange(cx-rad*1.7,cx+rad*1.7,0.005); gz=np.arange(cz-rad*1.7,cz+rad*1.7,0.005)
    H=np.full((len(gx),len(gz)),-9.); ix=np.clip(((V[m,0]-gx[0])/0.005).astype(int),0,len(gx)-1); iz=np.clip(((V[m,2]-gz[0])/0.005).astype(int),0,len(gz)-1)
    np.maximum.at(H,(ix,iz),V[m,1]); ok=H>0
    from scipy.ndimage import gaussian_filter
    Hs=gaussian_filter(np.where(ok,H,0),sig/0.005)/np.maximum(gaussian_filter(ok*1.,sig/0.005),1e-6)
    top=m&(V[:,1]>H[ix if False else 0,0]-1) if False else m
    tgt=map_coordinates(Hs,[(V[m,0]-gx[0])/0.005,(V[m,2]-gz[0])/0.005],order=1)
    near=np.abs(V[m,1]-tgt)<0.015                                 # top skin only
    w_=ss(rad,rad*0.5,np.hypot(V[m,0]-cx,V[m,2]-cz))*near
    V[np.where(m)[0],1]+=w_*(tgt-V[m,1]); print('smoothed top patch',int((w_>0.01).sum()))
smooth_top(0.0,-1.57,0.14,0.05)
# ---- 2) cut
Fc=V[F].mean(1); fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); fn/=np.maximum(np.linalg.norm(fn,axis=1),1e-12)[:,None]
outward=np.sign((fn*(Fc-C)).sum(1)).mean(); fn*=outward          # shell faces may be inward
front=(Fc[:,2]<-1.70)&(fn[:,2]<-0.15)
cut=np.zeros(len(F),bool); owner=-np.ones(len(F),int)
for k,(nm,poly,dep) in enumerate(OPEN_F):
    cand=(Fc[:,2]<-1.6)&inside(Fc[:,:2],poly); zs_=np.full(len(Fc),9.0); zs_[cand]=on_front(Fc[cand,:2])[:,2]
    m=cand&(Fc[:,2]<zs_+dep+0.02)&(Fc[:,2]>zs_-0.05); cut|=m; owner[m]=k
def lampuv(X,sg):
    Xs=X*[sg,1,1]-mu; return np.c_[Xs@uu,Xs@vv], Xs@nn
for k,sg in enumerate((1,-1)):
    uv,dn=lampuv(Fc,sg); m=(np.abs(dn)<0.08)&(np.linalg.norm(Fc*[sg,1,1]-mu,axis=1)<0.4)&inside(uv,LAMP)&(Fc[:,0]*sg>0)
    cut|=m; owner[m]=10+k
# old scan bits under the openings, down on the splitter: remove (the splitter top is the floor)
low=(Fc[:,1]<0.165)&(Fc[:,2]<-1.95)&(np.abs(Fc[:,0])<0.93)&(Fc[:,1]>0.05); cut|=low
# satin leftovers on the painted nose (old scanned lamp surrounds etc.) become paint; vents are re-drawn later
pz=(Fc[:,1]>0.46)&(Fc[:,2]<-1.70)&(cls==1); cls[pz]=0; print('nose satin->paint',pz.sum())
keep=~cut
bv=np.zeros(len(V),bool); bv[F[cut].ravel()]=True; kv=np.zeros(len(V),bool); kv[F[keep].ravel()]=True; edge=np.where(bv&kv)[0]
# snap each edge vert onto the outline of the opening it borders, then back onto the surface
vown=-np.ones(len(V),int)
for fi in np.where(cut)[0]: vown[F[fi]]=owner[fi]
for i in edge:
    o=vown[i]
    if o<10:
        P2=closest(V[i:i+1,:2],OPEN_F[o][1]); V[i]=on_front(P2)[0]
    else:
        sg=1 if o==10 else -1; uv,dn=lampuv(V[i:i+1],sg); P2=closest(uv,LAMP)
        X=(mu+P2[0,0]*uu+P2[0,1]*vv+dn[0]*nn)*[sg,1,1]; p_,q_,_=angles(X[None]); V[i]=surf(p_,q_)[0]
print('faces cut',cut.sum(),'edge verts',len(edge))
F2=F[keep]; c2=cls[keep]; used=np.unique(F2); remap=-np.ones(len(V),int); remap[used]=np.arange(len(used))
np.savez(OUT,V=V[used],F=remap[F2],cls=c2)
# ---- 3) parts
parts={}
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
def pocket(ring,back,shrink,name,view):
    M=len(ring); cen=ring.mean(0); rings=[ring]
    for a,sh in ((0.15,0.985),(0.5,0.96),(1.0,shrink)):
        rings.append(cen+(ring-cen)*sh+back*a)
    Vp=np.concatenate(rings+[(cen+np.atleast_2d(back).mean(0))[None]]); Fp=[]
    for k in range(len(rings)-1):
        for i in range(M):
            a,b=k*M+i,k*M+(i+1)%M; Fp+=[(a,b,b+M),(a,b+M,a+M)]
    ci=len(Vp)-1; base=(len(rings)-1)*M
    for i in range(M): Fp.append((base+i,base+(i+1)%M,ci))
    Fp=np.array(Fp); fnn=np.cross(Vp[Fp[:,1]]-Vp[Fp[:,0]],Vp[Fp[:,2]]-Vp[Fp[:,0]])
    if (fnn@view).mean()<0: Fp=Fp[:,::-1]                       # faces toward the viewer (out of the pocket)
    parts[name]=(Vp,Fp)
def pocket_flat(ring,dep,name):
    # straight-back walls with a little draft, and a flat floor (Delaunay, clipped to the outline)
    M=len(ring); cen=ring.mean(0); rings=[ring]
    for a,sh in ((0.3,0.99),(0.7,0.975),(1.0,0.96)):
        R_=cen+(ring-cen)*[sh,sh,1.0]; R_[:,2]=ring[:,2]+dep*a; rings.append(R_)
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
    axis=np.c_[cen[0]-cc[:,0],cen[1]-cc[:,1],-np.ones(len(cc))*0.5]
    flip=(fnn*axis).sum(1)<0; Fp[flip]=Fp[flip][:,::-1]
    parts[name]=(Vp,Fp)
for nm,poly,dep in OPEN_F:
    ring=on_front(poly); nrm=surfnormal(ring)
    pocket_flat(ring,dep,'pocket_'+nm)
    ringtube(ring,nrm,0.004,'lip_'+nm)
for k,sg in enumerate((1,-1)):
    nm='r' if sg>0 else 'l'
    X=(mu+LAMP[:,0:1]*uu+LAMP[:,1:2]*vv)*[sg,1,1]; p_,q_,_=angles(X); ring=surf(p_,q_); nrm=surfnormal(ring)
    pocket(ring,-nrm*0.03,0.9,'lamphousing_'+nm,nrm.mean(0))
    ringtube(ring,nrm,0.0045,'bezel_'+nm,proud=0.1)
    # lens: smooth surface inside the outline, set 6 mm in
    g=np.mgrid[LAMP[:,0].min():LAMP[:,0].max():0.006,LAMP[:,1].min():LAMP[:,1].max():0.006].reshape(2,-1).T
    g=g[inside(g,LAMP)]; uvp=np.r_[LAMP,g]
    X=(mu+uvp[:,0:1]*uu+uvp[:,1:2]*vv)*[sg,1,1]; p_,q_,_=angles(X); L=surf(p_,q_); Ln=surfnormal(L); L=L-Ln*0.006
    tri=Delaunay(uvp).simplices; cen_=uvp[tri].mean(1); tri=tri[inside(cen_,LAMP)]
    fnn=np.cross(L[tri[:,1]]-L[tri[:,0]],L[tri[:,2]]-L[tri[:,0]]); 
    if (fnn@Ln.mean(0)).mean()<0: tri=tri[:,::-1]
    parts['lens_'+nm]=(L,tri)
    # light strip: flat 7 mm band along the drawn DRL path, 1.5 mm above the lens
    t_=np.linspace(0,1,120); seg=np.r_[0,np.cumsum(np.linalg.norm(np.diff(DRL,axis=0),axis=1))]
    path=np.c_[np.interp(t_*seg[-1],seg,DRL[:,0]),np.interp(t_*seg[-1],seg,DRL[:,1])]
    tg=np.gradient(path,axis=0); tg/=np.linalg.norm(tg,axis=1)[:,None]; nb=np.c_[-tg[:,1],tg[:,0]]
    band=np.r_[path+nb*0.0035,path-nb*0.0035]
    X=(mu+band[:,0:1]*uu+band[:,1:2]*vv)*[sg,1,1]; p_,q_,_=angles(X); B_=surf(p_,q_); B_=B_-surfnormal(B_)*0.0045
    n_=len(path); Fb=[]
    for i in range(n_-1): Fb+=[(i,i+1,n_+i+1),(i,n_+i+1,n_+i)]
    Fb=np.array(Fb); fnn=np.cross(B_[Fb[:,1]]-B_[Fb[:,0]],B_[Fb[:,2]]-B_[Fb[:,0]])
    if (fnn@Ln.mean(0)).mean()<0: Fb=Fb[:,::-1]
    parts['drl_'+nm]=(B_,Fb)
old=dict(np.load(sys.argv[5])) if len(sys.argv)>5 else {}
for k,v in parts.items(): old[k+'_V']=v[0]; old[k+'_F']=v[1]
np.savez(PARTS,**old); print('parts',sorted(parts))
