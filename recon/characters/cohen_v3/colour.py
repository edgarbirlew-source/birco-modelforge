import sys, json, glob, time; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from common import *
from PIL import Image
import cv2
S=int(sys.argv[1]); PH=[int(a) for a in sys.argv[2].split(',')]
g,v,T=load_mesh(); sc=scene_of(v,g.faces)
Z=np.load('/tmp/claude-0/cohen/work/texels_%d.npz'%S); Pw=Z['Pw'].astype(np.float64); Nw=Z['Nw'].astype(np.float64); oc=Z['oc'].astype(np.float32)
fits={}
for fn in glob.glob('/tmp/claude-0/cohen/work/fit_*.json'): fits.update({int(k):x for k,x in json.load(open(fn)).items()})
heads={}
for fn in ['/tmp/claude-0/cohen/work/headfinal.json']: heads.update({int(k):x for k,x in json.load(open(fn)).items()})
y=Pw[:,1]; hw=np.clip((y-1.16)/(1.24-1.16),0,1)   # head blend weight
n=len(Pw); K=len(PH)
cols=np.zeros((K,n,3),np.float32); wts=np.zeros((K,n),np.float32); bws=np.zeros((K,n),np.float32)
for j,k in enumerate(PH):
    t0=time.time()
    img=np.asarray(Image.open('/tmp/claude-0/cohen/orig/o%02d.jpg'%k)).astype(np.float32); Hh,Ww=img.shape[:2]
    m=np.asarray(Image.open('/tmp/claude-0/cohen/orig/m%02d.png'%k))>127
    dt=cv2.distanceTransform(m.astype(np.uint8),cv2.DIST_L2,5); m=dt>3; mh,mw=m.shape
    for which,sel in (('body',hw<1),('head',hw>0)):
        if which=='body' and k in (9,10): continue
        if which=='head' and k not in heads: continue
        p=heads[k]['p'] if which=='head' else fits[k]['p']
        if which=='body' and k not in fits: continue
        idx=np.nonzero(sel)[0]
        uv,depth,C=project(Pw[idx],p,Ww,Hh)
        d=Pw[idx]-C; dist=np.linalg.norm(d,axis=1); dn=d/dist[:,None]
        cos=-(Nw[idx]*dn).sum(1)
        ok=(cos>0.15)&(uv[:,0]>=0)&(uv[:,0]<Ww-1)&(uv[:,1]>=0)&(uv[:,1]<Hh-1)
        vis=np.zeros(len(idx),bool)
        ii=np.nonzero(ok)[0]
        for s0 in range(0,len(ii),2_000_000):
            jj=ii[s0:s0+2_000_000]
            rays=np.concatenate([np.repeat(np.asarray(C)[None],len(jj),0),dn[jj]],1).astype(np.float32)
            th=sc.cast_rays(o3d.core.Tensor(rays))['t_hit'].numpy()
            vis[jj]=th>dist[jj]-0.006
        mi=m[np.clip((uv[:,1]*mh/Hh).astype(int),0,mh-1),np.clip((uv[:,0]*mw/Ww).astype(int),0,mw-1)]
        good=vis&mi
        # bilinear sample
        x=uv[good,0]; yy=uv[good,1]; x0=np.floor(x).astype(int); y0=np.floor(yy).astype(int); fx=(x-x0)[:,None]; fy=(yy-y0)[:,None]
        c=img[y0,x0]*(1-fx)*(1-fy)+img[y0,x0+1]*fx*(1-fy)+img[y0+1,x0]*(1-fx)*fy+img[y0+1,x0+1]*fx*fy
        res=FFULL/depth[good]   # px per metre
        fe=np.clip((dt[np.clip((uv[good,1]*mh/Hh).astype(int),0,mh-1),np.clip((uv[good,0]*mw/Ww).astype(int),0,mw-1)]-3)/20,0,1)
        w=cos[good]**2*res/1000.0*fe
        bw=(hw[idx[good]] if which=='head' else 1-hw[idx[good]])
        gi=idx[good]
        cols[j,gi]+=c*bw[:,None]; wts[j,gi]+=w*bw; bws[j,gi]+=bw
        # note: cols holds bw-weighted colour; normalise by bw sum later
    nz=bws[j]>0; cols[j,nz]/=bws[j,nz,None]; wts[j,nz]/=bws[j,nz]
    print(k,'done',time.time()-t0,'seen',(wts[j]>0).sum()); sys.stdout.flush()
np.savez('/tmp/claude-0/cohen/work/samples_%d.npz'%S,cols=cols.astype(np.float16),wts=wts,PH=np.array(PH))
