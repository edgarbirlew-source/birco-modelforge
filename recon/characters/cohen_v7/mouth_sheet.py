# mouth-aligned check: his video and the avatar cropped on the same mouth box (corners 61/291) at the same frames
import sys,pickle,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
from pose7 import *
WD=O+'clip/'; L=np.load(WD+'lm.npy'); D=pickle.load(open(WD+'out/weights_dump.pkl','rb'))
C=np.load(O+'paint_cams.npy',allow_pickle=True).item(); R,t=C[11]
NOC=len(sys.argv)>2 and sys.argv[2]=='nocorner'
frames=[int(x) for x in sys.argv[3].split(',')] if len(sys.argv)>3 else None
def crop_box(c,half): return (int(c[0]-half),int(c[1]-half*0.62),int(c[0]+half),int(c[1]+half*0.62))
rows=[]
for fi in frames:
    fr=cv2.imread(WD+'frames/%05d.jpg'%(fi+1)); P=L[fi][:,:2]
    c=(P[61]+P[291])/2; half=np.linalg.norm(P[61]-P[291])*0.95; b=crop_box(c,half)
    v=cv2.resize(fr[max(0,b[1]):b[3],max(0,b[0]):b[2]],(400,248))
    w,gz,hd=D[fi]; w=dict(w)
    if NOC:
        for k in list(w):
            if k.startswith('corner'): w.pop(k)
    V=posed(w,gaze=gz,head=hd); pc=V[nS+np.array([61,291])]@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]
    c2=uv.mean(0); h2=np.linalg.norm(uv[0]-uv[1])*0.95; b2=crop_box(c2,h2)
    im=render(V,F,R,t,b2,400/(b2[2]-b2[0]),col=COL,mat=MAT)[0]; im=cv2.resize(im,(400,248))
    rows.append(np.hstack([v,np.full((248,6,3),255,np.uint8),im]))
cv2.imwrite(sys.argv[1],np.vstack(rows))
