# multi-view agreement filter -> object-frame mm point cloud
import numpy as np,json,sys,open3d as o3d,pycolmap
M=sys.argv[1]; s_mm=float(sys.argv[2]); vox=float(sys.argv[3]) if len(sys.argv)>3 else 0.75; minsrc=int(sys.argv[4]) if len(sys.argv)>4 else 3
z=np.load(M+'/'+(sys.argv[5] if len(sys.argv)>5 else 'dense_raw.npz'));P=z['P'];C=z['C'];S=z['S']
b=json.load(open(M+'/objbox.json'));n=np.array(b['n']);d=b['d'];A=np.array(b['axes']);c=np.array(b['c'])
p0=c-n*(c@n+d)
Q=((P-p0)@A.T)*s_mm   # mm, z = height above table
rec=pycolmap.Reconstruction(M+'/undist/sparse')
ims=sorted(rec.images.values(),key=lambda i:i.name)
CC=np.array([((im.projection_center()-p0)@A.T)*s_mm for im in ims])   # ref ri == index (step 1)
json.dump(dict(p0=p0.tolist(),A=A.tolist(),s_mm=s_mm),open(M+'/frame.json','w'))
key=np.floor(Q/vox).astype(np.int64); key-=key.min(0)
kk=(key[:,0]*100000+key[:,1])*100000+key[:,2]
# distinct sources per voxel
ks=np.unique(np.stack([kk,S.astype(np.int64)],1),axis=0)
uk,cnt=np.unique(ks[:,0],return_counts=True)
good=uk[cnt>=minsrc]
m=np.isin(kk,good)
print('raw',len(P),'kept by >=%d-view agreement'%minsrc,m.sum())
pc=o3d.geometry.PointCloud(o3d.utility.Vector3dVector(Q[m])); pc.colors=o3d.utility.Vector3dVector(C[m]/255.)
pc.normals=o3d.utility.Vector3dVector(CC[S[m]]-Q[m])   # temp: view vectors
pc=pc.voxel_down_sample(vox*0.5)
pc,_=pc.remove_statistical_outlier(20,2.0)
# drop table points (anything below 0.6 mm) -> these are table, not slide
pts=np.asarray(pc.points); keep=pts[:,2]>0.6
pc=pc.select_by_index(np.nonzero(keep)[0])
# largest cluster
lab=np.array(pc.cluster_dbscan(eps=vox*3,min_points=10))
big=np.bincount(lab[lab>=0]).argmax(); pc=pc.select_by_index(np.nonzero(lab==big)[0])
pts=np.asarray(pc.points)
print('final pts',len(pts),'extent mm',(pts.max(0)-pts.min(0)).round(1))
V=np.asarray(pc.normals).copy()
pc.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=vox*3,max_nn=30))
N=np.asarray(pc.normals); flip=(N*V).sum(1)<0; N[flip]*=-1; pc.normals=o3d.utility.Vector3dVector(N)
o3d.io.write_point_cloud(M+'/'+(sys.argv[6] if len(sys.argv)>6 else 'fused_mm.ply'),pc)
