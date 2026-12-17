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
print('drop tris',drop.sum(),'rag verts',rag.sum())
NT=T.copy(); NT[drop]=NT[drop][:,[0,0,0]]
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
lines=cv2.dilate(lines.astype(np.uint8)*255,np.ones((3,3),np.uint8))
lines[mask==0]=0
print('inpaint texels',int((lines>0).sum()))
img=cv2.inpaint(img,lines,5,cv2.INPAINT_TELEA)
buf=io.BytesIO(); Image.fromarray(img).save(buf,'PNG'); newimg=buf.getvalue()
views=g['bufferViews']; parts=[]; off=0
for kk,vv in enumerate(views):
    data=newimg if kk==im['bufferView'] else B[vv.get('byteOffset',0):vv.get('byteOffset',0)+vv['byteLength']]
    pad=(-off)%4; parts.append(b'\0'*pad); off+=pad; vv['byteOffset']=off; vv['byteLength']=len(data); parts.append(data); off+=len(data)
binb=bytearray(b''.join(parts)); binb+=b'\0'*((-len(binb))%4)
a=g['accessors'][pr['indices']]; o=views[a['bufferView']]['byteOffset']+a.get('byteOffset',0)
dtp={5125:np.uint32,5123:np.uint16}[a['componentType']]; raw=NT.ravel().astype(dtp).tobytes(); binb[o:o+len(raw)]=raw
im['mimeType']='image/png'; g['buffers'][0]['byteLength']=len(binb)
j=json.dumps(g,separators=(',',':')).encode(); j+=b' '*((-len(j))%4)
open(dst,'wb').write(struct.pack('<III',0x46546C67,2,28+len(j)+len(binb))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(binb),0x004E4942)+bytes(binb))
