import sys; sys.path.insert(0,'tools'); import numpy as np
from scipy.spatial import cKDTree; from load import load; from PIL import Image
P,UV,F,tex,node=load('in/app_model.glb'); T=np.asarray(tex).astype(np.float32); H,W,_=T.shape
a,b,c=P[F[:,0]],P[F[:,1]],P[F[:,2]]; ar=np.linalg.norm(np.cross(b-a,c-a),axis=1)/2
sp=0.0012; n=np.maximum(1,np.ceil(ar/(sp*sp))).astype(int); fi=np.repeat(np.arange(len(F)),n)
u=np.random.default_rng(1).random((len(fi),2)); m=u.sum(1)>1; u[m]=1-u[m]; w0=1-u.sum(1)
S=w0[:,None]*a[fi]+u[:,:1]*b[fi]+u[:,1:]*c[fi]; SU=w0[:,None]*UV[F[fi,0]]+u[:,:1]*UV[F[fi,1]]+u[:,1:]*UV[F[fi,2]]
print('samples',len(S))
pos=np.load('pos4k.npy'); N=pos.shape[0]; cov=np.abs(pos).sum(2)>0
q=pos[cov]; d,j=cKDTree(S).query(q,k=4,workers=4)
def samp(uv):
    x=uv[...,0]*W-0.5; y=uv[...,1]*H-0.5; x0=np.floor(x).astype(int); y0=np.floor(y).astype(int); fx=(x-x0)[...,None]; fy=(y-y0)[...,None]
    g=lambda yy,xx: T[np.clip(yy,0,H-1),np.clip(xx,0,W-1)]
    return (g(y0,x0)*(1-fx)+g(y0,x0+1)*fx)*(1-fy)+(g(y0+1,x0)*(1-fx)+g(y0+1,x0+1)*fx)*fy
w=1/(d+2e-4)**2; col=(samp(SU[j])*w[...,None]).sum(1)/w.sum(1)[:,None]
out=np.zeros((N,N,3),np.float32); out[cov]=col
np.save('col4k.npy',out); np.save('cov4k.npy',cov); np.save('dist4k.npy',np.where(cov,0,0)); 
print('median dist',np.median(d[:,0]),'p99',np.percentile(d[:,0],99))
