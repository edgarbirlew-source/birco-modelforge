# Outline check of the whole head: photo with model outline (red) and photo outline (green) for side/back photos.
import sys,json,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
G=np.load(O+sys.argv[1] if len(sys.argv)>1 else O+'head_geo.npz'); V=np.r_[G['V'],G['eyeV']]; F=np.r_[G['F'],G['eyeF']+len(G['V'])]
C=np.load(O+'paint_cams.npy',allow_pickle=True).item(); X=np.load(O+'face_final.npz')['X']
row=[]
for k,mf in ((2,'m02b'),(6,'m06'),(3,'m03'),(4,'m04'),(5,'m05'),(7,'m07')):
    R,t=C[k]; pc=X@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]; c=uv.mean(0); s=np.ptp(uv[:,1])
    box=(int(c[0]-1.3*s),int(c[1]-1.3*s),int(c[0]+1.3*s),int(c[1]+1.3*s)); sc=420/(box[2]-box[0])
    _,hit=render(V,F,R,t,box,sc)
    ph=cv2.imread('/tmp/claude-0/cohen/orig/o%02d.jpg'%k); m=cv2.imread('/tmp/claude-0/cohen/orig/%s.png'%mf,0); m=cv2.resize(m,(ph.shape[1],ph.shape[0]),interpolation=cv2.INTER_NEAREST)
    P=2000; ph=cv2.copyMakeBorder(ph,P,P,P,P,cv2.BORDER_CONSTANT); m=cv2.copyMakeBorder(m,P,P,P,P,cv2.BORDER_CONSTANT)
    cr=cv2.resize(ph[box[1]+P:box[3]+P,box[0]+P:box[2]+P],hit.shape[::-1]); mc=cv2.resize(m[box[1]+P:box[3]+P,box[0]+P:box[2]+P],hit.shape[::-1],interpolation=cv2.INTER_NEAREST)
    for msk,colr in ((mc>127,(0,255,0)),(hit,(0,0,255))):
        cs,_=cv2.findContours(msk.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cv2.drawContours(cr,cs,-1,colr,2)
    row.append(cv2.resize(cr,(420,420)))
cv2.imwrite(O+'back_chk.jpg',np.hstack(row))
