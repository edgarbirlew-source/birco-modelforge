# v7 replacement head, geometry: the solved 3D face points (front + three-quarter photos, side-outline corrected)
# on MediaPipe face topology, subdivided, eyeballs from the iris points, joined to the scan's skull, ears and hair.
import sys,json,collections,numpy as np,trimesh,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from common import *
import scipy.sparse as sp, networkx as nx
from scipy.spatial import cKDTree
from matplotlib.path import Path
O='/tmp/claude-0/cohen/v8/'
X=np.load(O+'face_final.npz')['X']; cz=np.load(O+'canon.npz'); V0=cz['V']; F0=cz['F']; UV0=cz['UV']
EYE_R=[33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246]
EYE_L=[263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466]
LIP_IN=[78,95,88,178,87,14,317,402,318,324,308,415,310,311,312,13,82,81,80,191]
OVAL=[10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
sets=[set(EYE_R),set(EYE_L),set(LIP_IN)]
F=F0[[not any(set(f)<=s for s in sets) for f in F0]]
P=X[:468].copy()
# face frame
xa=P[454]-P[234]; xa/=np.linalg.norm(xa); ya=P[10]-P[152]; ya-=xa*(ya@xa); ya/=np.linalg.norm(ya); fwd=np.cross(xa,ya)
if (P[1]-P[[234,454]].mean(0))@fwd<0: fwd=-fwd
n=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]])
if ((n@fwd)>0).mean()<0.5: F=F[:,::-1]
def subdivide(nv,F,loops):
    W_=[{i:1.0} for i in range(nv)]; emap={}; loopnb={}
    for L in loops:
        k=len(L)
        for i in range(k): a,b=L[i],L[(i+1)%k]; loopnb[(min(a,b),max(a,b))]=(L[i-1],a,b,L[(i+2)%k])
    def mid(a,b):
        key=(min(a,b),max(a,b))
        if key in emap: return emap[key]
        if key in loopnb:
            p,a_,b_,q=loopnb[key]; w={}
            for j,ww in ((p,-1/16),(a_,9/16),(b_,9/16),(q,-1/16)): w[j]=w.get(j,0)+ww
        else: w={a:.5,b:.5}
        emap[key]=len(W_); W_.append(w); return emap[key]
    NF=[]
    for a,b,c in F:
        ab,bc,ca=mid(a,b),mid(b,c),mid(c,a); NF+=[[a,ab,ca],[ab,b,bc],[ca,bc,c],[ab,bc,ca]]
    NL=[]
    for L in loops:
        k=len(L); nl=[]
        for i in range(k): nl+=[L[i],emap[(min(L[i],L[(i+1)%k]),max(L[i],L[(i+1)%k]))]]
        NL.append(nl)
    r=[];c_=[];v_=[]
    for i,w in enumerate(W_):
        for j,ww in w.items(): r.append(i);c_.append(j);v_.append(ww)
    return sp.csr_matrix((v_,(r,c_)),(len(W_),nv)),np.array(NF),NL
LOOPS=[OVAL,EYE_R,EYE_L,LIP_IN]
Fc,Lc,M=F,LOOPS,sp.identity(468,format='csr')
for it in range(3):
    Mi,Fc,Lc=subdivide(M.shape[0],Fc,Lc); M=Mi@M
UVs=M@UV0; Cs=M@V0; Cs0=Cs.copy(); nv=Cs.shape[0]
# the canonical mesh is coarse: smooth it (Taubin, loops held) so the base shape has no facets
_nb=[set() for _ in range(nv)]
for f in Fc:
    for a in f: _nb[a].update(f)
_nb=[np.array(sorted(q-{i})) for i,q in enumerate(_nb)]
_lv=np.zeros(nv,bool); _lv[np.concatenate([np.array(l) for l in Lc])]=True
for it in range(60):
    for lam in (0.5,-0.53):
        Lp=np.array([Cs[nb].mean(0) for nb in _nb])-Cs; Lp[_lv]=0; Cs=Cs+lam*Lp
# smooth shape: canonical face (similarity-fitted) + a smooth displacement field that meets the solved points.
def umeyama(A,B):
    ma,mb=A.mean(0),B.mean(0); A0,B0=A-ma,B-mb; U,s_,Vt=np.linalg.svd(B0.T@A0); D=np.eye(3); D[2,2]=np.sign(np.linalg.det(U@Vt))
    R=U@D@Vt; return (s_*np.diag(D)).sum()/(A0**2).sum(),R,mb-((s_*np.diag(D)).sum()/(A0**2).sum())*R@ma
