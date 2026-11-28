"""Elk v4 assembly: v3 clean-up (flecks, cracks, hooves) plus the face paint that goes with face_edit.py: glossy dark
almond eyes with lid rims, tear-gland slits, nostrils and a dark moist nose pad, lip line, antler burrs, antlers from
dark brown at the base to ivory polished tips, and the white ear-base blobs toned down. usage: make_v4.py out.glb"""
import sys; sys.path.insert(0,'tools'); import numpy as np, scipy.ndimage as nd
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from objuv import read_obj_uv; from geo import vnormals; from write import write_glb; from load import load; from finish_tex import to_image
from hoofshape import frames, deform, hoof_weight
P,UV,F,vid,V,FV=read_obj_uv('pos4k.obj'); UV=np.stack([UV[:,0],1-UV[:,1]],1)
node=load('in/app_model.glb')[4]
frs=frames(V); X=deform(V,frs); N=vnormals(X,FV)
cov=np.load('cov4k.npy'); col=np.load('col4k_fixed.npy').copy(); pos=np.load('pos4k.npy')
mk=np.load('face_marks.npy',allow_pickle=True).item()
# --- v3 clean-up: flecks and crack marks -> surrounding fur
# (filters run on the padded image: v3 median-filtered across UV island borders, which painted black seam specks)
from finish_tex import pad
col=pad(col,cov).astype(np.float32)
lum=col.mean(-1); med=nd.median_filter(lum,7); fleck=cov&((lum>med+35)|(lum<med-28))
fleck=nd.binary_dilation(fleck,iterations=1)&cov
for k in range(3):
    mc=nd.median_filter(col[...,k],9); col[...,k]=np.where(fleck,mc,col[...,k])
lum=col.mean(-1); blur=np.stack([nd.gaussian_filter(col[...,k],6) for k in range(3)],-1); bl=blur.mean(-1)
crack=cov&(lum<bl*0.72)&(bl>25); crack=nd.binary_dilation(crack,iterations=2)&cov
col=np.where(crack[...,None],blur,col)
# muzzle: the closed mouth picked up the dark mouth-interior colours of the bugling photo; dark specks -> fur
mz=cov&(pos[...,0]>0.80)&(pos[...,1]>0.04)&(pos[...,1]<0.34)
hd=cov&(((pos[...,0]>0.45)&(pos[...,1]>0.08))|(pos[...,1]>0.36))
lum=col.mean(-1); dk=(mz&(lum<bl*0.86))|(hd&(lum<bl*0.74)); dk=nd.binary_dilation(dk,iterations=2)&mz
col=np.where(dk[...,None],blur,col); print('muzzle specks',dk.sum())
# head fur: the nearest-sample copy left flat polygon-shaped colour cells on the face; soften them and put back a fine
# fur grain so it reads as hair, not patchwork
fz=cov&(pos[...,0]>0.6)&(pos[...,1]>0.05)&(pos[...,1]<0.36)
sm=np.stack([nd.gaussian_filter(col[...,k],4.0) for k in range(3)],-1)
fg=nd.gaussian_filter(np.random.default_rng(3).standard_normal(cov.shape).astype(np.float32),0.8); fg/=fg.std()
wf=nd.gaussian_filter(fz.astype(np.float32),3)[...,None]
col=col*(1-wf)+sm*(1+0.07*fg[...,None])*wf
hp=np.clip(col.mean(-1)/(bl+1e-3),0.75,1.3)          # fine light/dark variation, reused for painted areas
rgh=np.full(cov.shape,0.85,np.float32)
# --- hooves (as v3)
q=pos[cov]; W=np.zeros(len(q)); ang=np.zeros(len(q)); hh=np.zeros(len(q))
for fr in frs:
    w,u,v,h=hoof_weight(fr,q); upd=w>W; W=np.where(upd,w,W); ang=np.where(upd,np.arctan2(v,u),ang); hh=np.where(upd,h,hh)
rng=np.random.default_rng(5)
stri=1+0.10*np.sin(ang*38+3*np.sin(ang*7))+0.04*rng.standard_normal(len(q))
hoof=np.array([30,26,24],np.float32)*(0.85+0.3*np.clip(hh/0.05,0,1))[:,None]*stri[:,None]
c=col[cov]; c=c*(1-W[:,None])+hoof*W[:,None]; col[cov]=c
rv=rgh[cov]; rgh[cov]=0.85*(1-W)+0.45*W
# --- head work on the head texels only
H=cov&(((pos[...,0]>0.45)&(pos[...,1]>0.08))|(pos[...,1]>0.36))
q=pos[H]; c=col[H]; r=rgh[H]; hv=hp[H]
def paint(w,rgb,rough=None):
    global c,r
    w=np.clip(w,0,1)[:,None]; tgt=np.asarray(rgb,np.float32)*hv[:,None]**0.6
    c=c*(1-w)+tgt*w
    if rough is not None: r=r*(1-w[:,0])+rough*w[:,0]
