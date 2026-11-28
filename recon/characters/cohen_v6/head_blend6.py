# v5: two-band, colour-matched blend of the photos on the head and neck (no hard two-tone edges)
import numpy as np, sys
from PIL import Image
from scipy.spatial import cKDTree
D='/tmp/claude-0/cohen/v4/'
Z=np.load('/tmp/claude-0/cohen/work/texels_4096.npz'); rr,cc,P,N,fi=Z['rr'],Z['cc'],Z['Pw'],Z['Nw'],Z['fi']
pid=np.load(D+'skin_partid.npy')[fi]
y=P[:,1]
H=np.nonzero((pid==0)&(y>1.12))[0]; print('head texels',len(H))
A=np.load('/tmp/claude-0/cohen/work/samples_4096.npz'); PH=list(A['PH'])
cols=A['cols'][:,H].astype(np.float32); wts=A['wts'][:,H]; del A
Ph=P[H]; K=len(PH); n=len(H)
img=np.asarray(Image.open(D+'tex_v4b.png').convert('RGB')).astype(np.float32).copy()
cur=img[rr[H],cc[H]]
valid=wts>0
Nh0=N[H]
lc=cols@np.array([0.3,0.59,0.11],np.float32)
shadow=(Nh0[:,1]<-0.05)[None]&(lc<70)&(Ph[:,1]>1.17)[None]&(Ph[:,1]<1.302)[None]&(np.hypot(Ph[:,0],Ph[:,2]+0.03)<0.13)[None]
print('shadow samples dropped',shadow.sum()); valid&=~shadow
# v6: the smiling front photo (0) blurs the lips and nose when mixed with the neutral ones: leave it out of the head
import os
for ph in [int(x) for x in os.environ.get('DROP','0').split(',') if x]: valid[PH.index(ph)]=False
wts=wts*valid
# smooth weights (as merge.py)
sub=np.arange(0,n,8); tr=cKDTree(Ph[sub]); ws=np.zeros_like(wts)
dd,ii=tr.query(Ph,k=16,distance_upper_bound=0.02,workers=-1); ok=np.isfinite(dd); ii[~ok]=0
for j in range(K): ws[j]=(wts[j][sub][ii]*ok).sum(1)/np.maximum(ok.sum(1),1)
ws*=valid
# per-photo low band (3D local mean, ~1.5 cm) and gain to the front photo on overlap
L=np.zeros_like(cols)
for j in range(K):
    vi=np.nonzero(valid[j])[0]
    if len(vi)<500: continue
    s=vi[::4]; t=cKDTree(Ph[s])
    for a in range(0,n,400000):
        d,i=t.query(Ph[a:a+400000],k=40,distance_upper_bound=0.015,workers=-1); o=np.isfinite(d); i[~o]=0
        L[j,a:a+400000]=(cols[j][s][i]*o[...,None]).sum(1)/np.maximum(o.sum(1),1)[:,None]
ref=PH.index(int(sys.argv[1]) if len(sys.argv)>1 else 11)
gain=np.ones((K,3),np.float32)
for it in range(2):
    wl=ws*valid; Lb=(L*gain[:,None,:]*wl[...,None]).sum(0)/np.maximum(wl.sum(0),1e-9)[:,None]
    for j in range(K):
        sel=valid[j]&(ws[j]>0.3)&(wl.sum(0)>0)
        if sel.sum()<2000: continue
        gain[j]=np.median(Lb[sel],0)/np.maximum(np.median(L[j,sel],0),1)
    gain/=gain[ref]
print('head gains',dict(zip(PH,np.round(gain.mean(1),3))))
# local residual correction: each photo's low band pulled to the blended low band where they overlap (smooth field)
def smooth(w,r,k):
    out=np.zeros_like(w); sb=np.arange(0,n,16); t=cKDTree(Ph[sb])
    for a in range(0,n,300000):
        d,i=t.query(Ph[a:a+300000],k=k,distance_upper_bound=r,workers=-1); o=np.isfinite(d); i[~o]=0
        wt=np.clip(1-d/r,0,1)*o
        for j in range(K): out[j,a:a+300000]=(w[j][sb][i]*wt).sum(1)/np.maximum(wt.sum(1),1e-9)
    return out
wn=ws/np.maximum(ws.max(0,keepdims=True),1e-9)
wl=smooth(wn,0.04,64)**2*valid
Lb=(L*gain[:,None,:]*wl[...,None]).sum(0)/np.maximum(wl.sum(0),1e-9)[:,None]
Hh=cols*gain[:,None,:]-L*gain[:,None,:]
BO=dict((int(a),float(b)) for a,b in (x.split(':') for x in os.environ.get('BOOST','11:6').split(',') if x))
wsb=ws.copy()
for ph,f in BO.items():
    j=PH.index(ph); med=np.median(ws[j][valid[j]]); ramp=np.clip((ws[j]-0.5*med)/(0.5*med),0,1)   # boost only where the photo sees the surface well (no grazing edges)
    wsb[j]*=1+(f-1)*ramp
