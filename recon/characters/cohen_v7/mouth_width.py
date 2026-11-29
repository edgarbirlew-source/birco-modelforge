# mouth width / face width per frame in the video, from MediaPipe landmarks
import numpy as np,cv2,glob,mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
WD='/tmp/claude-0/cohen/v8/clip/'; fs=sorted(glob.glob(WD+'frames/*.jpg'))
o=vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path='/tmp/claude-0/dl/mp/face_landmarker.task'),num_faces=1,running_mode=vision.RunningMode.VIDEO)
det=vision.FaceLandmarker.create_from_options(o); out=[]
for i,f in enumerate(fs):
    im=cv2.imread(f); h,w=im.shape[:2]
    r=det.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB,data=cv2.cvtColor(im,cv2.COLOR_BGR2RGB)),int(i*1000/30))
    if not r.face_landmarks: out.append(np.full((478,3),np.nan)); continue
    out.append(np.array([[p.x*w,p.y*h,p.z*w] for p in r.face_landmarks[0]]))
np.save(WD+'lm.npy',np.array(out))