def seg_d(p,pts):
    best=np.full(len(p),9.0)
    for a,b in zip(pts[:-1],pts[1:]):
        ab=b-a; t=np.clip(((p-a)@ab)/(ab@ab),0,1); best=np.minimum(best,np.linalg.norm(p-a-t[:,None]*ab,axis=1))
    return best
ss=lambda d,a,b: np.clip((b-d)/(b-a),0,1)          # 1 inside a, fading to 0 at b
# antlers: mesh components above the burr that reach high; geodesic distance from the burr; tips = local far ends
Vy=V[:,1]; cand=(Vy>mk['burr1'][1]+0.004)
e=np.concatenate([FV[:,[0,1]],FV[:,[1,2]],FV[:,[2,0]]]); e=e[cand[e[:,0]]&cand[e[:,1]]]
ln=np.linalg.norm(V[e[:,0]]-V[e[:,1]],axis=1); G=coo_matrix((ln,(e[:,0],e[:,1])),shape=(len(V),)*2).tocsr(); G=G.maximum(G.T)
nc,lab=connected_components(G,directed=False)
top=np.bincount(lab,weights=(cand&(Vy>0.6)).astype(float),minlength=nc)>0
ant=cand&top[lab]; print('antler verts',ant.sum())
seed=np.where(ant&(Vy<mk['burr1'][1]+0.012))[0]
dg=dijkstra(G,directed=False,indices=seed,min_only=True); dg[~np.isfinite(dg)]=0
ai=np.where(ant)[0]; tr=cKDTree(V[ai]); nb=tr.query_ball_point(V[ai],0.035)
tip=np.array([dg[i]>=dg[ai[n]].max()-1e-6 and dg[i]>0.12 for i,n in zip(ai,nb)]); tips=ai[tip]; print('tips',len(tips))
dt=dijkstra(G,directed=False,indices=tips,min_only=True); dt[~np.isfinite(dt)]=9
_,vi=cKDTree(V).query(q,workers=4); qa=ant[vi]; qdg=dg[vi]; qdt=dt[vi]
tipf=np.clip(1-qdt/0.10,0,1)**1.4
basef=np.clip(1-qdg/0.10,0,1)
amain=np.array([100,79,58],np.float32); abase=np.array([60,46,34],np.float32); aivory=np.array([226,214,188],np.float32)
ac=amain*(1-basef[:,None])+abase*basef[:,None]; ac=ac*(1-tipf[:,None])+aivory*tipf[:,None]
# antler grain: blotchy 3D noise plus fine streaks, stronger away from the polished tips
rg=np.random.default_rng(11); gn=nd.gaussian_filter(rg.standard_normal((96,96,96)),1.5); gn/=gn.std()
gf=nd.gaussian_filter(rg.standard_normal((256,256,256)).astype(np.float32),1.0); gf/=gf.std()
gi=lambda g,p,lo_,hi_: nd.map_coordinates(g,((p-lo_)/(hi_-lo_)*(g.shape[0]-1)).T,order=1,mode='wrap')
gq=gi(gn,q,np.array([-0.4,0.3,-0.45]),np.array([1.0,0.85,0.45])); gq2=gi(gf,q,np.array([-0.4,0.3,-0.45]),np.array([1.0,0.85,0.45]))
grain=(1+(0.10*gq+0.06*gq2)*(1-0.7*tipf))*np.clip(hv,0.9,1.12); ac=ac*grain[:,None]
c=np.where(qa[:,None],ac,c); r=np.where(qa,0.55-0.2*tipf,r)
# burr rings: dark knobbly coronet
for sd in ('1','-1'):
    b=mk['burr'+sd]; rr=np.hypot(q[:,0]-b[0],q[:,2]-b[2]); w=ss(np.abs(q[:,1]-b[1]),0.006,0.012)*(rr<0.075); paint(w,(58,44,32),0.7)
