import pycolmap,numpy as np,json,sys,cv2
W=sys.argv[1];k=sys.argv[2];M=f'{W}/m{k}'
rec=pycolmap.Reconstruction(M+'/undist/sparse');b=json.load(open(M+'/objbox.json'))
C0=np.array(b['c']);Ax=np.array(b['axes']);H=np.array(b['half'])
cs=np.array([[sx,sy,sz] for sx in(-1,1) for sy in(-1,1) for sz in(-1,1)])*H@Ax+C0
ims=sorted(rec.images.values(),key=lambda i:i.name);tiles=[]
for im in ims[::len(ims)//4][:4]:
    I=cv2.imread(M+'/undist/images/'+im.name);cam=rec.cameras[im.camera_id]
    T=im.cam_from_world().matrix();K=cam.calibration_matrix();q=(K@(T[:,:3]@cs.T+T[:,3:])).T;p=(q[:,:2]/q[:,2:]).astype(int)
    for a in range(8):
        for c in range(8):
            if bin(a^c).count('1')==1: cv2.line(I,tuple(p[a]),tuple(p[c]),(0,255,0),3)
    tiles.append(cv2.resize(I,(640,360)))
cv2.imwrite(M+'/box.jpg',np.vstack([np.hstack(tiles[:2]),np.hstack(tiles[2:])]))
