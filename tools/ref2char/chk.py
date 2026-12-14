import sys, json; sys.path.insert(0,'/home/user/workspace/rc')
import numpy as np, cv2
from r2c import *
M=json.load(open(sys.argv[1]+'_mesh.json')); atlas=cv2.imread(sys.argv[1]+'_atlas.png')
V3=[];UV=[];T3=[];off=0
for p in M['parts']:
    P=np.array(p['P']); R,N1,_=P.shape; V3.append(P.reshape(-1,3)); UV.append(np.array(p['uv']).reshape(-1,2))
    for i in range(R-1):
        for k in range(N1-1):
            a,b,c,d=i*N1+k,i*N1+k+1,(i+1)*N1+k+1,(i+1)*N1+k; T3+= [(off+a,off+b,off+c),(off+a,off+c,off+d)]
    off+=R*N1
V3=np.concatenate(V3);UV=np.concatenate(UV);T3=np.array(T3)
ar=np.linalg.norm(np.cross(V3[T3[:,1]]-V3[T3[:,0]],V3[T3[:,2]]-V3[T3[:,0]]),axis=1);T3=T3[ar>1e-6]
V=load('/home/user/workspace/rc/milo_v4')
tq=V['threequarter']; tq.cx+=M['tq']['dx']
names=[('front',V['front'],0),('tq',tq,M['tq']['az']),('side',V['side'],90),('back',V['back'],180)]
rows=[]
for n,v,az in names:
    cam=Cam(n,v,az); img,m=render_textured(cam,V3,UV,T3,atlas,v.mask.shape)
    ref=v.rgb.copy(); ref[~v.mask]=255
    crop=(slice(int(v.top-5),int(v.sole+5)),slice(0,None))
    rows.append(np.vstack([ref[crop],img[crop]]))
h=max(r.shape[1] for r in rows)
hh=max(r.shape[0] for r in rows)
out=np.hstack([cv2.copyMakeBorder(r,0,hh-r.shape[0],0,6,cv2.BORDER_CONSTANT,value=(255,255,255)) for r in rows])
cv2.imwrite(sys.argv[2],out); print(out.shape)
