# Retarget the clip's tracked face movement onto the rig + short demo clips for each control
from base import *
import json
from scipy.signal import savgol_filter
from scipy.io import wavfile
from scipy.spatial.transform import Rotation as Rr
z=np.load(W+'clip/track.npz'); n=list(z['names']); bs=z['bs']; ok=z['ok'].astype(bool); M=z['M']
NAMES=json.load(open(W+'rig_names.json'))['names']; K=len(NAMES); T=len(ok); fps=30.0; t=np.arange(T)/fps
yaw=np.array([Rr.from_matrix(m[:3,:3]).as_euler('YXZ',degrees=True)[0] if o else np.nan for m,o in zip(M,ok)])
conf=np.where(ok,np.clip(1-(np.abs(np.nan_to_num(yaw))-25)/25,0,1),0)
def fill(v):
    v=v.copy(); v[~ok]=np.nan; idx=np.arange(T); good=~np.isnan(v)
    out=np.interp(idx,idx[good],v[good])
    # long gaps (> 10 frames) ease back to neutral
    gap=np.zeros(T,int); run=0
    for i in range(T):
        run=run+1 if not good[i] else 0; gap[i]=run
    for i in range(T-1,-1,-1):
        if not good[i] and i+1<T and not good[i+1]: gap[i]=max(gap[i],gap[i+1])
    # distance to nearest good frame
    dn=np.array([np.min(np.abs(idx[good]-i)) for i in idx])
    out=out*np.clip(1-(dn-2)/6,0,1)
    return out
def raw(k): return bs[:,n.index(k)]
GAIN={'jawOpen':1.5,'mouthClose':1.5,'mouthSmile':1.15,'mouthFrown':1.0,'mouthStretch':1.6,'mouthFunnel':2.2,'mouthPucker':2.0,'mouthUpperUp':1.6,'mouthLowerDown':1.6,
      'browInnerUp':1.3,'browOuterUp':1.3,'browDown':1.4,'eyeWide':1.6,'eyeSquint':0.9,'jawLeft':1.5,'jawRight':1.5,'mouthLeft':1.4,'mouthRight':1.4}
W_=np.zeros((T,K))
for j,k in enumerate(NAMES):
    r=raw(k); base=np.percentile(r[ok],20)
    if k.startswith('eyeBlink'):
        top=np.percentile(r[ok],97); v=np.clip((r-base-0.03)/(top-base-0.03),0,1)**1.4
    else:
        g=next(v for kk,v in GAIN.items() if k.startswith(kk)); v=np.clip((r-base)*g,0,1)
    v=fill(v)*np.where(ok,conf,1)
    win=5 if not k.startswith('eyeBlink') else 3
    v=np.clip(savgol_filter(v,win,1),0,1)
    W_[:,j]=v
# gaze (degrees, + yaw = toward his left, + pitch = up), from the clip, relative to his typical gaze
h=(raw('eyeLookOutLeft')-raw('eyeLookInLeft')+raw('eyeLookInRight')-raw('eyeLookOutRight'))/2
vv=(raw('eyeLookUpLeft')+raw('eyeLookUpRight')-raw('eyeLookDownLeft')-raw('eyeLookDownRight'))/2
h=(h-np.median(h[ok]))*32; vv=(vv-np.median(vv[ok]))*24
gy=savgol_filter(fill(h)*np.where(ok,conf,1),5,1); gp=savgol_filter(fill(vv)*np.where(ok,conf,1),5,1)
gy=np.clip(gy,-28,28); gp=np.clip(gp,-20,18)
# lids follow the eyes: looking down lowers the lids, looking up lifts them
for side in ('Left','Right'):
    W_[:,NAMES.index('eyeBlink'+side)]=np.clip(W_[:,NAMES.index('eyeBlink'+side)]+0.30*np.clip(-gp/20,0,1),0,1)
    W_[:,NAMES.index('eyeWide'+side)]=np.clip(W_[:,NAMES.index('eyeWide'+side)]+0.35*np.clip(gp/18,0,1),0,1)
# one natural blink in the long untracked stretch at the end (he looks down, face not visible) -- marked as filled
def add_blink(Wm,tc,ts):
    b=np.exp(-((ts-tc)/0.06)**2)
    for side in ('Left','Right'): j=NAMES.index('eyeBlink'+side); Wm[:,j]=np.maximum(Wm[:,j],b)
