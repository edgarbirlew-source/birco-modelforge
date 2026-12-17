import sys,io;sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)));from load import *
from PIL import Image; import cv2
import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components
src,dst=sys.argv[1:3]; RAG=float(sys.argv[3]) if len(sys.argv)>3 else 0.70
g,B,P,J,Wt,I,acc=load(src); C=np.load(__import__('os').path.join(__import__('os').environ.get('MILO_WORK','/tmp/milo'),'vcol.npy')); T=I.reshape(-1,3)
pr=g['meshes'][0]['primitives'][0]; UV=acc(pr['attributes']['TEXCOORD_0'])
r,gg,b=C.T; mx=C.max(1); dark=(mx<170)&(r-gg>10); n=len(P); m=dark&(P[:,1]>0.5)
x,y,z=P.T
e=T[m[T].all(1)]; rows=np.r_[e[:,0],e[:,1],e[:,2]]; cols=np.r_[e[:,1],e[:,2],e[:,0]]
k,lab=connected_components(sp.csr_matrix((np.ones(len(rows)),(rows,cols)),shape=(n,n)),directed=False)
kill=np.isin(lab,[1221,1244,28301])&m
bright=(r>215)&(gg>150); fm=bright&(np.abs(x)<0.13)&(y>0.56)&(y<0.70)&(z>0.12)
X=lambda x,y: np.c_[np.ones(len(x)),x,y,x*x,x*y,y*y]
coef,*_=np.linalg.lstsq(X(x[fm],y[fm]),z[fm],rcond=None); f=X(x,y)@coef
rag=dark&(y<RAG)&(x>-0.16)&(x<0.0)&(z>f+0.002)&(y>0.648)
drop=kill[T].any(1)
MODE=__import__('os').environ.get('MILO_LOCK','shrink'); SHR=float(__import__('os').environ.get('MILO_SHRINK','0.3'))
lockP0=P[kill].copy()
if MODE=='shrink':
    # pull the clump up into a short stub at its root (its join with the hair mass); no hole, no torn edge
    from scipy.spatial import cKDTree as _K0
    kw_=np.zeros(len(P),bool); kw_[kill]=True
    key0=np.round(P*2e4).astype(np.int64); _,w0=np.unique(key0,axis=0,return_inverse=True); w0=w0.ravel()
    lockw=np.zeros(w0.max()+1,bool); lockw[w0[kill]]=True
    othw=np.zeros_like(lockw); othw[w0[T[~kill[T].all(1)].ravel()]]=True
    root=lockw&othw; Pw_=np.zeros((w0.max()+1,3)); Pw_[w0]=P
    mv=lockw&~root
    if __import__('os').environ.get('MILO_TIP','taper')=='taper':
        # shorten the lock along its own centre line and taper it to a point, like the other hair tips
        L=float(__import__('os').environ.get('MILO_TIPLEN','0.35')); NB=16
        idx=np.where(lockw)[0]; d=_K0(Pw_[root]).query(Pw_[idx])[0]; t=d/d.max()
        bins=np.minimum((t*NB).astype(int),NB-1); cen_=np.array([Pw_[idx][bins==k].mean(0) if (bins==k).any() else np.nan*np.ones(3) for k in range(NB)])
        ok=~np.isnan(cen_[:,0]); tk=(np.arange(NB)+0.5)/NB
        curve=lambda tt: np.stack([np.interp(tt,tk[ok],cen_[ok,c]) for c in range(3)],1)
        newp=curve(t*L)+(Pw_[idx]-curve(t))*np.clip(1-t,0,1)[:,None]**0.8
        m_=mv[idx]; Pw_[idx[m_]]=newp[m_]
    else:
        d,ix=_K0(Pw_[root]).query(Pw_[mv]); Pb=Pw_[root][ix]; Pw_[mv]=Pb+(Pw_[mv]-Pb)*SHR
    P=P.copy(); sel=mv[w0]; P[sel]=Pw_[w0[sel]]; x,y,z=P.T
    drop=np.zeros(len(T),bool); print('lock shrink verts',int(mv.sum()),'root verts',int(root.sum()))