# face: a touch lighter than the black-brown mane, warmer round the eyes and down the nose
face=ss(-q[:,0],-0.74,-0.70)*ss(q[:,1],0.335,0.35)*(~qa)
c=c*(1+0.14*face[:,None])
for sd in ('1','-1'):
    C=mk['eyec'+sd]; A=mk['eyeax'+sd]; u=((q-C)@A.T)/np.array([0.0195,0.0128,0.011]); rn=np.linalg.norm(u,axis=1)
    near=np.linalg.norm(q-C,axis=1)<0.06
    ring=near&(rn>1.05)&(rn<2.4); c[ring]*=1.0+0.05*np.clip(1-(rn[ring]-1.05)/1.35,0,1)[:,None]   # soft lighter eye ring
    lid=ss(rn,1.12,1.42)*near; paint(lid,(20,15,12),0.55)                                         # dark lid rim
    ball=(rn<1.12)&near&(u[:,2]>-0.3)
    pr=np.hypot(u[:,0]/0.42,u[:,1]/0.22)                                                         # horizontal pupil
    eyec=np.where(pr[:,None]<1,np.array([10,8,7.0]),np.array([44,27,15.0])*(0.75+0.25*np.clip(u[:,1:2],-1,1)))
    c=np.where(ball[:,None],eyec,c); r=np.where(ball,0.08,r)
    g=mk['gland'+sd]; d=seg_d(q,g); paint(ss(d,0.003,0.008),(22,16,13),0.5)                     # tear gland slit
    nn=mk['nostril'+sd]; d=seg_d(q,nn); paint(ss(d,0.0055,0.0085),(10,8,7),0.4); paint(ss(d,0.0085,0.013)*0.6,(30,25,23),0.45)
    lp=mk['lip'+sd]; d=seg_d(q,lp); paint(ss(d,0.0015,0.0045)*np.clip((q[:,0]-0.875)/0.05,0,1),(26,20,16),0.5)
# nose pad (small hairless dark patch between and above the nostrils) and darker lips
A1,A2=mk['nostril1'][0],mk['nostril-1'][0]; ctr=(A1+A2)/2
front=q[:,0]>ctr[0]-0.03
npad=front*ss(np.abs(q[:,2]),0.020,0.032)*ss(np.abs(q[:,1]-(ctr[1]-0.008)),0.012,0.022)*ss(ctr[0]+0.01-q[:,0],0.0,0.018)
paint(npad*0.7,(46,39,36),0.4)
lips=(q[:,0]>0.90)*ss(np.abs(q[:,1]-0.214),0.012,0.024)*(~qa); paint(lips*0.5,(34,26,21),None)
# ears: the white blob at the ear base becomes the pale grey-buff of an elk's inner ear hair, edges stay dark
ear=(q[:,0]>0.46)&(q[:,0]<0.68)&(np.abs(q[:,2])>0.11)&(q[:,1]>0.17)&(q[:,1]<0.48)&(~qa)
lq=c.mean(1); hot=ear&(lq>80); w=np.clip((lq-80)/50,0,1)*hot
c=c*(1-0.9*w[:,None])+np.array([108,95,80.0])*hv[:,None]**0.5*0.9*w[:,None]
col[H]=c; rgh[H]=r
mr=np.stack([np.zeros_like(rgh),rgh*255,np.zeros_like(rgh)],-1); mrt=to_image(mr,cov)
tex=to_image(col,cov)
# fur-detail normal map from the final colour, high-passed on the PADDED image so UV island borders make no false
# ridges (the v3 map had them: they showed as dark specks around the nose and ears); eyes stay smooth
cp=pad(col,cov)/255.0; L=0.3*cp[...,0]+0.59*cp[...,1]+0.11*cp[...,2]
hgt=L-nd.gaussian_filter(L,4); hgt=nd.gaussian_filter(hgt,0.7)*nd.gaussian_filter((pad(rgh[...,None],cov)[...,0]>0.2).astype(np.float32),1)
gy_,gx_=np.gradient(hgt); sn=6.0
nv=np.stack([-gx_*sn,gy_*sn,np.ones_like(hgt)],-1); nv/=np.linalg.norm(nv,axis=-1,keepdims=True)
nt=to_image(((nv*0.5+0.5)*255).astype(np.float32),np.ones_like(cov))
tex.save('v4_tex.png')
size=write_glb(sys.argv[1],[dict(name='elk_body',P=X[vid],F=F,N=N[vid],UV=UV,tex=tex,rough=0.82,mr_tex=mrt,normal_tex=nt,normal_scale=0.6)],
               {'name':'mf_real_size','scale':node['scale'],'translation':node['translation']})
print('wrote',size,'tris',len(F))
