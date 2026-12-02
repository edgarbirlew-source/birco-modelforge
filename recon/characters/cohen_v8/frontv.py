import sys,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
from pose7 import *
C=np.load(O+'paint_cams.npy',allow_pickle=True).item(); row=[]; V=posed({})
for k in (11,7,2):
    R,t=C[k]; ph=cv2.imread('/tmp/claude-0/cohen/orig/o%02d.jpg'%k)
    pc=V[nS:nS+478]@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]; c=uv[[1,152]].mean(0)-[0,np.ptp(uv[:,1])*0.25]; s=np.ptp(uv[:,1])*0.85
    b=(int(c[0]-s),int(c[1]-s),int(c[0]+s),int(c[1]+s))
    row.append(np.vstack([cv2.resize(ph[max(b[1],0):b[3],max(b[0],0):b[2]],(300,300)),cv2.resize(render(V,F,R,t,b,420/(b[2]-b[0]),col=COL,mat=MAT)[0],(300,300))]))
cv2.imwrite(sys.argv[1],np.hstack(row))
