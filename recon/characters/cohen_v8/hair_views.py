import sys,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
from pose7 import *
from scipy.spatial.transform import Rotation as Rr
C=np.load(O+'paint_cams.npy',allow_pickle=True).item(); R,t=C[11]
V=posed({'mouthStretchLeft':0.15,'mouthStretchRight':0.15,'cornerUpA':1.4,'cornerUpB':1.4})
piv=(Vm[nS+234]+Vm[nS+454])/2; tiles=[]
for ang,lab in ((0,'front'),(35,'three-quarter'),(90,'side'),(180,'back'),(-35,'other 3/4')):
    Rm=Rr.from_rotvec(np.radians(ang)*G['ya']).as_matrix(); Vr=(V-piv)@Rm.T+piv
    pc=Vm[nS:nS+478]@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]; c=uv[[10,152]].mean(0); s=np.ptp(uv[:,1])*1.0
    box=(int(c[0]-s),int(c[1]-s*1.15),int(c[0]+s),int(c[1]+s*0.85))
    im=render(Vr,F,R,t,box,420/(box[2]-box[0]),col=COL,mat=MAT)[0]; im=cv2.resize(im,(420,420))
    cv2.putText(im,lab,(10,25),cv2.FONT_HERSHEY_SIMPLEX,0.7,(20,20,20),2,cv2.LINE_AA); tiles.append(im)
cv2.imwrite(sys.argv[1],np.hstack(tiles))
