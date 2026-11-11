# Give the photos the v3 solve did not place their own camera: SuperPoint+LightGlue matches to every solved photo's
# 3D points, then PnP. Writes poses (cam_from_world, in the sparse/0 world) and inlier counts.
import onnxruntime as ort,numpy as np,cv2,sys,json,pycolmap
S=sys.argv[1]; NAMES=sys.argv[2].split(','); SZ=1024
exec(open(S+'/scripts/holdout.py').read().split('build={im.name')[0].split('so=ort.SessionOptions()')[1].join(['so=ort.SessionOptions()',''])) if False else None
so=ort.SessionOptions(); so.intra_op_num_threads=4; sess=ort.InferenceSession(S+'/../models/sp_lg.onnx',so,providers=['CPUExecutionProvider'])
rec=pycolmap.Reconstruction(S+'/sparse/0'); cam=list(rec.cameras.values())[0]; D=pycolmap.Database.open(S+'/db.db')
src=open(S+'/scripts/holdout.py').read(); exec(src[src.index('def prep'):src.index('build={im.name')])
build={im.name:im for im in rec.images.values()}; bp={n:prep(S+'/build/'+n,S+'/bmask/'+n+'.png',False) for n in build}
pts={n:np.array([p.point3D_id if p.has_point3D() else -1 for p in im.points2D]) for n,im in build.items()}
out={}
for h in NAMES:
    I=cv2.imread(S+'/img/'+h+'.jpg'); hh,ww=I.shape[:2]
    c=pycolmap.Camera(cam.todict()) if ww==cam.width else pycolmap.Camera(model='OPENCV',width=ww,height=hh,params=[cam.params[0],cam.params[1],ww/2,hh/2,cam.params[4],cam.params[5],0,0])
    hp=prep(S+'/img/'+h+'.jpg',S+'/mask/'+h+'.png'); p2=[];p3=[];per={}
    for n,im in build.items():
        x=np.stack([hp[0],bp[n][0]])[:,None].astype(np.float32)/255
        kp,m,sc=sess.run(None,{'images':x}); m=m[sc>0.2]; k=0
        for _,i0,i1 in m:
            pid=pts[n][int(i1)]
            if pid>=0: p2.append([kp[0][i0,0]/hp[1]+hp[2],kp[0][i0,1]/hp[1]+hp[3]]); p3.append(rec.points3D[pid].xyz); k+=1
        per[n[:3]]=k
    ro=pycolmap.AbsolutePoseRefinementOptions(); ro.refine_focal_length=ww!=cam.width; ro.refine_extra_params=ww!=cam.width
    ans=pycolmap.estimate_and_refine_absolute_pose(np.array(p2,np.float64),np.array(p3,np.float64),c,refinement_options=ro) if len(p2)>=15 else None
    if ans is None: out[h]=dict(status='failed',matches=len(p2)); print(h,out[h]); continue
    T=ans['cam_from_world']; out[h]=dict(status='ok',matches=len(p2),inliers=int(ans['num_inliers']),R=T.rotation.matrix().tolist(),t=list(map(float,T.translation)),
        camera=dict(width=ww,height=hh,params=list(map(float,c.params))),top_links=sorted(per.items(),key=lambda x:-x[1])[:5])
    print(h,len(p2),int(ans['num_inliers']),out[h]['top_links'],flush=True)
json.dump(out,open(S+'/localized.json','w'),indent=1)