end_gap=t>15.6
if end_gap.any(): add_blink(W_,16.6,t)
eye=np.stack([gy,gp],1)
A={'names':[]}
def put(name,ts,Wm,eL,eR): A['names'].append(name); A[name+'_t']=ts.astype(np.float32); A[name+'_w']=Wm.astype(np.float32); A[name+'_eL']=eL.astype(np.float32); A[name+'_eR']=eR.astype(np.float32)
put('Clip (Cohen)',t,W_,eye,eye)
s0,s1=int(3.0*fps),int(6.2*fps); put('Talk (from clip)',t[s0:s1]-t[s0],W_[s0:s1],eye[s0:s1],eye[s0:s1])
# demo clips: each control on its own
def demo(dur,f):
    ts=np.arange(int(dur*fps)+1)/fps; Wm=np.zeros((len(ts),K)); E=np.zeros((len(ts),2)); f(ts,Wm,E); return ts,Wm,E
def pulse(ts,a,b,ramp=0.15):
    return np.clip(np.minimum((ts-a)/ramp,(b-ts)/ramp),0,1)
def blink(ts,Wm,E):
    add_blink(Wm,0.5,ts); add_blink(Wm,1.6,ts); add_blink(Wm,1.9,ts)
def glance(ts,Wm,E):
    keys=[(0,0,0),(0.4,0,0),(0.6,25,0),(1.4,25,0),(1.6,-25,0),(2.4,-25,0),(2.6,0,14),(3.2,0,14),(3.4,0,-16),(4.0,0,-16),(4.3,0,0),(5,0,0)]
    kt=[k[0] for k in keys]; E[:,0]=np.interp(ts,kt,[k[1] for k in keys]); E[:,1]=np.interp(ts,kt,[k[2] for k in keys])
    for side in ('Left','Right'):
        Wm[:,NAMES.index('eyeBlink'+side)]=0.3*np.clip(-E[:,1]/20,0,1); Wm[:,NAMES.index('eyeWide'+side)]=0.35*np.clip(E[:,1]/18,0,1)
def brows(ts,Wm,E):
    Wm[:,NAMES.index('browInnerUp')]=pulse(ts,0.3,1.2,0.2)
    for s in ('Left','Right'): Wm[:,NAMES.index('browOuterUp'+s)]=pulse(ts,1.5,2.4,0.2); Wm[:,NAMES.index('browDown'+s)]=pulse(ts,2.7,3.6,0.2)
def smile(ts,Wm,E):
    for s in ('Left','Right'): Wm[:,NAMES.index('mouthSmile'+s)]=pulse(ts,0.3,2.2,0.35); Wm[:,NAMES.index('eyeSquint'+s)]=0.4*pulse(ts,0.3,2.2,0.35)
def jaw(ts,Wm,E):
    Wm[:,NAMES.index('jawOpen')]=0.8*pulse(ts,0.3,1.3,0.3); Wm[:,NAMES.index('mouthFunnel')]=0.8*pulse(ts,1.6,2.4,0.2); Wm[:,NAMES.index('mouthPucker')]=pulse(ts,2.7,3.5,0.2)
for nm,dur,f in (('Blink',2.4,blink),('Glance',5.0,glance),('Brows',4.0,brows),('Smile',2.6,smile),('Jaw and lips',3.8,jaw)):
    ts,Wm,E=demo(dur,f); put(nm,ts,Wm,E,E)
np.savez(W+'anims.npz',**{k:(np.array(v,dtype=object) if k=='names' else v) for k,v in A.items()},allow_pickle=True)
# ---- speech timing check: mouth opening vs audio loudness ----
sr,a=wavfile.read(W+'clip/audio.wav'); a=a.astype(float); hop=sr/fps
rms=np.array([np.sqrt((a[int(i*hop):int((i+1)*hop)]**2).mean()) for i in range(T)])
mo=W_[:,NAMES.index('jawOpen')]+0.5*W_[:,NAMES.index('mouthFunnel')]+0.5*W_[:,NAMES.index('mouthLowerDownLeft')]
seg=slice(int(3.0*fps),int(6.0*fps)); x1=(mo[seg]-mo[seg].mean())/mo[seg].std(); x2=(rms[seg]-rms[seg].mean())/rms[seg].std()
lags=range(-6,7); cc=[np.mean(x1[max(0,l):len(x1)+min(0,l)]*x2[max(0,-l):len(x2)-max(0,l)]) for l in lags]
best=list(lags)[int(np.argmax(cc))]
res={'speech_window_s':[3.0,6.0],'corr_at_0':float(cc[6]),'best_lag_frames':best,'best_lag_ms':best*1000/fps,'best_corr':float(max(cc)),
     'tracked_frames':int(ok.sum()),'frames':T}
json.dump(res,open(W+'sync.json','w'),indent=1); print(res)
print('anims',A['names'])
