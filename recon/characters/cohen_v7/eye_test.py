import sys,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
from pose7 import *
C=np.load(O+'paint_cams.npy',allow_pickle=True).item(); X=np.load(O+'face_final.npz')['X']
rows=[]
for k in (11,7):
    R,t=C[k]; pc=X@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]; c=(uv[33]+uv[263])/2; s=np.linalg.norm(uv[33]-uv[263])*0.9
    box=(int(c[0]-s),int(c[1]-s*0.35),int(c[0]+s),int(c[1]+s*0.35)); sc=500/(box[2]-box[0])
    rows.append(np.hstack([cv2.resize(render(posed({'eyeBlinkLeft':v,'eyeBlinkRight':v}),F,R,t,box,sc,col=COL)[0],(500,175)) for v in (0.2,0.5,1.0)]))
cv2.imwrite(O+'eye_test.jpg',np.vstack(rows))