wh=(smooth(wsb,0.008,24)*valid)**6
Hb=(Hh*wh[...,None]).sum(0)/np.maximum(wh.sum(0),1e-12)[:,None]
new=Lb+Hb
cov=np.clip((ws.max(0)-0.05)/0.25,0,1)
rad0=np.hypot(Ph[:,0],Ph[:,2]+0.03); hoodz=(rad0>0.085)&((Ph[:,1]<1.20)|((Ph[:,1]<1.245)&(Ph[:,2]<-0.04)))
good=np.nonzero((cov>0.8)&~hoodz)[0]; need=np.nonzero((cov<0.99)&~hoodz&(Ph[:,1]>1.14))[0]
t=cKDTree(Ph[good[::3]]); fill=cur.copy()
for a in range(0,len(need),300000):
    q=need[a:a+300000]; d,i=t.query(Ph[q],k=32,distance_upper_bound=0.05,workers=-1); o=np.isfinite(d); i[~o]=0
    w=o/(d+0.004); fill[q]=np.where(o.any(1)[:,None],(new[good[::3]][i]*w[...,None]).sum(1)/np.maximum(w.sum(1),1e-9)[:,None],cur[q])
print('inpainted',len(need))
out=fill*(1-cov[:,None])+new*cov[:,None]
# fade in from the body below y 1.12-1.17
f=np.clip((Ph[:,1]-1.12)/0.05,0,1)[:,None]; out=cur*(1-f)+out*f
lum=lambda a:a@np.array([0.3,0.59,0.11])
# under-jaw / neck: lift dark shadow while keeping detail (ratio, not flat colour)
skin=np.median(out[(Ph[:,1]>1.30)&(Ph[:,1]<1.40)&(np.abs(Ph[:,0])<0.04)&(Ph[:,2]>0.03)],0); print('skin',skin)
rad=np.hypot(Ph[:,0],Ph[:,2]+0.03)
Nh=N[H]
neck=((Ph[:,1]>1.15)&(Ph[:,1]<1.31)&(rad<0.075))|((Ph[:,1]>1.19)&(Ph[:,1]<1.33)&(Nh[:,1]<-0.15)&(rad<0.13)&~hoodz)
m=np.clip((-Nh[:,1]-0.0)/0.35,0,1)*((Ph[:,1]>1.17)&(rad<0.13)&~hoodz)*np.clip((1.312-Ph[:,1])/0.03,0,1)*np.clip((Ph[:,1]-1.17)/0.02,0,1)   # v6: soft top edge below the mouth   # v6: stop below the mouth (1.34 washed out the lips)
m=np.maximum(m,((Ph[:,1]>1.15)&(Ph[:,1]<1.31)&(rad<0.075))*1.0)
# soften the mask spatially (no hard borders)
sb=np.arange(0,n,10); t=cKDTree(Ph[sb]); ms=np.zeros(n,np.float32)
for a0 in range(0,n,400000):
    d,i=t.query(Ph[a0:a0+400000],k=32,distance_upper_bound=0.015,workers=-1); o=np.isfinite(d); i[~o]=0
    ms[a0:a0+400000]=(m[sb][i]*o).sum(1)/np.maximum(o.sum(1),1)
l=lum(out); tgt=0.80*lum(skin)
dark=np.clip(2.5*(tgt-l)/tgt,0,1)            # only darker-than-skin texels change
w=(ms*dark)[:,None]
detail=np.clip(l/np.maximum(l.mean(),1),0.7,1.3)[:,None]**0.25
out=out*(1-w)+(skin*0.85*detail)*w
low=w[:,0]>0.05
print('neck lifted',low.sum())
# hood fabric near the neck: skin-coloured spots back to fleece grey
hood=(Ph[:,1]>1.10)&hoodz
sat=out.max(1)-out.min(1); warm=out[:,0]-out[:,2]
bad=hood&((warm>18)|(sat>28))
g=np.nonzero(hood&~bad)[0]; t=cKDTree(Ph[g[::3]]); _,i=t.query(Ph[bad],k=24,workers=-1)
src=out[g[::3]][i]; o=np.argsort(lum(src),1)[:,12]; out[bad]=src[np.arange(bad.sum()),o]
print('hood spots fixed',bad.sum())
img[rr[H],cc[H]]=np.clip(out,0,255)
import cv2
S=img.shape[0]; m=np.zeros((S,S),np.float32); m[rr,cc]=1; img*=m[...,None]
for it in range(24):
    k=np.ones((3,3),np.float32); num=cv2.filter2D(img*m[...,None],-1,k); den=cv2.filter2D(m,-1,k)
    grow=(m==0)&(den>0); img[grow]=num[grow]/den[grow,None]; m[grow]=1
img[m==0]=img[m>0].mean(0)
Image.fromarray(np.clip(img,0,255).astype(np.uint8)).save(D+'tex_v6.png')
