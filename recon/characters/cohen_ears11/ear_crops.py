import sys,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import FFULL,O
G=np.load(O+'head_geo_c.npz'); V=G['V']; nS=int(G['nS']); C=np.load(O+'paint_cams.npy',allow_pickle=True).item()
for k,s in ((6,234),(2,454),(7,234),(1,454),(11,234),(11,454),(3,234),(10,234),(10,454),(9,234),(9,454),(4,454),(5,454),(0,234),(0,454)):
    R,t=C[k]; p=V[nS+s]-G['fwd']*0.014-G['ya']*0.008; pc=p@R.T+t; u=pc[:2]/pc[2]*FFULL+[1500,2000]; h=0.040*FFULL/pc[2]
    b=np.array([u[0]-h,u[1]-h,u[0]+h,u[1]+h]).astype(int); np.save('fbox_%02d_%d.npy'%(k,s),b)
    ph=cv2.imread('/tmp/claude-0/cohen/orig/o%02d.jpg'%k); ph=cv2.copyMakeBorder(ph,2000,2000,2000,2000,cv2.BORDER_CONSTANT,value=(235,235,235))
    im=cv2.resize(ph[b[1]+2000:b[3]+2000,b[0]+2000:b[2]+2000],(800,800))
    for i in range(21):
        c=(0,255,255) if i%2==0 else (0,150,150); x=i*40
        cv2.line(im,(x,0),(x,800),c,1); cv2.line(im,(0,x),(800,x),c,1)
        if i%2==0: cv2.putText(im,str(i//2),(x+2,12),0,0.4,(0,255,255),1); cv2.putText(im,str(i//2),(2,x+12),0,0.4,(0,255,255),1)
    cv2.imwrite('f_%02d_%d.jpg'%(k,s),im)
