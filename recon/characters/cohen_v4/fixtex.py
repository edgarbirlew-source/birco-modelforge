# class clean-up on the v4 texture: sleeves are grey fleece, shorts black, shins skin
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
D='/tmp/claude-0/cohen/v4/'
img=np.asarray(Image.open(D+'tex_v4.png').convert('RGB')).astype(np.float32).copy()
Z=np.load('/tmp/claude-0/cohen/work/texels_4096.npz'); rr,cc,P,fi=Z['rr'],Z['cc'],Z['Pw'],Z['fi']
pid=np.load(D+'skin_partid.npy')[fi]
col=img[rr,cc]; lum=col@np.array([0.3,0.59,0.11]); y=P[:,1]
def fix(region,bad,name,k=24):
    good=region&~bad; gi=np.nonzero(good)[0]; bi=np.nonzero(region&bad)[0]
    if len(bi)==0: return
    t=cKDTree(P[gi[::2]]); _,ii=t.query(P[bi],k=k,workers=-1)
    src=col[gi[::2]][ii]; l=src@np.array([0.3,0.59,0.11]); o=np.argsort(l,1)[:,k//2]
    col[bi]=src[np.arange(len(bi)),o]; print(name,'fixed',len(bi),'of',region.sum())
sleeve=(pid==1)|(pid==2)
sat=col.max(1)-col.min(1)
ms=np.median(lum[sleeve]); fix(sleeve,(lum<0.75*ms)|(lum>1.3*ms)|(sat>22),'sleeve')
hood=(pid==0)&(y>0.68)&(y<1.12)
mh=np.median(lum[hood]); fix(hood,(lum<0.5*mh)|((sat>30)&(np.abs(P[:,0])>0.11)),'hoodie')
body=pid==0
shorts=body&(y>0.47)&(y<0.66)
fix(shorts,lum>58,'shorts')
shin=body&(y>0.17)&(y<0.45)
skin_m=np.median(lum[shin&(lum>70)]); fix(shin,lum<0.6*skin_m,'shins')
def calm(region,keep,name,k=300):
    ri=np.nonzero(region)[0]; sub=ri[::25]; t=cKDTree(P[sub]); _,ii=t.query(P[ri],k=k,workers=-1)
    sm=np.zeros((len(ri),3),np.float32)
    for a in range(0,len(ri),200000): sm[a:a+200000]=col[sub][ii[a:a+200000]].mean(1)
    col[ri]=keep*col[ri]+(1-keep)*sm; print(name,'calmed',len(ri))
calm(sleeve,0.4,'sleeve')
calm(shorts,0.5,'shorts')
img[rr,cc]=col
Image.fromarray(np.clip(img,0,255).astype(np.uint8)).save(D+'tex_v4b.png')
