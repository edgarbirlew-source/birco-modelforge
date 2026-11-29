import sys,os,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
from pose7 import *
C=np.load(O+'paint_cams.npy',allow_pickle=True).item(); rows=[]
for w in ({'mouthStretchLeft':0.15,'mouthStretchRight':0.15,'cornerUpA':1.4,'cornerUpB':1.4},{'jawOpen':0.3,'lipGap':1,'cornerUpA':1.4,'cornerUpB':1.4}):
    tl=[]
    for k,sc_ in ((11,1.25),(7,1.4),(2,1.6)):
        R,t=C[k]; V=posed(w); pc=V[nS+np.array([61,291,13])]@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]; c=uv[2]; s=max(np.linalg.norm(uv[0]-uv[1]),200)*sc_*0.6
        box=(int(c[0]-s),int(c[1]-s*0.75),int(c[0]+s),int(c[1]+s*0.75)); tl.append(cv2.resize(render(V,F,R,t,box,320/(box[2]-box[0]),col=COL,mat=MAT)[0],(320,240)))
    rows.append(np.hstack(tl))
cv2.imwrite(sys.argv[1],np.vstack(rows))
