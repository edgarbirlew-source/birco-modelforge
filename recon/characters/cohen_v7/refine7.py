# Local expression critic (no images leave the machine): track the rendered FRONT tile of every test frame with the same
# MediaPipe face landmarker used on his video, compare channel curves (blinks, smile, speech) and write structured corrections.
# Output v8/refine/refine.json: per-channel gain, clamp, lag; plus scores per segment. render7.py reads it.
import sys,json,os,glob,numpy as np,cv2
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
O='/tmp/claude-0/cohen/v8/'; WD=O+'clip/'; RF=O+'refine/'
seg=json.load(open(WD+'segments.json'))['segments_s']
T=np.load(WD+'track.npz',allow_pickle=True); bn=list(T['names']); ref=T['bs']; rok=T['ok'].astype(bool)
o=vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path='/tmp/claude-0/dl/mp/face_landmarker.task'),output_face_blendshapes=True,num_faces=1)
det=vision.FaceLandmarker.create_from_options(o)
REN=np.full_like(ref,np.nan)
for si,(nm,a,b) in enumerate(seg):
    f0=int(round(a*30))
    for p in sorted(glob.glob(WD+'out/s%d/*.jpg'%si)):
        j=int(os.path.basename(p)[:4]); im=cv2.imread(p)[40:,360:720]   # front tile only
        im=cv2.copyMakeBorder(im,60,60,60,60,cv2.BORDER_CONSTANT,value=(235,234,232))
        r=det.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(im,cv2.COLOR_BGR2RGB)))
        if r.face_blendshapes: REN[f0+j]=[c.score for c in r.face_blendshapes[0]]
np.save(RF+'render_bs.npy',REN)
used=np.isfinite(REN[:,0])&rok
print('frames compared',used.sum())
CH=['eyeBlinkLeft','eyeBlinkRight','eyeSquintLeft','eyeSquintRight','eyeWideLeft','eyeWideRight','browInnerUp','browDownLeft','browDownRight','browOuterUpLeft','browOuterUpRight',
    'cheekSquintLeft','cheekSquintRight','jawOpen','mouthClose','mouthSmileLeft','mouthSmileRight','mouthStretchLeft','mouthStretchRight','mouthFunnel','mouthPucker',
    'mouthUpperUpLeft','mouthUpperUpRight','mouthLowerDownLeft','mouthLowerDownRight','mouthPressLeft','mouthPressRight','mouthRollLower','mouthRollUpper','mouthDimpleLeft','mouthDimpleRight']
prev=json.load(open(RF+'refine.json')) if os.path.exists(RF+'refine.json') and '--fresh' not in sys.argv else {'channels':{}}
out={'note':'gain multiplies the rig weight after all other gains; clamp is the max weight; computed by refine7.py from MediaPipe curves of his clip vs the rendered front view','channels':{},'scores':{}}
for k in CH:
    i=bn.index(k); r_=ref[used,i]; m_=REN[used,i]
    act=(r_>0.08)|(m_>0.08)
    if act.sum()<8: continue
    pr,pm=np.percentile(r_[act],90),np.percentile(m_[act],90)
    ratio=float(np.clip((pr+0.02)/(pm+0.02),0.6,1.6))
    g_old=prev['channels'].get(k,{}).get('gain',1.0)
    # lag: best shift (frames) of render vs ref
    best=0;bc=-9
    for s in range(-4,5):
        a_=np.roll(m_,s); c=np.corrcoef(r_,a_)[0,1] if np.std(a_)>1e-6 and np.std(r_)>1e-6 else -9
        if c>bc: bc,best=c,s
    out['channels'][k]={'gain':round(float(np.clip(g_old*ratio,0.3,2.5)),3),'clamp':round(float(min(1.0,np.percentile(r_,99)*1.15+0.05)),3),
        'ref_p90':round(float(pr),3),'render_p90':round(float(pm),3),'corr':round(float(np.corrcoef(r_,m_)[0,1]),3) if np.std(m_)>1e-6 else None,'lag_frames':int(best)}
for si,(nm,a,b) in enumerate(seg):
    f0,f1=int(round(a*30)),int(round(b*30)); u=used.copy(); u[:f0]=False; u[f1:]=False
    idx=[bn.index(k) for k in CH]
    out['scores'][nm]={'mean_abs_err':round(float(np.nanmean(np.abs(ref[u][:,idx]-REN[u][:,idx]))),4),'frames':int(u.sum())}
json.dump(out,open(RF+'refine.json','w'),indent=1)
for k,v in out['channels'].items(): print('%-20s ref %.2f ren %.2f corr %s lag %d -> gain %.2f clamp %.2f'%(k,v['ref_p90'],v['render_p90'],v['corr'],v['lag_frames'],v['gain'],v['clamp']))
print(out['scores'])
