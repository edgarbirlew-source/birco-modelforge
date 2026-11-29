# v21: lamp openings in the skin did not follow the lamp outlines any more (later smoothing moved the skin round the headlamps,
# leaving a dark gap of up to 1 cm above the bezel; the tail lamp openings ran 5 cm past the lamp at the outer top corner).
# Every vert of each lamp opening loop moves onto the lamp outline (the bezel's centreline on the surface); the skin next to it
# is relaxed (3 rings) and put back on the original surface.   python3 lampedge.py skin.npz parts_v20.npz out.npz
import bpy, numpy as np, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
s=np.load(sys.argv[1]); V,F,c=s['V'].copy(),s['F'],s['cls']; P=np.load(sys.argv[2])
T0=BVHTree.FromPolygons([tuple(v) for v in V],[tuple(f) for f in F])
E=np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1); u,cnt=np.unique(E,axis=0,return_counts=True); be=u[cnt==1]; bv=np.unique(be.ravel())
_,lab=connected_components(coo_matrix((np.ones(len(be)),(be[:,0],be[:,1])),shape=(len(V),len(V))),directed=False)
nb=[[] for _ in range(len(V))]
for a,b in u: nb[a].append(b); nb[b].append(a)
def onpoly(p,R):
    a=R; b=np.roll(R,-1,0); ab=b-a; t=np.clip(((p[:,None,:]-a[None])*ab[None]).sum(2)/np.maximum((ab*ab).sum(1),1e-12)[None],0,1)
    X=a[None]+t[...,None]*ab[None]; d=np.linalg.norm(X-p[:,None,:],axis=2); j=d.argmin(1); return X[np.arange(len(p)),j],d[np.arange(len(p)),j]
bset=set(bv.tolist())
for k in ('bezel_r','bezel_l','bezel_taillamp_r','bezel_taillamp_l'):
    B=P[k+'_V']; M=len(B)//8; R8=B.reshape(M,8,3); C=R8.mean(1); rad=np.linalg.norm(R8[:,0]-C,axis=1).mean(); N=(R8[:,0]-C)/rad
    R=C-0.1*rad*N                                                   # the drawn outline the tube was swept along
    db=cKDTree(R).query(V[bv])[0]; L_,n_=np.unique(lab[bv][db<0.015],return_counts=True); best=L_[n_.argmax()]
    loop=bv[(lab[bv]==best)&(db<(0.06 if 'tail' in k else 0.025))]; tgt,d=onpoly(V[loop],R)
    # leave the part of the loop that belongs to a neighbouring opening (fascia intake): far from the outline AND near its ends
    keep=d<0.06
    if 'tail' not in k:                                              # headlamps: only the top / ends, not the edge on the fascia
        Bn=(R8[:,2]-C)/rad; sg=np.sign(np.mean(np.einsum('ij,ij->i',Bn,R-R.mean(0)))); j=cKDTree(R).query(V[loop])[1]
        keep&=(sg*Bn[j,1]>-0.35)
    loop,tgt,d=loop[keep],tgt[keep],d[keep]
    print(k,'loop verts',len(loop),'gap mm median %.1f max %.1f'%(np.median(d)*1e3,d.max()*1e3))
    ring=set(loop.tolist())
    for _ in range(3): ring|={n for v in list(ring) for n in nb[v]}
    inner=np.array(sorted(ring-bset)); V0=V[loop].copy()
    for st in range(1,5):
        V[loop]=V0+(tgt-V0)*st/4
        for _ in range(8): V[inner]=0.5*V[inner]+0.5*np.array([V[nb[i]].mean(0) for i in inner])
        V[inner]=np.array([T0.find_nearest(Vector(tuple(p)))[0][:] for p in V[inner]])
# clean-up: faces turned over by the moves get their free verts relaxed; loop verts of faces still turned over step back
s0=np.load(sys.argv[1]); Vo=s0['V']
def fnorm(X): return np.cross(X[F[:,1]]-X[F[:,0]],X[F[:,2]]-X[F[:,0]])
n0=fnorm(Vo)
for it in range(12):
    fl=np.where((fnorm(V)*n0).sum(1)<0)[0]
    if not len(fl): break
    vs=np.unique(F[fl].ravel()); free=np.array([v for v in vs if v not in bset]); fixd=np.array([v for v in vs if v in bset])
    for _ in range(5):
        if len(free): V[free]=0.5*V[free]+0.5*np.array([V[nb[i]].mean(0) for i in free])
    if len(free): V[free]=np.array([T0.find_nearest(Vector(tuple(p)))[0][:] for p in V[free]])
    fixd=fixd[Vo[fixd,2]<0] if len(fixd) else fixd                  # tail lamp loops stay on the outline
    if it>=4 and len(fixd): V[fixd]=0.5*V[fixd]+0.5*Vo[fixd]
    print('clean-up',it,'turned faces',len(fl))
fl=np.where((fnorm(V)*n0).sum(1)<0)[0]
F=F.copy(); F[fl]=F[fl][:,::-1]; print('folded faces left (re-wound, they lie on the surface)',len(fl))
np.savez(sys.argv[3],V=V,F=F,cls=c)