print('drop tris',drop.sum(),'rag verts',rag.sum())
# tidy the cut: erode ragged hair triangles (2+ open edges) and tiny hair islands near the cut
key=np.round(P*2e4).astype(np.int64); _,wid=np.unique(key,axis=0,return_inverse=True); wid=wid.ravel()
WT=wid[T]; cen=P[T].mean(1)
box=(cen[:,0]>-0.17)&(cen[:,0]<0.06)&(cen[:,1]>0.655)&(cen[:,1]<0.80)&(cen[:,2]>0.10)&dark[T].all(1)
def edge_counts(alive):
    E=np.r_[np.sort(WT[alive][:,[0,1]],1),np.sort(WT[alive][:,[1,2]],1),np.sort(WT[alive][:,[2,0]],1)]
    k=E[:,0]*10**7+E[:,1]; u,inv,c=np.unique(k,return_inverse=True,return_counts=True); cc=c[inv]
    na=alive.sum(); return (cc[:na]==1).astype(int)+(cc[na:2*na]==1)+(cc[2*na:]==1)
for it in range(int(__import__('os').environ.get('MILO_ERODE','3'))):
    alive=~drop; oe=np.zeros(len(T),int); oe[alive]=edge_counts(alive)
    kill2=alive&box&(oe>=2)
    if not kill2.any(): break
    drop|=kill2
alive=~drop; sub=np.where(alive&box)[0]
if len(sub):
    E=np.r_[WT[sub][:,[0,1]],WT[sub][:,[1,2]],WT[sub][:,[2,0]]]; tt=np.r_[sub,sub,sub]
    import scipy.sparse as sp2; from scipy.sparse.csgraph import connected_components as cc2
    nv=wid.max()+1; A=sp2.csr_matrix((np.ones(len(E)),(E[:,0],E[:,1])),shape=(nv,nv))
    _,vl=cc2(A,directed=False); tl=vl[WT[sub][:,0]]; ul,uc=np.unique(tl,return_counts=True); small=set(ul[uc<40])
    drop[sub[[l in small for l in tl]]]=True
print('drop tris after tidy',drop.sum())
# trim the torn hair edge where the clump joined the hair mass (open loop of 20+ edges near the cut)
from scipy.spatial import cKDTree as _KD
FLAP=int(__import__('os').environ.get('MILO_FLAP','0'))
cutw=np.unique(WT[kill[T].any(1)])
Pw0=np.zeros((wid.max()+1,3)); Pw0[wid]=P
def open_loops(alive):
    A=WT[alive]; E=np.r_[np.sort(A[:,[0,1]],1),np.sort(A[:,[1,2]],1),np.sort(A[:,[2,0]],1)]
    k=E[:,0]*10**7+E[:,1]; u,inv,c=np.unique(k,return_inverse=True,return_counts=True); return E[c[inv]==1]
if FLAP and len(cutw):
    Eb=open_loops(~drop); mid=Pw0[Eb].mean(1); Eb=Eb[_KD(Pw0[cutw]).query(mid)[0]<0.03]
    nv=wid.max()+1; _,bl=connected_components(sp.csr_matrix((np.ones(len(Eb)),(Eb[:,0],Eb[:,1])),shape=(nv,nv)),directed=False)
    ll=bl[Eb[:,0]]; seeds=np.zeros(nv,bool)
    for l in np.unique(ll):
        if (ll==l).sum()>=20: seeds[np.unique(Eb[ll==l])]=True
    lp=Pw0[seeds]; region=seeds.copy(); darkt=(~drop)&dark[T].all(1)
    for it in range(FLAP):
        t=darkt&region[WT].any(1); region[WT[t].ravel()]=True
    t=darkt&region[WT].any(1)
    if seeds.any(): t&=_KD(lp).query(cen)[0]<0.025
    drop|=t; print('flap trim tris',int(t.sum()),'seed verts',int(seeds.sum()))
