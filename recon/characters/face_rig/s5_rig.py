# Facial rig: ARKit-named morph targets on the face patch, falloff onto the head skin, eyeballs, mouth interior
from base import *
import scipy.sparse as sp, json
from scipy.spatial import cKDTree
V3,UV3,F3,tex3=load_v3()
Z=np.load(W+'smooth.npz'); S=Z['S']; inv=Z['inv']
pz=np.load(W+'patch.npz',allow_pickle=True); X=pz['X']; loops=[np.array(l) for l in pz['loops']]; R=pz['R']; sc=float(pz['sc']); Cs=pz['Cs']
fp=np.load(W+'face_prim.npz'); Vf=fp['V']; Ff=fp['F']; n=int(fp['n']); nb=int(fp['nb']); B=fp['B']; rims=fp['rims']
az=np.load(W+'assembled.npz'); Fa=az['Fa']
V0=np.load(W+'models/canon.npz')['V']; LM=np.load(W+'lm3d.npy')
def toW(d): return (sc*(R@d.T)).T          # canonical displacement -> world metres
fwd=R[:,2]; upv=R[:,1]; rgt=R[:,0]          # +x canonical = subject's left
x,y,z=Cs[:,0],Cs[:,1],Cs[:,2]
def ss(e0,e1,t): u=np.clip((t-e0)/(e1-e0),0,1); return u*u*(3-2*u)
def gauss(cx,cy,s,sy=None): sy=sy or s; return np.exp(-((x-cx)**2/(2*s*s)+(y-cy)**2/(2*sy*sy)))
D={}   # name -> (n,3) canonical deltas on patch verts
# ---------- eyelids ----------
def lid_arcs(loop,c1,c2):
    L=list(loop); i1,i2=L.index(c1),L.index(c2)
    a=L[i1:i2+1] if i1<i2 else L[i1:]+L[:i2+1]
    b=L[i2:i1+1] if i2<i1 else L[i2:]+L[:i1+1]; b=b[::-1]
    up,lo=(a,b) if Cs[a,1].mean()>Cs[b,1].mean() else (b,a)
    return np.array(up),np.array(lo)
def arcparam(a): d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Cs[a],axis=0),axis=1))]; return d/d[-1]
Xc=((X-pz['t'])@R)/sc   # actual patch positions expressed in canonical axes/units
def interp_arc(a,t): s=arcparam(a); return np.stack([np.interp(t,s,Xc[a,k]) for k in range(3)],1)
EYES={'Right':(loops[1],33,133),'Left':(loops[2],263,362)}
for side,(loop,c1,c2) in EYES.items():
    up,lo=lid_arcs(loop,c1,c2); tu=arcparam(up); tl=arcparam(lo)
    meet_u=interp_arc(lo,tu)+0.02*(Xc[up]-interp_arc(lo,tu))      # upper lid travels ~82% of the gap
    lo_up=interp_arc(up,tl); meet_l=Xc[lo]+0.16*(lo_up-Xc[lo])
    bd=np.zeros((len(Cs),3)); bd[up]=meet_u-Xc[up]; bd[lo]=meet_l-Xc[lo]
    # upper lid comes down to just past the lower one (lash lines overlap, no slit)
    meet_u2=interp_arc(lo,tu)+0.16*(Xc[up]-interp_arc(lo,tu))-np.array([0,0.04,0]); bd[up]=meet_u2-Xc[up]
    bd[up,2]+=0.12*np.sin(np.pi*tu)  # closed lid rounds forward over the eyeball
    # spread into the lid skin: upper lid up to the crease, lower lid a little
    ec=Cs[loop].mean(0); tree_u=cKDTree(Cs[up]); tree_l=cKDTree(Cs[lo])
    du,iu=tree_u.query(Cs); dl,il=tree_l.query(Cs)
    d=np.zeros_like(Cs)
    above=(y>=np.interp(x,np.sort(Cs[lo,0]),Cs[lo,1][np.argsort(Cs[lo,0])]))
    fu=(1-ss(0,1.0,du))*(np.abs(x-ec[0])<2.6)
    fl=(1-ss(0,0.45,dl))*(np.abs(x-ec[0])<2.6)
    useu=du<dl
    d[useu]=bd[up][iu[useu]]*fu[useu,None]; d[~useu]=bd[lo][il[~useu]]*fl[~useu,None]
    d[up]=bd[up]; d[lo]=bd[lo]
    D['eyeBlink'+side]=d
    # wide: upper lid up
    dw=np.zeros_like(Cs); amt=0.22*np.sin(np.pi*tu)
    dw[up,1]=amt; f=(1-ss(0,1.0,du))*useu*(np.abs(x-ec[0])<2.6); dw[:,1]=np.where(np.isin(np.arange(len(Cs)),up),dw[:,1],amt[iu]*f)
    D['eyeWide'+side]=dw
    # squint: lower lid and cheek up
    dq=np.zeros_like(Cs); amt=0.18*np.sin(np.pi*tl); f=(1-ss(0,1.2,dl))*(~useu)*(np.abs(x-ec[0])<3.0)
    dq[:,1]=amt[il]*f; dq[lo,1]=amt
    D['eyeSquint'+side]=dq
