# side overlay: model silhouette (red) drawn over Edgar's side photos 1 and 3, in the wheel frame of b4/prof.py
import sys, numpy as np, trimesh
from PIL import Image, ImageOps, ImageDraw
from scipy import ndimage as nd
sys.path.insert(0,'/home/claude/b4/v4'); from common import gl2my
WB=2.743; R=0.33
CFG={1:((322,311),(1012,321),False),3:((1280-1-967,262),(1280-1-268,270),True)}
K={}
def frame(i):
    (rx,ry),(fx,fy),flip=CFG[i]; ang=np.arctan2(fy-ry,fx-rx); s=np.hypot(fx-rx,fy-ry)/WB
    return fx,fy,ang,s,flip
def to_px(i,q, kc):
    fx,fy,ang,s,flip=frame(i); k,cy,cz=kc
    p=np.c_[cy+(q[:,0]-cy)/k, cz+(q[:,1]-cz)/k]
    u=p[:,0]*s; v=(R-p[:,1])*s
    c,sn=np.cos(ang),np.sin(ang)
    dx=u*c-v*sn; dy=u*sn+v*c
    return np.c_[dx+fx, dy+fy]
# k, cy, cz per photo from prof.py's printout (recomputed here)
def kc(i, thr):
    im=Image.open(f'/home/claude/b4/photo_{i}.jpg').convert('L'); fx,fy,ang,s,flip=frame(i)
    if flip: im=ImageOps.mirror(im)
    a=np.asarray(im).astype(float); m=a<thr; m=nd.binary_opening(m,iterations=1)
    lab,n=nd.label(m); ss=nd.sum(m,lab,range(1,n+1)); m=lab==(np.argmax(ss)+1)
    H,W=m.shape; xs=np.array([x for x in range(W) if m[:,x].any()],float)
    c,sn=np.cos(-ang),np.sin(-ang)
    def f(x,yp):
        dx,dy=x-fx,yp-fy; u=dx*c-dy*sn; v=dx*sn+dy*c; return u/s, R-v/s
    y,_=f(xs,np.full_like(xs,H/2)); cy,cz=f(W/2,H/2); L=y.max()-y.min()
    return 4.76/L, cy, cz, im
def model_mask_poly(path):
    s=trimesh.load(path); tris=[]
    for n in s.graph.nodes_geometry:
        T,g=s.graph.get(n); m=s.geometry[g].copy(); m.apply_transform(T); v=gl2my(m.vertices)
        tris.append(v[m.faces])
    return np.concatenate(tris)
def run(path,out):
    T=model_mask_poly(path); tiles=[]
    for i,thr in ((1,80),(3,110)):
        k,cy,cz,im=kc(i,thr); im=im.convert('RGB'); W,H=im.size
        q=np.c_[T[:,:,1].ravel()-1.37, T[:,:,2].ravel()]
        px=to_px(i,q,(k,cy,cz)).reshape(-1,3,2)
        mk=Image.new('L',(W,H),0); d=ImageDraw.Draw(mk)
        for t in px: d.polygon([tuple(p) for p in t],fill=255)
        m=np.asarray(mk)>0; e=m ^ nd.binary_erosion(m,iterations=2)
        a=np.asarray(im).copy(); a[e]=(255,0,0)
        tiles.append(Image.fromarray(a))
    w=max(t.width for t in tiles); Hs=sum(t.height for t in tiles); O=Image.new('RGB',(w,Hs),'white'); y=0
    for t in tiles: O.paste(t,(0,y)); y+=t.height
    O.save(out,quality=90)
if __name__=='__main__': run(sys.argv[1],sys.argv[2])
