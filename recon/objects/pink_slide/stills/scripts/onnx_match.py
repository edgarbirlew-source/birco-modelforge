# Learned matching (DISK+LightGlue and SuperPoint+LightGlue, ONNX, CPU). Each photo: background greyed using the
# cut-out, cropped to the slide, fit in a SZ square. Keypoints of both detectors are pooled per photo.
import onnxruntime as ort,numpy as np,cv2,sys,os,pycolmap,itertools,time,shutil,json
S=sys.argv[1]; SZ=int(sys.argv[2]); KINDS=sys.argv[3].split(','); MOD=S+'/../models/'
so=ort.SessionOptions(); so.intra_op_num_threads=4
sess={k:ort.InferenceSession(MOD+{'disk':'disk_lg.onnx','sp':'sp_lg.onnx'}[k],so,providers=['CPUExecutionProvider']) for k in KINDS}
db=S+'/db.db'; D=pycolmap.Database.open(db); ims={im.name:im.image_id for im in D.read_all_images()}
prep={}
for n in sorted(ims):
    I=cv2.imread(S+'/build/'+n); M=cv2.imread(S+'/bmask/'+n+'.png',0)
    ys,xs=np.nonzero(M); x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max(); pad=int(0.05*max(x1-x0,y1-y0))
    x0=max(0,x0-pad);y0=max(0,y0-pad);x1=min(I.shape[1],x1+pad);y1=min(I.shape[0],y1+pad)
    J=I.copy(); J[M==0]=128; C=J[y0:y1,x0:x1]; s=SZ/max(C.shape[:2]); C=cv2.resize(C,(int(C.shape[1]*s),int(C.shape[0]*s)),interpolation=cv2.INTER_AREA)
    canvas=np.full((SZ,SZ,3),128,np.uint8); canvas[:C.shape[0],:C.shape[1]]=C
    prep[n]=dict(img=canvas,s=s,x0=x0,y0=y0,M=M)
def run(kind,a,b):
    A=prep[a]['img'];B=prep[b]['img']
    if kind=='disk': x=np.stack([A,B])[...,::-1].transpose(0,3,1,2).astype(np.float32)/255
    else: x=np.stack([cv2.cvtColor(A,cv2.COLOR_BGR2GRAY),cv2.cvtColor(B,cv2.COLOR_BGR2GRAY)])[:,None].astype(np.float32)/255
    kp,m,sc=sess[kind].run(None,{'images':np.ascontiguousarray(x)}); return kp,m,sc
kps={k:{} for k in sess}; allm={}; t=time.time(); names=sorted(ims)
pairs=list(itertools.combinations(names,2))
for pi,(a,b) in enumerate(pairs):
    for kind in sess:
        kp,m,sc=run(kind,a,b)
        for j,n in ((0,a),(1,b)):
            if n not in kps[kind]: kps[kind][n]=kp[j].copy()
        m=m[sc>0.2]
        allm.setdefault((a,b),[]).append((kind,m[:,1],m[:,2]))
    if pi%50==0: print(pi,len(pairs),round(time.time()-t),flush=True)
# pooled keypoints: disk first then sp
off={};XY={}
for n in names:
    P=[];o={}
    for kind in sess:
        o[kind]=sum(len(p) for p in P); k=kps[kind][n]; p=prep[n]
        P.append(np.stack([k[:,0]/p['s']+p['x0'],k[:,1]/p['s']+p['y0']],1))
    XY[n]=np.concatenate(P).astype(np.float32); off[n]=o
D.clear_matches(); D.clear_two_view_geometries(); D.clear_descriptors(); D.clear_keypoints()
for n in names: D.write_keypoints(ims[n],XY[n])
lines=[];stat={}
for (a,b),L in allm.items():
    mm=[]
    for kind,i0,i1 in L:
        i0=i0+off[a][kind]; i1=i1+off[b][kind]
        ok=[]
        for u,v in zip(i0,i1):
            pa=XY[a][u];pb=XY[b][v]
            ok.append(prep[a]['M'][int(pa[1]),int(pa[0])]>0 and prep[b]['M'][int(pb[1]),int(pb[0])]>0)
        mm.append(np.stack([i0,i1],1)[np.array(ok,bool)] if len(ok) else np.zeros((0,2),int))
    mm=np.concatenate(mm).astype(np.uint32)
    if len(mm)>=15: D.write_matches(ims[a],ims[b],mm); lines.append(f'{a} {b}'); stat[f'{a[:3]}-{b[:3]}']=len(mm)
D.close(); open(S+'/onnx_pairs.txt','w').write('\n'.join(lines)); json.dump(stat,open(S+'/onnx_matches.json','w'))
print('pairs with matches',len(lines),round(time.time()-t),flush=True)
pycolmap.verify_matches(db,S+'/onnx_pairs.txt')
shutil.rmtree(S+'/sparse',ignore_errors=True); os.makedirs(S+'/sparse')
o=pycolmap.IncrementalPipelineOptions(); o.min_model_size=3; o.mapper.abs_pose_min_num_inliers=12; o.mapper.abs_pose_min_inlier_ratio=0.15; o.mapper.init_min_num_inliers=50; o.mapper.init_min_tri_angle=6; o.mapper.filter_min_tri_angle=1.0; o.mapper.abs_pose_max_error=8; o.triangulation.min_angle=1.0
recs=pycolmap.incremental_mapping(db,S+'/build',S+'/sparse',options=o)
for k,r in recs.items(): print(k,r.num_reg_images(),r.num_points3D(),round(r.compute_mean_reprojection_error(),3),sorted(i.name[:3] for i in r.images.values()),flush=True)
