import sys,os,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
from pose7 import *
from scipy.spatial.transform import Rotation as Rr
C=np.load(O+'paint_cams.npy',allow_pickle=True).item(); R,t=C[11]
V=posed({}); piv=(Vm[nS+234]+Vm[nS+454])/2; tiles=[]
grey=np.full_like(COL,0.55)
for ang,col,mat in ((90,grey,None),(90,COL,MAT),(-90,grey,None),(130,grey,None)):
    Rm=Rr.from_rotvec(np.radians(ang)*G['ya']).as_matrix(); Vr=(V-piv)@Rm.T+piv
    E=np.where(EAR_W[:nA]>0.2)[0]; pc=Vr[E]@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]
    c=np.median(uv,0); s=np.ptp(uv[:,1])*0.9
    box=(int(c[0]-s),int(c[1]-s),int(c[0]+s),int(c[1]+s)); tiles.append(cv2.resize(render(Vr,F,R,t,box,500/(box[2]-box[0]),col=col,mat=mat)[0],(450,450)))
cv2.imwrite(sys.argv[1],np.hstack(tiles))
