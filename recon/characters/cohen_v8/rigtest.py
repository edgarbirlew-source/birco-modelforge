# rig test sheet: key poses at front and 3/4 (crop to the face)
import sys,numpy as np,cv2,os; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
from pose7 import *
C=np.load(O+'paint_cams.npy',allow_pickle=True).item()
S=0.15
P=[('silent rest',{},(0,0,0)),('turn left',{},(25,0,0)),('turn right',{},(-25,0,0)),('blink',{'eyeBlinkLeft':1,'eyeBlinkRight':1},(0,0,0)),
   ('smile',{'mouthSmileLeft':0.8,'mouthSmileRight':0.8,'cheekSquint':0.8,'eyeSquintLeft':0.4,'eyeSquintRight':0.4},(0,0,0)),
   ('M/B/P closed',{'jawOpen':0.12,'lipSeal':1.0},(0,0,0)),('F/V',{'jawOpen':0.12,'lipFV':1.0},(0,0,0)),
   ('OO round',{'jawOpen':0.2,'mouthPucker':0.7,'mouthFunnel':0.5},(0,0,0)),('EE wide',{'jawOpen':0.12,'mouthStretchLeft':0.6,'mouthStretchRight':0.6,'mouthSmileLeft':0.3,'mouthSmileRight':0.3},(0,0,0)),
   ('AA open',{'jawOpen':0.55,'mouthLowerDownLeft':0.4,'mouthLowerDownRight':0.4},(0,0,0))]
tiles=[]
for nm,w,hd in P:
    w=dict(w); w.setdefault('mouthStretchLeft',S); w.setdefault('mouthStretchRight',S)
    V=posed(w,head=hd); row=[]
    for k in (11,7):
        R,t=C[k]; pc=V[nS:nS+478]@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]; c=uv[[1,152]].mean(0); s=np.ptp(uv[:,1])*0.62
        b=(int(c[0]-s),int(c[1]-s),int(c[0]+s),int(c[1]+s)); im=render(V,F,R,t,b,420/(b[2]-b[0]),col=COL,mat=MAT)[0]
        row.append(cv2.resize(im,(300,300)))
    t_=np.vstack(row); cv2.putText(t_,nm,(8,22),cv2.FONT_HERSHEY_SIMPLEX,0.6,(20,20,20),2,cv2.LINE_AA); tiles.append(t_)
cv2.imwrite(sys.argv[1],np.vstack([np.hstack(tiles[:5]),np.hstack(tiles[5:])]))
