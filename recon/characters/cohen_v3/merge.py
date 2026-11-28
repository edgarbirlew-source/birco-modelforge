import sys; sys.path.insert(0,'/tmp/claude-0/cohen/src')
import numpy as np, cv2
from PIL import Image
S=int(sys.argv[1]); out=sys.argv[2]
Z=np.load('/tmp/claude-0/cohen/work/texels_%d.npz'%S); rr,cc,oc=Z['rr'],Z['cc'],Z['oc'].astype(np.float32); y=Z['Pw'][:,1]
A=np.load('/tmp/claude-0/cohen/work/samples_%d.npz'%S); cols=A['cols']; wts=A['wts']; PH=list(A['PH'])
K=len(PH)
# clean the old texture's flecks: 3D median of neighbours
from scipy.spatial import cKDTree
P0=Z['Pw']; sub0=np.arange(0,len(P0),6); t0=cKDTree(P0[sub0])
lum0=oc[sub0]@np.array([0.3,0.59,0.11]); ocs=oc[sub0].copy()
for a0 in range(0,len(P0),1000000):
    _,i0=t0.query(P0[a0:a0+1000000],k=24,workers=-1)
    o=np.argsort(lum0[i0],1)[:,12]; oc[a0:a0+1000000]=ocs[i0[np.arange(len(i0)),o]]
del ocs
print('old cleaned')
valid=wts>0
gain=np.ones((K,3),np.float32)
def wavg(w):
    c=np.zeros((cols.shape[1],3),np.float32); s=w.sum(0)
    for a0 in range(0,cols.shape[1],1000000):
        sl=slice(a0,a0+1000000)
        c[sl]=(cols[:,sl].astype(np.float32)*gain[:,None,:]*w[:,sl,None]).sum(0)/np.maximum(s[sl],1e-12)[:,None]
    return c,s
def blend(excl=None):
    w=(wts**4)*valid
    return wavg(w)
for it in range(3):
    c,s=blend()
    for j in range(K):
        sel=valid[j]&(s>0)&(wts[j]>0.6)
        if sel.sum()<1000: continue
        r=np.median(c[sel],0)/np.maximum(np.median(cols[j,sel].astype(np.float32),0),1)
        gain[j]=r
    gain/=gain[PH.index(11)]   # front photo is the reference exposure
print('gains',dict(zip(PH,np.round(gain.mean(1),3))))
P=Z['Pw']
from scipy.spatial import cKDTree
sub=np.arange(0,len(P),20); tr=cKDTree(P[sub])
ws=np.zeros_like(wts)
for a0 in range(0,len(P),1000000):
    dd,ii=tr.query(P[a0:a0+1000000],k=16,distance_upper_bound=0.025,workers=-1); ok=np.isfinite(dd); ii[~ok]=0
    for j in range(K):
        ws[j,a0:a0+1000000]=(wts[j][sub][ii]*ok).sum(1)/np.maximum(ok.sum(1),1)
ws*=valid
hd=(y>1.2)[None]
w=np.where(hd,ws**5,ws**2); c,s_=wavg(w)
excl=np.zeros_like(valid)
wmax=ws.max(0)
alpha=np.clip((wmax-0.05)/0.25,0,1)
# old texture exposure match
sel=alpha>0.9
og=np.median(c[sel],0)/np.maximum(np.median(oc[sel],0),1); print('old gain',og)
from scipy.spatial import cKDTree
P=Z['Pw']
good=np.nonzero(alpha>0.6)[0]; sub=good[::4]
tree=cKDTree(P[sub]); need=np.nonzero(alpha<1)[0]
fill=np.zeros((len(need),3),np.float32); has=np.zeros(len(need),bool); csub=c[sub]
for a0 in range(0,len(need),500000):
    dd,ii=tree.query(P[need[a0:a0+500000]],k=12,distance_upper_bound=0.05,workers=-1)
    okk=np.isfinite(dd); ii[~okk]=0; wk=okk/(dd+0.005)
    fill[a0:a0+500000]=(csub[ii]*wk[...,None]).sum(1)/np.maximum(wk.sum(1),1e-9)[:,None]; has[a0:a0+500000]=okk.any(1)
fc=oc*og; fc[need[has]]=fill[has]
# hands: keep the old (skin) colours where photos land on shorts/hoodie
x=P[:,0]; hand=(np.abs(x)>0.20)&(y>0.55)&(y<0.80)
print('hand texels',hand.sum())
col=c*alpha[:,None]+fc*(1-alpha[:,None])
col[hand]=oc[hand]*og
lum=lambda a:a@np.array([0.3,0.59,0.11])
ref=oc*og; ln=lum(col); lo=lum(ref)
body=y<1.17
bad=body&((np.abs(ln-lo)>55)|((lo<35)&(ln>45)))
print('body texels swapped to old (class mismatch)',bad.sum()/body.sum())
col[bad]=ref[bad]
# neck under the jaw: lift black smudges to skin
neck=(y>1.15)&(y<1.27)
skin=np.median(col[(y>1.3)&(y<1.4)&(lum(col)>90)],0); print('skin',skin)
Nn=Z['Nw']
dark=(((y>1.15)&(y<1.27)&(np.abs(P[:,0])<0.09))|((y>1.15)&(y<1.31)&(Nn[:,1]<-0.15)&(P[:,2]>-0.03)))&(ln<0.6*lum(skin))
col[dark]=skin*0.75
print('neck lifted',dark.sum())
# final fleck pass on the body: a texel far from its 3D neighbourhood median takes the median
del cols, wts, ws, w, valid
import gc; gc.collect()
sb=np.arange(0,len(P),3); tb=cKDTree(P[sb]); colsb=col[sb].copy(); lb=lum(colsb); nfix=0
bi=np.nonzero(y<1.2)[0]
for s0 in range(0,len(bi),500000):
    q=bi[s0:s0+500000]
    _,ib=tb.query(P[q],k=20,workers=-1)
    ob=np.argsort(lb[ib],1)[:,10]; medc=colsb[ib[np.arange(len(q)),ob]]
    fl=np.abs(lum(col[q])-lum(medc))>35
    col[q[fl]]=medc[fl]; nfix+=fl.sum()
print('flecks fixed',nfix)
print('photo coverage',(alpha>0.5).mean(), 'head coverage',(alpha[y>1.22]>0.5).mean())
img=np.zeros((S,S,3),np.float32); m=np.zeros((S,S),np.float32)
img[rr,cc]=np.clip(col,0,255); m[rr,cc]=1
# pad islands outward (stops dark seams/speckles in mipmaps)
for i in range(24):
    k=np.ones((3,3),np.float32)
    num=cv2.filter2D(img*m[...,None],-1,k); den=cv2.filter2D(m,-1,k)
    grow=(m==0)&(den>0)
    img[grow]=num[grow]/den[grow,None]; m[grow]=1
rest=m==0; img[rest]=img[m>0].mean(0)
Image.fromarray(img.astype(np.uint8)).save(out)
np.save('/tmp/claude-0/cohen/work/alpha.npy',alpha)
