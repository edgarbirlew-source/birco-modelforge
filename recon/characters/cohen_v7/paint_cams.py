# Cameras for painting/review. 11,1,7,9,10: PnP of the solved face points (10 = holdout, never used for shape or paint).
# Side/back photos: start from the old head cameras, refine 6-DoF on the new head's outline vs the photo outline.
import sys,json,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
from scipy.optimize import minimize
G=np.load(O+'head_geo.npz'); V=np.r_[G['V'],G['eyeV']]; F=np.r_[G['F'],G['eyeF']+len(G['V'])]
X=np.load(O+'face_final.npz')['X']; LM=json.load(open('/tmp/claude-0/cohen/v7/lm_all.json'))
C={}
for k in (11,1,7,9,10,0):
    R,t,e=pnp(X,k,LM); fw=np.ptp((X@R.T+t)[:,0]/(X@R.T+t)[:,2]*FFULL)
    print('photo %d: landmark reproj median %.1f px = %.2f%% of face width'%(k,np.median(e),100*np.median(e)/fw)); C[k]=(R,t)
sc=scene_of(V,F)
def sil(R,t,w,h,K):
    E=np.eye(4);E[:3,:3]=R;E[:3,3]=t
    return np.isfinite(sc.cast_rays(sc.create_rays_pinhole(o3d.core.Tensor(K),o3d.core.Tensor(E),w,h))['t_hit'].numpy())
for k,mf in ((2,'m02b'),(6,'m06'),(3,'m03'),(4,'m04'),(5,'m05')):
    R0,t0=head_cam(k); m=cv2.imread('/tmp/claude-0/cohen/orig/%s.png'%mf,0); m=cv2.resize(m,(3000,4000),interpolation=cv2.INTER_NEAREST)>127
    top=V[G['V'][:,1].argmax()] if False else None
    pc=X@R0.T+t0; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]; c=uv.mean(0); s=np.ptp(uv[:,1])
    box=[int(c[0]-1.1*s),int(c[1]-1.3*s),int(c[0]+1.1*s),int(c[1]+0.55*s)]  # rows to just below the chin
    scl=300/(box[2]-box[0]); w=300; h=int((box[3]-box[1])*scl)
    K=KF*scl; K[2,2]=1; K[0,2]=(1500-box[0])*scl; K[1,2]=(2000-box[1])*scl
    pm=np.zeros((h,w),bool); ys=(np.arange(h)/scl+box[1]).astype(int); xs=(np.arange(w)/scl+box[0]).astype(int)
    ok=(ys[:,None]>=0)&(ys[:,None]<4000)&(xs[None]>=0)&(xs[None]<3000)
    pm[ok]=m[np.clip(ys,0,3999)[:,None].repeat(w,1)[ok],np.clip(xs,0,2999)[None].repeat(h,0)[ok]]
    def f(a):
        dR,_=cv2.Rodrigues(a[:3]*0.05); R=dR@R0; t=dR@t0+a[3:]*0.01
        q=sil(R,t,w,h,K); return 1-(q&pm).sum()/max((q|pm).sum(),1)
    r0=f(np.zeros(6)); r=minimize(f,np.zeros(6),method='Powell',options={'maxiter':3000,'xtol':1e-3,'ftol':1e-4})
    dR,_=cv2.Rodrigues(r.x[:3]*0.05); C[k]=(dR@R0,dR@t0+r.x[3:]*0.01)
    print('photo %d outline IoU %.3f -> %.3f'%(k,1-r0,1-r.fun))
np.save(O+'paint_cams.npy',{k:(R,t) for k,(R,t) in C.items()},allow_pickle=True)
