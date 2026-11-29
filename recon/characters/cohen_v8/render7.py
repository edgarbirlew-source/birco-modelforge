# Side-by-side test video: his clip (face crop) | new head front | new head three-quarter, driven by the tracked weights.
import sys,json,os,subprocess,numpy as np,cv2; sys.path.insert(0,'/tmp/claude-0/cohen/src')
from hr import *
from pose7 import *
WD=O+'clip/'; Wt=np.load(WD+'weights.npy'); seg=json.load(open(WD+'segments.json'))['segments_s']
if os.environ.get('HELDOUT'): seg=seg+[['Held-out line (not used for fitting)',9.0,12.5]]
C=np.load(O+'paint_cams.npy',allow_pickle=True).item(); X=np.load(O+'face_final.npz')['X']
from scipy.signal import savgol_filter
from scipy.spatial.transform import Rotation as Rr
PZ=np.load(WD+'pose.npz'); TK=np.load(WD+'track.npz'); bn=list(TK['names']); bs=TK['bs']; okp=PZ['ok'].astype(bool)
eul=np.array([Rr.from_matrix(m[:3,:3]).as_euler('YXZ',degrees=True) if k else [np.nan]*3 for m,k in zip(PZ['M'],okp)])
ix=np.arange(len(eul))
for j in range(3): eul[:,j]=np.interp(ix,ix[okp],eul[okp,j])
eul=eul-np.median(eul[okp],0); eul=np.stack([savgol_filter(eul[:,j],9,2) for j in range(3)],1)
HEAD=np.c_[np.clip(eul[:,0]*0.8,-28,28),np.clip(eul[:,1]*0.8,-18,18),np.clip(eul[:,2]*0.8,-12,12)]
def rb(k): return bs[:,bn.index(k)]
gh=(rb('eyeLookOutLeft')-rb('eyeLookInLeft')+rb('eyeLookInRight')-rb('eyeLookOutRight'))/2
gv=(rb('eyeLookUpLeft')+rb('eyeLookUpRight')-rb('eyeLookDownLeft')-rb('eyeLookDownRight'))/2
okb=TK['ok'].astype(bool); gh=np.interp(ix,ix[okb],gh[okb]); gv=np.interp(ix,ix[okb],gv[okb])
GAZE=np.c_[np.clip(savgol_filter((gh-np.median(gh))*32,5,1),-28,28),np.clip(savgol_filter((gv-np.median(gv))*24,5,1),-20,18)]
BOOST={'browInnerUp':1.4,'browOuterUpLeft':1.4,'browOuterUpRight':1.4,'browDownLeft':1.3,'browDownRight':1.3,'eyeSquintLeft':1.5,'eyeSquintRight':1.5,
       'mouthSmileLeft':1.4,'mouthSmileRight':1.4,'eyeWideLeft':1.3,'eyeWideRight':1.3,
       # more mouth on speech (Edgar 00:03Z: mouth doesn't move enough)
       'jawOpen':1.45,'mouthLowerDownLeft':2.0,'mouthLowerDownRight':2.0,'mouthUpperUpLeft':1.7,'mouthUpperUpRight':1.7,
       'mouthFunnel':1.2,'mouthPucker':1.1,'mouthStretchLeft':1.6,'mouthStretchRight':1.6,'mouthRollLower':1.5,'mouthRollUpper':1.5,
       'mouthPressLeft':1.5,'mouthPressRight':1.5,'mouthShrugLower':1.4,'mouthShrugUpper':1.4}
