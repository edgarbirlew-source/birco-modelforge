import pycolmap,numpy as np,json,sys,cv2,os,glob,trimesh
W=sys.argv[1]; meshf=sys.argv[2]; out=sys.argv[3]; os.makedirs(out,exist_ok=True)
tm=trimesh.load(meshf,process=False,force='mesh'); Vmm=np.asarray(tm.vertices); F=np.asarray(tm.faces)
db=pycolmap.Database.open(W+'/db.db') if hasattr(pycolmap.Database,'open') else pycolmap.Database(W+'/db.db')
T10=np.array(json.load(open(W+'/m1_to_m0.json'))['T'])
sift=pycolmap.Sift(options=pycolmap.FeatureExtractionOptions(),device=pycolmap.Device.cpu)
res=[]
for vid,k in (('A','0'),('B','1')):
    rec=pycolmap.Reconstruction(W+'/sparse/'+k); fr=json.load(open(f'{W}/m{k}/frame.json'))
    p0=np.array(fr['p0']);Ax=np.array(fr['A']);s=fr['s_mm']
    X=Vmm if k=='0' else (np.c_[Vmm,np.ones(len(Vmm))]@np.linalg.inv(T10).T)[:,:3]
    Xw=p0+(X/s)@Ax
    tr={}
    for im in rec.images.values():
        num=int(im.name.split('_')[1][:4]); tr[num]=im
    cam=list(rec.cameras.values())[0]
    for f in sorted(glob.glob(f'{W}/holdout_in/{vid}/*.jpg')):
        name=os.path.basename(f); num=int(name.split('_')[1][:4])
        near=sorted(tr,key=lambda n:abs(n-num))[:6]
        g=cv2.imread(f,0).astype(np.float32)/255.
        kp,desc=sift.extract(g); kp=np.asarray(kp); desc=np.asarray(desc)
        if desc.max()>2: desc=desc/512.
        p2=[];p3=[]
        bf=cv2.BFMatcher(cv2.NORM_L2)
        for n in near:
            im=tr[n]; d2=np.asarray(db.read_descriptors(im.image_id).data).astype(np.float32)
            ids=np.array([p.point3D_id if p.has_point3D() else -1 for p in im.points2D])
            ok=ids>=0
            if ok.sum()<10: continue
            mt=bf.knnMatch((np.asarray(desc)*512).astype(np.float32),np.asarray(d2)[ok].astype(np.float32),k=2)
            sel=ids[ok]
            for m in mt:
                if len(m)==2 and m[0].distance<0.75*m[1].distance:
                    p2.append(kp[m[0].queryIdx,:2]); p3.append(rec.points3D[sel[m[0].trainIdx]].xyz)
        if len(p2)<20: res.append(dict(frame=name,status='not localised',matches=len(p2))); continue
        ans=pycolmap.estimate_and_refine_absolute_pose(np.array(p2,np.float64),np.array(p3,np.float64),cam)
        if ans is None: res.append(dict(frame=name,status='pose failed')); continue
        pose=ans['cam_from_world']; Tm=pose.matrix()
        Xc=Xw@Tm[:,:3].T+Tm[:,3]
        uv=np.array(cam.img_from_cam(Xc)) if False else None
        # distorted projection
        uv=np.array([cam.img_from_cam(x) for x in Xc[:, :]]) if len(Xc)<1 else cam.img_from_cam(Xc)
        uv=np.asarray(uv)
        I=cv2.imread(f); h,w=I.shape[:2]
        sil=np.zeros((h,w),np.uint8)
        tri=np.round(uv[F]*4).astype(np.int32)
        cv2.fillPoly(sil,list(tri),1,lineType=cv2.LINE_8,shift=2)
        mk=(cv2.imread(f'{W}/holdout_masks/{vid}/'+name.replace('.jpg','.png'),0)>0).astype(np.uint8)
        inter=(sil&mk).sum(); uni=(sil|mk).sum(); iou=inter/max(uni,1)
        # boundary distance (px)
        e1=cv2.Canny(sil*255,50,150)>0; e2=cv2.Canny(mk*255,50,150)>0
        dt2=cv2.distanceTransform((~e2).astype(np.uint8),cv2.DIST_L2,3); dt1=cv2.distanceTransform((~e1).astype(np.uint8),cv2.DIST_L2,3)
        bd=float(np.mean(np.r_[dt2[e1],dt1[e2]]))
        res.append(dict(frame=name,status='ok',inliers=int(ans['num_inliers']),iou=round(float(iou),4),edge_px=round(bd,2)))
        o=I.copy(); cs,_=cv2.findContours(mk,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cv2.drawContours(o,cs,-1,(0,255,0),3)
        cs,_=cv2.findContours(sil,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cv2.drawContours(o,cs,-1,(0,0,255),3)
        cv2.putText(o,f'{name} holdout IoU {iou:.3f}',(30,60),cv2.FONT_HERSHEY_SIMPLEX,1.5,(0,0,0),6); cv2.putText(o,f'{name} holdout IoU {iou:.3f}',(30,60),cv2.FONT_HERSHEY_SIMPLEX,1.5,(255,255,255),2)
        cv2.imwrite(f'{out}/{name}',cv2.resize(o,(960,540)))
        print(res[-1],flush=True)
ok=[r for r in res if r['status']=='ok']
summ=dict(n_holdout=len(res),n_localised=len(ok),iou_mean=float(np.mean([r['iou'] for r in ok])),iou_min=float(np.min([r['iou'] for r in ok])),edge_px_mean=float(np.mean([r['edge_px'] for r in ok])),frames=res)
json.dump(summ,open(out+'/holdout.json','w'),indent=1); print({k:v for k,v in summ.items() if k!='frames'})
