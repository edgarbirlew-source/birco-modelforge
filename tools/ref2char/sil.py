import sys; sys.path.insert(0,'/home/user/workspace/rc')
import importlib, cv2, numpy as np
from r2c import *
import milo_geom; 
def assemble(P):
    V3=[];T3=[];off=0
    for p in P:
        g=p.grid(getattr(p,'nose',None)); R,N1,_=g.shape
        V3.append(g.reshape(-1,3)); T3.append(p.tris()+off); off+=R*N1
    V3=np.concatenate(V3);T3=np.concatenate(T3)
    ar=np.linalg.norm(np.cross(V3[T3[:,1]]-V3[T3[:,0]],V3[T3[:,2]]-V3[T3[:,0]]),axis=1)
    return V3,T3[ar>1e-6]
if __name__=='__main__':
    V=load('/home/user/workspace/rc/milo_v4'); E=Env(V); P=milo_geom.build_parts(E); V3,T3=assemble(P); print('tris',len(T3))
    crops={'head':(95,127),'hands':(34,62),'feet':(-1,16),'torso':(44,92)}
    out={}
    for name,az in (('front',0),('side',90),('back',180)):
        v=V[name]; cam=Cam(name,v,az); Z=zbuffer(cam,V3,T3,v.mask.shape); m=Z>-1e8
        print(name,'iou',round((m&v.mask).sum()/(m|v.mask).sum(),4))
        ov=v.rgb.copy(); ov[~v.mask]=255
        ed=lambda mm: cv2.morphologyEx(mm.astype(np.uint8),cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8))>0
        ov[ed(v.mask)]=(255,0,0); ov[ed(m)]=(0,0,255)
        for k,(y0,y1) in crops.items():
            r0=int(v.sole-y1*cam.sc); r1=int(v.sole-y0*cam.sc); c=ov[max(r0,0):r1]
            xs=np.where(v.mask[max(r0,0):r1].any(axis=0))[0]; out.setdefault(k,[]).append(c[:, max(xs.min()-10,0):xs.max()+10])
    for k,l in out.items():
        h=max(x.shape[0] for x in l); l=[cv2.copyMakeBorder(x,0,h-x.shape[0],0,6,cv2.BORDER_CONSTANT,value=(255,255,255)) for x in l]
        cv2.imwrite(f'/tmp/sil_{k}.png',np.hstack(l))
