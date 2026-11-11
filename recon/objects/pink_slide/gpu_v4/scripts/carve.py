# Outline check on the measured points: a real point of the slide must fall inside the slide's cut-out in every photo
# that frames it (it can be hidden behind other parts, but never outside the outline). Table, shadow and stray points
# fail this in the photos taken after the slide was moved. Only the photos allowed for this model are used.
import numpy as np,open3d as o3d,json,sys,cv2,pycolmap
W,CAMS,MASKS,FRAME,USE=sys.argv[1],sys.argv[2],sys.argv[3],sys.argv[4],sys.argv[5]   # USE: 'all' or comma list to exclude
FRAC=float(sys.argv[6]) if len(sys.argv)>6 else 0.9; DIL=int(sys.argv[7]) if len(sys.argv)>7 else 25
pc=o3d.io.read_point_cloud(W+'/fused_mm.ply'); P=np.asarray(pc.points)
fr=json.load(open(FRAME)); c0=np.array(fr['origin']);Ax=np.array(fr['axes']);mm=fr['mm_per_unit']; Xw=c0+(P/mm)@Ax
rec=pycolmap.Reconstruction(CAMS); excl=set() if USE=='all' else set(x+'.jpg' for x in USE.split(','))
inside=np.zeros(len(P),int); seen=np.zeros(len(P),int); per={}
for im in rec.images.values():
    if im.name in excl: continue
    cam=rec.cameras[im.camera_id]; T=im.cam_from_world().matrix(); Xc=Xw@T[:,:3].T+T[:,3]
    uv=np.asarray(cam.img_from_cam(Xc)); ok=(Xc[:,2]>0)&(uv[:,0]>=0)&(uv[:,1]>=0)&(uv[:,0]<cam.width)&(uv[:,1]<cam.height)
    m=cv2.imread(MASKS+'/'+im.name.replace('.jpg','.png'),0); m=cv2.dilate((m>0).astype(np.uint8),np.ones((DIL,DIL),np.uint8))
    ins=np.zeros(len(P),bool); ins[ok]=m[uv[ok,1].astype(int),uv[ok,0].astype(int)]>0
    seen+=ok; inside+=ins; per[im.name[:3]]=round(float(1-ins[ok].mean()),3) if ok.any() else None
keep=(seen>0)&(inside>=FRAC*seen)
print('points',len(P),'kept',int(keep.sum()),'removed %.1f%%'%(100*(1-keep.mean())))
pc2=pc.select_by_index(np.where(keep)[0]); o3d.io.write_point_cloud(W+'/fused_mm.ply',pc2)
o3d.io.write_point_cloud(W+'/fused_mm_precarve.ply',pc)
json.dump(dict(points=int(len(P)),kept=int(keep.sum()),frac=FRAC,dilate_px=DIL,photos_used=len(per),outside_share_per_photo=per),open(W+'/carve.json','w'),indent=1)
