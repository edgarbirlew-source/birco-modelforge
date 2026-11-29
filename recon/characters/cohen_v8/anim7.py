# Video test for the v7 head: track Cohen's clip with MediaPipe (local CPU), turn blendshapes into rig weights
# (same mapping as recon/characters/face_rig/s7_anim.py), find a blink, a smile and a spoken stretch, render side by side.
import sys,os,glob,json,subprocess,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
from scipy.signal import savgol_filter
from scipy.io import wavfile
VID=sys.argv[1]; WD='/tmp/claude-0/cohen/v8/clip/'; os.makedirs(WD+'frames',exist_ok=True)
if not glob.glob(WD+'frames/*.jpg'):
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',VID,'-vf','fps=30,scale=720:-2','-q:v','3',WD+'frames/%05d.jpg'],check=True)
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',VID,'-ac','1','-ar','16000',WD+'audio.wav'],check=True)
fs=sorted(glob.glob(WD+'frames/*.jpg')); T=len(fs); fps=30.0
if not os.path.exists(WD+'track.npz'):
    o=vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path='/tmp/claude-0/dl/mp/face_landmarker.task'),
        output_face_blendshapes=True,output_facial_transformation_matrixes=True,num_faces=1,running_mode=vision.RunningMode.VIDEO)
    det=vision.FaceLandmarker.create_from_options(o); bs=[];ok=[];names=None
    for i,f in enumerate(fs):
        rgb=cv2.cvtColor(cv2.imread(f),cv2.COLOR_BGR2RGB); r=det.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,data=rgb),int(i*1000/fps))
        if not r.face_landmarks: ok.append(0); bs.append(np.zeros(52)); continue
        names=[c.category_name for c in r.face_blendshapes[0]]; bs.append([c.score for c in r.face_blendshapes[0]]); ok.append(1)
    np.savez(WD+'track.npz',bs=np.array(bs),ok=np.array(ok),names=np.array(names))
z=np.load(WD+'track.npz'); n=list(z['names']); bs=z['bs']; ok=z['ok'].astype(bool)
print('frames',T,'tracked',ok.sum())
from pose7 import names as NAMES
GAIN={'jawOpen':1.5,'mouthClose':1.5,'mouthSmile':1.15,'mouthFrown':1.0,'mouthStretch':1.6,'mouthFunnel':2.2,'mouthPucker':2.0,'mouthUpperUp':1.6,'mouthLowerDown':1.6,
      'browInnerUp':1.3,'browOuterUp':1.3,'browDown':1.4,'eyeWide':1.6,'eyeSquint':0.9,'jawLeft':1.5,'jawRight':1.5,'mouthLeft':1.4,'mouthRight':1.4,'cheek':1.0}
idx=np.arange(T)
def fill(v):
    v=v.copy(); g=ok.copy(); out=np.interp(idx,idx[g],v[g]); dn=np.array([np.min(np.abs(idx[g]-i)) for i in idx]); return out*np.clip(1-(dn-2)/6,0,1)
W=np.zeros((T,len(NAMES)))
for j,k in enumerate(NAMES):
    r=bs[:,n.index(k)]; base=np.percentile(r[ok],20)
    if k.startswith('eyeBlink'): top=np.percentile(r[ok],98); v=np.clip((r-base-0.03)/max(top-base-0.03,1e-3),0,1)**1.4
    else: g=next(v for kk,v in GAIN.items() if k.startswith(kk)); v=np.clip((r-base)*g,0,1)
    W[:,j]=np.clip(savgol_filter(fill(v),3 if k.startswith('eyeBlink') else 5,1),0,1)
sr,a=wavfile.read(WD+'audio.wav'); a=a.astype(float); hop=sr/fps
rms=np.array([np.sqrt((a[int(i*hop):int((i+1)*hop)]**2).mean()+1e-9) for i in range(T)])
blink=W[:,NAMES.index('eyeBlinkLeft')]+W[:,NAMES.index('eyeBlinkRight')]
smile=W[:,NAMES.index('mouthSmileLeft')]+W[:,NAMES.index('mouthSmileRight')]
# speech: 3.5 s window with the most loud frames, fully tracked
win=int(3.5*fps); loud=(rms>np.percentile(rms,60)).astype(float)*ok
sc=np.convolve(loud,np.ones(win),'valid'); s0=int(np.argmax(sc))
def around(c,half): a_=max(0,c-half); return a_,min(T,a_+2*half)
b0=around(int(np.argmax(blink*ok)),int(0.8*fps)); m0=around(int(np.argmax(smile*ok)),int(1.2*fps))
SEG=[('Blink',*b0),('Smile',*m0),('Spoken line',s0,s0+win)]
json.dump({'segments_s':[(nm,a_/fps,b_/fps) for nm,a_,b_ in SEG],'tracked':int(ok.sum()),'frames':T},open(WD+'segments.json','w'),indent=1)
np.save(WD+'weights.npy',W)
# lip-sync check over the spoken stretch: mouth opening vs loudness
mo=W[:,NAMES.index('jawOpen')]+0.5*W[:,NAMES.index('mouthFunnel')]+0.5*W[:,NAMES.index('mouthLowerDownLeft')]
sl=slice(s0,s0+win); x1=(mo[sl]-mo[sl].mean())/(mo[sl].std()+1e-9); x2=(rms[sl]-rms[sl].mean())/(rms[sl].std()+1e-9)
cc=[np.mean(x1[max(0,l):len(x1)+min(0,l)]*x2[max(0,-l):len(x2)-max(0,l)]) for l in range(-6,7)]
print('segments',SEG,'speech corr at 0 lag %.2f best lag %d frames'%(cc[6],int(np.argmax(cc))-6))