REST_LID=0.32   # Edgar 05:02Z: eyes slightly more closed
# inner-lip gap from his video landmarks (13 upper inner, 14 lower inner) relative to face width -> 0..1 lip parting
_LMv=np.load(O+'clip/lm.npy'); _fw=np.linalg.norm(_LMv[:,234,:2]-_LMv[:,454,:2],axis=1)
_g=np.linalg.norm(_LMv[:,13,:2]-_LMv[:,14,:2],axis=1)/np.maximum(_fw,1e-6); _g=np.where(np.isfinite(_g),_g,0)
GAP=np.clip((_g-0.008)/0.035,0,1)
# Edgar 19:01Z: match his lip gap frame by frame (closures included). Target = his inner-lip gap / face width, in mesh metres.
GAPT=savgol_filter(_g,5,2)*float(np.linalg.norm(Vm[nS+234]-Vm[nS+454]))*float(os.environ.get('GAP_K','0.82')); GAPT=np.clip(GAPT,0,None)
_OPEN=('jawOpen','mouthLowerDownLeft','mouthLowerDownRight','lipGap')
_PAIRS=[(13,14),(82,87),(312,317),(81,178),(311,402)]
def _gap(w,mode='mean'):
    V_=posed(w); g_=[float(np.linalg.norm(V_[nS+a_]-V_[nS+b_])) for a_,b_ in _PAIRS]
    return max(g_) if mode=='max' else g_[0]
def match_gap(w,tg):
    base={k:w.get(k,0.0) for k in _OPEN}
    def at(s_,seal=0.0):
        w2=dict(w); w2.update({k:min(1.0,v*s_) for k,v in base.items()}); w2['lipSeal']=seal; return w2
    g0=_gap(at(0.0))
    if tg<=g0 or tg<0.0012:   # closed or nearly: no opening; seal the whole lip line toward his gap
        w2=at(0.0); g1=_gap(w2,'max')
        return at(0.0,float(np.clip(1-tg/max(g1,1e-6),0,1)))
    lo,hi=0.0,2.5
    if _gap(at(hi))<tg: return at(hi)
    for _ in range(7):
        m_=(lo+hi)/2
        if _gap(at(m_))<tg: lo=m_
        else: hi=m_
    return at((lo+hi)/2)
FWM=float(np.linalg.norm(Vm[nS+234]-Vm[nS+454]))
# Edgar 14:08Z: mouth corners too stiff. Track each corner in his video (nose-base frame, / face width), remove what head pose and
# jaw opening explain, and drive the free corner handles (pose7 cornerOut/cornerUp, mm) with the rest.
from scipy.spatial.transform import Rotation as _Rr
_PZ=np.load(O+'clip/pose.npz'); _okp=_PZ['ok'].astype(bool)
_eu=np.array([_Rr.from_matrix(m[:3,:3]).as_euler('YXZ',degrees=True) if k else [np.nan]*3 for m,k in zip(_PZ['M'],_okp)])
def _cfeat(P):
    fw=np.linalg.norm(P[234]-P[454]); xd=(P[454]-P[234])/fw; yd=np.array([xd[1],-xd[0]])
    if (P[10]-P[152])@yd<0: yd=-yd
    c=P[2]; return [-(P[61]-c)@xd/fw,(P[61]-c)@yd/fw,(P[291]-c)@xd/fw,(P[291]-c)@yd/fw]
_n=len(_LMv); CF=np.full((_n,4),np.nan)
for f in range(_n):
    if np.isfinite(_LMv[f]).all() and _okp[f]: CF[f]=_cfeat(_LMv[f][:,:2])
_m=np.isfinite(CF[:,0]); _A=np.c_[np.ones(_n),GAP,_eu[:,1],np.abs(_eu[:,0])]
CK=(float(os.environ.get('CORNER_KX','0.55')),float(os.environ.get('CORNER_KY','0.5'))); CORNER_REST_UP=float(os.environ.get('CORNER_REST_UP','1.4'))
CORN=np.zeros((_n,4)); _ix=np.arange(_n)
for j in range(4):
    c_,*_=np.linalg.lstsq(_A[_m],CF[_m,j],rcond=None); r=np.where(_m,CF[:,j]-_A@c_,np.nan)
    r=np.interp(_ix,_ix[_m],r[_m]); r=savgol_filter(r,9,2)
    # Edgar 14:54Z test 17 'worse': letting corners drop read as a frown/hook. Corners now only lift (never below rest), with a rest lift
    # (his corners sit ~2 mm higher vs the lip centre than the fit), and smaller side travel.
    CORN[:,j]=np.clip(r*CK[j%2]*FWM*1000,-2.0,2.5) if j%2==0 else CORNER_REST_UP+np.clip(r*CK[1]*FWM*1000,0,3.0)
