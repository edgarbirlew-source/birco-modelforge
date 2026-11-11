# Silhouette check: draw the frozen v3 mesh from each solved camera and compare with that photo's cut-out (IoU).
import numpy as np,cv2,json,sys,pycolmap
S=sys.argv[1]; rec=pycolmap.Reconstruction(S+'/'+sys.argv[2])
fr=json.load(open(S+'/frame.json')); c0=np.array(fr['origin']);Ax=np.array(fr['axes']);mm=fr['mm_per_unit']
z=np.load(S+'/mesh_dec.npz'); V=z['V'];F=z['F']; Xw=c0+(V/mm)@Ax
def sil(im):
    cam=rec.cameras[im.camera_id]; T=im.cam_from_world().matrix(); Xc=Xw@T[:,:3].T+T[:,3]
    uv=np.asarray(cam.img_from_cam(Xc)); h,w=cam.height,cam.width; s=np.zeros((h,w),np.uint8)
    ok=(Xc[:,2]>1e-6)[F].all(1); cv2.fillPoly(s,list(np.round(uv[F[ok]]*4).astype(np.int32)),1,shift=2); return s
out={}
for im in sorted(rec.images.values(),key=lambda i:i.name):
    m=(cv2.imread(S+'/mask/'+im.name.replace('.jpg','.png'),0)>0).astype(np.uint8); s=sil(im)
    if s.shape!=m.shape: s=cv2.resize(s,(m.shape[1],m.shape[0]),interpolation=cv2.INTER_NEAREST)
    out[im.name[:3]]=round(float((s&m).sum()/max((s|m).sum(),1)),3)
print(out)
