# Solid shape from all photos: start from a voxel block around the slide, then
#  1) outline carving: drop a voxel that falls outside the slide's cut-out in more than ALLOW photos that frame it;
#  2) depth carving: drop a voxel when >= 2 photos measured surface clearly BEHIND it (they saw through that spot).
# What is left agrees with every outline and every measured depth. Its surface fills what depth could not measure.
import numpy as np,json,sys,glob,cv2,pycolmap,os
from skimage import measure
SP,OUTW,EXCL=sys.argv[1],sys.argv[2],sys.argv[3]; VOX=float(sys.argv[4]) if len(sys.argv)>4 else 0.6
ALLOW=int(sys.argv[5]) if len(sys.argv)>5 else 2; TOLMM=float(sys.argv[6]) if len(sys.argv)>6 else 2.0
S=SP+'/stills'; os.makedirs(OUTW,exist_ok=True); excl=set() if EXCL=='none' else set(x+'.jpg' for x in EXCL.split(','))
fr=json.load(open(S+'/frame.json')); c0=np.array(fr['origin']);Ax=np.array(fr['axes']);mm=fr['mm_per_unit']
import open3d as o3d
P=np.asarray(o3d.io.read_point_cloud(OUTW+'/fused_mm_precarve.ply').points) if os.path.exists(OUTW+'/fused_mm_precarve.ply') else None
lo=np.array([-115.,-55.,-50.]); hi=np.array([115.,55.,50.])
if P is not None: lo=np.percentile(P,0.5,0)-12; hi=np.percentile(P,99.5,0)+12
g=[np.arange(lo[i],hi[i],VOX) for i in range(3)]; shape=tuple(len(x) for x in g)
G=np.stack(np.meshgrid(*g,indexing='ij'),-1).reshape(-1,3); Xw=c0+(G/mm)@Ax
print('grid',shape,len(G),flush=True)
out_cnt=np.zeros(len(G),np.int16); empty_cnt=np.zeros(len(G),np.int16); seen_cnt=np.zeros(len(G),np.int16)
rec=pycolmap.Reconstruction(SP+'/fullres_sparse')
for im in rec.images.values():
    if im.name in excl: continue
    cam=rec.cameras[im.camera_id]; T=im.cam_from_world().matrix()
    m=cv2.imread(SP+'/gpujob/mask/'+im.name.replace('.jpg','.png'),0); m=cv2.dilate((m>0).astype(np.uint8),np.ones((15,15),np.uint8))
    for s in range(0,len(G),4_000_000):
        X=Xw[s:s+4_000_000]; Xc=X@T[:,:3].T+T[:,3]; uv=np.asarray(cam.img_from_cam(Xc))
        ok=(Xc[:,2]>0)&(uv[:,0]>=0)&(uv[:,1]>=0)&(uv[:,0]<cam.width)&(uv[:,1]<cam.height)
        idx=np.where(ok)[0]; ins=m[uv[idx,1].astype(int),uv[idx,0].astype(int)]>0
        out_cnt[s+idx[~ins]]+=1
# depth carving with the GPU depth maps (undistorted pinhole cameras)
dr=pycolmap.Reconstruction(SP+'/gpuout3/dense_sparse'); by={i.name:i for i in dr.images.values()}
tol=TOLMM/mm
for f in sorted(glob.glob(SP+'/gpuout3/depth_part*.npz')):
    z=np.load(f)
    for n in [k for k in z.files if '|' not in k]:
        if n in excl or n not in by: continue
        D=z[n].astype(np.float32); x0,y0,x1,y1=z[n+'|box']; im=by[n]; cam=dr.cameras[im.camera_id]; T=im.cam_from_world().matrix()
        for s in range(0,len(G),4_000_000):
            X=Xw[s:s+4_000_000]; Xc=X@T[:,:3].T+T[:,3]; uv=np.asarray(cam.img_from_cam(Xc))
            u=uv[:,0]-x0; v=uv[:,1]-y0
            ok=(Xc[:,2]>0)&(u>=0)&(v>=0)&(u<x1-x0)&(v<y1-y0); idx=np.where(ok)[0]
            d=D[v[idx].astype(int),u[idx].astype(int)]
            seen=(d>0)&(d>Xc[idx,2]+tol)
            seen_cnt[s+idx[d>0]]+=1
            empty_cnt[s+idx[seen]]+=1
        print(n,flush=True)
np.savez(OUTW+"/hull_counts.npz",o=out_cnt,e=empty_cnt,v=seen_cnt,shape=np.array(shape),lo=lo)
print("out<=allow",int((out_cnt<=ALLOW).sum()),"empty<2",int((empty_cnt<2).sum()),"out hist",np.bincount(out_cnt)[:8])
solid=(out_cnt<=ALLOW)&~((empty_cnt>=3)&(empty_cnt>=0.4*seen_cnt))
V=solid.reshape(shape).astype(np.float32)
from scipy import ndimage
lab,nl=ndimage.label(V>0); sz=ndimage.sum(V>0,lab,range(1,nl+1)); V=(lab==1+np.argmax(sz)).astype(np.float32)
V=ndimage.gaussian_filter(V,1.0)
verts,faces,_,_=measure.marching_cubes(V,0.5,spacing=(VOX,VOX,VOX))
verts+=lo
np.savez(OUTW+'/hull.npz',V=verts,F=faces)
print('solid voxels',int(solid.sum()),'mesh',len(verts),len(faces),'bbox',(verts.max(0)-verts.min(0)).round(1))
