# Fuse plane-sweep depth maps: a pixel's 3D point is kept only if at least MINAG OTHER photos' depth maps agree
# with it (within TOL relative depth) where it lands inside their slide cut-out. Output in mm, frame: z = up from
# the table of placement P00-P07, x = slide length.
import numpy as np,cv2,glob,json,sys,os,open3d as o3d
S=sys.argv[1]; SCORE=float(sys.argv[2]); TOL=float(sys.argv[3]); MINAG=int(sys.argv[4])
ONLY=None if sys.argv[5]=='all' else set(sys.argv[5].split(',')); SKIP=set(sys.argv[6].split(',')) if sys.argv[6]!='none' else set(); OUT=sys.argv[7]
CORR=json.load(open(sys.argv[8])) if len(sys.argv)>8 else {}
sc=json.load(open(S+'/scale.json')); mm=sc['mm_per_model_unit']; n=np.array(sc['plane_n']); d=sc['plane_d']
OBJ=np.load(S+'/obj_sparse.npy')
if np.median(OBJ@n+d)<0: n,d=-n,-d
c=OBJ.mean(0); c0=c-n*(c@n+d)
_,_,Vt=np.linalg.svd(OBJ-c,full_matrices=False); x=Vt[0]-n*(Vt[0]@n); x/=np.linalg.norm(x); y=np.cross(n,x); Ax=np.stack([x,y,n])
json.dump(dict(origin=c0.tolist(),axes=Ax.tolist(),mm_per_unit=mm),open(S+'/frame.json','w'))
V={}
for f in sorted(glob.glob(S+'/depth/*.npz')):
    k=os.path.basename(f)[:3]
    if (ONLY and k not in ONLY) or k in SKIP: continue
    z=np.load(f); D=z['depth']; h,w=D.shape
    m=cv2.resize(cv2.imread(S+'/umask/'+k+'.png',0),(w,h),interpolation=cv2.INTER_NEAREST)>0
    ok=m&(z['score']>SCORE)&~z['edge']
    I=cv2.resize(cv2.imread(S+'/undist/images/'+k+'.jpg'),(w,h),interpolation=cv2.INTER_AREA)
    Rc=np.array(CORR['R']) if k in CORR.get('photos',[]) else np.eye(3); tc=np.array(CORR['t']) if k in CORR.get('photos',[]) else np.zeros(3)
    R=z['R']@Rc.T; t=z['t']-R@tc   # corrected camera: x_cam = R_old (Rc^T (X - tc)) + t_old
    V[k]=dict(D=np.where(ok,D,np.nan),m=m,K=z['K'],R=R,t=t,I=I,C=-R.T@t)
allP=[];allC=[];allN=[];log={}
for k,A in V.items():
    vv,uu=np.nonzero(~np.isnan(A['D'])); zz=A['D'][vv,uu]
    Pc=(np.linalg.inv(A['K'])@np.stack([uu*zz,vv*zz,zz])).T; Pw=(Pc-A['t'])@A['R']
    agree=np.zeros(len(Pw),int); sumP=Pw.copy(); cnt=np.ones(len(Pw))
    for j,B in V.items():
        if j==k: continue
        q=(Pw@B['R'].T+B['t']); zb=q[:,2]; p=q@B['K'].T; u=np.round(p[:,0]/p[:,2]).astype(int); v=np.round(p[:,1]/p[:,2]).astype(int)
        h,w=B['D'].shape; inn=(zb>0)&(u>=0)&(u<w)&(v>=0)&(v<h)
        db=np.full(len(Pw),np.nan); db[inn]=B['D'][v[inn],u[inn]]
        a=np.abs(db-zb)<TOL*zb
        agree+=a
        # average with the agreeing view's point (along that view's ray)
        if a.any():
            r=np.c_[u[a],v[a],np.ones(a.sum())]*db[a][:,None]; Pb=(r@np.linalg.inv(B['K']).T-B['t'])@B['R']; sumP[a]+=Pb; cnt[a]+=1
    keep=agree>=MINAG; P=sumP[keep]/cnt[keep][:,None]
    allP.append(P); allC.append(A['I'][vv[keep],uu[keep]][:,::-1]/255.); allN.append(np.repeat(A['C'][None],keep.sum(),0)-P)
    log[k]=dict(depth_pixels=int(len(Pw)),kept=int(keep.sum())); print(k,len(Pw),keep.sum(),flush=True)
P=np.concatenate(allP); Cc=np.concatenate(allC); N=np.concatenate(allN)
Q=((P-c0)@Ax.T)*mm; NQ=N@Ax.T
pc=o3d.geometry.PointCloud(o3d.utility.Vector3dVector(Q)); pc.colors=o3d.utility.Vector3dVector(Cc); pc.normals=o3d.utility.Vector3dVector(NQ)
pc=pc.voxel_down_sample(0.4); pc,_=pc.remove_statistical_outlier(20,2.0)
lab=np.array(pc.cluster_dbscan(eps=2.0,min_points=10)); big=np.bincount(lab[lab>=0]).argmax(); pc=pc.select_by_index(np.nonzero(lab==big)[0])
Vv=np.asarray(pc.normals).copy(); pc.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=2.5,max_nn=40))
Nn=np.asarray(pc.normals); Nn[(Nn*Vv).sum(1)<0]*=-1; pc.normals=o3d.utility.Vector3dVector(Nn)
pts=np.asarray(pc.points); print('final',len(pts),'extent mm',np.ptp(pts,0).round(1),'z range',pts[:,2].min().round(1),pts[:,2].max().round(1))
o3d.io.write_point_cloud(S+'/'+OUT+'.ply',pc); json.dump(dict(score=SCORE,tol=TOL,min_agree=MINAG,per_photo=log,final_points=len(pts),correction=CORR),open(S+'/'+OUT+'.json','w'),indent=1)
