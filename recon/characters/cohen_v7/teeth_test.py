import sys,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
from pose7 import *
C=np.load(O+'paint_cams.npy',allow_pickle=True).item(); X=np.load(O+'face_final.npz')['X']
P=[('ah',{'jawOpen':0.6}),('smile+talk',{'mouthSmileLeft':0.8,'mouthSmileRight':0.8,'jawOpen':0.25,'mouthUpperUpLeft':0.4,'mouthUpperUpRight':0.4}),('ee',{'jawOpen':0.15,'mouthStretchLeft':0.6,'mouthStretchRight':0.6,'mouthSmileLeft':0.3,'mouthSmileRight':0.3,'mouthUpperUpLeft':0.5,'mouthUpperUpRight':0.5})]
rows=[]
for k in (11,7):
    R,t=C[k]; pc=X@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]; c=(uv[13]+uv[14])/2; s=np.linalg.norm(uv[61]-uv[291])*1.1
    box=(int(c[0]-s),int(c[1]-s*0.55),int(c[0]+s),int(c[1]+s*0.6)); sc=420/(box[2]-box[0])
    rows.append(np.hstack([cv2.resize(render(posed(w),F,R,t,box,sc,col=COL)[0],(420,240)) for nm,w in P]))
cv2.imwrite(O+'teeth_test.jpg',np.vstack(rows))
