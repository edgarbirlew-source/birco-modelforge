import sys; sys.path.insert(0,'tools'); import numpy as np, scipy.ndimage as nd
from objuv import read_obj_uv; from geo import vnormals; from write import write_glb; from load import load; from finish_tex import to_image
from hoofshape import frames, deform, hoof_weight
P,UV,F,vid,V,FV=read_obj_uv('pos4k.obj'); UV=np.stack([UV[:,0],1-UV[:,1]],1)
node=load('in/app_model.glb')[4]
frs=frames(V); X=deform(V,frs); N=vnormals(X,FV)
cov=np.load('cov4k.npy'); col=np.load('col4k_fixed.npy').copy(); pos=np.load('pos4k.npy')
# despeckle: isolated light flecks (antlers, face, legs) -> local median
lum=col.mean(-1); med=nd.median_filter(lum,7); fleck=cov&((lum>med+35)|(lum<med-28))
fleck=nd.binary_dilation(fleck,iterations=1)&cov
for k in range(3):
    mc=nd.median_filter(col[...,k],9); col[...,k]=np.where(fleck,mc,col[...,k])
# larger dark crack marks (legs, flanks): darker than the surrounding fur -> surrounding fur colour
lum=col.mean(-1); cw=nd.gaussian_filter(cov.astype(np.float32),6)+1e-6
blur=np.stack([nd.gaussian_filter(col[...,k]*cov,6)/cw for k in range(3)],-1); bl=blur.mean(-1)
crack=cov&(lum<bl*0.72)&(bl>25); crack=nd.binary_dilation(crack,iterations=2)&cov
col=np.where(crack[...,None],blur,col)
print('fleck texels',fleck.sum(),'crack texels',crack.sum())
# leg-end flecks too: earlier white sock fix kept; now hoof colour
q=pos[cov]; W=np.zeros(len(q)); ang=np.zeros(len(q)); hh=np.zeros(len(q))
for fr in frs:
    w,u,v,h=hoof_weight(fr,q); upd=w>W; W=np.where(upd,w,W); ang=np.where(upd,np.arctan2(v,u),ang); hh=np.where(upd,h,hh)
rng=np.random.default_rng(5)
stri=1+0.10*np.sin(ang*38+3*np.sin(ang*7))+0.04*rng.standard_normal(len(q))   # vertical growth lines
base=np.array([30,26,24],np.float32)*(0.85+0.3*np.clip(hh/0.05,0,1))[:,None]   # darker toward the sole
hoof=base*stri[:,None]
c=col[cov]; c=c*(1-W[:,None])+hoof*W[:,None]; col[cov]=c
rgh=np.full(cov.shape,0.85,np.float32); rv=rgh[cov]; rv=0.85*(1-W)+0.45*W; rgh[cov]=rv
mr=np.stack([np.zeros_like(rgh),rgh*255,np.zeros_like(rgh)],-1); mrt=to_image(mr,cov)
tex=to_image(col,cov); nrm=np.load('nrm4k.npy'); nt=to_image(nrm,np.ones_like(cov))
size=write_glb(sys.argv[1],[dict(name='elk_body',P=X[vid],F=F,N=N[vid],UV=UV,tex=tex,rough=0.82,mr_tex=mrt,normal_tex=nt,normal_scale=0.6)],
               {'name':'mf_real_size','scale':node['scale'],'translation':node['translation']})
print('wrote',size,'tris',len(F),'max move',np.linalg.norm(X-V,axis=1).max())
