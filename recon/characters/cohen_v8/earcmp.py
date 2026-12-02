import sys,numpy as np,cv2,os; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
from pose7 import *
C=np.load(O+'paint_cams.npy',allow_pickle=True).item(); out=[]
V=posed({})
for k,side in ((2,0),(6,1),(7,0),(1,1)):
    R,t=C[k]; ph=cv2.imread('/tmp/claude-0/cohen/orig/o%02d.jpg'%k)
    n=EARM['n']//2; pe=EARM['V'][side*n:(side+1)*n]@R.T+t; ue=pe[:,:2]/pe[:,2:]*FFULL+[1500,2000]
    c=ue.mean(0); h=np.ptp(ue[:,1])*1.3
    b=(int(c[0]-h),int(c[1]-h),int(c[0]+h),int(c[1]+h))
    im=render(V,F,R,t,b,400/(b[2]-b[0]),col=COL,mat=MAT)[0]
    out.append(np.hstack([cv2.resize(ph[b[1]:b[3],b[0]:b[2]],(300,300)),cv2.resize(im,(300,300)),np.full((300,6,3),255,np.uint8)]))
cv2.imwrite(sys.argv[1],np.vstack([np.hstack(out[:2]),np.hstack(out[2:])]))
