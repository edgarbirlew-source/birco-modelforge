# Quick neck/jaw check: front, 3/4 and side views of the neutral head.
import sys,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
from pose7 import *
C=np.load(O+'paint_cams.npy',allow_pickle=True).item(); X=np.load(O+'face_final.npz')['X']
V=posed({}); tiles=[]
for k in (11,7,6):
    R,t=C[k]; pc=Vm[:nA]@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]
    c=np.median(uv,0); s=(uv.max(0)-uv.min(0)).max()*0.62
    box=(int(c[0]-s*0.8),int(c[1]-s),int(c[0]+s*0.8),int(c[1]+s)); sc=360/(box[2]-box[0])
    tiles.append(render(V,F,R,t,box,sc,col=COL)[0])
h=min(t.shape[0] for t in tiles); cv2.imwrite(O+'neck_test.jpg',np.hstack([t[:h] for t in tiles]))
