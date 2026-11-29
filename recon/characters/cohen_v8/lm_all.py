import numpy as np, json
from PIL import Image
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
det=vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path='/tmp/claude-0/dl/mp/face_landmarker.task'),num_faces=1,min_face_detection_confidence=0.2,min_face_presence_confidence=0.2))
def run(a):
    r=det.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=np.ascontiguousarray(a)))
    return None if not r.face_landmarks else np.array([[l.x,l.y,l.z] for l in r.face_landmarks[0]])
res={}
for k in range(15):
    im=Image.open('/tmp/claude-0/cohen/orig/o%02d.jpg'%k).convert('RGB'); W,H=im.size
    best=None
    for s in (0.25,0.5):
        small=np.asarray(im.resize((int(W*s),int(H*s))))
        L=run(small)
        if L is not None: best=L; break
    if best is None:
        # try tiles of the top half at full res
        for y0 in range(0,2400,600):
            for x0 in range(0,2400,600):
                a=np.asarray(im.crop((x0,y0,x0+1200,y0+1200))); L=run(a)
                if L is not None: best=L*[1200/W,1200/H,1200/W]+[x0/W,y0/H,0]; break
            if best is not None: break
    if best is None: print(k,'none'); continue
    P=best[:,:2]*[W,H]; x0,y0=P.min(0); x1,y1=P.max(0); w=x1-x0
    # refine on a crop around the face at full res
    m=0.6*w; box=(int(max(x0-m,0)),int(max(y0-m,0)),int(min(x1+m,W)),int(min(y1+m,H)))
    a=np.asarray(im.crop(box)); L=run(a)
    if L is not None: P=L[:,:2]*[box[2]-box[0],box[3]-box[1]]+[box[0],box[1]]; Z=L[:,2]*(box[2]-box[0])
    else: Z=best[:,2]*W
    # yaw estimate from nose tip vs cheek points
    nose=P[1]; l=P[234]; r=P[454]; yaw=(nose[0]-(l[0]+r[0])/2)/max(abs(r[0]-l[0]),1)
    res[k]={'P':P.tolist(),'Z':Z.tolist(),'facew':float(np.ptp(P[:,0])),'faceh':float(np.ptp(P[:,1])),'yawidx':float(yaw)}
    print(k,'face px w %.0f h %.0f  nose-offset %.2f'%(np.ptp(P[:,0]),np.ptp(P[:,1]),yaw))
json.dump(res,open('/tmp/claude-0/cohen/v7/lm_all.json','w'))