# ---------- brows ----------
for side,sgn,inner,mid,outer in (('Left',1,336,334,300),('Right',-1,107,105,70)):
    ey=V0[inner][1]-2.0
    region=ss(ey,ey+1.2,y)
    gi=gauss(*V0[inner][:2],1.3)*region; go=gauss(*V0[outer][:2],1.5)*region; gm=gauss(*V0[mid][:2],1.6)*region
    D.setdefault('browInnerUp',np.zeros_like(Cs))
    D['browInnerUp'][:,1]+=0.55*np.maximum(gi,0.5*gm)*(sgn*x>0)
    D['browInnerUp'][:,0]+=-sgn*0.08*gi*(sgn*x>0)
    d=np.zeros_like(Cs); d[:,1]=0.5*np.maximum(go,0.6*gm)*(sgn*x>0); D['browOuterUp'+side]=d
    d=np.zeros_like(Cs); g=np.maximum.reduce([gi,gm,go])*(sgn*x>0); d[:,1]=-0.35*g; d[:,0]=-sgn*0.15*gi*(sgn*x>0); d[:,2]=-0.05*g; D['browDown'+side]=d
# ---------- mouth / jaw ----------
LIP=loops[3]; Lset=list(LIP)
cR,cL=61,291
# upper/lower inner arcs
def arcs(loop,c1,c2):
    L=list(loop); i1,i2=L.index(c1),L.index(c2)
    a=L[i1:i2+1] if i1<i2 else L[i1:]+L[:i2+1]; b=L[i2:i1+1] if i2<i1 else L[i2:]+L[:i1+1]
    return (np.array(a),np.array(b)) if Cs[a,1].mean()>Cs[b,1].mean() else (np.array(b),np.array(a))
upA,loA=arcs(LIP,78,308)
xs=np.sort(Cs[LIP,0]); xc=Cs[[78,308],0].max()
def yl(xx):
    ou=np.argsort(Cs[upA,0]); ol=np.argsort(Cs[loA,0])
    xx=np.clip(xx,-xc,xc)
    return 0.5*(np.interp(xx,Cs[upA,0][ou],Cs[upA,1][ou])+np.interp(xx,Cs[loA,0][ol],Cs[loA,1][ol]))
ylx=yl(x); ax=np.abs(x)
line=np.where(ax<xc,ylx,ylx-0.55*(ax-xc))
width=np.where(ax<xc,0.35,0.35+0.5*(ax-xc))
wj=ss(line+0.08,line-width,y)
wj[upA]=0; wj[loA]=1; wj[[78,308]]=0.45
# corners neighbourhood softly half-way
cn=np.exp(-(((ax-xc)**2+(y-ylx)**2)/(2*0.35**2))); wj=wj*(1-cn)+0.45*cn*(ax>=xc-0.6)+wj*cn*(ax<xc-0.6)
# above the cheekbone nothing moves
wj*=1-ss(V0[1][1]-2.0,V0[1][1]-0.5,y)
piv=np.array([0.0,V0[234][1]-1.2,-3.6])
def rotx(P,ang):  # rotate about x through pivot (positive ang opens: chin down/back)
    q=P-piv; c,s=np.cos(ang),np.sin(ang); yy=q[:,1]*c-q[:,2]*s; zz=q[:,1]*s+q[:,2]*c
    return np.stack([q[:,0],yy,zz],1)+piv
