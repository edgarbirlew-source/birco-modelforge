import numpy as np, scipy.sparse as sp
def adj(F,n):
    e=np.vstack([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]); e=np.vstack([e,e[:,::-1]])
    A=sp.csr_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(n,n)); A.data[:]=1; return A
def vnormals(V,F):
    fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); N=np.zeros_like(V)
    for k in range(3): np.add.at(N,F[:,k],fn)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
def smooth_scalar(A,x,it):
    d=np.asarray(A.sum(1)).ravel()
    for _ in range(it): x=(A@x+x)/(d+1)
    return x
