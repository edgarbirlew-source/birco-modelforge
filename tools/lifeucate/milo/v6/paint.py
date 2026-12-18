# repaint the skin texture around each eye opening with clean skin tone (old v5 rim paint no longer lines up)
import sys, io; sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); from eyedata import *
from PIL import Image, ImageDraw, ImageFilter
G0,g,W,pr,P,T,wid,nw,Tw,eu,ec,Pw=setup(sys.argv[1]); out=sys.argv[2]; LV=int(__import__('os').environ.get('LV','6')); PC=float(__import__('os').environ.get('PC','50'))
UV=G0.acc(pr['attributes']['TEXCOORD_0']).astype(float)
mat=g['materials'][pr['material']]; ti=mat['pbrMetallicRoughness']['baseColorTexture']['index']; im_i=g['textures'][ti]['source']
users=[ (mi,k) for mi,m in enumerate(g['meshes']) for k,p in enumerate(m['primitives']) if g['materials'][p.get('material',0)].get('pbrMetallicRoughness',{}).get('baseColorTexture',{}).get('index')==ti]
print('texture users',users)
bv=g['bufferViews'][g['images'][im_i]['bufferView']]; img=Image.open(io.BytesIO(bytes(G0.B[bv.get('byteOffset',0):bv.get('byteOffset',0)+bv['byteLength']]))).convert('RGBA')
w,h=img.size; arr=np.asarray(img).copy(); mask=Image.new('L',(w,h),0); dm=ImageDraw.Draw(mask)
bv_=np.unique(eu[ec==1]); MOV=[]
for sd in 'LR':
    S=W[G0.node('eyeSocket.'+sd)]; Si=np.linalg.inv(S); r=np.linalg.norm(tx(Si,Pw),axis=1)
    r0=bv_[r[bv_]<1.2]; lv=rings(Tw,nw,r0,LV+9)
    lvT=lv[Tw]; ok=(lvT>=0).all(1)
    fill=ok&(lvT.max(1)<=LV)
    # smooth the crumpled skin around the opening (levels 1..SM), ring0 and outer ring fixed
    SM=int(__import__('os').environ.get('SM','4')); mv=np.where((lv>=1)&(lv<=SM))[0]
    E=np.vstack([Tw[:,[0,1]],Tw[:,[1,2]],Tw[:,[2,0]]]); E=np.vstack([E,E[:,::-1]]); E=E[E[:,0]!=E[:,1]]
    deg=np.bincount(E[:,0],minlength=nw).astype(float)
    for it in range(15):
        acc=np.zeros((nw,3)); np.add.at(acc,E[:,0],Pw[E[:,1]]); avg=acc/np.maximum(deg,1)[:,None]
        Pw[mv]=0.5*Pw[mv]+0.5*avg[mv]
        Q=tx(Si,Pw[mv]); rq=np.linalg.norm(Q,axis=1); Q=Q/rq[:,None]*np.maximum(rq,1.075)[:,None]; Pw[mv]=tx(S,Q)
    MOV.extend(mv.tolist())
    samp=np.unique(T[(lvT>=LV+3).all(1)&(lvT<=LV+9).all(1)].ravel())
    px=np.clip((UV[samp]*[w,h]).astype(int),0,[w-1,h-1]); cc=arr[px[:,1],px[:,0],:3].astype(float); lum=cc.sum(1); cc=cc[lum>=np.percentile(lum,PC)]; col=np.median(cc,0).astype(np.uint8)
    print(sd,'ring0',len(r0),'faces repainted',int(fill.sum()),'skin',col)
    sub=Image.new('RGBA',(w,h),tuple(col.tolist())+(255,))
    m=Image.new('L',(w,h),0); d=ImageDraw.Draw(m)
    for f in np.where(fill)[0]:
        d.polygon([tuple(xy) for xy in (UV[T[f]]*[w,h])],fill=255)
    m=m.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.5))
    img=Image.composite(sub,img,m); arr=np.asarray(img).copy()
MOV=np.array(MOV)
fn=np.cross(Pw[Tw[:,1]]-Pw[Tw[:,0]],Pw[Tw[:,2]]-Pw[Tw[:,0]]); Nw=np.zeros((nw,3))
for k in range(3): np.add.at(Nw,Tw[:,k],fn)
Nw/=np.maximum(np.linalg.norm(Nw,axis=1,keepdims=True),1e-12)
N0=G0.acc(pr['attributes']['NORMAL']).astype(float); tv=np.isin(wid,MOV); N0[tv]=Nw[wid][tv]
pr['attributes']['POSITION']=G0.add(Pw[wid].astype(np.float32),5126,'VEC3',34962,True)
pr['attributes']['NORMAL']=G0.add(N0.astype(np.float32),5126,'VEC3',34962)
print('smoothed points',len(MOV))
buf=io.BytesIO(); img.convert('RGB').save(buf,'PNG',optimize=True); b=buf.getvalue()
G0.B+=b'\0'*((-len(G0.B))%4); off=len(G0.B); G0.B+=b
g['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(b)}); g['images'][im_i]['bufferView']=len(g['bufferViews'])-1
G0.save(out); print('saved',out)
