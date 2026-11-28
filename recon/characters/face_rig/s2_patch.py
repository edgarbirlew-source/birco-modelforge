# Build the clean face patch (MediaPipe face topology, eye and mouth openings, 2x interpolating subdivision) on the smoothed v3 head
from base import *
import scipy.sparse as sp, json, collections
Z=np.load(W+'smooth.npz'); S=Z['S']; Fw=Z['Fw']
cz=np.load(W+'models/canon.npz'); V0=cz['V']; F0=cz['F']
P=np.load(W+'lm3d.npy')[:468]
EYE_R=[33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246]   # loop order: corner33 -> lower -> corner133 -> upper back
EYE_L=[263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466]
LIP_IN=[78,95,88,178,87,14,317,402,318,324,308,415,310,311,312,13,82,81,80,191]
OVAL=[10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
# similarity canonical -> avatar (Umeyama) on valid points, fill missing
ok=~np.isnan(P).any(1)
def umeyama(A,B):
    ma,mb=A.mean(0),B.mean(0); A0,B0=A-ma,B-mb; U,s,Vt=np.linalg.svd(B0.T@A0); D=np.eye(3); D[2,2]=np.sign(np.linalg.det(U@Vt))
    R=U@D@Vt; sc=(s*np.diag(D)).sum()/(A0**2).sum(); return sc,R,mb-sc*R@ma
sc,R,t=umeyama(V0[ok],P[ok]); P[~ok]=(sc*(R@V0[~ok].T)).T+t
print('scale m/canon-unit',sc,'missing',(~ok).sum(),'fit rms mm',np.sqrt(((sc*(R@V0[ok].T)).T+t-P[ok])**2).sum(1).mean()*1000)
# remove triangles inside eye and mouth openings
sets=[set(EYE_R),set(EYE_L),set(LIP_IN)]
keep=np.array([not any(set(f)<=s for s in sets) for f in F0]); F=F0[keep]
# orientation: make normals point forward (+z canonical)
n=np.cross(V0[F[:,1]]-V0[F[:,0]],V0[F[:,2]]-V0[F[:,0]])
if (n[:,2]>0).mean()<0.5: F=F[:,::-1]
m=trimesh.Trimesh(V0,F,process=False)
e=m.edges_sorted; u,c=np.unique(e,axis=0,return_counts=True); print('boundary edges',(c==1).sum(), 'loops expect',36+16+16+20)
LOOPS=[OVAL,EYE_R,EYE_L,LIP_IN]
# --- interpolating subdivision as a sparse linear operator (midpoint interior, 4-point rule on loops) ---
def subdivide(nv,F,loops):
    rows=[];  # each new vertex = dict(idx->w)
    W_=[{i:1.0} for i in range(nv)]
    emap={}; nxt=[]
    loopnb={}
    for L in loops:
        k=len(L)
        for i in range(k):
            a,b=L[i],L[(i+1)%k]; loopnb[(min(a,b),max(a,b))]=(L[i-1],a,b,L[(i+2)%k])
    def mid(a,b):
        key=(min(a,b),max(a,b))
        if key in emap: return emap[key]
        if key in loopnb:
            p,a_,b_,q=loopnb[key]; w={}
            for j,ww in ((p,-1/16),(a_,9/16),(b_,9/16),(q,-1/16)): w[j]=w.get(j,0)+ww
        else: w={a:.5,b:.5}
        emap[key]=len(W_); W_.append(w); return emap[key]
    NF=[]
    for f in F:
        a,b,c=f; ab,bc,ca=mid(a,b),mid(b,c),mid(c,a)
        NF+= [[a,ab,ca],[ab,b,bc],[ca,bc,c],[ab,bc,ca]]
    # refine loops
    NL=[]
    for L in loops:
        k=len(L); nl=[]
        for i in range(k): nl+=[L[i],emap[(min(L[i],L[(i+1)%k]),max(L[i],L[(i+1)%k]))]]
        NL.append(nl)
    r=[];cidx=[];vals=[]
    for i,w in enumerate(W_):
        for j,ww in w.items(): r.append(i);cidx.append(j);vals.append(ww)
    M=sp.csr_matrix((vals,(r,cidx)),(len(W_),nv))
    return M,np.array(NF),NL
M1,F1,L1=subdivide(468,F,LOOPS); M2,F2,L2=subdivide(M1.shape[0],F1,L1); Sop=M2@M1
Xs=Sop@P; Cs=Sop@V0
print('patch verts',Xs.shape[0],'tris',len(F2))
# project to the smoothed head surface along the head normal direction (closest point)
head=trimesh.Trimesh(S,Fw,process=False)
cp,dist,tid=trimesh.proximity.closest_point(head,Xs)
O=cp-Xs
# ---- lips: close the rest mouth along a clean lip line, then give the lips volume ----
L2l=list(L2[3]); fwdw=R[:,2]; upw=R[:,1]
def arcs(L,c1,c2):
    i1,i2=L.index(c1),L.index(c2)
    a=L[i1:i2+1] if i1<i2 else L[i1:]+L[:i2+1]; b=L[i2:i1+1] if i2<i1 else L[i2:]+L[:i1+1]; b=b[::-1]
    return (np.array(a),np.array(b)) if Cs[a,1].mean()>Cs[b,1].mean() else (np.array(b),np.array(a))
ua,la=arcs(L2l,78,308)
def par(a): d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(cp[a],axis=0),axis=1))]; return d/d[-1]
tu,tl=par(ua),par(la)
lo_at_u=np.stack([np.interp(tu,tl,cp[la,k]) for k in range(3)],1); up_at_l=np.stack([np.interp(tl,tu,cp[ua,k]) for k in range(3)],1)
gap0=np.linalg.norm(cp[ua]-lo_at_u,axis=1).max(); 
mid_u=(cp[ua]+lo_at_u)/2; mid_l=(cp[la]+up_at_l)/2
cp[ua]=mid_u+upw*0.00012; cp[la]=mid_l-upw*0.00012
print('rest mouth gap closed from %.1f mm'%(gap0*1000))
# relax folded spots (mouth corners, nostril) on the head surface, loops fixed
import collections
nbr=collections.defaultdict(set)
for f in F2:
    for a in f:
        nbr[a].update(f)
