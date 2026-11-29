import sys,json,numpy as np,cv2,trimesh; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
G=np.load(O+'head_geo.npz'); V=np.r_[G['V'],G['eyeV']]; F=np.r_[G['F'],G['eyeF']+len(G['V'])]
X=np.load(O+'face_final.npz')['X']; LM=json.load(open('/tmp/claude-0/cohen/v7/lm_all.json'))
row=[]
for k in [11,1,7,6,2,10]:
    if k in (2,6): R,t=head_cam(k)
    else:
        R,t,e=pnp(X,k,LM); print('photo',k,'pnp reproj median %.1f px'%np.median(e))
    pc=(X@R.T+t); uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]
    c=uv[[1,10,152,234,454]].mean(0); s=np.ptp(uv[:,1])*1.25
    box=(int(c[0]-s*0.6),int(c[1]-s*0.75),int(c[0]+s*0.6),int(c[1]+s*0.55)); sc=420/(box[2]-box[0])
    im,_=render(V,F,R,t,box,sc)
    ph=cv2.imread('/tmp/claude-0/cohen/orig/o%02d.jpg'%k); ph=cv2.copyMakeBorder(ph,2000,2000,2000,2000,cv2.BORDER_CONSTANT)
    crop=cv2.resize(ph[box[1]+2000:box[3]+2000,box[0]+2000:box[2]+2000],(im.shape[1],im.shape[0]))
    row.append(cv2.resize(np.vstack([crop,im]),(420,910)))
cv2.imwrite(O+'clay_chk.jpg',np.hstack(row))
