import open3d as o3d,numpy as np,json,sys,trimesh
W=sys.argv[1]; depth=int(sys.argv[2]) if len(sys.argv)>2 else 10
pc=o3d.io.read_point_cloud(W+'/merged_hull_mm.ply')
N=np.asarray(pc.normals); N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12; pc.normals=o3d.utility.Vector3dVector(N)
mesh,dens=o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(pc,depth=depth,scale=1.1,linear_fit=False)
V=np.asarray(mesh.vertices); F=np.asarray(mesh.triangles)
kd=o3d.geometry.KDTreeFlann(pc); P=np.asarray(pc.points); C=np.asarray(pc.colors)
dist=np.zeros(len(V)); col=np.zeros((len(V),3))
for i,v in enumerate(V):
    k,idx,d2=kd.search_knn_vector_3d(v,4); dist[i]=np.sqrt(d2[0]); col[i]=C[idx].mean(0)
MEAS=1.0; KEEP=float(sys.argv[5]) if len(sys.argv)>5 else 6.0
# drop invented surface far from any measured point, and anything under the table
keepv=(dist<=KEEP)
keepf=keepv[F].all(1)
F=F[keepf]
tm=trimesh.Trimesh(V,F,process=False); tm.remove_unreferenced_vertices()
# map attributes
used=np.unique(F); remap=-np.ones(len(V),int); remap[used]=np.arange(len(used))
V2=V[used]; D2=dist[used]; C2=col[used]; F2=remap[F]
tm=trimesh.Trimesh(V2,F2,process=False)
parts=tm.split(only_watertight=False)
parts=sorted(parts,key=lambda p:-len(p.faces)); print('pieces',len(parts),[len(p.faces) for p in parts[:4]])
tm=parts[0]
import fast_simplification
target=int(sys.argv[3]) if len(sys.argv)>3 else 95000
v,f=fast_simplification.simplify(np.asarray(tm.vertices,np.float32),np.asarray(tm.faces),target_count=target)
tm=trimesh.Trimesh(v,f,process=True)
v0=np.asarray(tm.vertices).copy()
NT=int(sys.argv[4]) if len(sys.argv)>4 else 0
if NT:
    om=o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(np.asarray(tm.vertices,np.float64)),o3d.utility.Vector3iVector(np.asarray(tm.faces,np.int32)))
    om=om.filter_smooth_taubin(number_of_iterations=NT)
    tm=trimesh.Trimesh(np.asarray(om.vertices),np.asarray(om.triangles),process=False)
smv=np.linalg.norm(np.asarray(tm.vertices)-v0,axis=1); print('taubin move mm median %.2f p95 %.2f max %.2f'%(np.median(smv),np.percentile(smv,95),smv.max()))
V2=np.asarray(tm.vertices);F2=np.asarray(tm.faces)
MP=np.load(W+'/measured_pts.npy'); mpc=o3d.geometry.PointCloud(o3d.utility.Vector3dVector(MP)); kdm=o3d.geometry.KDTreeFlann(mpc)
D2=np.zeros(len(V2));C2=np.zeros((len(V2),3))
for i,vv in enumerate(V2):
    k,idx,d2=kd.search_knn_vector_3d(vv,6); D2[i]=np.sqrt(d2[0]); C2[i]=C[idx].mean(0)
# face-level: measured if centroid AND all corners within MEAS of a measured point
cen=V2[F2].mean(1); Dc=np.array([np.sqrt(kdm.search_knn_vector_3d(c,1)[2][0]) for c in cen])
Dm=np.array([np.sqrt(kdm.search_knn_vector_3d(v,1)[2][0]) for v in V2]); D2=Dm
fm=(Dc<=MEAS)&(D2[F2].max(1)<=MEAS*1.5)
fa=tm.area_faces
stats=dict(faces=int(len(F2)),verts=int(len(V2)),area_mm2=float(fa.sum()),measured_area_pct=round(float(100*fa[fm].sum()/fa.sum()),1),filled_area_pct=round(float(100*fa[~fm].sum()/fa.sum()),1),meas_threshold_mm=MEAS,keep_threshold_mm=KEEP,bbox_mm=(V2.max(0)-V2.min(0)).round(1).tolist(),points=int(len(P)),taubin_iters=NT,taubin_move_p95_mm=float(np.percentile(smv,95)))
print(stats)
json.dump(stats,open(W+'/mesh_v5_stats.json','w'),indent=1)
np.savez(W+'/mesh_v5.npz',V=V2,F=F2,D=D2,C=C2,FM=fm)
