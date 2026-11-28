import numpy as np, scipy.sparse as sp
d=np.load('v5.npz'); V,F,mat=d['V'],d['F'],d['mat']; cls=np.load('cls2.npy'); cls0=cls.copy(); C=V[F].mean(1)
_,wid=np.unique(np.round(V*2e4).astype(np.int64),axis=0,return_inverse=True); wid=wid.ravel(); FW=wid[F]
nF=len(F); rows=np.repeat(np.arange(nF),3); A=sp.csr_matrix((np.ones(nF*3),(rows,FW.ravel())),shape=(nF,wid.max()+1))
adj=(A@A.T); adj.setdiag(0); adj.eliminate_zeros(); adj.data[:]=1
SK=mat==0
for it in range(10):
    P=np.eye(8)[cls]; P=adj@P+P
    new=P.argmax(1); cls=np.where(SK,new,cls)
    cls[~SK & (mat==1)]=6; cls[mat>=2]=7
x,y,z=C.T
for sx in (1,-1):
    L=SK&(x*sx>0.02)&(z>0.37)&(z<0.41)&(cls==4); lcx,lcy=np.median(x[L]),np.median(y[L])
    rl=np.hypot(x-lcx,y-lcy); lr=np.percentile(rl[L],80)
    for zz in np.arange(0.40,0.50,0.005):
        band=SK&(x*sx>0.0)&(z>=zz)&(z<zz+0.005)&(cls==4)
        rr=np.percentile(rl[SK&(x*sx>0.0)&(z>=0.39)&(z<0.41)&(cls==4)],90)
        cls[band&(rl>rr+0.010)]=3
_N=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); _N/=np.linalg.norm(_N,axis=1)[:,None]+1e-12
_r=np.hypot(x,y-0.02)
for _ in range(3):
    flap=SK&(cls==0)&(((y>-0.035)&(z<1.292)&(_r>np.where(z>1.25,0.071,0.064)))|((z<1.272)&(_N[:,2]>0.35)&(y>-0.06)))
    cls[flap]=2
print('flap',flap.sum())
# small islands: connected components per class, merge tiny ones into neighbour majority
from scipy.sparse.csgraph import connected_components
for rep in range(2):
  for c in range(6):
    m=np.where(cls==c)[0]; sub=adj[m][:,m]; n,lab=connected_components(sub,directed=False)
    sz=np.bincount(lab)
    for k in np.where(sz<300)[0]:
        fi=m[lab==k]; nb=adj[fi].indices; nb=nb[cls[nb]!=c]
        if len(nb): cls[fi]=np.bincount(cls[nb]).argmax()
np.save('cls3.npy',cls); print(np.bincount(cls))
pal=np.array([[230,180,150],[120,70,30],[140,140,160],[30,30,90],[240,140,110],[200,0,200],[255,220,0],[0,160,0]],np.uint8)
np.savez('vis.npz',V=V,F=F,FC=pal[cls])
