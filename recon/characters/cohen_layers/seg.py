import numpy as np, scipy.sparse as sp
d=np.load('v5.npz'); V,F,mat=d['V'],d['F'],d['mat']; C=V[F].mean(1); col=np.load('fcol.npy')
nF=len(F); r,g,b=(col.T+1)
L=col.mean(1); br=b/r; sat=(col.max(1)-col.min(1))/(col.max(1)+1)
# face adjacency via shared vertices
rows=np.repeat(np.arange(nF),3); A=sp.csr_matrix((np.ones(nF*3),(rows,F.ravel())),shape=(nF,len(V)))
adj=(A@A.T); adj.setdiag(0); adj.eliminate_zeros(); adj.data[:]=1
deg=np.asarray(adj.sum(1)).ravel()+1
def smooth(p,it):
    for _ in range(it): p=(adj@p+p)/deg[:,None] if p.ndim==2 else (adj@p+p)/deg
    return p
cls=np.full(nF,-1)
SK=mat==0; z=C[:,2]; y=C[:,1]; x=C[:,0]
# classes: 0 head skin, 1 hair, 2 top, 3 bottoms, 4 leg skin, 5 sock
skinlike=(br<0.80)&(sat>0.18)&(r>70)
# head zone
head=SK&(z>1.17)
# top vs head-skin around neck: grey (low sat)
grey=(sat<0.14)
P=np.zeros((nF,6))
# head region: skin vs hair vs top(grey hood)
hairc=((br<0.64)&(L<95))|((br<0.60))
P[head,0]=(skinlike&~hairc)[head]*1.0
P[head,1]=(hairc&(z>1.25))[head]*1.0 + ((z>1.47)[head])*1.0
P[head,2]=grey[head]*1.0
# torso/arm zone
body=SK&(z<=1.17)&(z>0.69)
P[body,2]=1
mid=SK&(z<=0.69)&(z>0.36)
dark=L<55
P[mid,3]=dark[mid]*1.0; P[mid,4]=(~dark&(z>0.38))[mid]*1.0+((~dark)&(z<0.5))[mid]*0.5; P[mid,2]=(grey&~dark&(z>0.62))[mid]*1.0
low=SK&(z<=0.36)
P[low,4]=(~dark)[low]*1.0; P[low,5]=(dark&(z<0.2))[low]*1.0; P[low,3]=(dark&(z>0.3))[low]*0.5
# prior: hair impossible below 1.25 front
P[:,1]*= ~((y<-0.05)&(z<1.38))
P=smooth(P,12)
cls=P.argmax(1); cls[~SK]=-1
cls[mat==1]=6; cls[mat>=2]=7   # hands, shoes
np.save('cls.npy',cls)
print(np.bincount(cls[cls>=0]))
pal=np.array([[230,180,150],[120,70,30],[140,140,160],[30,30,90],[240,140,110],[200,0,200],[255,220,0],[0,160,0]],np.uint8)
np.savez('vis.npz',V=V,F=F,FC=pal[cls])