scl,Rc,tc=umeyama(V0,P); base=(scl*(Rc@Cs.T)).T+tc
d0=P-((scl*(Rc@V0.T)).T+tc)
# denoise the shape difference on the 468-point graph (point noise makes lumps); eye/lip rims keep their own shape
import os
nit=int(os.environ.get('DNIT','8'))
gn=[set() for _ in range(468)]
for f in F0:
    for a in f: gn[a].update(f)
gn=[np.array(sorted(q-{i})) for i,q in enumerate(gn)]
keep=np.zeros(468,bool); keep[EYE_R+EYE_L+LIP_IN+[61,291,0,17,1,4,2]]=True
for it in range(nit):
    for lam in (0.5,-0.52):
        Ld=np.array([d0[nb].mean(0) for nb in gn])-d0; Ld[keep]*=0.15; d0=d0+lam*Ld
print('canonical->solved rms mm %.1f'%(np.sqrt((d0**2).sum(1).mean())*1000))
rows=[];cols=[];vals=[]
E=set()
for a,b,c in Fc:
    for u,w in ((a,b),(b,c),(c,a)): E.add((min(u,w),max(u,w)))
E=np.array(list(E)); deg=np.bincount(E.ravel(),minlength=nv)
A=sp.coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(nv,nv)).tocsr()
Lap=sp.diags(np.ones(nv))-sp.diags(1/deg)@A
B2=Lap.T@Lap
Sel=sp.csr_matrix((np.ones(468),(np.arange(468),np.arange(468))),(468,nv))
alpha=float(sys.argv[1]) if len(sys.argv)>1 else 30.0
from scipy.sparse.linalg import spsolve
if os.environ.get('BASE')=='0': base=np.zeros_like(base); d0=P.copy()
Amat=(alpha*B2+Sel.T@Sel).tocsc()
Dsp=np.stack([spsolve(Amat,Sel.T@d0[:,k]) for k in range(3)],1)
Xs=base+Dsp
res=np.linalg.norm(Xs[:468]-P,axis=1); print('smooth fit to solved points: median %.2f mm p90 %.2f max %.2f'%(np.median(res)*1000,np.percentile(res,90)*1000,res.max()*1000))
# lips: close the rest mouth on a clean lip line
lipL=list(Lc[3])
def arcs(L,c1,c2):
    i1,i2=L.index(c1),L.index(c2)
    a=L[i1:i2+1] if i1<i2 else L[i1:]+L[:i2+1]; b=L[i2:i1+1] if i2<i1 else L[i2:]+L[:i1+1]; b=b[::-1]
    return (np.array(a),np.array(b)) if (Xs[a]@ya).mean()>(Xs[b]@ya).mean() else (np.array(b),np.array(a))
ua,la=arcs(lipL,78,308)
def par(a): d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Xs[a],axis=0),axis=1))]; return d/d[-1]
tu,tl=par(ua),par(la)
lo_u=np.stack([np.interp(tu,tl,Xs[la,k]) for k in range(3)],1); up_l=np.stack([np.interp(tl,tu,Xs[ua,k]) for k in range(3)],1)
print('rest mouth gap %.1f mm'%(np.linalg.norm(Xs[ua]-lo_u,axis=1).max()*1000))
Xs[ua[1:-1]]=((Xs[ua]+lo_u)/2+ya*0.0002)[1:-1]; Xs[la[1:-1]]=((Xs[la]+up_l)/2-ya*0.0002)[1:-1]
# eyeballs from the iris points
eyes=[]
for ic,ring,loop in ((468,range(469,473),EYE_R),(473,range(474,478),EYE_L)):
    c=X[ic]; rad_iris=np.mean([np.linalg.norm(X[j]-c) for j in ring])
    R_eye=0.0118; lid=np.array(list(loop)); mids=[159,145] if ic==468 else [386,374]; front=(P[mids]@fwd).mean(); c=c-fwd*((c@fwd)-(front+0.0008)); ctr=c-fwd*(R_eye-0.0012)            # cornea sits ~1.2 mm proud of the sclera sphere
    eyes.append((ctr,R_eye,c,rad_iris))
    print('eye: iris radius %.1f mm'%(rad_iris*1000))
