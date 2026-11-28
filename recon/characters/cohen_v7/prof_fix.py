# Compare face midline (solved points) with the side-photo silhouette front edge, row by row.
import sys,json,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from common import *
d=np.load('/tmp/claude-0/cohen/v7/face_ba.npz'); X=d['X']
heads={int(k):x for k,x in json.load(open('/tmp/claude-0/cohen/work/headfinal.json')).items()}
MID=[10,151,9,8,168,6,197,195,5,4,1,19,94,2,164,0,11,12,13,14,15,16,17,18,200,199,175,152]
names={10:'forehead',168:'brow-mid',6:'nose bridge',4:'nose',1:'nose tip',2:'under nose',0:'upper lip',13:'lip mid',17:'lower lip',200:'chin dip',152:'chin'}
res={}
crops=[]
for k in (2,6):
    im=cv2.imread('/tmp/claude-0/cohen/orig/o%02d.jpg'%k); m=cv2.imread('/tmp/claude-0/cohen/orig/m%02d.png'%k,0)
    m=cv2.resize(m,(im.shape[1],im.shape[0]),interpolation=cv2.INTER_NEAREST)>127
    p=heads[k]['p']; uv,zc,C=project(X,p,3000,4000)
    # which way is "front" in this image: direction from ear (234/454 mean) to nose tip
    s=np.sign(uv[1,0]-uv[[234,454],0].mean())
    off=[]
    for i in MID:
        r=int(round(uv[i,1])); row=np.where(m[r])[0]
        # silhouette front edge near the face (within 250 px search)
        cand=row[np.abs(row-uv[i,0])<250]
        if not len(cand): off.append(np.nan); continue
        edge=cand.max() if s>0 else cand.min()
        off.append((edge-uv[i,0])*s)   # +: silhouette sticks out further than the model
    off=np.array(off); mpp=zc[MID]/(FFULL)   # metres per px at that depth
    res[k]=off*mpp*100
    print('photo',k,' '.join('%s %+.1f'%(names.get(i,i),o) for i,o in zip(MID,off*mpp*100) if i in names),'(cm)')
    for i in MID: cv2.circle(im,tuple(int(a) for a in uv[i]),6,(0,0,255),-1)
    cs,_=cv2.findContours(m.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cv2.drawContours(im,cs,-1,(0,255,0),2)
    c=uv[1].astype(int); crops.append(cv2.resize(im[c[1]-450:c[1]+350,c[0]-400:c[0]+400],(500,500)))
cv2.imwrite('/tmp/claude-0/cohen/v8/prof_mid.jpg',np.hstack(crops))
np.save('/tmp/claude-0/cohen/v8/prof_off.npy',np.nanmean([res[2],res[6]],0))
