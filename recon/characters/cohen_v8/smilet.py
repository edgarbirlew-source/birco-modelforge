import sys,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
from pose7 import *
C=np.load(O+'paint_cams.npy',allow_pickle=True).item(); row=[]
for s in (0.5,1.0):
    w={'mouthSmileLeft':s,'mouthSmileRight':s,'cheekSquint':s,'eyeSquintLeft':0.5*s,'eyeSquintRight':0.5*s,'mouthStretchLeft':0.15,'mouthStretchRight':0.15}
    V=posed(w)
    for k in (11,7):
        R,t=C[k]; pc=V[nS:nS+478]@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]; c=uv[[1,152]].mean(0); s_=np.ptp(uv[:,1])*0.62
        b=(int(c[0]-s_),int(c[1]-s_),int(c[0]+s_),int(c[1]+s_)); row.append(cv2.resize(render(V,F,R,t,b,420/(b[2]-b[0]),col=COL,mat=MAT)[0],(300,300)))
ph=cv2.imread('/tmp/claude-0/ref2/0242e37f-image.jpg'); ph=cv2.resize(ph,(270,300)); ph=np.pad(ph,((0,0),(0,30),(0,0)),constant_values=255)
cv2.imwrite(sys.argv[1],np.hstack([ph]+row))