loopv=set(np.concatenate([np.array(l) for l in L2]).tolist())
zone=[]
for c in (V0[61],V0[291],np.array([-1.65,-0.6,5.1]),np.array([1.65,-0.6,5.1])):
    zone+=list(np.where(np.linalg.norm(Cs[:,:2]-c[:2],axis=1)<1.1)[0])
zone=[v for v in set(zone) if v not in loopv]
for it in range(15):
    newp=cp.copy()
    for v in zone:
        nb_=list(nbr[v]-{v}); newp[v]=0.4*cp[v]+0.6*cp[nb_].mean(0)
    cpz,_,_=trimesh.proximity.closest_point(head,newp[zone]); cp[zone]=cpz
mm=trimesh.Trimesh(cp,F2,process=False); dd=(mm.face_normals*mm.vertex_normals[F2].mean(1)).sum(1); print('folded faces after relax',(dd<0.2).sum())
# lip volume (vermilion bulge) in canonical coordinates
OUT_UP=[61,185,40,39,37,0,267,269,270,409,291]; OUT_LO=[61,146,91,181,84,17,314,405,321,375,291]
xc=V0[[61,291],0].max(); x_,y_=Cs[:,0],Cs[:,1]
def line(ids): o=np.argsort(V0[ids,0]); return lambda xx: np.interp(np.clip(xx,-xc,xc),V0[ids,0][o],V0[ids,1][o])
yuo,ylo=line(OUT_UP),line(OUT_LO)
ylip=0.5*(np.interp(np.clip(x_,-xc,xc),np.sort(Cs[ua,0]),Cs[ua,1][np.argsort(Cs[ua,0])])+np.interp(np.clip(x_,-xc,xc),np.sort(Cs[la,0]),Cs[la,1][np.argsort(Cs[la,0])]))
taper=np.clip(1-(np.abs(x_)/xc)**4,0,1)
su=np.clip((y_-ylip)/np.maximum(yuo(x_)-ylip,1e-3),0,1); sl=np.clip((ylip-y_)/np.maximum(ylip-ylo(x_),1e-3),0,1)
bu=np.where((y_>=ylip)&(y_<=yuo(x_)+0.35),np.sin(np.pi*np.clip(su*0.85+0.08,0,1))*0.0021,0)
bl=np.where((y_<ylip)&(y_>=ylo(x_)-0.45),np.sin(np.pi*np.clip(sl*0.80+0.10,0,1))*0.0027,0)
bump=(bu+bl)*taper*(np.abs(x_)<xc*1.05)
bump[ua]*=0.55; bump[la]*=0.55   # lip line sits slightly in, so the parting reads as a line
cp=cp+fwdw*bump[:,None]
print('lip bulge max mm',bump.max()*1000)
print('projection offset mm: median',np.median(dist)*1000,'max',dist.max()*1000)
np.savez(W+'patch.npz',Sop_data=Sop.data,Sop_ind=Sop.indices,Sop_ptr=Sop.indptr,Sop_shape=Sop.shape,F=F2,X=cp,Cs=Cs,P=P,R=R,sc=sc,t=t,
         loops=np.array([np.array(l) for l in L2],dtype=object),allow_pickle=True)
json.dump({'EYE_R':EYE_R,'EYE_L':EYE_L,'LIP_IN':LIP_IN,'OVAL':OVAL},open(W+'idx.json','w'))