print('corner handles mm std',CORN.std(0).round(2))
views=[]
for k in (11,7):
    R,t=C[k]; pc=X@R.T+t; uv=pc[:,:2]/pc[:,2:]*FFULL+[1500,2000]; c=uv[[1,10,152,234,454]].mean(0); s=np.ptp(uv[:,1])*1.15
    box=(int(c[0]-s*0.5),int(c[1]-s*0.62),int(c[0]+s*0.5),int(c[1]+s*0.5)); views.append((R,t,box,360/(box[2]-box[0])))
_R11,_t11=np.load(O+'paint_cams.npy',allow_pickle=True).item()[11]
def mwidth(V):
    pc=V[nS+np.array([61,291,234,454])]@_R11.T+_t11; uv=pc[:,:2]/pc[:,2:]
    return np.linalg.norm(uv[0]-uv[1])/np.linalg.norm(uv[2]-uv[3])
import trimesh as _tmh
_V0=posed({}); NREF=_tmh.Trimesh(_V0,F,process=False).vertex_normals.copy()
MWR=np.load(WD+'mw_ratio.npy'); _g=np.isfinite(MWR); _ix=np.arange(len(MWR)); MWR=savgol_filter(np.interp(_ix,_ix[_g],MWR[_g]),7,2); MW_BASE=np.nanpercentile(MWR,15); MW_REST=mwidth(posed({}))
STRETCH_PER=mwidth(posed({'mouthStretchLeft':1,'mouthStretchRight':1}))-MW_REST
WIDTH_GAIN=0.4; UPPER_LIFT=0.55; SMILE_TALK=0.45; REST_WIDE=0.15   # rest mouth a touch wider (his front photos average 0.36 of face width, model 0.346)
print('width base',MW_BASE,'rest',MW_REST,'stretch per',STRETCH_PER)
USE_MAT=not os.environ.get('NO_MAT')
RFP=O+'refine/refine.json'; RFN=json.load(open(RFP))['channels'] if os.path.exists(RFP) and not os.environ.get('NO_REFINE') else {}
print('refine channels',len(RFN))
SP=O+'refine/solved_weights.npy'; SOLVED=np.load(SP) if os.path.exists(SP) and not os.environ.get('LEGACY') else None
AP=O+'refine/ai_fixes.json'; AIF=json.load(open(AP)) if os.path.exists(AP) else {}
ALPHA={'eyes':1.0,'brows':0.5,'mouth':0.65,'jaw':0.6}; ALPHA.update({x['group']:x['alpha'] for x in AIF.get('smoothing',[])})
import skin7; skin7.LEVEL.update(AIF.get('shader',{}))
print('mode', 'solved' if SOLVED is not None else 'legacy', 'ai fixes', bool(AIF))
# micro-saccades (Edgar 18:21Z): tiny involuntary eye jumps (0.2-0.5 deg every 0.3-0.9 s) on top of the tracked gaze, so the eyes
# never sit dead still between his real eye movements; fixed seed so every render is the same
_rs=np.random.RandomState(7); _ms=np.zeros((len(GAZE),2)); _t=0
while _t<len(GAZE):
    _n=int(_rs.uniform(9,27)); _ms[_t:_t+_n]=_rs.normal(0,0.30,2); _t+=_n
