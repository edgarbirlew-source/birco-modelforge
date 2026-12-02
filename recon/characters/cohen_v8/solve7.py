# Retarget by measured response (no images leave the machine): render each rig shape alone on the front view, track the render with
# the same MediaPipe landmarker used on his clip, build a linear response matrix J (52 MediaPipe channels x 29 rig shapes),
# then solve every frame for rig weights w in [0,1] so J w + b matches his tracked curves (lsq with a pull toward the old weights).
# Output: v8/refine/solved_weights.npy (frames x 29) and response.npz. Fixes cross-talk (e.g. our jawOpen reads as lowerDown).
import sys,json,os,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
from pose7 import *
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
from scipy.optimize import lsq_linear
RF=O+'refine/'; WD=O+'clip/'
det=vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path='/tmp/claude-0/dl/mp/face_landmarker.task'),output_face_blendshapes=True,num_faces=1))
C=np.load(O+'paint_cams.npy',allow_pickle=True).item(); R,t=C[11]
pc=Vm[:nA]@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]; c=np.median(uv,0); s=(uv.max(0)-uv.min(0)).max()*0.5
box=(int(c[0]-s*0.8),int(c[1]-s*0.9),int(c[0]+s*0.8),int(c[1]+s*0.8)); sc=480/(box[2]-box[0])
def mpbs(w):
    im=render(posed(w),F,R,t,box,sc,col=COL)[0]; im=cv2.copyMakeBorder(im,60,60,60,60,cv2.BORDER_CONSTANT,value=(235,234,232))
    r=det.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(im,cv2.COLOR_BGR2RGB)))
    return np.array([c.score for c in r.face_blendshapes[0]]) if r.face_blendshapes else None
REST={'eyeBlinkLeft':0.2,'eyeBlinkRight':0.2}
b=mpbs(REST); J=np.zeros((52,len(names)))
for i,k in enumerate(names):
    w=dict(REST); w[k]=w.get(k,0)+0.6
    if k.startswith('eyeBlink'): w[k]=0.8
    y=mpbs(w); J[:,i]=(y-b)/(w[k]-REST.get(k,0)) if y is not None else 0
    print('%-20s top: %s'%(k,', '.join('%s %.2f'%(n_[:16],J[j,i]) for j,n_ in sorted(enumerate(range(52)),key=lambda x:-abs(J[x[0],i]))[:0]) if False else ''),end='')
T=np.load(WD+'track.npz',allow_pickle=True); bn=list(T['names']); ref=T['bs']; ok=T['ok'].astype(bool)
for i,k in enumerate(names):
    top=np.argsort(-np.abs(J[:,i]))[:3]; print('%-20s'%k,', '.join('%s %.2f'%(bn[j],J[j,i]) for j in top))
np.savez(RF+'response.npz',J=J,b=b,names=np.array(names),bn=np.array(bn))
Wt=np.load(WD+'weights.npy'); S=Wt.copy()
use=[j for j,n_ in enumerate(bn) if not n_.startswith(('eyeLook','_neutral','tongue'))]
Ju=J[use]; lam=0.35
for fi in range(len(Wt)):
    if not ok[fi]: continue
    y=ref[fi,use]-b[use]
    A=np.r_[Ju,lam*np.eye(len(names))]; yy=np.r_[y,lam*Wt[fi]]
    S[fi]=lsq_linear(A,yy,bounds=(0,1)).x
np.save(RF+'solved_weights.npy',S)
print('done; mean |solved-old| per shape:'); print({k:round(float(np.mean(np.abs(S[:,i]-Wt[:,i]))),3) for i,k in enumerate(names)})
