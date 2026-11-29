# face-level check: front photo 11 vs render from the same camera, both cropped on the same landmark box (eyes to chin)
import sys,json,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
from pose7 import *
import glob
r=json.load(open('/tmp/claude-0/cohen/v7/lm_all.json')); C=np.load(O+'paint_cams.npy',allow_pickle=True).item()
out=[]
for k in sys.argv[2].split(','):
    P=np.asarray(r[k]['P'])[:,:2]
    ph=cv2.imread('/tmp/claude-0/cohen/orig/o%02d.jpg'%int(k)); bp=box(P) if False else None
    def box(P): c=(P[33]+P[263]+P[152]*2)/4; h=np.linalg.norm(P[33]-P[263])*0.85; return (int(c[0]-h),int(c[1]-h),int(c[0]+h),int(c[1]+h))
    R,t=C[int(k)]
    V=posed({'mouthStretchLeft':0.15,'mouthStretchRight':0.15,'cornerUpA':1.4,'cornerUpB':1.4})
    pc=V[nS:nS+478]@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]
    b=box(uv); im=render(V,F,R,t,b,420/(b[2]-b[0]),col=COL,mat=MAT)[0]
    bp=box(P); out.append(np.hstack([cv2.resize(ph[bp[1]:bp[3],bp[0]:bp[2]],(420,420)),cv2.resize(im,(420,420)),np.full((420,8,3),255,np.uint8)]))
cv2.imwrite(sys.argv[1],np.hstack(out))
