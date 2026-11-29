# Clean head mask for photo 2 (the old mask merged the face with the dark stair rail): GrabCut around the head.
import sys,json,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from common import *
X=np.load('/tmp/claude-0/cohen/v7/face_ba.npz')['X']
heads={int(k):x for k,x in json.load(open('/tmp/claude-0/cohen/work/headfinal.json')).items()}
k=2; im=cv2.imread('/tmp/claude-0/cohen/orig/o%02d.jpg'%k); old=cv2.imread('/tmp/claude-0/cohen/orig/m%02d.png'%k,0)
old=cv2.resize(old,(im.shape[1],im.shape[0]),interpolation=cv2.INTER_NEAREST)>127
uv,_,_=project(X,heads[k]['p'],3000,4000); c=uv[1].astype(int)
x0,y0,x1,y1=max(c[0]-500,0),max(c[1]-900,0),min(c[0]+1100,3000),min(c[1]+700,4000); print(c,x0,y0,x1,y1)
sub=im[y0:y1,x0:x1].copy(); o=old[y0:y1,x0:x1]
gm=np.full(o.shape,cv2.GC_PR_BGD,np.uint8); gm[o]=cv2.GC_PR_FGD
gm[cv2.erode(o.astype(np.uint8),np.ones((61,61)))>0]=cv2.GC_FGD
gm[~cv2.dilate(o.astype(np.uint8),np.ones((41,41))).astype(bool)]=cv2.GC_BGD
# the rail region left of the face (darker than skin) is likely background
hsv=cv2.cvtColor(sub,cv2.COLOR_BGR2HSV); dark=hsv[...,2]<90
gm[o&dark]=cv2.GC_PR_BGD
bg=np.zeros((1,65));fg=np.zeros((1,65))
cv2.grabCut(sub,gm,None,bg,fg,6,cv2.GC_INIT_WITH_MASK)
nm=((gm==cv2.GC_FGD)|(gm==cv2.GC_PR_FGD)).astype(np.uint8)
n,l,st,_=cv2.connectedComponentsWithStats(nm); nm=(l==1+np.argmax(st[1:,4])).astype(np.uint8)
full=old.copy().astype(np.uint8); full[y0:y1,x0:x1]=nm
cv2.imwrite('/tmp/claude-0/cohen/orig/m02b.png',full*255)
vis=sub.copy(); cs,_=cv2.findContours(nm,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cv2.drawContours(vis,cs,-1,(0,255,0),3)
cv2.imwrite('/tmp/claude-0/cohen/v8/m02b.jpg',cv2.resize(vis,(800,800)))
