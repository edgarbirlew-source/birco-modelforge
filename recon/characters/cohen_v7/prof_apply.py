# Apply the profile correction (mean of photos 2 and 6) as a smooth depth field, moving points along photo-11 rays
# so the front view is unchanged; then report reprojection in the three-quarter views.
import sys,json,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from common import *
d=dict(np.load('/tmp/claude-0/cohen/v7/face_ba.npz')); X=d['X'].copy(); views=list(d['views']); Cm=d['cams']
LM=json.load(open('/tmp/claude-0/cohen/v7/lm_all.json'))
MID=[10,151,9,8,168,6,197,195,5,4,1,19,94,2,164,0,11,12,13,14,15,16,17,18,200,199,175,152]
NOSE={197,195,5,4,1,19,94,2}
r=np.load('/tmp/claude-0/cohen/v8/prof_res.npy').mean(0)/100   # metres, + = needs to come forward
K=np.array([[FFULL,0,1500],[0,FFULL,2000],[0,0,1.0]])
Rm,_=cv2.Rodrigues(Cm[views.index(11),:3]); C11=-Rm.T@Cm[views.index(11),3:]
ctr=X[MID,0].mean()
dz=np.zeros(478)
for i in range(478):
    w=[];v=[]
    for j,ri in zip(MID,r):
        sx=0.012 if j in NOSE else 0.05; sy=0.008
        w.append(np.exp(-((X[i,0]-ctr)/sx)**2-((X[i,1]-X[j,1])/sy)**2)); v.append(ri)
    w=np.array(w); dz[i]=(w@v)/(w.sum()+1e-6)*min(1,w.sum())
ray=X-C11; ray/=np.linalg.norm(ray,axis=1,keepdims=True)
fwd=np.array([0,0,1.0])
Xn=X+ray*(dz/(-(ray@fwd)))[:,None]*-1   # move so that the z change equals dz
print('z change: midline',np.round((Xn-X)[MID,2]*100,2))
for vi,k in enumerate(views):
    P=np.array(LM[str(k)]['P'])
    for nm,XX in (('before',X),('after',Xn)):
        pr,_=cv2.projectPoints(XX,Cm[vi,:3],Cm[vi,3:],K,None); e=np.linalg.norm(pr[:,0]-P,axis=1)
        print('view',k,nm,'median %.2f p90 %.2f'%(np.median(e),np.percentile(e,90)))
np.savez('/tmp/claude-0/cohen/v8/face_fix.npz',X=Xn,cams=Cm,views=views)
