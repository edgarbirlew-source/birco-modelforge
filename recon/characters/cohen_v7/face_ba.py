# Multi-view solve of Cohen's face: 478 MediaPipe points seen in photos 11, 9 (front), 1, 7 (three-quarter).
# Unknowns: 3D point positions + each photo's head-relative camera (rotation, position); focal length fixed (phone).
# Init: points from the old head (ray hits from photo 11) + MediaPipe depth; cameras by PnP; then bundle adjustment.
import sys, json, numpy as np, cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from common import *
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
LM=json.load(open('/tmp/claude-0/cohen/v7/lm_all.json')); heads={int(k):x for k,x in json.load(open('/tmp/claude-0/cohen/work/headfinal.json')).items()}
VIEWS=[int(x) for x in (sys.argv[1] if len(sys.argv)>1 else '11,9,1,7').split(',')]
K=np.array([[FFULL,0,1500],[0,FFULL,2000],[0,0,1.0]])
g,v,T=load_mesh('/tmp/claude-0/cohen/v4/skin.glb'); sc=scene_of(v,g.faces)
# init X: rays of photo-11 landmarks onto the old head, then MediaPipe relative depth for points that miss
k0=11; Kc,E,C=cam(heads[k0]['p'],3000,4000); R=E[:3,:3]
P=np.array(LM[str(k0)]['P']); Z=np.array(LM[str(k0)]['Z'])
q=np.c_[(P[:,0]-Kc[0,2])/Kc[0,0],(P[:,1]-Kc[1,2])/Kc[1,1],np.ones(len(P))]; dw=q@R; dw/=np.linalg.norm(dw,axis=1,keepdims=True)
t=sc.cast_rays(o3d.core.Tensor(np.c_[np.repeat(C[None],len(P),0),dw].astype(np.float32)))['t_hit'].numpy()
zc_hit=t*(dw@R[2]); nose_z=zc_hit[1]
pxm=FFULL/nose_z                                # px per metre at the nose
zc=nose_z+(Z-Z[1])/pxm                          # MediaPipe depth, relative to the nose tip
X0=C+dw*(zc/(dw@R[2]))[:,None]
print('init face width cm %.1f'%(np.ptp(X0[:,0])*100))
cams={}
for k in VIEWS:
    P=np.array(LM[str(k)]['P'])
    if k in heads:
        Kc,E,C=cam(heads[k]['p'],3000,4000); rv,_=cv2.Rodrigues(E[:3,:3]); tv=E[:3,3]
        ok,rv,tv=cv2.solvePnP(X0,P,K,None,rv,tv.reshape(3,1),useExtrinsicGuess=True,flags=cv2.SOLVEPNP_ITERATIVE)
    else:
        ok,rv,tv=cv2.solvePnP(X0,P,K,None,flags=cv2.SOLVEPNP_EPNP)
        ok,rv,tv=cv2.solvePnP(X0,P,K,None,rv,tv,useExtrinsicGuess=True,flags=cv2.SOLVEPNP_ITERATIVE)
    pr,_=cv2.projectPoints(X0,rv,tv,K,None); e=np.linalg.norm(pr[:,0]-P,axis=1)
    print('view',k,'PnP reproj px median %.1f'%np.median(e)); cams[k]=np.r_[rv.ravel(),tv.ravel()]
obs=[(vi,i,np.array(LM[str(k)]['P'][i])) for vi,k in enumerate(VIEWS) for i in range(478)]
nV=len(VIEWS); nX=478
def unpack(x): return x[:6*nV].reshape(nV,6), x[6*nV:].reshape(nX,3)
def resid(x):
    Cm,X=unpack(x); out=[]
    for vi in range(nV):
        pr,_=cv2.projectPoints(X,Cm[vi,:3],Cm[vi,3:],K,None); out.append((pr[:,0]-np.array(LM[str(VIEWS[vi])]['P']))/3.0)
    r=np.concatenate(out).ravel()
    # weak priors: stay near the init depth layout (gauge) and keep camera 11 where it is
    return np.r_[r,(X-X0).ravel()*30.0,(Cm[VIEWS.index(11)]-cams[11])*[50,50,50,500,500,500]]
x0=np.r_[np.concatenate([cams[k] for k in VIEWS]),X0.ravel()]
# sparsity
m=len(VIEWS)*478*2+nX*3+6; S=lil_matrix((m,len(x0)),dtype=int)
row=0
for vi in range(nV):
    for i in range(478):
        for c in range(2): S[row,vi*6:vi*6+6]=1; S[row,6*nV+3*i:6*nV+3*i+3]=1; row+=1
for j in range(nX*3): S[row,6*nV+j]=1; row+=1
for j in range(6): S[row,VIEWS.index(11)*6+j]=1; row+=1
r=least_squares(resid,x0,jac_sparsity=S,loss='soft_l1',f_scale=2.0,x_scale='jac',max_nfev=200,verbose=0)
Cm,X=unpack(r.x)
for vi,k in enumerate(VIEWS):
    pr,_=cv2.projectPoints(X,Cm[vi,:3],Cm[vi,3:],K,None); e=np.linalg.norm(pr[:,0]-np.array(LM[str(k)]['P']),axis=1)
    Rm,_=cv2.Rodrigues(Cm[vi,:3]); Cw=-Rm.T@Cm[vi,3:]; fwd=Rm[2]
    print('view',k,'reproj px median %.1f p90 %.1f'%(np.median(e),np.percentile(e,90)),'cam pos',Cw.round(3),'yaw %.0f'%np.degrees(np.arctan2(-fwd[0],-fwd[2])))
print('face width cm (234-454) %.1f, nose tip to chin(152) cm %.1f, eye corners (33-263) cm %.1f, nose depth cm %.1f'%(
 np.linalg.norm(X[234]-X[454])*100,np.linalg.norm(X[1]-X[152])*100,np.linalg.norm(X[33]-X[263])*100,(X[1,2]-X[[234,454],2].mean())*100))
np.savez('/tmp/claude-0/cohen/v7/face_ba.npz',X=X,X0=X0,cams=Cm,views=VIEWS)
