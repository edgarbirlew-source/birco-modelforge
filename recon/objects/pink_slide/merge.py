import open3d as o3d,numpy as np,json,sys
W=sys.argv[1]
a=o3d.io.read_point_cloud(W+'/m0/fused_mm.ply'); b=o3d.io.read_point_cloud(W+'/m1/fused_mm.ply')
A=np.asarray(a.points);B=np.asarray(b.points)
ea=np.percentile(A,99,0)-np.percentile(A,1,0); eb=np.percentile(B,99,0)-np.percentile(B,1,0)
s0=np.median(ea/eb); print('extent A',ea.round(1),'B (units)',eb.round(3),'init scale',s0)
ad=a.voxel_down_sample(1.5); ad.estimate_normals(o3d.geometry.KDTreeSearchParamHybrid(radius=5,max_nn=30))
reg=o3d.pipelines.registration
best=None
ca=np.array([*(np.percentile(A,99,0)+np.percentile(A,1,0))[:2]/2,0]); cb=np.array([*(np.percentile(B,99,0)+np.percentile(B,1,0))[:2]/2,0])
for sc in np.arange(0.80,1.21,0.04)*s0:
  bd=o3d.geometry.PointCloud(b).voxel_down_sample(1.5/sc)
  for ang in np.radians(np.arange(0,360,20)):
    R=np.array([[np.cos(ang),-np.sin(ang),0],[np.sin(ang),np.cos(ang),0],[0,0,1]])
    T=np.eye(4); T[:3,:3]=R*sc; T[:3,3]=ca-(R*sc)@cb
    for th in (10,5,2.5):
        r=reg.registration_icp(bd,ad,th,T,reg.TransformationEstimationPointToPoint(False),reg.ICPConvergenceCriteria(max_iteration=40)); T=r.transformation
    if best is None or r.fitness>best[0].fitness: best=(r,sc,ang)
r,sc,ang=best; print('coarse best scale',sc,'yaw',np.degrees(ang),'fit',r.fitness)
# refine scale finely around best with rigid ICP
T=r.transformation
for it in range(3):
  for th in (2.5,1.5):
    rr=reg.registration_icp(o3d.geometry.PointCloud(b).voxel_down_sample(1.0),ad,th,T,reg.TransformationEstimationPointToPoint(True),reg.ICPConvergenceCriteria(max_iteration=60)); T=rr.transformation
best=rr
T=best.transformation; sc=np.cbrt(np.linalg.det(T[:3,:3]))
print('B->A scale',sc,'fitness',best.fitness,'rmse mm',best.inlier_rmse)
json.dump(dict(T=T.tolist(),scale=float(sc),fitness=best.fitness,rmse=best.inlier_rmse),open(W+'/m1_to_m0.json','w'))
b.transform(T)
# overlap stats: how far B points are from A (agreement of two independent rings)
dist=np.asarray(b.compute_point_cloud_distance(a))
print('B->A distance mm: median %.2f p90 %.2f'%(np.median(dist),np.percentile(dist,90)))
pts=np.vstack([A,np.asarray(b.points)]); col=np.vstack([np.asarray(a.colors),np.asarray(b.colors)]); nrm=np.vstack([np.asarray(a.normals),np.asarray(b.normals)])
m=o3d.geometry.PointCloud(o3d.utility.Vector3dVector(pts)); m.colors=o3d.utility.Vector3dVector(col); m.normals=o3d.utility.Vector3dVector(nrm)
m=m.voxel_down_sample(0.4)
o3d.io.write_point_cloud(W+'/merged_mm.ply',m); print('merged pts',len(m.points), 'extent',(np.asarray(m.points).max(0)-np.asarray(m.points).min(0)).round(1))
