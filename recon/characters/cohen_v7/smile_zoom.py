import sys,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
from pose7 import *
exec(open('/tmp/claude-0/smile_w.py').read())   # defines w
C=np.load(O+'paint_cams.npy',allow_pickle=True).item(); L=np.load(O+'clip/lm.npy'); fi=144
V=posed(w); R,t=C[11]
P=L[fi][:,:2]; c=(P[61]+P[291])/2; hh=np.linalg.norm(P[61]-P[291])*0.9
fr=cv2.imread(O+'clip/frames/%05d.jpg'%(fi+1)); b=(int(c[0]-hh),int(c[1]-hh*0.6),int(c[0]+hh),int(c[1]+hh*0.6))
v=cv2.resize(fr[b[1]:b[3],b[0]:b[2]],(500,300))
pc=V[nS+np.array([61,291])]@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]; c2=uv.mean(0); h2=np.linalg.norm(uv[0]-uv[1])*0.9
b2=(int(c2[0]-h2),int(c2[1]-h2*0.6),int(c2[0]+h2),int(c2[1]+h2*0.6))
im=cv2.resize(render(V,F,R,t,b2,500/(b2[2]-b2[0]),col=smile_col(1.0),mat=MAT)[0],(500,300))
R7,t7=C[7]; pc=V[nS+np.array([61,291])]@R7.T+t7; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]; c3=uv.mean(0); h3=np.linalg.norm(uv[0]-uv[1])*1.1
b3=(int(c3[0]-h3),int(c3[1]-h3*0.6),int(c3[0]+h3),int(c3[1]+h3*0.6))
im3=cv2.resize(render(V,F,R7,t7,b3,500/(b3[2]-b3[0]),col=smile_col(1.0),mat=MAT)[0],(500,300))
cv2.imwrite(sys.argv[1],np.hstack([v,np.full((300,6,3),255,np.uint8),im,np.full((300,6,3),255,np.uint8),im3]))
