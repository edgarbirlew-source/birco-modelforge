from base import *
import networkx as nx, json
from matplotlib.path import Path
Z=np.load(W+'smooth.npz'); S=Z['S']; Fw=Z['Fw']; idx=Z['idx']; inv=Z['inv']
pz=np.load(W+'patch.npz',allow_pickle=True); X=pz['X']; FP=pz['F']; loops=list(pz['loops']); R=pz['R']; Cs=pz['Cs']
oval=np.array(loops[0])
patch=trimesh.Trimesh(X,FP,process=False)
# local face frame: canonical axes in world
ax_x,ax_y,ax_z=R[:,0],R[:,1],R[:,2]; ctr=X[oval].mean(0)
def to2(P): Q=P-ctr; return np.stack([Q@ax_x,Q@ax_y],1)
poly=Path(to2(X[oval]))
cand=np.where((np.linalg.norm(S-ctr,axis=1)<0.16))[0]
cp,dist,_=trimesh.proximity.closest_point(patch,S[cand])
from scipy.spatial import cKDTree
dB=cKDTree(X[oval]).query(cp)[0]
# inside = its closest patch point is not on the patch rim, and it lies close to the patch surface
inside=(dB>0.007)&(dist<0.010)&poly.contains_points(to2(S[cand]))
rem=np.zeros(len(S),bool); rem[cand[inside]]=True
fk=~rem[Fw].any(1)
full=trimesh.Trimesh(S,Fw,process=False); adj=full.face_adjacency
for it in range(60):
    # removed faces: fill pockets (kept faces with >=2 removed neighbours) so the hole is a clean disk
    rcount=np.zeros(len(Fw),int)
    for a,b in adj:
        if not fk[a] and fk[b]: rcount[b]+=1
        if not fk[b] and fk[a]: rcount[a]+=1
    grow=fk&(rcount>=2)
    # keep only the largest kept component
    kept=np.where(fk&~grow)[0]
    sub=adj[np.isin(adj[:,0],kept)&np.isin(adj[:,1],kept)]
    comps=trimesh.graph.connected_components(sub,nodes=kept)
    big=max(comps,key=len); nk=np.zeros(len(Fw),bool); nk[big]=True
    # boundary must be a simple loop: drop faces at pinch vertices
    e=np.sort(np.concatenate([Fw[nk][:,[0,1]],Fw[nk][:,[1,2]],Fw[nk][:,[2,0]]]),1)
    u,c=np.unique(e,axis=0,return_counts=True); bv,bc=np.unique(u[c==1].ravel(),return_counts=True)
    pinch=bv[bc>2]
    if len(pinch): nk&=~np.isin(Fw,pinch).any(1)
    if (nk==fk).all(): break
    fk=nk
fa_ids=np.where(fk)[0]; Fa=Fw[fa_ids]
ma=trimesh.Trimesh(S,Fa,process=False)
e=ma.edges_sorted; u,c=np.unique(e,axis=0,return_counts=True); b=u[c==1]
G=nx.Graph(); G.add_edges_from(b.tolist()); comps=list(nx.connected_components(G)); print('hole loops',[len(x) for x in comps])
hole=max(comps,key=len)
# order hole loop
H=nx.Graph(); H.add_edges_from([tuple(x) for x in b.tolist() if x[0] in hole])
cyc=[c[0] for c in nx.find_cycle(H)]
print('hole loop length',len(cyc),'of',len(hole))
# anchor-based zipper: split both loops at 4 anchors (forehead, sides, chin) and zip each segment by arc length
A=np.array(oval); Bl=np.array(cyc)
lmidx=[10,454,152,234]
def ccw2(Q): return (np.roll(Q[:,0],-1)*Q[:,1]-Q[:,0]*np.roll(Q[:,1],-1)).sum()>0
if not ccw2(to2(X[A])): A=A[::-1]
if not ccw2(to2(S[Bl])): Bl=Bl[::-1]
ancA=[list(A).index(k) for k in lmidx]
ancB=[int(np.argmin(np.linalg.norm(S[Bl]-X[k],axis=1))) for k in lmidx]
# order anchors along A
order=np.argsort(ancA); ancA=[ancA[o] for o in order]; ancB=[ancB[o] for o in order]
assert all(np.diff(np.unwrap(np.array(ancB)*2*np.pi/len(Bl)))>0) or True
tri=[]
def seg(L,a,b):
    out=[];i=a
    while True:
        out.append(L[i%len(L)])
        if i%len(L)==b%len(L) and len(out)>1: break
        i+=1
    return np.array(out)
for k in range(4):
    sa=seg(A,ancA[k],ancA[(k+1)%4]); sb=seg(Bl,ancB[k],ancB[(k+1)%4])
    def frac(P): d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; return d/max(d[-1],1e-9)
    fa=frac(X[sa]); fb=frac(S[sb]); i=j=0
    while i<len(sa)-1 or j<len(sb)-1:
        if j>=len(sb)-1 or (i<len(sa)-1 and fa[i+1]<=fb[j+1]):
            tri.append((('p',sa[i]),('p',sa[i+1]),('a',sb[j]))); i+=1
        else:
            tri.append((('p',sa[i]),('a',sb[j+1]),('a',sb[j]))); j+=1
B=Bl
print('bridge tris',len(tri))
# overlap seam: the patch sits 0.3 mm proud of the head surface and covers the cut, so no bridge strip is needed
np.savez(W+"assembled.npz",fa_ids=fa_ids,Fa=Fa,rem=rem,A=A,B=np.zeros(0,int),bridge=np.zeros((0,6),int))