NT=T.copy(); NT[drop]=NT[drop][:,[0,0,0]]
# smooth the forehead skin (welded, so UV seams move together) to remove the crease where the lock was fused
sm=(~dark)&(((np.abs(x)<0.13)&(y>0.62))|((x>-0.06)&(x<0.03)&(y>0.60)))&(y<0.73)&(z>0.15)
alive_t=T[~drop]; Ew=np.r_[WT[~drop][:,[0,1]],WT[~drop][:,[1,2]],WT[~drop][:,[2,0]]]
nv=wid.max()+1; Aw=sp.csr_matrix((np.ones(2*len(Ew)),(np.r_[Ew[:,0],Ew[:,1]],np.r_[Ew[:,1],Ew[:,0]])),shape=(nv,nv)); Aw.data[:]=1
deg=np.asarray(Aw.sum(1)).ravel(); Pw=np.zeros((nv,3)); np.add.at(Pw,wid,P); Pw/=np.bincount(wid,minlength=nv)[:,None]
smw=np.zeros(nv,bool); smw[wid[sm]]=True
for it in range(int(__import__('os').environ.get('MILO_SMOOTH','8'))):
    avg=(Aw@Pw)/np.maximum(deg,1)[:,None]; Pw[smw]=Pw[smw]*0.5+avg[smw]*0.5
Pnew=P.copy(); Pnew[sm]=Pw[wid[sm]]
print('forehead verts smoothed',sm.sum(),'max move mm',round(float(np.abs(Pnew-P).max())*1000,2))
P=Pnew
# texture inpaint on forehead skin
bc=g['materials'][pr['material']]['pbrMetallicRoughness']['baseColorTexture']['index']; im=g['images'][g['textures'][bc]['source']]
v=g['bufferViews'][im['bufferView']]; img=np.asarray(Image.open(io.BytesIO(B[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])).convert('RGB')).copy()
Hh,Ww=img.shape[:2]
fore=(((~dark)&(np.abs(x)<0.14)&(y>0.60))|((np.abs(x)<0.035)&(y>0.616)))&(y<0.73)&(z>0.12)
ft=T[(~drop)&fore[T].all(1)]
mask=np.zeros((Hh,Ww),np.uint8)
for t in ft:
    cv2.fillPoly(mask,[np.round(UV[t]*[Ww,Hh]*4).astype(np.int32)],255,shift=2)
