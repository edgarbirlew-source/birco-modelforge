# Three-API face review client (Edgar approved face-only crops to Gemini/Claude/OpenAI, 2026-11-29 01:48Z).
# Sends pairs: his video frame cropped to the face (hairline to chin, nothing below the chin) and the avatar front + 3/4 render
# of the same frame, plus the tracked-curve comparison from refine7.py. Writes v8/refine/ai_review.json and ai_fixes.json
# (merged median fixes) that render7.py applies. Key: MF_FACE_REVIEW_KEY in the environment (never written to disk here).
import os,sys,json,base64,glob,numpy as np,cv2,urllib.request
O='/tmp/claude-0/cohen/v8/'; WD=O+'clip/'; RF=O+'refine/'
URL=os.environ.get('MF_URL','https://modelforge-web-production.up.railway.app')+'/api/face-review'
KEY=os.environ['MF_FACE_REVIEW_KEY']
seg=json.load(open(WD+'segments.json'))['segments_s']; L=np.load(WD+'lm.npy')
T=np.load(WD+'track.npz',allow_pickle=True); bn=list(T['names']); bs=T['bs']
sys.path.insert(0,'/tmp/claude-0/cohen/src'); from pose7 import names
def b64(im): ok,buf=cv2.imencode('.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,88]); return base64.b64encode(buf).decode()
def face_crop(fi):
    im=cv2.imread(WD+'frames/%05d.jpg'%(fi+1)); P=L[fi][:,:2]
    if not np.isfinite(P).all(): return None
    x0,y0=P.min(0); x1,y1=P.max(0); w=x1-x0; chin=P[152,1]
    x0=int(max(0,x0-0.18*w)); x1=int(min(im.shape[1],x1+0.18*w)); y0=int(max(0,y0-0.30*w)); y1=int(min(im.shape[0],chin+0.04*w))   # stop at the chin
    return im[y0:y1,x0:x1]
def pick(name,key,fn):
    si=[i for i,s in enumerate(seg) if s[0]==name][0]; a,b=seg[si][1],seg[si][2]; f0,f1=int(round(a*30)),int(round(b*30))
    j=int(fn(bs[f0:f1,bn.index(key)] if key else np.arange(f1-f0))); return si,f0,j
picks=[('blink peak',)+pick('Blink','eyeBlinkLeft',np.argmax),('smile peak',)+pick('Smile','mouthSmileLeft',np.argmax),
       ('speech, mouth most open',)+pick('Spoken line','jawOpen',np.argmax),('speech, mid word',)+pick('Spoken line',None,lambda a:len(a)//3)]
pics=[]
for lab,si,f0,j in picks[:3]:
    ref=face_crop(f0+j); ren=cv2.imread(WD+'out/s%d/%04d.jpg'%(si,j))[40:,360:1080]
    if ref is None: continue
    pics.append({'mime':'image/jpeg','data':b64(ref),'label':f'{lab}: REFERENCE video face crop'})
    pics.append({'mime':'image/jpeg','data':b64(ren),'label':f'{lab}: AVATAR render of the same frame (left front, right three-quarter)'})
# close-ups (Edgar 02:22Z): upper lip, eyes and hairline, reference next to avatar front, found with MediaPipe on both pictures (local)
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
_det=vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path='/tmp/claude-0/dl/mp/face_landmarker.task'),num_faces=1))
def _lm(im):
    r=_det.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(im,cv2.COLOR_BGR2RGB).copy()))
    return None if not r.face_landmarks else np.array([[p.x*im.shape[1],p.y*im.shape[0]] for p in r.face_landmarks[0]])
ZONES={'upper lip and mouth':[61,291,0,17,164],'eyes, lids and lashes':[70,300,33,263,145,374],'hairline and hair edge':[54,284,10,67,297]}
def _zone(im,P,ids,pad=0.25,up=0.0):
    q=P[ids]; x0,y0=q.min(0); x1,y1=q.max(0); w=x1-x0; h=max(y1-y0,w*0.3)
    y0-=up*w; return cv2.resize(im[int(max(0,y0-pad*h)):int(y1+pad*h),int(max(0,x0-pad*w)):int(x1+pad*w)],None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
for lab,si,f0,j in picks[1:2]:
    ref=face_crop(f0+j); ren=cv2.imread(WD+'out/s%d/%04d.jpg'%(si,j))[40:,360:720]
    Pr,Pa=_lm(ref),_lm(ren)
    if Pr is None or Pa is None: continue
    for zn,ids in ZONES.items():
        upx=0.35 if zn.startswith('hair') else 0.0
        pics.append({'mime':'image/jpeg','data':b64(_zone(ref,Pr,ids,up=upx)),'label':f'{lab}, close-up of {zn}: REFERENCE'})
        pics.append({'mime':'image/jpeg','data':b64(_zone(ren,Pa,ids,up=upx)),'label':f'{lab}, close-up of {zn}: AVATAR front'})
pics=pics[:12]
rf=json.load(open(RF+'refine.json'))
ctx=('Reference video line: "Hi I\'m Cohen, let\'s explore". Owner feedback: expressions look goofy/uncanny; lids do not follow through with cheek/squint; eyes glassy/stiff; '
     'mouth corners, lip compression, cheek lift and jaw over-driven or misaligned; inner mouth/teeth flat; skin waxy. '
     'Latest owner focus: (1) upper lip: crisp Cupid\'s bow, vermilion border contrast, natural lift and roll in smiles and speech; '
     '(2) eyes: lid and lash-line definition, socket and crease depth, iris and pupil depth, blink/gaze/squint follow-through, not flat or detached; '
     '(3) hair: a separate layer with a clean hairline boundary, its own motion and shading. Shader levels lip_border, lip_roll, lash_line, lid_crease, socket_shadow, hair_strands, hair_sheen control these.\n'
     'Tracked comparison (MediaPipe on the reference vs on the avatar render, 90th percentile while active, correlation):\n'+
     '\n'.join(f"{k}: reference {v['ref_p90']}, avatar {v['render_p90']}, corr {v['corr']}" for k,v in rf['channels'].items())+
     '\nMean absolute error per segment: '+json.dumps(rf['scores']))
body=json.dumps({'title':'Cohen v7 head (private)','context':ctx,'shapes':[str(n) for n in names],'pictures':pics}).encode()
req=urllib.request.Request(URL,data=body,headers={'Content-Type':'application/json','Authorization':'Bearer '+KEY},method='POST')
r=json.loads(urllib.request.urlopen(req,timeout=400).read())
json.dump(r,open(RF+'ai_review.json','w'),indent=1); json.dump(r['merged'],open(RF+'ai_fixes.json','w'),indent=1)
for x in r['reviews']: print(x.get('by'),x.get('error') or ('score %s: %s'%(x['score'],x['summary'])))
print(json.dumps(r['merged'],indent=1))
