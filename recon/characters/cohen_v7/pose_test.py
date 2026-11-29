import sys,json,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
from pose7 import *
C=np.load(O+'paint_cams.npy',allow_pickle=True).item(); X=np.load(O+'face_final.npz')['X']
P=[('neutral',{}),('blink',{'eyeBlinkLeft':1,'eyeBlinkRight':1}),('smile',{'mouthSmileLeft':1,'mouthSmileRight':1,'eyeSquintLeft':0.4,'eyeSquintRight':0.4}),
   ('"ah"',{'jawOpen':0.7}),('"oo"',{'jawOpen':0.25,'mouthFunnel':0.8,'mouthPucker':0.4}),('"ee"',{'jawOpen':0.15,'mouthStretchLeft':0.6,'mouthStretchRight':0.6,'mouthSmileLeft':0.3,'mouthSmileRight':0.3})]
rows=[]
for k in (11,7):
    R,t=C[k]; pc=X@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]; c=uv[[1,10,152,234,454]].mean(0); s=np.ptp(uv[:,1])*1.05
    box=(int(c[0]-s*0.55),int(c[1]-s*0.6),int(c[0]+s*0.55),int(c[1]+s*0.55)); sc=300/(box[2]-box[0])
    r=[]
    for nm,w in P:
        im,_=render(posed(w),F,R,t,box,sc,col=COL); im=cv2.resize(im,(300,314)); cv2.putText(im,nm,(8,24),cv2.FONT_HERSHEY_SIMPLEX,0.7,(20,20,20),2,cv2.LINE_AA); r.append(im)
    rows.append(np.hstack(r))
cv2.imwrite(O+'pose_test.jpg',np.vstack(rows))
