from base import *
import scipy.sparse as sp
V,UV,F,tex=load_v3(); idx,inv=weld(V); Vw=V[idx].copy(); Fw=inv[F]
# adjacency laplacian
n=len(Vw); e=np.concatenate([Fw[:,[0,1]],Fw[:,[1,2]],Fw[:,[2,0]]]); e=np.concatenate([e,e[:,::-1]])
A=sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(n,n)).tocsr(); A.data[:]=1
deg=np.asarray(A.sum(1)).ravel(); Lm=sp.diags(1/deg)@A
w=np.clip((Vw[:,1]-1.18)/0.06,0,1)[:,None]   # head only, ramp in at the neck
S=Vw.copy()
for it in range(40):
    for lam in (0.5,-0.53):
        S=S+lam*w*(Lm@S-S)
np.savez(W+'smooth.npz',S=S,Vw=Vw,Fw=Fw,idx=idx,inv=inv)
m=trimesh.Trimesh(S,Fw,process=False)
L=np.load(W+'r/lmfront.npy')
C,x,up,z,f=cam_rays([0,1.36,0.02],0,0.9,20,1024,1024)
D=pix_dirs(L[:,:2],C,x,up,z,f,1024,1024)
loc,ri,ti=m.ray.intersects_location(np.repeat(C[None],len(D),0),D,multiple_hits=False)
P=np.full((len(D),3),np.nan); P[ri]=loc
print('hits',len(ri),'/',len(D)); print('disp max mm',np.abs(S-Vw).max()*1000)
np.save(W+'lm3d.npy',P)
