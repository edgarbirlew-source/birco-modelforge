# Project solved face points into the profile photos (2, 6) with their head cameras; draw on photo + mask outline.
import sys,json,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from common import *
d=np.load('/tmp/claude-0/cohen/v7/face_ba.npz'); X=d['X']
heads={int(k):x for k,x in json.load(open('/tmp/claude-0/cohen/work/headfinal.json')).items()}
g,v,T=load_mesh('/tmp/claude-0/cohen/v4/skin.glb')
out=[]
for k in (2,6,0):
    im=cv2.imread('/tmp/claude-0/cohen/orig/o%02d.jpg'%k); m=cv2.imread('/tmp/claude-0/cohen/orig/m%02d.png'%k,0)
    p=heads[k]['p']; uv,_,_=project(X,p,3000,4000)
    hv=v[(v[:,1]>1.25)]; uv2,_,_=project(hv[::7],p,3000,4000)
    if m is not None:
        m=cv2.resize(m,(im.shape[1],im.shape[0])); cs,_=cv2.findContours((m>127).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cv2.drawContours(im,cs,-1,(0,255,0),3)
    for q in uv2: cv2.circle(im,tuple(int(a) for a in q),2,(255,0,0),-1)
    for q in uv: cv2.circle(im,tuple(int(a) for a in q),5,(0,0,255),-1)
    c=uv.mean(0).astype(int); x0,y0=max(c[0]-500,0),max(c[1]-600,0)
    out.append(cv2.resize(im[y0:y0+1100,x0:x0+1000],(500,550)))
cv2.imwrite('/tmp/claude-0/cohen/v8/prof_chk.jpg',np.hstack(out))
