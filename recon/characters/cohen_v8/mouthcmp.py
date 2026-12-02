# per-frame mouth metrics: his video tile vs our front render tile (same frame), MediaPipe on both
import sys,glob,numpy as np,cv2
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
det=vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path='/tmp/claude-0/dl/mp/face_landmarker.task'),num_faces=1))
INNER=[78,191,80,81,82,13,312,311,310,415,308,324,318,402,317,14,87,178,88,95]
def met(img):
    rgb=cv2.cvtColor(img,cv2.COLOR_BGR2RGB); r=det.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=np.ascontiguousarray(rgb)))
    if not r.face_landmarks: return None
    H,W=img.shape[:2]; L=np.array([[l.x*W,l.y*H] for l in r.face_landmarks[0]])
    ew=np.linalg.norm(L[33]-L[263]); gap=np.linalg.norm(L[13]-L[14])/ew; wid=np.linalg.norm(L[61]-L[291])/ew
    m=np.zeros((H,W),np.uint8); cv2.fillPoly(m,[L[INNER].astype(np.int32)],1)
    hsv=cv2.cvtColor(img,cv2.COLOR_BGR2HSV); teeth=(hsv[...,2]>150)&(hsv[...,1]<90)&(m>0)
    area=m.sum()/ew**2; tA=teeth.sum()/ew**2
    mid=(L[13,1]+L[14,1])/2; ys=np.where(teeth)[0]
    up=(ys<mid).sum()/ew**2; lo=(ys>=mid).sum()/ew**2
    cy=((L[61,1]+L[291,1])/2-(L[13,1]+L[14,1])/2)/ew   # corner height vs lip centre (neg = corners up)
    return np.array([gap,wid,area,tA,up,lo,cy])
d=sys.argv[1]; R=[]
for f in sorted(glob.glob(d+'/*.jpg')):
    im=cv2.imread(f); top=im[40:,:]; a=cv2.resize(top[:,0:360],(720,800)); b=cv2.resize(top[:,360:720],(720,800))
    ma,mb=met(a),met(b); R.append((np.full(7,np.nan) if ma is None else ma, np.full(7,np.nan) if mb is None else mb))
R=np.array(R); np.save(sys.argv[2],R)
nm=['gap','width','open area','teeth area','upper teeth','lower teeth','corner y']
for i,n in enumerate(nm): print('%-12s his %.3f  ours %.3f   corr %.2f'%(n,np.nanmean(R[:,0,i]),np.nanmean(R[:,1,i]),np.ma.corrcoef(np.ma.masked_invalid(R[:,0,i]),np.ma.masked_invalid(R[:,1,i]))[0,1]))