# lid rims must wrap the eyeball: push any loop point inside the sphere out to 0.4 mm above it
for (ctr,Re,_,_),L in zip(eyes,Lc[1:3]):
    for i in L:
        d=Xs[i]-ctr; r=np.linalg.norm(d)
        if r<Re+0.0004: Xs[i]=ctr+d/r*(Re+0.0004)
# ---- join to the scan skull ----
g,v,T=load_mesh('/tmp/claude-0/cohen/v4/skin.glb'); Fw=np.array(g.faces)
hk=v[:,1]>1.12; keepf=hk[Fw].all(1); used=np.unique(Fw[keepf]); remap=-np.ones(len(v),int); remap[used]=np.arange(len(used))
S=v[used].copy(); FS=remap[Fw[keepf]]
oval=np.array(Lc[0]); patch=trimesh.Trimesh(Xs,Fc,process=False)
skull=trimesh.Trimesh(S,FS,process=False)
cps=scene_of(S,FS).compute_closest_points(o3d.core.Tensor(Xs[oval].astype(np.float32)))['points'].numpy().astype(float)
D=Xs[oval]-cps
print('oval to skull gap mm: median %.1f max %.1f'%(np.median(np.linalg.norm(D,axis=1))*1000,np.linalg.norm(D,axis=1).max()*1000))
# smooth displacement of the skull toward the new face edge, fading out over 4 cm (ears/back untouched)
tr=cKDTree(cps); dist,_=tr.query(S)
w=np.exp(-(np.linalg.norm(S[:,None,:]-cps[None],axis=2)/0.012)**2); disp=(w@D)/(w.sum(1,keepdims=True)+1e-9)
fade=np.clip(1-dist/0.04,0,1)**2; S2=S+disp*fade[:,None]
# also carry the under-jaw/cheek skin with the face: points under the patch follow the nearest face displacement
# cut the skull under the patch
ctr=Xs[oval].mean(0)
def to2(Q): Q=Q-ctr; return np.stack([Q@xa,Q@ya],1)
poly=Path(to2(Xs[oval]))
cq=scene_of(Xs,Fc).compute_closest_points(o3d.core.Tensor(S2.astype(np.float32))); cp=cq['points'].numpy().astype(float)
dB=cKDTree(Xs[oval]).query(cp)[0]
front=((S2-ctr)@fwd)>-0.03
rem=(dB>0.004)&poly.contains_points(to2(S2))&front
fk=~rem[FS].any(1)
full=trimesh.Trimesh(S2,FS,process=False); adj=full.face_adjacency
for it in range(80):
    rc=np.zeros(len(FS),int)
    a,b=adj[:,0],adj[:,1]
    np.add.at(rc,b[~fk[a]&fk[b]],1); np.add.at(rc,a[~fk[b]&fk[a]],1)
    grow=fk&(rc>=2)
    kept=np.where(fk&~grow)[0]
    sub=adj[np.isin(adj[:,0],kept)&np.isin(adj[:,1],kept)]
    comps=trimesh.graph.connected_components(sub,nodes=kept); big=max(comps,key=len); nk=np.zeros(len(FS),bool); nk[big]=True
    e=np.sort(np.concatenate([FS[nk][:,[0,1]],FS[nk][:,[1,2]],FS[nk][:,[2,0]]]),1)
    u,c=np.unique(e,axis=0,return_counts=True); bv,bc=np.unique(u[c==1].ravel(),return_counts=True)
    pinch=bv[bc>2]
    if len(pinch): nk&=~np.isin(FS,pinch).any(1)
    if (nk==fk).all(): break
    fk=nk
