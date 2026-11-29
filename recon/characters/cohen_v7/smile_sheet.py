import sys,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
from pose7 import *
C=np.load(O+'paint_cams.npy',allow_pickle=True).item(); X=np.load(O+'face_final.npz')['X']
L=np.load(O+'clip/lm.npy'); fi=144
sm=1.0
w={'mouthSmileLeft':sm,'mouthSmileRight':sm,'jawOpen':0.06,'lipGap':1.0,'mouthUpperUpLeft':0.8,'mouthUpperUpRight':0.8,
   'mouthStretchLeft':0.25,'mouthStretchRight':0.25,'cheekSquint':1.0,'eyeSquintLeft':0.8,'eyeSquintRight':0.8,
   'eyeBlinkLeft':0.47,'eyeBlinkRight':0.47,'cornerUpA':3.4,'cornerUpB':3.4,'cornerOutA':1.5,'cornerOutB':1.5}
V=posed(w); S=560
P=L[fi][:,:2]; c=P[[1,10,152,234,454]].mean(0); h=np.ptp(P[:,1])*1.15
fr=cv2.imread(O+'clip/frames/%05d.jpg'%(fi+1))
# privacy: face only. Below ear level keep only the face outline (landmark hull, slightly grown); everything else white (no neck, shoulders or body)
_hull=cv2.convexHull(P.astype(np.int32)); _m=np.zeros(fr.shape[:2],np.uint8); cv2.fillConvexPoly(_m,_hull,255); _m=cv2.dilate(_m,np.ones((15,15),np.uint8))
_ye=int(min(P[234,1],P[454,1])); _m[:_ye]=255; fr[_m==0]=255; 
b=(int(c[0]-h*0.5),int(c[1]-h*0.62),int(c[0]+h*0.5),int(c[1]+h*0.5))
yb=int(min(b[3],P[152,1]+0.03*h)); vt=fr[max(0,b[1]):yb,max(0,b[0]):b[2]]; vt=cv2.resize(vt,(S,int(S*vt.shape[0]/vt.shape[1])))
tiles=[vt]
for k in (11,7):
    R,t=C[k]; pc=X@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]; cc=uv[[1,10,152,234,454]].mean(0); s=np.ptp(uv[:,1])*1.15
    bx=(int(cc[0]-s*0.5),int(cc[1]-s*0.62),int(cc[0]+s*0.5),int(cc[1]+s*0.5))
    im=render(V,F,R,t,bx,S/(bx[2]-bx[0]),col=smile_col(sm),mat=MAT)[0]; tiles.append(cv2.resize(im,(S,int(S*1.12))))
H=max(x.shape[0] for x in tiles); tiles=[np.vstack([x,np.full((H-x.shape[0],S,3),255,np.uint8)]) for x in tiles]
bar=np.full((44,S*3,3),255,np.uint8)
for x,tx in ((10,'his video, biggest smile'),(S+10,'avatar full smile, front'),(2*S+10,'avatar full smile, three-quarter')): cv2.putText(bar,tx,(x,30),cv2.FONT_HERSHEY_SIMPLEX,0.8,(20,20,20),2,cv2.LINE_AA)
cv2.imwrite(sys.argv[1],np.vstack([bar,np.hstack(tiles)]),[cv2.IMWRITE_JPEG_QUALITY,90])
