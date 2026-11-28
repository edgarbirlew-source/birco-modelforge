import sys, numpy as np, mediapipe as mp, json
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
def landmarker(video=False):
    o=vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path='/home/claude/work/models/face_landmarker.task'),
        output_face_blendshapes=True, output_facial_transformation_matrixes=True, num_faces=1,
        running_mode=vision.RunningMode.VIDEO if video else vision.RunningMode.IMAGE)
    return vision.FaceLandmarker.create_from_options(o)
def detect(det, rgb, ts=None):
    im=mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
    r=det.detect_for_video(im, ts) if ts is not None else det.detect(im)
    if not r.face_landmarks: return None
    h,w=rgb.shape[:2]
    L=np.array([[p.x*w,p.y*h,p.z*w] for p in r.face_landmarks[0]])
    bs={c.category_name:c.score for c in r.face_blendshapes[0]}
    M=np.array(r.facial_transformation_matrixes[0])
    return L,bs,M