JAW=0.28
D['jawOpen']=(rotx(Cs,JAW)-Cs)*wj[:,None]
lipzone=np.exp(-((x/(xc*1.15))**4))*np.exp(-((y-ylx)/0.9)**2)
lowlip=lipzone*(wj>0.5)
D['mouthClose']=-D['jawOpen']*lowlip[:,None]*0.9
d=np.zeros_like(Cs); d[:,0]=0.35*wj; D['jawLeft']=d; D['jawRight']=-d
G=np.exp(-((x/(xc*1.2))**4))*np.exp(-((y-ylx)/1.4)**2)
d=np.zeros_like(Cs); d[:,0]=-0.30*x*G; d[:,2]=0.45*G; d[:,1]=-(y-ylx)*0.12*G; D['mouthPucker']=d
d=np.zeros_like(Cs); d[:,0]=-0.22*x*G; d[:,2]=0.38*G
cen=np.cos(np.clip(x/xc,-1,1)*np.pi/2)
op=np.exp(-((y-ylx)/0.45)**2)*cen
d[:,1]+=np.where(y>=ylx,0.18,-0.22)*op; d[upA,1]=0.18*cen[upA]; d[loA,1]=-0.22*cen[loA]; D['mouthFunnel']=d
for side,sgn,c in (('Left',1,cL),('Right',-1,cR)):
    cx,cy=V0[c][0],V0[c][1]; gc=gauss(cx,cy,0.9)*(sgn*x>-0.3); gch=gauss(cx+sgn*0.6,cy+1.7,1.4)*(sgn*x>0)
    d=np.zeros_like(Cs); d[:,0]=sgn*0.42*gc; d[:,1]=0.36*gc+0.2*gch; d[:,2]=-0.12*gc+0.08*gch; D['mouthSmile'+side]=d
    d=np.zeros_like(Cs); d[:,1]=-0.32*gc; d[:,0]=sgn*0.05*gc; D['mouthFrown'+side]=d
    gs=gauss(cx,cy,1.0)*(sgn*x>-0.3); d=np.zeros_like(Cs); d[:,0]=sgn*0.38*gs; d[:,1]=-0.12*gs; D['mouthStretch'+side]=d
    gu=gauss(sgn*0.8,ylx.max()+0.45,0.8)*(y>=ylx); d=np.zeros_like(Cs); d[:,1]=0.25*gu; d[upA,1]=0.25*gauss(sgn*0.8,ylx.max(),0.8)[upA]; D['mouthUpperUp'+side]=d
    gd=gauss(sgn*0.8,ylx.min()-0.5,0.8)*(y<ylx); d=np.zeros_like(Cs); d[:,1]=-0.3*gd; d[loA,1]=-0.3*gauss(sgn*0.8,ylx.min(),0.8)[loA]; D['mouthLowerDown'+side]=d
d=np.zeros_like(Cs); d[:,0]=0.35*G; D['mouthLeft']=d; D['mouthRight']=-d
NAMES=sorted(D)
print(len(NAMES),'targets:',NAMES)
# ---------- to world, face primitive (patch + bridge + rims) and head skin ----------
Dw={k:toW(v) for k,v in D.items()}
# avatar vertices (welded, smoothed) near the patch get a falloff copy of the nearest patch motion
tree=cKDTree(X); used=np.unique(Fa); dd,ii=tree.query(S[used],k=8)
fall=1-ss(0.0,0.040,dd[:,0])
wts=1/np.maximum(dd,1e-4)**2; wts/=wts.sum(1,keepdims=True)
skin_ids=used[fall>0]; print('head-skin verts with motion',len(skin_ids))
Davatar={}
for k,v in Dw.items():
    dv=np.zeros((len(S),3)); dv[used]=(v[ii]*wts[:,:,None]).sum(1)*fall[:,None]; Davatar[k]=dv
Dface={}
for k,v in Dw.items():
    d=np.zeros((len(Vf),3)); d[:n]=v; d[n:n+nb]=Davatar[k][B]
    for kind,base,cnt in rims:
        loop=loops[1] if base==rims[0][1] else loops[2] if base==rims[1][1] else loops[3]
        d[base:base+cnt]=d[loop]
    Dface[k]=d
# ---------- eyes ----------
eyes={}
for side,lp,iris in (('L',loops[2],473),('R',loops[1],468)):
    ring=Vf[lp]; c=ring.mean(0); r=0.0118
    ctr=c-fwd*(r-0.0012)
    gap=np.linalg.norm(ring-ctr,axis=1).min()
    if gap<r+0.0004: ctr-=fwd*(r+0.0004-gap)
    gaze=LM[iris]-ctr; gaze/=np.linalg.norm(gaze)
    eyes[side]=dict(center=ctr,r=r,gaze=gaze,ring=ring)
    print('eye',side,'centre',ctr.round(4),'gaze vs forward deg',np.degrees(np.arccos(np.clip(gaze@fwd,-1,1))).round(1))
# ---------- mouth interior (in a local frame: x=rgt, y=upv, z=fwd) ----------
mc=(X[13]+X[14])/2; lipw=np.linalg.norm(X[61]-X[291])
np.savez(W+'rig.npz',names=np.array(NAMES),Dface=np.stack([Dface[k] for k in NAMES]),Davatar=np.stack([Davatar[k] for k in NAMES]),
         skin_ids=skin_ids,mc=mc,lipw=lipw,fwd=fwd,upv=upv,rgt=rgt,sc=sc,R=R,piv_w=(sc*(R@piv))+pz['t'],JAW=JAW,
         eyes=np.array([[*eyes[s]['center'],eyes[s]['r'],*eyes[s]['gaze']] for s in ('L','R')]))
json.dump({'names':NAMES},open(W+'rig_names.json','w'))