Fa=FS[fk]
e=np.sort(np.concatenate([Fa[:,[0,1]],Fa[:,[1,2]],Fa[:,[2,0]]]),1); u,c=np.unique(e,axis=0,return_counts=True); bnd=u[c==1]
G=nx.Graph(); G.add_edges_from(bnd.tolist()); comps=sorted(nx.connected_components(G),key=len)
# the face hole is the boundary loop closest to the face centre
hole=min(comps,key=lambda cc: np.linalg.norm(S2[list(cc)].mean(0)-ctr))
H=G.subgraph(hole); cyc=[e[0] for e in nx.find_cycle(H)]
print('hole loop',len(cyc),'other loops',[len(x) for x in comps if x is not hole])
A=oval.copy(); Bl=np.array(cyc)
def ccw2(Q): return (np.roll(Q[:,0],-1)*Q[:,1]-Q[:,0]*np.roll(Q[:,1],-1)).sum()>0
if not ccw2(to2(Xs[A])): A=A[::-1]
if not ccw2(to2(S2[Bl])): Bl=Bl[::-1]
# pull the hole rim onto the oval (it is ~4 mm away) for a tight seam, then zip by arc length between anchors
lmidx=[10,454,152,234]
ancA=[list(A).index(k) for k in lmidx]; o=np.argsort(ancA); ancA=[ancA[i] for i in o]
ancB=[int(np.argmin(np.linalg.norm(S2[Bl]-Xs[lmidx[i]],axis=1))) for i in o]
def seg(L,a,b):
    out=[];i=a
    while True:
        out.append(L[i%len(L)])
        if i%len(L)==b%len(L) and len(out)>1: break
        i+=1
    return np.array(out)
nS=len(S2); tri=[]
for k in range(4):
    sa=seg(A,ancA[k],ancA[(k+1)%4]); sb=seg(Bl,ancB[k],ancB[(k+1)%4])
    def frac(Q): d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q,axis=0),axis=1))]; return d/max(d[-1],1e-9)
    fa=frac(Xs[sa]); fb=frac(S2[sb]); i=j=0
    while i<len(sa)-1 or j<len(sb)-1:
        if j>=len(sb)-1 or (i<len(sa)-1 and fa[i+1]<=fb[j+1]): tri.append([nS+sa[i],nS+sa[i+1],sb[j]]); i+=1
        else: tri.append([nS+sa[i],sb[j+1],sb[j]]); j+=1
tri=np.array(tri)
Vall=np.r_[S2,Xs]; Fall=np.r_[Fa,Fc+nS,tri]
# orient bridge like the face
m=trimesh.Trimesh(Vall,Fall,process=False)
nb_=m.face_normals[len(Fa)+len(Fc):]; if_=((Vall[tri].mean(1)-ctr)@fwd)
print('bridge tris',len(tri))
# fix bridge winding to agree with neighbours
trimesh.repair.fix_winding(m)
# blend the seam: relax a band ~12 mm either side of the join (fading), so face and skull meet without a step
VV=m.vertices.copy(); bv=np.unique(tri.ravel()); dseam=cKDTree(VV[bv]).query(VV)[0]
wgt=np.clip(1-dseam/0.012,0,1)
nbm=[set() for _ in range(len(VV))]
for f in m.faces:
    for a in f: nbm[a].update(f)
nbm=[np.array(sorted(q-{i}),dtype=int) for i,q in enumerate(nbm)]; band=np.array([i for i in np.where(wgt>0)[0] if len(nbm[i])])
for it in range(40):
    Lp=np.array([VV[nbm[i]].mean(0) for i in band]); VV[band]+=(Lp-VV[band])*0.5*wgt[band,None]
m=trimesh.Trimesh(VV,m.faces,process=False)
# eyeballs
eyeV=[];eyeF=[];off=len(Vall)
for ctr_e,Re,ic,ri in eyes:
    s=trimesh.creation.icosphere(4,Re); s.apply_translation(ctr_e); eyeV.append(s.vertices); eyeF.append(s.faces+off); off+=len(s.vertices)
np.savez(O+'head_geo.npz',V=m.vertices,F=m.faces,nS=nS,nface=len(Xs),Fc=Fc,UVs=UVs,eyeV=np.concatenate(eyeV),eyeF=np.concatenate(eyeF)-len(Vall),
         eyes=np.array([np.r_[e[0],e[1],e[2],e[3]] for e in eyes]),fwd=fwd,xa=xa,ya=ya,usedS=used,landmark_idx=np.arange(468),Cs=Cs0,Rc=Rc,scl=scl,tc=tc,loops=np.array([np.array(l) for l in Lc],dtype=object))
trimesh.Trimesh(np.r_[m.vertices,np.concatenate(eyeV)],np.r_[m.faces,np.concatenate(eyeF)],process=False).export(O+'head_geo.ply')
print('verts',len(m.vertices),'tris',len(m.faces),'face patch verts',len(Xs))