if not os.environ.get('NO_SACCADE'): GAZE=GAZE+_ms
# springs: critically damped second-order filter per weight (ease-in/ease-out instead of the one-pole lag); natural
# frequency per group in rad/s. Blinks stay crisp (eyes not filtered).
SPRING=not os.environ.get('NO_SPRING'); OMEGA={'mouth':float(os.environ.get('OM_MOUTH','34')),'jaw':float(os.environ.get('OM_JAW','30')),'brows':18.0}
SPX={}; SPV={}
def spring(k,g,x):
    if k not in SPX: SPX[k]=x; SPV[k]=0.0; return x
    om=OMEGA[g]; dt=1/30.0
    for _ in range(4):   # 4 substeps for stability
        h=dt/4; a_=om*om*(x-SPX[k])-2*om*SPV[k]; SPV[k]+=a_*h; SPX[k]+=SPV[k]*h
    return float(np.clip(SPX[k],0,1.2))
# hair spring (follow-through): the hair layer lags behind head turns like a damped spring (under-damped, ~2.5 Hz)
HS={'x':None,'v':np.zeros(2)}
def hair_lag(head):
    h=np.array(head[:2],float)
    if HS['x'] is None: HS['x']=h.copy(); return (0.0,0.0)
    om,ze=2*np.pi*2.5,0.35; dt=1/30.0
    for _ in range(4):
        a_=om*om*(h-HS['x'])-2*ze*om*HS['v']; HS['v']=HS['v']+a_*dt/4; HS['x']=HS['x']+HS['v']*dt/4
    d=np.clip(HS['x']-h,-6,6); return (float(d[0]),float(d[1]))
