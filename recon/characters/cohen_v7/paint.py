# Paint the new head from the photos (vertex colours): visibility-tested, facing-weighted, colour-matched to photo 11.
# Photo 10 (holdout) and photo 0 (smiling) are not used.
import sys,json,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
G=np.load(O+'head_geo_c.npz'); V=np.r_[G['V'],G['eyeV']]; F=np.r_[G['F'],G['eyeF']+len(G['V'])]
C=np.load(O+'paint_cams.npy',allow_pickle=True).item()
m=trimesh.Trimesh(V,F,process=False); N=m.vertex_normals; sc=scene_of(V,F)
nfaceS=G['nS']; isface=np.zeros(len(V),bool); isface[nfaceS:nfaceS+G['nface']]=True
USE=[11,1,7,9,2,6,3,4,5]
PRI={11:3.0,1:1.0,7:1.0,9:1.5,2:1.0,6:1.0,3:0.7,4:0.7,5:0.7}
cols={};wts={}
for k in USE:
    R,t=C[k]; im=cv2.imread('/tmp/claude-0/cohen/orig/o%02d.jpg'%k).astype(np.float32)/255
    im=cv2.GaussianBlur(im,(0,0),1.2)
    pc=V@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]
    Cw=-R.T@t; d=V-Cw; dist=np.linalg.norm(d,axis=1); dn=d/dist[:,None]
    hit=sc.cast_rays(o3d.core.Tensor(np.c_[np.repeat(Cw[None],len(V),0),dn].astype(np.float32)))['t_hit'].numpy()
    vis=(hit>dist-0.002)&(uv[:,0]>0)&(uv[:,0]<2999)&(uv[:,1]>0)&(uv[:,1]<3999)
    cosv=np.clip(-(N*dn).sum(1),0,1)
    ppm=FFULL/pc[:,2]                         # pixels per metre
    w=vis*cosv**3*np.minimum(ppm/2500,1)*PRI[k]
    w*=np.clip((cosv-0.15)/0.2,0,1)            # avoid grazing edges
    n_=len(uv); side=int(np.ceil(np.sqrt(n_))); pad=side*side-n_
    mx=np.r_[uv[:,0],np.zeros(pad)].astype(np.float32).reshape(side,side); my=np.r_[uv[:,1],np.zeros(pad)].astype(np.float32).reshape(side,side)
    col=cv2.remap(im,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).reshape(-1,3)[:n_]
    cols[k]=col; wts[k]=w
# colour match each photo to photo 11 on skin both see well
ref=11
for k in USE:
    if k==ref: continue
    ov=(wts[k]>0.05)&(wts[ref]>0.05)&isface
    if ov.sum()<200: ov=(wts[k]>0.05)&isface
    if ov.sum()<200: print('photo',k,'no face overlap, gain from all'); ov=wts[k]>0.05
    gain=np.median(cols[ref][ov],0)/np.maximum(np.median(cols[k][ov],0),1e-3) if ((wts[ref]>0.05)&ov).sum()>200 else np.ones(3)
    cols[k]=cols[k]*gain; print('photo',k,'gain',gain.round(3),'overlap',ov.sum())
W=np.stack([wts[k] for k in USE]); Cc=np.stack([cols[k] for k in USE])
# sharpen the blend toward the best view, keep soft transitions
Wn=W**2; col=(Wn[...,None]*Cc).sum(0)/np.maximum(Wn.sum(0),1e-9)[:,None]
miss=Wn.sum(0)<1e-6
# fill unseen vertices by diffusion from neighbours
nb=[set() for _ in range(len(V))]
for f in F:
    for a in f: nb[a].update(f)
nb=[np.array(sorted(q),dtype=int) for q in nb]
mi=np.where(miss)[0]; print('unseen verts',len(mi))
for it in range(200):
    if not len(mi): break
    col[mi]=np.array([col[nb[i]].mean(0) for i in mi])
np.save(O+'head_col.npy',col[:,::-1])   # RGB
