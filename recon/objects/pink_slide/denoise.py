import numpy as np,open3d as o3d,sys,json
from scipy.spatial import cKDTree
W=sys.argv[1]; k=int(sys.argv[2]); iters=int(sys.argv[3])
pc=o3d.io.read_point_cloud(W+'/m0/'+(sys.argv[4] if len(sys.argv)>4 else 'fused_mm.ply')).voxel_down_sample(0.5)
P0=np.asarray(pc.points).copy(); P=P0.copy(); N0=np.asarray(pc.normals).copy()
for it in range(iters):
    t=cKDTree(P); d,idx=t.query(P,k=k,workers=4)
    out=np.empty_like(P); nrm=np.empty_like(P)
    for s in range(0,len(P),200000):
        nb=P[idx[s:s+200000]]; w=np.exp(-(d[s:s+200000]/ (d[s:s+200000,-1:]+1e-9))**2*2)[...,None]
        mu=(nb*w).sum(1)/w.sum(1); X=(nb-mu[:,None])*np.sqrt(w)
        cov=np.einsum('nki,nkj->nij',X,X); ev,evec=np.linalg.eigh(cov); n=evec[:,:,0]
        p=P[s:s+200000]; out[s:s+200000]=p-((p-mu)*n).sum(1)[:,None]*n; nrm[s:s+200000]=n
    P=out
mv=np.linalg.norm(P-P0,axis=1)
print('point move mm: median %.2f p95 %.2f max %.2f'%(np.median(mv),np.percentile(mv,95),mv.max()))
flip=(nrm*N0).sum(1)<0; nrm[flip]*=-1
pc.points=o3d.utility.Vector3dVector(P); pc.normals=o3d.utility.Vector3dVector(nrm)
o3d.io.write_point_cloud(W+'/merged_mm.ply',pc)
json.dump(dict(k=k,iters=iters,move_median_mm=float(np.median(mv)),move_p95_mm=float(np.percentile(mv,95))),open(W+'/denoise.json','w'))