lum=img.mean(2).astype(np.float32); med=cv2.medianBlur(img,21).mean(2)
skinv=np.median(lum[mask>0]); lines=(((med-lum)>9)|(lum<0.8*skinv))&(mask>0)
# brown smear beside the inner brow ends (where the clump touched): mid-dark texels, brighter than the brows
bt=(~drop)&((x>-0.06)&(x<0.03)&(y>0.60)&(y<0.665)&(z>0.15))[T].any(1)
bm=np.zeros((Hh,Ww),np.uint8)
for t in T[bt]: cv2.fillPoly(bm,[np.round(UV[t]*[Ww,Hh]*4).astype(np.int32)],255,shift=2)
sm_=((lum>float(__import__('os').environ.get('MILO_BROWLUM','70')))&(lum<0.86*skinv)&(bm>0)).astype(np.uint8)*255
lines=cv2.dilate(lines.astype(np.uint8)*255,np.ones((3,3),np.uint8)); lines[mask==0]=0; lines|=sm_
print('smear texels',int((sm_>0).sum()))
print('inpaint texels',int((lines>0).sum()))
img=cv2.inpaint(img,lines,5,cv2.INPAINT_TELEA)
# the smear texels border more smear, so inpainting copies it: fill them from good skin nearby instead
lum2=img.mean(2); SK=float(__import__('os').environ.get('MILO_SKINCUT','0.55'))
good=((bm>0)|(mask>0))&(lum2>=SK*skinv); sm2=(bm>0)&(lum2>=SK*skinv)   # every non-brow texel beside the brow ends takes the local skin average
gf=good.astype(np.float32); num=cv2.GaussianBlur(img.astype(np.float32)*gf[...,None],(0,0),14); den=cv2.GaussianBlur(gf,(0,0),14)
fill=np.where(den[...,None]>0.02,num/np.maximum(den,1e-6)[...,None],np.median(img[good],0) if good.any() else 0)
fw=cv2.GaussianBlur(sm2.astype(np.float32),(0,0),3)[...,None]*sm2[...,None]; img=np.clip(img*(1-fw)+fill*fw,0,255).astype(np.uint8); print('smear filled from skin',int(sm2.sum()))
cutv=np.unique(T[drop]); near=np.zeros(len(P),bool); cutp=np.r_[P[cutv],lockP0]
from scipy.spatial import cKDTree
if len(cutp): near=cKDTree(cutp).query(P,distance_upper_bound=0.015)[0]<0.015
ht=T[(~drop)&dark[T].all(1)&near[T].any(1)]
hm=np.zeros((Hh,Ww),np.uint8)
for t in ht: cv2.fillPoly(hm,[np.round(UV[t]*[Ww,Hh]*4).astype(np.int32)],255,shift=2)
hl=img.mean(2); hmed=np.median(hl[hm>0]) if (hm>0).any() else 0
dk=((hl<0.6*hmed)&(hm>0)).astype(np.uint8)*255
print('dark hair texels near cut',int((dk>0).sum()))
img=cv2.inpaint(img,cv2.dilate(dk,np.ones((3,3),np.uint8)),7,cv2.INPAINT_TELEA)
buf=io.BytesIO(); Image.fromarray(img).save(buf,'PNG'); newimg={im['bufferView']:buf.getvalue()}
# the clump's ridge is baked into the normal map: flatten it over forehead skin (feathered)
mat=g['materials'][pr['material']]
if 'normalTexture' in mat:
    nim=g['images'][g['textures'][mat['normalTexture']['index']]['source']]; nv_=g['bufferViews'][nim['bufferView']]
    nmap=np.asarray(Image.open(io.BytesIO(B[nv_.get('byteOffset',0):nv_.get('byteOffset',0)+nv_['byteLength']])).convert('RGB')).astype(np.float32)
    fs=(~dark)&(np.abs(x)<0.14)&(y>0.60)&(y<0.75)&(z>0.12)
    nm=np.zeros(nmap.shape[:2],np.uint8)
    for t in T[(~drop)&fs[T].all(1)]: cv2.fillPoly(nm,[np.round(UV[t]*[nmap.shape[1],nmap.shape[0]]*4).astype(np.int32)],255,shift=2)
    nm=cv2.dilate(nm,np.ones((5,5),np.uint8))
    if nm.shape==bm.shape: nm|=((bm>0)&(img.mean(2)>float(__import__('os').environ.get('MILO_BROWLUM','70')))).astype(np.uint8)*255
    wgt=cv2.GaussianBlur(nm.astype(np.float32)/255,(0,0),1.5)[...,None]*float(__import__('os').environ.get('MILO_NFLAT','1.0'))
    nmap=nmap*(1-wgt)+np.array([128,128,255],np.float32)*wgt
    nb=io.BytesIO(); Image.fromarray(np.clip(nmap+0.5,0,255).astype(np.uint8)).save(nb,'PNG'); newimg[nim['bufferView']]=nb.getvalue(); nim['mimeType']='image/png'
    print('normal map flattened texels',int((nm>0).sum()))
views=g['bufferViews']; parts=[]; off=0
for kk,vv in enumerate(views):
    data=newimg[kk] if kk in newimg else B[vv.get('byteOffset',0):vv.get('byteOffset',0)+vv['byteLength']]
    pad=(-off)%4; parts.append(b'\0'*pad); off+=pad; vv['byteOffset']=off; vv['byteLength']=len(data); parts.append(data); off+=len(data)
binb=bytearray(b''.join(parts)); binb+=b'\0'*((-len(binb))%4)
a=g['accessors'][pr['indices']]; o=views[a['bufferView']]['byteOffset']+a.get('byteOffset',0)
dtp={5125:np.uint32,5123:np.uint16}[a['componentType']]; raw=NT.ravel().astype(dtp).tobytes(); binb[o:o+len(raw)]=raw
a2=g['accessors'][pr['attributes']['POSITION']]; o2=views[a2['bufferView']]['byteOffset']+a2.get('byteOffset',0); raw2=P.astype(np.float32).tobytes(); binb[o2:o2+len(raw2)]=raw2
a2['min']=P.min(0).tolist(); a2['max']=P.max(0).tolist()
im['mimeType']='image/png'; g['buffers'][0]['byteLength']=len(binb)
j=json.dumps(g,separators=(',',':')).encode(); j+=b' '*((-len(j))%4)
open(dst,'wb').write(struct.pack('<III',0x46546C67,2,28+len(j)+len(binb))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(binb),0x004E4942)+bytes(binb))
