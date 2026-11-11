# Honest test: each held-out photo (never used for cameras, depth or mesh) gets its own camera by matching it
# (SuperPoint+LightGlue) to the build photos' solved 3D points, PnP. The frozen mesh is drawn from that camera and its
# outline compared with the photo's cut-out.
import onnxruntime as ort,numpy as np,cv2,sys,os,json,pycolmap
S=sys.argv[1]; meshz=sys.argv[2]; out=sys.argv[3]; HO=sys.argv[4].split(','); os.makedirs(S+'/'+out,exist_ok=True); SZ=1024
so=ort.SessionOptions(); so.intra_op_num_threads=4; sess=ort.InferenceSession(S+'/../models/sp_lg.onnx',so,providers=['CPUExecutionProvider'])
rec=pycolmap.Reconstruction(S+'/sparse/0'); cam=list(rec.cameras.values())[0]
D=pycolmap.Database.open(S+'/db.db')
fr=json.load(open(S+'/frame.json')); c0=np.array(fr['origin']);Ax=np.array(fr['axes']);mm=fr['mm_per_unit']
z=np.load(S+'/'+meshz); V=z['V'];F=z['F']; Xw=c0+(V/mm)@Ax
def prep(path,mpath,dil=True):
    I=cv2.imread(path); M=cv2.imread(mpath,0)
    if dil: M=cv2.dilate(M,np.ones((9,9),np.uint8))
    ys,xs=np.nonzero(M); x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max(); pad=int(0.05*max(x1-x0,y1-y0))
    x0=max(0,x0-pad);y0=max(0,y0-pad);x1=min(I.shape[1],x1+pad);y1=min(I.shape[0],y1+pad)
    J=I.copy(); J[M==0]=128; C=J[y0:y1,x0:x1]; s=SZ/max(C.shape[:2]); C=cv2.resize(C,(int(C.shape[1]*s),int(C.shape[0]*s)),interpolation=cv2.INTER_AREA)
    cv=np.full((SZ,SZ,3),128,np.uint8); cv[:C.shape[0],:C.shape[1]]=C; return cv2.cvtColor(cv,cv2.COLOR_BGR2GRAY),s,x0,y0
build={im.name:im for im in rec.images.values()}; bp={n:prep(S+'/build/'+n,S+'/bmask/'+n+'.png',False) for n in build}
res=[]
for h in HO:
    hp=prep(S+'/img/'+h+'.jpg',S+'/mask/'+h+'.png'); p2=[];p3=[]
    for n,im in build.items():
        x=np.stack([hp[0],bp[n][0]])[:,None].astype(np.float32)/255
        kp,m,sc=sess.run(None,{'images':x}); m=m[sc>0.2]
        dbk=D.read_keypoints(im.image_id)[:,:2]; kb=kp[1]; kb=np.c_[kb[:,0]/bp[n][1]+bp[n][2],kb[:,1]/bp[n][1]+bp[n][3]]
        if len(dbk)!=len(kb) or np.abs(dbk-kb).max()>0.5: print('keypoint mismatch',n,np.abs(dbk-kb).max()); continue
        for _,i0,i1 in m:
            p=im.points2D[int(i1)]
            if p.has_point3D(): p2.append([kp[0][i0,0]/hp[1]+hp[2],kp[0][i0,1]/hp[1]+hp[3]]); p3.append(rec.points3D[p.point3D_id].xyz)
    if len(p2)<15: res.append(dict(photo=h,status='not localised',matches=len(p2))); print(res[-1]); continue
    ans=pycolmap.estimate_and_refine_absolute_pose(np.array(p2,np.float64),np.array(p3,np.float64),cam)
    if ans is None: res.append(dict(photo=h,status='pose failed',matches=len(p2))); print(res[-1]); continue
    Tm=ans['cam_from_world'].matrix(); Xc=Xw@Tm[:,:3].T+Tm[:,3]; uv=np.asarray(cam.img_from_cam(Xc),float)
    I=cv2.imread(S+'/img/'+h+'.jpg'); hh,ww=I.shape[:2]; sil=np.zeros((hh,ww),np.uint8)
    okv=(Xc[:,2]>1e-6)&np.all(np.abs(uv)<4*ww,axis=1); okf=okv[F].all(1)
    # one triangle at a time: a single fillPoly over overlapping triangles uses even-odd fill and punches holes
    for tri in np.round(uv[F[okf]]*4).astype(np.int32): cv2.fillConvexPoly(sil,tri,1,lineType=cv2.LINE_8,shift=2)
    mk=(cv2.imread(S+'/mask/'+h+'.png',0)>0).astype(np.uint8)
    iou=(sil&mk).sum()/max((sil|mk).sum(),1)
    e1=cv2.Canny(sil*255,50,150)>0; e2=cv2.Canny(mk*255,50,150)>0
    dt2=cv2.distanceTransform((~e2).astype(np.uint8),cv2.DIST_L2,3); dt1=cv2.distanceTransform((~e1).astype(np.uint8),cv2.DIST_L2,3)
    bd=float(np.mean(np.r_[dt2[e1],dt1[e2]]))
    res.append(dict(photo=h,status='ok',matches=len(p2),inliers=int(ans['num_inliers']),iou=round(float(iou),4),edge_px=round(bd,2)))
    o=I.copy(); cs,_=cv2.findContours(mk,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cv2.drawContours(o,cs,-1,(0,255,0),3)
    cs,_=cv2.findContours(sil,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); cv2.drawContours(o,cs,-1,(0,0,255),3)
    for col,th in (((0,0,0),6),((255,255,255),2)): cv2.putText(o,f'{h} held out  IoU {iou:.3f}',(30,60),cv2.FONT_HERSHEY_SIMPLEX,1.5,col,th)
    cv2.imwrite(f'{S}/{out}/{h}.jpg',cv2.resize(o,(800,600))); print(res[-1],flush=True)
ok=[r for r in res if r['status']=='ok']
summ=dict(n_holdout=len(res),n_localised=len(ok),iou_mean=float(np.mean([r['iou'] for r in ok])) if ok else None,iou_min=float(np.min([r['iou'] for r in ok])) if ok else None,photos=res)
json.dump(summ,open(f'{S}/{out}/holdout.json','w'),indent=1); print({k:v for k,v in summ.items() if k!='photos'})
ims=[cv2.imread(f'{S}/{out}/{r["photo"]}.jpg') for r in ok]
if ims:
    while len(ims)%3: ims.append(np.full_like(ims[0],255))
    cv2.imwrite(f'{S}/{out}/holdout_sheet.jpg',np.vstack([np.hstack(ims[i:i+3]) for i in range(0,len(ims),3)]))