os.makedirs(WD+'out',exist_ok=True); parts=[]; WDUMP={}
for si,(nm,a,b) in enumerate(seg):
    f0,f1=int(round(a*30)),int(round(b*30)); d=WD+'out/s%d/'%si; os.makedirs(d,exist_ok=True)
    for j,fi in enumerate(range(f0,f1)):
        if SOLVED is None:
            w={k:float(Wt[fi,i]) for i,k in enumerate(names)}
            bl=(w['eyeBlinkLeft']+w['eyeBlinkRight'])/2   # he blinks both eyes together: share the blink, keep a little of each side
            w['eyeBlinkLeft']=0.8*bl+0.2*w['eyeBlinkLeft']; w['eyeBlinkRight']=0.8*bl+0.2*w['eyeBlinkRight']
            for k_ in ('eyeBlinkLeft','eyeBlinkRight'): w[k_]=REST_LID+(1-REST_LID)*w[k_]   # relaxed upper lid rests over the top of the iris
            for k_,b_ in BOOST.items():
                if k_ in w: w[k_]=min(1.0,w[k_]*b_)
            # mouth width: match how far his corners spread in the video (Edgar 00:21Z: mouth not wide enough corner to corner)
            if np.isfinite(MWR[fi]):
                need=(MWR[fi]-MW_BASE)*WIDTH_GAIN - (mwidth(posed(w))-MW_REST)
                st=float(np.clip(need/STRETCH_PER,0,1)); w['mouthStretchLeft']=min(1,w['mouthStretchLeft']+st); w['mouthStretchRight']=min(1,w['mouthStretchRight']+st)
            w['mouthStretchLeft']=max(w['mouthStretchLeft'],REST_WIDE); w['mouthStretchRight']=max(w['mouthStretchRight'],REST_WIDE)
            for k_ in ('mouthUpperUpLeft','mouthUpperUpRight'): w[k_]=max(w[k_],UPPER_LIFT*w['jawOpen'])   # talking lifts his upper lip off the teeth
            if nm=='Spoken line':   # he smiles while he talks (Edgar 00:30Z)
                for k_ in ('mouthSmileLeft','mouthSmileRight'): w[k_]=max(w[k_],SMILE_TALK)
            sm=(w['mouthSmileLeft']+w['mouthSmileRight'])/2   # a real smile lifts the cheeks and narrows the eyes
            w['eyeSquintLeft']=max(w['eyeSquintLeft'],0.75*sm); w['eyeSquintRight']=max(w['eyeSquintRight'],0.75*sm); w['cheekSquint']=min(1.0,1.2*sm)
            for k_ in ('eyeBlinkLeft','eyeBlinkRight'): w[k_]=min(1.0,w[k_]+0.12*sm)   # smiling eyes
            # blink follows through: lower lid and cheek rise a little, brows dip (natural blink coupling)
            bl=(w['eyeBlinkLeft']+w['eyeBlinkRight'])/2
            for k_ in ('eyeSquintLeft','eyeSquintRight'): w[k_]=min(1.0,w[k_]+0.25*max(0,bl-REST_LID))
            w['cheekSquint']=min(1.0,w.get('cheekSquint',0)+0.12*max(0,bl-REST_LID))
            for k_ in ('browDownLeft','browDownRight'): w[k_]=min(1.0,w[k_]+0.10*max(0,bl-REST_LID))
            # measured corrections from refine7.py (his clip vs our render, same tracker): gain then clamp
            for k_,cc in RFN.items():
                if k_ in w: w[k_]=min(cc['clamp'],w[k_]*cc['gain'])
            # smooth mouth/jaw/brow transitions frame to frame (blinks stay crisp)
            if j>0:
                for k_ in w:
                    if k_.startswith(('mouth','jaw')): w[k_]=WPREV[k_]+0.55*(w[k_]-WPREV[k_])
                    elif k_.startswith('brow'): w[k_]=WPREV[k_]+0.45*(w[k_]-WPREV[k_])
            WPREV=dict(w)
        else:
            # retargeted weights (solve7.py: response-matched to his tracked curves), then light, rule-based corrections only
            # solved weights for the mouth and jaw only; eyes/brows keep the directly tracked curves (they already matched: blink corr 0.95),
            # and mouthClose/frown stay tracked (the solver used them to fake 'shrug', which read as a frown)
            w={k:float(SOLVED[fi,i] if (k.startswith(('mouth','jaw')) and not k.startswith(('mouthClose','mouthFrown'))) else Wt[fi,i]) for i,k in enumerate(names)}
            for k_ in ('eyeBlinkLeft','eyeBlinkRight'): w[k_]=REST_LID+(1-REST_LID)*w[k_]
            bl=(w['eyeBlinkLeft']+w['eyeBlinkRight'])/2; w['eyeBlinkLeft']=0.8*bl+0.2*w['eyeBlinkLeft']; w['eyeBlinkRight']=0.8*bl+0.2*w['eyeBlinkRight']
            for k_ in ('eyeBlinkLeft','eyeBlinkRight'): w[k_]=max(w[k_],REST_LID)
            sm=(w['mouthSmileLeft']+w['mouthSmileRight'])/2
            w['cheekSquint']=min(1.0,1.1*sm)
            bl=(w['eyeBlinkLeft']+w['eyeBlinkRight'])/2   # blink follow-through: lower lid and cheek rise a little, brows dip
            for k_ in ('eyeSquintLeft','eyeSquintRight'): w[k_]=min(1.0,max(w[k_],0.4*sm)+0.15*max(0,bl-REST_LID))
            w['cheekSquint']=min(1.0,w['cheekSquint']+0.10*max(0,bl-REST_LID))
            for k_ in ('browDownLeft','browDownRight'): w[k_]=min(1.0,w[k_]+0.08*max(0,bl-REST_LID))
            # three-API review fixes (face_review.py -> ai_fixes.json, median of Claude/Gemini/OpenAI, two votes needed)
            for c_ in AIF.get('couplings',[]):
                if c_['driver'] in w and c_['target'] in w: w[c_['target']]=float(np.clip(w[c_['target']]+c_['amount']*w[c_['driver']],0,1))
            for c_ in AIF.get('channels',[]):
                if c_['shape'] in w: w[c_['shape']]=min(c_['clamp'],w[c_['shape']]*c_['gain'])
            if SPRING:
                for k_ in w:
                    g_=('brows' if k_.startswith('brow') else 'jaw' if k_.startswith('jaw') else 'mouth' if k_.startswith('mouth') else None)
                    if g_: w[k_]=spring(k_,g_,w[k_])
            elif j>0:
                for k_ in w:
                    g_=('eyes' if k_.startswith('eye') else 'brows' if k_.startswith('brow') else 'jaw' if k_.startswith('jaw') else 'mouth' if k_.startswith('mouth') else None)
                    if g_ and k_ in WPREV: w[k_]=WPREV[k_]+ALPHA[g_]*(w[k_]-WPREV[k_])
            # brow-to-lid coupling: raised brows lift the upper lids (eyes open wider), lowered brows bring the lids down a little
            for s_ in ('Left','Right'):
                bu=max(w.get('browInnerUp',0.0),w.get('browOuterUp'+s_,0.0)); bd=w.get('browDown'+s_,0.0)
                w['eyeWide'+s_]=min(1.0,w.get('eyeWide'+s_,0.0)+0.30*bu)
                w['eyeBlink'+s_]=float(np.clip(w.get('eyeBlink'+s_,0.0)-0.10*bu+0.12*bd,0,1))
            WPREV=dict(w)
        if not os.environ.get('NO_CORNER'): w.update(cornerOutA=CORN[fi,0],cornerUpA=CORN[fi,1],cornerOutB=CORN[fi,2],cornerUpB=CORN[fi,3])
        w['lipGap']=float(GAP[fi]); w['jawOpen']=max(w.get('jawOpen',0.0),0.42*float(GAP[fi]))   # Edgar 03:06Z: his lips part (dark gap) whenever his video shows it, even if the solved jaw is small
        if not os.environ.get('NO_GAPMATCH'): w=match_gap(w,float(GAPT[fi]))
        WDUMP[fi]=(dict(w),tuple(GAZE[fi]),tuple(HEAD[fi]))
        V=posed(w,gaze=tuple(GAZE[fi]),head=tuple(HEAD[fi]),hair_lag=hair_lag(HEAD[fi])); tiles=[]
        fr=cv2.imread(WD+'frames/%05d.jpg'%(fi+1))[30:820,0:720]; tiles.append(cv2.resize(fr,(360,400)))
        for R,t,box,sc in views:
            im,_=render(V,F,R,t,box,sc,col=smile_col(sm),mat=MAT if USE_MAT else None); tiles.append(cv2.resize(im,(360,400)))
        img=np.hstack(tiles); bar=np.full((40,1080,3),255,np.uint8)
        cv2.putText(bar,'%s   (left: his video, middle/right: new head)'%nm,(10,28),cv2.FONT_HERSHEY_SIMPLEX,0.7,(20,20,20),2,cv2.LINE_AA)
        cv2.imwrite(d+'%04d.jpg'%j,np.vstack([bar,img]))
    out=WD+'out/seg%d.mp4'%si
    subprocess.run(['ffmpeg','-loglevel','error','-y','-framerate','30','-i',d+'%04d.jpg','-ss',str(f0/30),'-t',str((f1-f0)/30),'-i','/tmp/claude-0/cohen/video/clip.mp4',
                    '-map','0:v','-map','1:a','-c:v','libx264','-pix_fmt','yuv420p','-crf','20','-c:a','aac','-shortest',out],check=True)
    parts.append(out); print('segment',nm,f1-f0,'frames done',flush=True)
open(WD+'out/list.txt','w').write(''.join("file '%s'\n"%p for p in parts))
subprocess.run(['ffmpeg','-loglevel','error','-y','-f','concat','-safe','0','-i',WD+'out/list.txt','-c','copy',WD+'out/cohen_head_video_test_1.mp4'],check=True)
import pickle; pickle.dump(WDUMP,open(WD+'out/weights_dump.pkl','wb'))
