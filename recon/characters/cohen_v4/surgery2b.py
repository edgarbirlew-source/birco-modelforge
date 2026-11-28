import trimesh, numpy as np, pymeshlab, sys, scipy.sparse as sp
from scipy.spatial import cKDTree
D='/tmp/claude-0/cohen/v4/'
t=trimesh.load(D+'torso_cut.ply',process=False); v=t.vertices.copy(); f=t.faces.copy()
sel=(v[:,0]<-0.185)&(v[:,1]>1.08)&(v[:,1]<1.22)
w=np.clip((v[:,1]-1.08)/0.03,0,1)*np.clip((1.22-v[:,1])/0.03,0,1)
v[:,0]+=np.where(sel,np.clip(-v[:,0]-0.185,0,None)*0.75*w,0)
tt0=trimesh.Trimesh(v,f,process=False); u0,c0=np.unique(tt0.edges_sorted,axis=0,return_counts=True)
bv=np.unique(u0[c0==1].ravel()); bv=bv[(np.abs(v[bv,0])>0.1)&(v[bv,1]>0.6)]
dd,_=cKDTree(v[bv]).query(v); near=dd<float(sys.argv[1]) if len(sys.argv)>1 else dd<0.015
kill=near[f].any(1); f=f[~kill]; print('eroded faces',kill.sum())
ms=pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(v,f)); ms.meshing_remove_unreferenced_vertices()
ms.compute_selection_by_small_disconnected_components_per_face(nbfaceratio=0.01); ms.meshing_remove_selected_vertices_and_faces()
ms.meshing_remove_duplicate_vertices(); ms.meshing_remove_unreferenced_vertices()
ms.meshing_close_holes(maxholesize=100000,newfaceselected=True,selfintersection=False,refinehole=True,refineholeedgelen=pymeshlab.PureValue(0.005))
ms.meshing_isotropic_explicit_remeshing(iterations=4,targetlen=pymeshlab.PureValue(0.005),selectedonly=True,featuredeg=80,checksurfdist=False)
m=ms.current_mesh(); V=m.vertex_matrix().copy(); F=m.face_matrix().copy(); fsel=m.face_selection_array()
cap=np.zeros(len(V),bool); cap[F[fsel].ravel()]=True
orig=np.ones(len(V),bool); orig[F[fsel].ravel()]=False; orig[F[~fsel].ravel()]=True  # verts touching old faces
inner=cap&~orig
side=inner&(np.abs(V[:,0])>0.1)&(V[:,1]>0.6)
kt=cKDTree(V[orig&(np.abs(V[:,0])>0.1)][:,[1,2]]); d,_=kt.query(V[side][:,[1,2]])
V[side,0]+=np.sign(V[side,0])*np.minimum(d*0.45,0.014)
# adjacency
e=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]); e=np.concatenate([e,e[:,::-1]])
A=sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(V),)*2).tocsr(); A.data[:]=1
W=sp.diags(1/np.asarray(A.sum(1)).ravel())@A
band=cap.copy()
for _ in range(6): band=band|((A@band.astype(float))>0)
wt=band.astype(float)[:,None]; wt[cap&~orig]=1
for _ in range(40):
    V=V+0.5*wt*(W@V-V); V=V-0.53*wt*(W@V-V)*-1 if False else V+(-0.53)*wt*(W@V-V)
tt=trimesh.Trimesh(V,F,process=False); u,c=np.unique(tt.edges_sorted,axis=0,return_counts=True)
print('faces',len(F),'cap',fsel.sum(),'bnd',(c==1).sum(),'nm',(c>2).sum(),'wt',tt.is_watertight)
tt.export(D+'body.ply')
