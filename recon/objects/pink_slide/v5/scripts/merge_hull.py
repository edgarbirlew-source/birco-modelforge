# Measured points where we have them + points from the outline/depth solid everywhere else -> one oriented cloud.
import numpy as np,open3d as o3d,trimesh,sys
from scipy.spatial import cKDTree
W=sys.argv[1]; GAP=float(sys.argv[2]) if len(sys.argv)>2 else 1.5
z=np.load(W+'/hull.npz'); tm=trimesh.Trimesh(z['V'],z['F'],process=True); tm.fix_normals()
om=o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(tm.vertices),o3d.utility.Vector3iVector(tm.faces)).filter_smooth_taubin(number_of_iterations=30)
om.compute_vertex_normals(); H=np.asarray(om.vertices); HN=np.asarray(om.vertex_normals)
if np.mean(((H-H.mean(0))*HN).sum(1))<0: HN=-HN     # outward
pc=o3d.io.read_point_cloud(W+'/merged_mm.ply'); P=np.asarray(pc.points); N=np.asarray(pc.normals); C=np.asarray(pc.colors)
d,_=cKDTree(P).query(H,k=1); add=d>GAP
# measured normals: orient outward using the solid's normal nearby
_,j=cKDTree(H).query(P,k=1); flip=(N*HN[j]).sum(1)<0; N[flip]*=-1
P2=np.r_[P,H[add]]; N2=np.r_[N,HN[add]]; C2=np.r_[C,np.tile([[0.15,0.45,1.0]],(int(add.sum()),1))]
out=o3d.geometry.PointCloud(o3d.utility.Vector3dVector(P2)); out.normals=o3d.utility.Vector3dVector(N2); out.colors=o3d.utility.Vector3dVector(C2)
o3d.io.write_point_cloud(W+'/merged_hull_mm.ply',out)
np.save(W+'/measured_pts.npy',P)
print('measured',len(P),'outline-solid points added',int(add.sum()),'of',len(H))
