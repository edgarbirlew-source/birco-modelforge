# Review sheet: reference photo | new head painted | new head clay, same camera and framing, plain light.
import sys,json,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
G=np.load(O+'head_geo_c.npz'); V=np.r_[G['V'],G['eyeV']]; F=np.r_[G['F'],G['eyeF']+len(G['V'])]
col=np.load(O+'head_col.npy'); C=np.load(O+'paint_cams.npy',allow_pickle=True).item()
X=np.load(O+'face_final.npz')['X']
ROWS=[(11,'Front (photo 11, fitted)'),(7,'Three-quarter (photo 7, fitted)'),(6,'Side, right (photo 6, outline used), wider to show the back of the head'),(2,'Side, left (photo 2, outline used)'),(10,'HOLDOUT front-from-below (photo 10, never used)')]
out=[]
for k,lab in ROWS:
    R,t=C[k]; pc=X@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]
    c=uv[[1,10,152,234,454]].mean(0); s=np.ptp(uv[:,1])*1.3
    if k in (2,6):
        sg=np.sign(uv[1,0]-uv[[234,454],0].mean()); c=c-[sg*s*0.38,0]; s=s*1.25
    box=(int(c[0]-s*0.62),int(c[1]-s*0.72),int(c[0]+s*0.62),int(c[1]+s*0.58)); sc=520/(box[2]-box[0])
    a,_=render(V,F,R,t,box,sc,col=col); b,_=render(V,F,R,t,box,sc)
    ph=cv2.imread('/tmp/claude-0/cohen/orig/o%02d.jpg'%k); ph=cv2.copyMakeBorder(ph,2000,2000,2000,2000,cv2.BORDER_CONSTANT,value=(235,235,235))
    p=cv2.resize(ph[box[1]+2000:box[3]+2000,box[0]+2000:box[2]+2000],(a.shape[1],a.shape[0]))
    r=np.hstack([p,a,b]); r=cv2.resize(r,(1560,int(r.shape[0]*1560/r.shape[1])))
    bar=np.full((44,1560,3),255,np.uint8); cv2.putText(bar,lab,(12,31),cv2.FONT_HERSHEY_SIMPLEX,0.9,(30,30,30),2,cv2.LINE_AA)
    out+= [bar,r]
hdr=np.full((60,1560,3),255,np.uint8)
for x,tx in ((12,'Reference photo'),(532,'New head (painted from photos)'),(1052,'New head shape (no paint)')): cv2.putText(hdr,tx,(x,40),cv2.FONT_HERSHEY_SIMPLEX,0.95,(0,0,0),2,cv2.LINE_AA)
cv2.imwrite(O+'review.jpg',np.vstack([hdr]+out),[cv2.IMWRITE_JPEG_QUALITY,90])
