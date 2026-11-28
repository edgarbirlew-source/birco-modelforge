"""Rebuild the elk as one closed surface: exact signed distance near the surface, morphological closing (fills slots and
pockets) only inside the throat and belly boxes, marching cubes, then reduce."""
import sys; sys.path.insert(0,'tools')
import numpy as np, scipy.ndimage as nd
from scipy.spatial import cKDTree
from load import load, weld
from skimage.measure import marching_cubes
h=float(sys.argv[1]) if len(sys.argv)>1 else 0.004; R=float(sys.argv[2]) if len(sys.argv)>2 else 5
P,UV,F,tex,node=load('in/app_model.glb'); V,FW,inv=weld(P,F)
a,b,c=V[FW[:,0]],V[FW[:,1]],V[FW[:,2]]; fn=np.cross(b-a,c-a); ar=np.linalg.norm(fn,axis=1)/2; fn/=np.maximum(2*ar,1e-15)[:,None]
sp=h*0.35; n=np.maximum(1,np.ceil(ar/(sp*sp))).astype(int); print('area',ar.sum(),'samples',n.sum())
fi=np.repeat(np.arange(len(FW)),n); u=np.random.default_rng(0).random((len(fi),2)); m=u.sum(1)>1; u[m]=1-u[m]
S=a[fi]+u[:,:1]*(b-a)[fi]+u[:,1:]*(c-a)[fi]; SN=fn[fi]
pad=8*h; lo=V.min(0)-pad; shape=np.ceil((V.max(0)+pad-lo)/h).astype(int)+1; print('grid',shape,np.prod(shape)/1e6,'M')
idx=np.floor((S-lo)/h+0.5).astype(int); shell=np.zeros(shape,bool); shell[idx[:,0],idx[:,1],idx[:,2]]=True
shellD=nd.binary_dilation(shell,iterations=1); lab,nl=nd.label(~shellD); ext=lab==lab[0,0,0]; occ=~ext; del lab
print('occ voxels',occ.sum())
# exact narrow band
band=nd.binary_dilation(shell,iterations=3); bi=np.argwhere(band); bp=lo+bi*h
tree=cKDTree(S); d,j=tree.query(bp,k=6,workers=4)
w_=1/(d+0.3*h)**2; pl=((bp[:,None,:]-S[j])*SN[j]).sum(2); d=(w_*pl).sum(1)/w_.sum(1); sgn=1
sdf=np.where(occ,-1.0,1.0)*(3.5*h); sdf[bi[:,0],bi[:,1],bi[:,2]]=sgn*d
# closing inside region boxes
dil=nd.distance_transform_edt(~occ)<=R; clo=nd.distance_transform_edt(dil)>R; del dil
X=lo[0]+np.arange(shape[0])*h; Y=lo[1]+np.arange(shape[1])*h; Z=lo[2]+np.arange(shape[2])*h
def box(x0,x1,y0,y1,s=0.06):
    fx=np.clip(np.minimum(X-x0,x1-X)/s,0,1); fy=np.clip(np.minimum(Y-y0,y1-Y)/s,0,1); return fx[:,None,None]*fy[None,:,None]*np.ones(shape[2])[None,None,:]
W=np.maximum(box(0.26,0.94,-0.38,0.12),box(-0.74,-0.06,-0.45,-0.20)).astype(np.float32)
add=clo&~occ&(W>0); print('voxels added by closing',add.sum())
occ2=occ|(clo&(W>0)); del clo
sdfc=(nd.distance_transform_edt(~occ2)-nd.distance_transform_edt(occ2))*h
sdfc=nd.gaussian_filter(sdfc,1.2)
lb,nlb=nd.label(add,structure=np.ones((3,3,3))); sz=np.bincount(lb.ravel()); big=sz>=int(sys.argv[3]) if len(sys.argv)>3 else sz>=150; big[0]=False; add=big[lb]; print('kept add comps',big.sum(),'voxels',add.sum())
M=nd.gaussian_filter(nd.binary_dilation(add,iterations=4).astype(np.float32),2.0); M=np.clip(M*2,0,1)
sdf=(1-M)*sdf+M*np.minimum(sdfc,sdf)
Ws=nd.gaussian_filter(W,4)*0.85; sdf=(1-Ws)*sdf+Ws*nd.gaussian_filter(sdf,2.2)
v,f,_,_=marching_cubes(sdf.astype(np.float32),0.0,spacing=(h,h,h)); v+=lo
# skimage winding is already outward for this sign convention
print('mc',v.shape,f.shape)
np.save('mc_v.npy',v); np.save('mc_f.npy',f)
